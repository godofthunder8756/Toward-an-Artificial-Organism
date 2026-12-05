"""Test addressed reliability as the common input to sensing and paid preservation."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
from statistics import median

import numpy as np

import live_register_reliability as live
from run_p6w_contextual_witness_correction import predict
from tools.provenance import record
from trackc_swap.monitor_forecast import sha


relay = live.relay
ridge = relay.live.prior.fit
OUT = Path('p7l_register_reliability/discovery')
SOURCES = ('../docs/P7L_REGISTER_RELIABILITY_PROTOCOL.md', 'run_p7l_register_reliability.py',
           'live_register_reliability.py', *live.allocation.SOURCES)
FITS = ('PUBLIC', 'LEGACY', 'RAW', 'OWN')
ARMS = (*FITS, 'MEAN', 'SWAP', 'CUT', 'RESCUE')
INITIAL = ('charge', 'threat', 'priority', 'thresholds', 'port', 'fee', 'accept', 'row', 'offset', 'internal',
           'drift', 'target', 'errors', 'gap', 'cut_gap', 'written', 'checksum_kept', 'checksum_cut')
ARCHIVE = (*live.FIRST_ORDER, *live.OUTCOMES, 'held', 'choice', 'risk')
FORCED = ('protected', 'checked', 'adc', 'earned', 'utility')


def monitor_features(gap):
    register = np.tile([0, 1], len(gap))
    return np.column_stack((gap.ravel(), register))


def reliability(gap, model):
    return predict(monitor_features(gap), model).reshape(gap.shape).clip(0., 1.)


def action_features(data, signal):
    bank = live.BANK
    context = np.column_stack((data['threat'][:, None] == bank, data['priority'][:, None] == bank,
                               data['port'], data['thresholds'], data['fee'], data['charge']))
    if signal is None:
        return context
    products = signal[:, :, None] * context[:, None, :]
    return np.column_stack((context, signal, products.reshape(len(signal), -1)))


def sample(args, law, offsets, variance, threshold, correction):
    directions = live.geometry(args)
    for offset in offsets:
        paired = relay.collect(args, law, (offset,), variance, threshold, correction, ('RETAINED',))
        for episode in paired['RETAINED']:
            yield live.Trial(episode, args, offset, law, directions)


def development(trials):
    sheets = []
    for trial in trials:
        state, gap, _, _ = trial.monitor()
        forced, feasible = trial.forced(state)
        sheets.append(trial.inputs(gap, forced, feasible))
    return relay.live.early.concatenate(sheets)


def fit(data):
    model = ridge(monitor_features(data['gap']), data['errors'].reshape(-1, 1).astype(float))
    risk = reliability(data['gap'], model)
    indicators = (None, data['accept'][:, None], data['gap'], risk)
    fitted = {}
    for k, signal in zip(FITS, indicators, strict=True):
        inputs = action_features(data, signal)
        relative = data['outcome'] - data['outcome'][:, :1]
        fitted[k] = [ridge(inputs[use], relative[use, j, None]) for j, use in enumerate(data['feasible'].T)]
    return model, fitted, data['errors'].mean(0)


def choose(data, signal, fitted):
    features = action_features(data, signal)
    forecasts = np.column_stack([predict(features, rule).ravel() for rule in fitted])
    return np.where(data['feasible'], forecasts, -np.inf).argmax(1)


def intervene(trial, model, fitted):
    powered, original, kept, full_work = trial.monitor()
    worn, interrupted, cut, cut_work = trial.monitor(cut=True)
    forced, feasible = trial.forced(powered)
    cut_forced, cut_feasible = trial.forced(worn)
    if (not np.array_equal(full_work, ~cut_work) or not np.array_equal(feasible, cut_feasible)
            or not relay.close(forced, cut_forced, live.FIRST_ORDER, 8e-6)
            or not relay.live.recurrent.same(forced, cut_forced, live.OUTCOMES)):
        raise ValueError('Cutting checksum power changed the available first-order branches or allowed work')
    data = trial.inputs(original, forced, feasible) | {'cut_gap': interrupted, 'checksum_kept': kept,
                                                        'checksum_cut': cut, 'written': trial.written}
    risk = reliability(original, model)
    risk_cut = reliability(interrupted, model)
    mean = np.broadcast_to(risk.mean(1, keepdims=True), risk.shape)
    signals = (None, data['accept'][:, None], original, risk, mean, risk[:, ::-1], risk_cut, risk)
    lanes = {}
    alternatives = np.array(live.ACTIONS)
    index = np.arange(trial.size)
    for k, signal in zip(ARMS, signals, strict=True):
        is_cut = k in ('CUT', 'RESCUE')
        learned = fitted[k] if k in FITS else fitted['OWN']
        acted = choose(data, signal, learned)
        power, check = alternatives[acted].T
        tape = trial.branch(worn if is_cut else powered, power, check)
        controls = cut_forced if is_cut else forced
        if not all(np.array_equal(tape[f], controls[f][index, acted]) for f in (*live.FIRST_ORDER, *live.OUTCOMES, 'held')):
            raise ValueError(f'{k} did not reproduce the physical forced outcome of its actual choice')
        consumed = signal if k in ('MEAN', 'SWAP', 'CUT') else risk
        lanes[k] = tape | {'choice': acted, 'risk': consumed}
    if not relay.live.recurrent.same(lanes['OWN'], lanes['RESCUE'], ('choice', *live.OUTCOMES)):
        raise ValueError('Rescuing only the monitor input did not restore actions and payoff')
    return data, lanes, {f: forced[f] for f in FORCED}


def assess(data, lanes, constant):
    live_mask = data['charge'] != 0
    arms = {}
    for k, tape in lanes.items():
        body, world = tape['earned'][live_mask].mean(0)
        arms[k] = {'utility': float(tape['utility'][live_mask].mean()), 'body': float(body), 'world': float(world),
                   'fresh': float(tape['checked'][live_mask].any(1).mean()),
                   'fresh_fee': float((tape['checked'][live_mask].any(1) * data['fee'][live_mask]).mean())}
    own = lanes['OWN']

    def contrast(k):
        other = lanes[k]
        power = (own['protected'][live_mask] != other['protected'][live_mask]).any(1)
        check = (own['checked'][live_mask] != other['checked'][live_mask]).any(1)
        return {'power': float(power.mean()), 'check': float(check.mean()), 'both': float((power & check).mean()),
                'gain': arms['OWN']['utility'] - arms[k]['utility']}

    swaps = {k: contrast(k) for k in ('MEAN', 'SWAP', 'CUT')}
    swap, cut = swaps['SWAP'], swaps['CUT']
    constant_brier = float(np.square(data['errors'] - constant).mean())
    brier = float(np.square(data['errors'] - own['risk']).mean())
    cut_brier = float(np.square(data['errors'] - lanes['CUT']['risk']).mean())
    gain = arms['OWN']['utility'] - max(arms[k]['utility'] for k in ('PUBLIC', 'LEGACY', 'RAW'))
    return {'arms': arms, 'changes': swaps, 'brier': brier, 'constant_brier': constant_brier, 'cut_brier': cut_brier,
            'gain': gain, 'funded': int(live_mask.sum()), 'opportunities': len(live_mask),
            'calibration_gate': constant_brier - brier >= .005,
            'address_gate': min(swap['power'], swap['check']) >= .05 and round(swap['gain'], 12) >= .02,
            'physical_gate': min(cut['power'], cut['check']) >= .02 and round(cut['gain'], 12) >= .01,
            'comparative_gate': round(gain, 12) >= .02}


def job(bundle, policy, inherited, destination=None):
    args, lineage, variance, threshold, correction = relay.prepared(bundle, policy, inherited)
    seed = args[0]
    train = development(sample(args, False, range(5230, 5236), variance, threshold, correction))
    model, fitted, constant = fit(train)
    arrays = {f'DEV_{k}': v for k, v in train.items()} | {f'MONITOR_{k}': v for k, v in model.items()}
    arrays.update({f'FIT_{arm}_{i}_{k}': v for arm, rules in fitted.items() for i, fitted_rule in enumerate(rules)
                   for k, v in fitted_rule.items()})
    row = {'seed': seed, 'lineage': lineage, 'result': {}}
    for law, shifted in relay.LAWS:
        runs = [intervene(trial, model, fitted) for trial in sample(args, shifted, range(5240, 5246), variance, threshold, correction)]
        data = relay.live.early.concatenate([part[0] for part in runs])
        lanes = {k: relay.live.early.concatenate([part[1][k] for part in runs]) for k in ARMS}
        forced = relay.live.early.concatenate([part[2] for part in runs])
        row['result'][law] = assess(data, lanes, constant)
        arrays.update({f'{law}_INITIAL_{k}': data[k] for k in INITIAL})
        arrays.update({f'{law}_FORCED_{k}': v for k, v in forced.items()})
        arrays.update({f'{law}_{arm}_{k}': tape[k] for arm, tape in lanes.items() for k in ARCHIVE})
    if destination is not None:
        files = relay.ledger.online.scheduled.live.live.continued
        row['archive'] = files.save_file(destination, seed, 'reliability', arrays)
        print(f'{seed}: per-register reliability, paired controls and actual decisions complete', flush=True)
    return row, arrays


def report(rows):
    lines = ['# P7l register-specific reliability', '', f'Audited {len(rows)} substrates.', '']
    for law, _ in relay.LAWS:
        results = [r['result'][law] for r in rows]
        lines += [f'## {law}', '', *(f'{k} {sum(r[k] for r in results)}/{len(rows)}.' for k in
                                     ('calibration_gate', 'address_gate', 'physical_gate', 'comparative_gate')), '',
                  '| Arm | Net tokens | Body accuracy | World accuracy | Fresh fraction | Fresh fee |',
                  '| --- | ---: | ---: | ---: | ---: | ---: |']
        for k in ARMS:
            cells = [f'{median(r["arms"][k][f] for r in results):.6f}' for f in
                     ('utility', 'body', 'world', 'fresh', 'fresh_fee')]
            lines.append(f'| {k} | ' + ' | '.join(cells) + ' |')
        lines += ['', '| Intervention | Power switches | Check switches | Both | Intact net advantage |',
                  '| --- | ---: | ---: | ---: | ---: |']
        for k in ('MEAN', 'SWAP', 'CUT'):
            cells = [f'{median(r["changes"][k][f] for r in results):.6f}' for f in ('power', 'check', 'both', 'gain')]
            lines.append(f'| {k} | ' + ' | '.join(cells) + ' |')
        lines += ['', *(f'{k} {median(r[k] for r in results):.6f}.' for k in ('brier', 'constant_brier', 'cut_brier', 'gain')),
                  f'Funded {sum(r["funded"] for r in results)} of {sum(r["opportunities"] for r in results)}.', '']
    return '\n'.join(lines)


def verify():
    saved = json.loads((OUT / 'raw.json').read_text(encoding='utf-8'))
    if any(sha(p) != h for p, h in (saved['sources'] | saved['provenance']['modules_sha256']).items()):
        raise ValueError('Source hash mismatch')
    files = relay.ledger.online.scheduled.live.live.continued
    with ProcessPoolExecutor(max_workers=4) as pool:
        results = [pool.submit(job, *data) for data in relay.inputs()]
        for result, item in zip(results, saved['runs'], strict=True):
            row, arrays = result.result()
            archived = files.read_file(item['archive'])
            if (row != {k: v for k, v in item.items() if k != 'archive'} or archived.keys() != arrays.keys()
                    or not all(np.array_equal(archived[k], v, equal_nan=True) for k, v in arrays.items())):
                raise ValueError('Register estimate, read/protection paths or reward failed to replay')
    if (OUT / 'REPORT.md').read_text(encoding='utf-8') != report(saved['runs']):
        raise ValueError('Report differs')
    print('Replayed calibration, physical checks and both live decisions')


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('--verify', action='store_true')
    if parser.parse_args().verify:
        verify()
        return
    provenance = record('run_p7l_register_reliability')
    if not provenance['tracked_tree_clean']:
        raise SystemExit('Commit the design before evaluating')
    target = OUT / 'artifacts'
    target.mkdir(parents=True, exist_ok=False)
    with ProcessPoolExecutor(max_workers=4) as pool:
        futures = [pool.submit(job, *data, str(target)) for data in relay.inputs()]
        rows = [result.result()[0] for result in futures]
    raw = {'runs': rows, 'provenance': provenance, 'sources': {p: sha(p) for p in SOURCES}}
    (OUT / 'raw.json').write_bytes((json.dumps(raw, indent=2) + '\n').encode())
    (OUT / 'REPORT.md').write_bytes(report(rows).encode())
    print(report(rows))


if __name__ == '__main__':
    main()
