"""Compose learned probabilities for separate consumers into one live decision."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
from statistics import median

import numpy as np

import run_p7l_register_reliability as study
import run_p7m_recurring_register_renewal as closure
from run_p6w_contextual_witness_correction import predict as predict_joint
from tools.provenance import record
from trackc_swap.monitor_forecast import sha


relay, live = study.relay, study.live
logistic = relay.source.coherent
OUT = Path('p7n_factored_confidence/discovery')
SOURCES = ('../docs/P7N_FACTORED_CONFIDENCE_PROTOCOL.md', 'run_p7n_factored_confidence.py',
           str(study.OUT / 'raw.json'), *closure.SOURCES)
FACTORED = ('MARGIN', 'OLD_BIT', 'RAW', 'RISK')
ARMS = (*FACTORED, 'JOINT', 'MEAN', 'SWAP')
ROLES = ('UNPOWERED', 'POWERED', 'FRESH')
KEEP = (*live.OUTCOMES, 'adc', 'choice')


def inputs(trial, state, gap, forced, feasible, monitor):
    data = trial.inputs(gap, forced, feasible)
    data['content'] = live.projection(state, trial.contacts[:, :2]).numpy() / trial.scale + trial.current_noise
    data['risk'] = study.reliability(gap, monitor)
    roles = np.where(forced['checked'], 2, forced['protected'].astype(np.int8))
    bank = live.BANK
    canonical = np.column_stack(((1 - bank) * 3, bank * 3, bank + 1))
    local = forced['earned'][:, canonical, bank[:, None]]
    mask = np.stack((np.ones_like(data['port']), np.broadcast_to(data['charge'][:, None] > 0, data['port'].shape),
                     data['port']), axis=2)
    expanded = local[np.arange(trial.size)[:, None, None], bank, roles]
    if not np.array_equal(expanded, forced['earned']):
        raise ValueError('A predicted consumer is coupled to an action outside its own observation or power')
    return data | {'local': local, 'local_feasible': mask}


def phase(trial, monitor):
    state, gap, _, _ = trial.monitor()
    branches, available = trial.forced(state)
    return state, branches, inputs(trial, state, gap, branches, available, monitor)


def features(data, signal):
    margin = (data['content'] - data['thresholds']).clip(-2., 2.)
    distance = np.abs(margin)
    threat = data['threat'][:, None] == live.BANK
    register = np.broadcast_to(live.BANK, margin.shape)
    base = (margin, distance, data['thresholds'], margin * data['thresholds'], register, threat, threat * distance)
    augmentation = () if signal is None else (signal, np.square(signal), signal * distance)
    return np.stack((*base, *augmentation), axis=2)


def joint_features(data):
    risk_and_content = np.column_stack((data['content'], data['risk']))
    return study.action_features(data, risk_and_content)


def signals(data):
    return {'MARGIN': None, 'OLD_BIT': np.broadcast_to(data['accept'][:, None], data['risk'].shape),
            'RAW': data['gap'], 'RISK': data['risk'], 'MEAN': np.broadcast_to(data['risk'].mean(1, keepdims=True), data['risk'].shape),
            'SWAP': data['risk'][:, ::-1]}


def fit(data):
    channel = {}
    for k in FACTORED:
        values = features(data, signals(data)[k])
        channel[k] = []
        for status in range(len(ROLES)):
            visible = data['local_feasible'][:, :, status]
            target = data['local'][:, :, status][visible]
            channel[k].append(logistic.fit(values[visible], np.full(len(target), .5), target, np.ones(len(target))))
    context = joint_features(data)
    relative = data['outcome'] - data['outcome'][:, :1]
    channel['JOINT'] = [study.ridge(context[use], relative[use, j, None]) for j, use in enumerate(data['feasible'].T)]
    return channel


def action_roles(data):
    power, check = np.array(live.ACTIONS).T
    protected = (power[:, None] == live.BANK) & (data['charge'][:, None, None] > 0)
    fresh = check[:, None] == live.BANK
    return np.where(fresh, 2, protected.astype(np.int8))


def compose(data, probabilities):
    requested = action_roles(data)
    potential = probabilities[np.arange(len(requested))[:, None, None], live.BANK, requested]
    weights = 1 + (data['priority'][:, None] == live.BANK)
    billed = np.array(live.ACTIONS)[:, 1] >= 0
    return (potential * weights[:, None]).sum(2) - data['fee'][:, None] * billed


def execute(trial, monitor, fitted):
    state, forced, data = phase(trial, monitor)
    for k, enabled in enumerate(data['feasible'].T):
        registered = np.where(forced['checked'], 2, forced['protected'].astype(np.int8))
        if not np.array_equal(action_roles(data)[enabled, k], registered[enabled, k]):
            raise ValueError('The value composer misidentified the physical role of a feasible action')
    lanes = {}
    views = signals(data)
    for arm in ARMS:
        if arm == 'JOINT':
            scores = np.column_stack([predict_joint(joint_features(data), head).ravel() for head in fitted[arm]])
            probability = np.zeros((trial.size, 2, 3))
        else:
            model = 'RISK' if arm in ('SWAP', 'MEAN') else arm
            x = features(data, views[arm])
            flat = x.reshape(-1, x.shape[-1])
            anchor = np.full(len(flat), .5)
            probability = np.stack([logistic.predict(flat, anchor, head).reshape(-1, 2) for head in fitted[model]], axis=2)
            scores = compose(data, probability)
        choice = np.where(data['feasible'], scores, -np.inf).argmax(1)
        power, check = np.array(live.ACTIONS)[choice].T
        result = trial.branch(state, power, check)
        if not all(np.array_equal(result[k], forced[k][np.arange(trial.size), choice]) for k in (*live.OUTCOMES, *live.FIRST_ORDER)):
            raise ValueError(f'{arm} selected a branch it failed to physically execute')
        lanes[arm] = result | {'choice': choice, 'probability': probability}
    return data, lanes


def assess(data, lanes):
    funded = data['charge'] > 0
    arms = {}
    for k, val in lanes.items():
        body, world = val['earned'][funded].mean(0)
        probabilities = {}
        for i, name in enumerate(ROLES):
            use = data['local_feasible'][:, :, i]
            if k != 'JOINT':
                probabilities[name] = float(np.square(data['local'][:, :, i][use] - val['probability'][:, :, i][use]).mean())
        arms[k] = {'utility': float(val['utility'][funded].mean()), 'body': float(body), 'world': float(world),
                   'fresh': float(val['checked'][funded].any(1).mean()), 'protected_body': float(val['protected'][funded, 0].mean()),
                   'brier': probabilities}
    intact = arms['RISK']['utility']
    factor = intact - arms['JOINT']['utility']
    value = intact - max(arms[k]['utility'] for k in ('MARGIN', 'OLD_BIT'))
    raw = intact - arms['RAW']['utility']
    swap = intact - arms['SWAP']['utility']
    power = float((lanes['RISK']['protected'][funded] != lanes['SWAP']['protected'][funded]).any(1).mean())
    fresh = float((lanes['RISK']['checked'][funded] != lanes['SWAP']['checked'][funded]).any(1).mean())
    return {'arms': arms, 'factored_gain': factor, 'value_gain': value, 'raw_gain': raw, 'swap_gain': swap,
            'swap_protection': power, 'swap_fresh': fresh, 'funded': int(funded.sum()),
            'factor_gate': round(factor, 12) >= .015, 'confidence_gate': round(value, 12) >= .015,
            'raw_gate': round(raw, 12) >= .015, 'address_gate': min(power, fresh) >= .02 and round(swap, 12) >= .01}


def job(bundle, policy, inherited, frozen, directory=None):
    args, lineage, variance, threshold, correction = relay.prepared(bundle, policy, inherited)
    seed = args[0]
    if seed != frozen['seed'] or lineage != frozen['lineage']:
        raise ValueError('The calibration originated on a different carrier')
    monitor, _ = closure.weights_of(frozen)
    slices = [phase(t, monitor)[2] for t in study.sample(args, False, range(5260, 5266), variance, threshold, correction)]
    development = relay.live.early.concatenate(slices)
    fitted = fit(development)
    arrays = {f'DEV_{k}': v for k, v in development.items()}
    arrays.update({f'MODEL_{k}_{i}_{f}': value for k, fits in fitted.items() for i, head in enumerate(fits) for f, value in head.items()})
    row = {'seed': seed, 'lineage': lineage, 'result': {}}
    for law, shifted in relay.LAWS:
        runs = [execute(trial, monitor, fitted) for trial in study.sample(args, shifted, range(5270, 5276), variance, threshold, correction)]
        data = relay.live.early.concatenate([part[0] for part in runs])
        lanes = {k: relay.live.early.concatenate([part[1][k] for part in runs]) for k in ARMS}
        row['result'][law] = assess(data, lanes)
        arrays.update({f'{law}_INITIAL_{k}': value for k, value in data.items()})
        arrays.update({f'{law}_{k}_{field}': lane[field] for k, lane in lanes.items() for field in (*KEEP, 'probability')})
    if directory is not None:
        files = relay.ledger.online.scheduled.live.live.continued
        row['archive'] = files.save_file(directory, seed, 'factored', arrays)
        print(f'{seed}: factored consumer predictions, selected actions and reward complete', flush=True)
    return row, arrays


def report(rows):
    lines = ['# P7n factored confidence', '', f'Audited {len(rows)} substrates.', '']
    for law, _ in relay.LAWS:
        results = [r['result'][law] for r in rows]
        lines += [f'## {law}', '', *(f'{k} {sum(r[k] for r in results)}/{len(rows)}.' for k in
                                     ('factor_gate', 'confidence_gate', 'raw_gate', 'address_gate')), '',
                  '| Arm | Net tokens | Body | World | Fresh reads | Body power | Unpowered Brier | Powered Brier | Fresh Brier |',
                  '| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |']
        for k in ARMS:
            cells = [f'{median(r["arms"][k][f] for r in results):.6f}' for f in ('utility', 'body', 'world', 'fresh', 'protected_body')]
            cells.extend([f'{median(r["arms"][k]["brier"][f] for r in results):.6f}' if k != 'JOINT' else '—' for f in ROLES])
            lines.append(f'| {k} | ' + ' | '.join(cells) + ' |')
        lines += ['', *(f'{k} {median(r[k] for r in results):+.6f}.' for k in
                        ('factored_gain', 'value_gain', 'raw_gain', 'swap_gain', 'swap_protection', 'swap_fresh')),
                  f'Funded {sum(row["funded"] for row in results)}.', '']
    return '\n'.join(lines)


def verify():
    saved = json.loads((OUT / 'raw.json').read_text(encoding='utf-8'))
    if any(sha(p) != h for p, h in (saved['sources'] | saved['provenance']['modules_sha256']).items()):
        raise ValueError('Source hash mismatch')
    load = relay.ledger.online.scheduled.live.live.continued.read_file
    with ProcessPoolExecutor(max_workers=4) as pool:
        futures = [pool.submit(job, *data) for data in closure.inputs()]
        for future, item in zip(futures, saved['runs'], strict=True):
            row, arrays = future.result()
            archived = load(item['archive'])
            if (row != {k: v for k, v in item.items() if k != 'archive'} or archived.keys() != arrays.keys()
                    or not all(np.array_equal(archived[k], v, equal_nan=True) for k, v in arrays.items())):
                raise ValueError('Factored prediction or causal choices did not replay')
    if (OUT / 'REPORT.md').read_text(encoding='utf-8') != report(saved['runs']):
        raise ValueError('Report differs')
    print('Replayed the fitted models, all physical choices and scored predictions')


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('--verify', action='store_true')
    if parser.parse_args().verify:
        verify()
        return
    provenance = record('run_p7n_factored_confidence')
    if not provenance['tracked_tree_clean']:
        raise SystemExit('Commit the design before evaluating')
    target = OUT / 'artifacts'
    target.mkdir(parents=True, exist_ok=False)
    with ProcessPoolExecutor(max_workers=4) as pool:
        futures = [pool.submit(job, *data, str(target)) for data in closure.inputs()]
        rows = [result.result()[0] for result in futures]
    raw = {'runs': rows, 'provenance': provenance, 'sources': {p: sha(p) for p in SOURCES}}
    (OUT / 'raw.json').write_bytes((json.dumps(raw, indent=2) + '\n').encode())
    (OUT / 'REPORT.md').write_bytes(report(rows).encode())
    print(report(rows))


if __name__ == '__main__':
    main()
