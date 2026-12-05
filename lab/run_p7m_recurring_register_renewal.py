"""Test whether acquisitions restore the registers and evidence used by later choices."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
from statistics import median

import numpy as np

import live_recurring_register_renewal as recurrence
import run_p7l_register_reliability as study
from tools.provenance import record
from trackc_swap.monitor_forecast import sha


relay, live = study.relay, study.live
OUT = Path('p7m_recurring_register_renewal/discovery')
SOURCES = ('../docs/P7M_RECURRING_REGISTER_RENEWAL_PROTOCOL.md', 'run_p7m_recurring_register_renewal.py',
           'live_recurring_register_renewal.py', str(study.OUT / 'raw.json'), *study.SOURCES)
ARMS = recurrence.ARMS
KEEP = ('row', 'charge', 'paid', 'drift', 'target', 'thresholds', 'port', 'fee', 'accept', 'gain', 'damaged', 'risk',
        'checksum_kept', 'initial_state', 'held', 'final_projection', 'renewed_projection', 'receipt', 'pulses',
        'choice', 'adc', 'actions', 'earned', 'utility', 'protected', 'checked', 'errors')


def execute(initial, seed, offset, shifted, monitor, weights):
    schedules = [recurrence.Schedule(initial, seed, offset, shifted, phase) for phase in range(recurrence.ROUNDS)]
    previous = {k: None for k in ARMS}
    lanes = {k: [] for k in ARMS}
    actions = np.array(live.ACTIONS)
    for phase, schedule in enumerate(schedules):
        physical = {}
        for k in ARMS:
            start = previous[k]
            trial = initial if phase == 0 else recurrence.Round(initial, start, schedule)
            state, gap, kept, _ = trial.monitor()
            if k == 'RESCUE' and phase:
                current = live.projection(state, trial.contacts[:, :2]).numpy() / trial.scale + trial.current_noise
                paired = physical['LOOP'][1] + trial.checksum_noise
                gap = np.abs(paired - live.checksum(current))
            physical[k] = (state, kept, trial)
            data = recurrence.inputs(trial, gap)
            risk = study.reliability(gap, monitor)
            head = k if phase and k in ('PUBLIC', 'RAW') else 'OWN'
            signal = {'OWN': risk, 'PUBLIC': None, 'RAW': gap}[head]
            choice = study.choose(data, signal, weights[head])
            chosen_power, chosen_check = actions[choice].T
            act = trial.branch(state, chosen_power, chosen_check)
            following = recurrence.renew(trial, act, k, schedule.receipt, initial.scale)
            carried = initial.encoded if start is None else start['state']
            archived = act | data | {'choice': choice, 'risk': risk, 'checksum_kept': kept, 'initial_state': carried.numpy(),
                                     'row': trial.tape['row'], 'target': trial.tape['targets'], 'drift': trial.drift,
                                     'gain': np.broadcast_to(trial.scale, act['damaged'].shape),
                                     'paid': following['paid'], 'receipt': following['receipt'],
                                     'renewed_projection': following['renewed_projection'], 'pulses': following['pulses'],
                                     'errors': np.abs(act['damaged'] / trial.scale - trial.tape['targets']) > .18}
            lanes[k].append(archived)
            previous[k] = following
            if not np.array_equal(following['pulses'], 2 * act['checked'].sum(1)):
                raise ValueError('The resettable evidence store did not get its paid write pulses')
        original = lanes['LOOP'][phase]
        for k in ARMS:
            stable = ('target', 'thresholds', 'port', 'fee', 'drift', 'accept', 'row')
            if not relay.live.recurrent.same(original, lanes[k][phase], stable):
                raise ValueError(f'{k} changed the body or world challenge it was given')
            if phase == 0 and not relay.live.recurrent.same(original, lanes[k][phase], ('choice', 'charge', *live.OUTCOMES)):
                raise ValueError(f'{k} changed actual behavior before the first potential renewal')
            if phase and not np.array_equal(lanes[k][phase]['charge'], lanes[k][phase - 1]['paid']):
                raise ValueError(f'{k} lost the charge earned by its actual previous world response')
        if not relay.live.recurrent.same(original, lanes['RESCUE'][phase], ('choice', 'charge', 'paid', *live.OUTCOMES)):
            raise ValueError('Rescuing the paired receipt failed to restore the later behavior and power')
        if phase == 1:
            comparison = [physical[k] for k in ('LOOP', 'STALE')]
            alternatives_a, feasible_a = comparison[0][2].forced(comparison[0][0])
            alternatives_b, feasible_b = comparison[1][2].forced(comparison[1][0])
            if (not np.array_equal(feasible_a, feasible_b) or not relay.close(alternatives_a, alternatives_b, live.FIRST_ORDER, 1e-8)
                    or not relay.live.recurrent.same(alternatives_a, alternatives_b, live.OUTCOMES)
                    or not relay.live.recurrent.same(original, lanes['STALE'][phase], ('charge', 'gain', 'errors'))):
                raise ValueError('The first receipt intervention changed a first-order potential outcome')
    return {k: {f: np.stack([part[f] for part in stages], axis=1) for f in KEEP} for k, stages in lanes.items()}


def assess(lanes):
    arms = {}
    for k, tape in lanes.items():
        loss = np.square(tape['risk'] - tape['errors'])
        arms[k] = {'round0': float(tape['utility'][:, 0].mean()), 'round1': float(tape['utility'][:, 1].mean()),
                   'round2': float(tape['utility'][:, 2].mean()), 'later': float(tape['utility'][:, 1:].mean()),
                   'body': float(tape['earned'][:, 1:, 0].mean()), 'world': float(tape['earned'][:, 1:, 1].mean()),
                   'brier': float(loss[:, 1].mean()), 'fresh': float(tape['checked'][:, 1:].any(2).mean()),
                   'charged': float(tape['charge'][:, 1:].mean())}
    own = arms['LOOP']['later']
    repair_gain = own - arms['READ_ONLY']['later']
    monitor_gain = own - arms['STALE']['later']
    causal_risk = arms['STALE']['brier'] - arms['LOOP']['brier']
    comparative = own - max(arms[k]['later'] for k in ('PUBLIC', 'RAW'))
    intact, stale, read = (lanes[k] for k in ('LOOP', 'STALE', 'READ_ONLY'))
    funded = intact['charge'][:, 1] > 0
    power = float((intact['protected'][funded, 1] != stale['protected'][funded, 1]).any(1).mean())
    check = float((intact['checked'][:, 1] != stale['checked'][:, 1]).any(1).mean())
    future_charge = float(np.mean(intact['charge'][:, 2] != read['charge'][:, 2]))
    return {'arms': arms, 'repair_gain': repair_gain, 'monitor_gain': monitor_gain, 'causal_risk': causal_risk,
            'comparative': comparative, 'power': power, 'check': check, 'future_charge': future_charge,
            'renewal_gate': round(repair_gain, 12) >= .02, 'comparative_gate': round(comparative, 12) >= .02,
            'receipt_gate': causal_risk >= .005 and min(power, check) >= .02 and round(monitor_gain, 12) >= .01}


def inputs():
    records = json.loads((study.OUT / 'raw.json').read_text(encoding='utf-8'))['runs']
    index = {row['seed']: row for row in records}
    return [(*args, index[args[1]['seed']]) for args in relay.inputs()]


def weights_of(item):
    files = relay.ledger.online.scheduled.live.live.continued
    saved = files.read_file(item['archive'])

    def model(prefix):
        return {name.removeprefix(prefix): v for name, v in saved.items() if name.startswith(prefix)}

    monitor = model('MONITOR_')
    weights = {k: [model(f'FIT_{k}_{i}_') for i in range(len(live.ACTIONS))] for k in ('OWN', 'RAW', 'PUBLIC')}
    return monitor, weights


def job(bundle, policy, inherited, fitted, directory=None):
    args, lineage, variance, threshold, correction = relay.prepared(bundle, policy, inherited)
    seed = args[0]
    if fitted['seed'] != seed or fitted['lineage'] != lineage:
        raise ValueError('The recurrent assay got a foreign reliability observer')
    monitor, weights = weights_of(fitted)
    arrays = {}
    row = {'seed': seed, 'lineage': lineage, 'result': {}}
    for law, shifted in relay.LAWS:
        tapes = []
        for trial in study.sample(args, shifted, range(5250, 5256), variance, threshold, correction):
            offset = int(trial.tape['offset'][0])
            tapes.append(execute(trial, seed, offset, shifted, monitor, weights))
        lanes = {k: relay.live.early.concatenate([t[k] for t in tapes]) for k in ARMS}
        row['result'][law] = assess(lanes)
        arrays.update({f'{law}_{k}_{f}': lane[f] for k, lane in lanes.items() for f in KEEP})
    if directory is not None:
        files = relay.ledger.online.scheduled.live.live.continued
        row['archive'] = files.save_file(directory, seed, 'renewal', arrays)
        print(f'{seed}: recurrent registers, returned charge and receipt rescue complete', flush=True)
    return row, arrays


def report(rows):
    lines = ['# P7m recurrent register renewal', '', f'Audited {len(rows)} substrates.', '']
    for law, _ in relay.LAWS:
        results = [r['result'][law] for r in rows]
        lines += [f'## {law}', '', *(f'{k} {sum(r[k] for r in results)}/{len(rows)}.' for k in
                                     ('renewal_gate', 'receipt_gate', 'comparative_gate')), '',
                  '| Arm | Round 0 | Round 1 | Round 2 | Later net | Body | World | Brier in round 1 | Later fresh | Later charge |',
                  '| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |']
        for k in ARMS:
            cells = [f'{median(r["arms"][k][f] for r in results):.6f}' for f in
                     ('round0', 'round1', 'round2', 'later', 'body', 'world', 'brier', 'fresh', 'charged')]
            lines.append(f'| {k} | ' + ' | '.join(cells) + ' |')
        lines += ['', *(f'{k} {median(r[k] for r in results):+.6f}.' for k in
                        ('repair_gain', 'monitor_gain', 'causal_risk', 'comparative', 'power', 'check', 'future_charge')), '']
    return '\n'.join(lines)


def verify():
    saved = json.loads((OUT / 'raw.json').read_text(encoding='utf-8'))
    if any(sha(p) != h for p, h in (saved['sources'] | saved['provenance']['modules_sha256']).items()):
        raise ValueError('Source hash mismatch')
    load = relay.ledger.online.scheduled.live.live.continued.read_file
    with ProcessPoolExecutor(max_workers=4) as pool:
        futures = [pool.submit(job, *data) for data in inputs()]
        for future, item in zip(futures, saved['runs'], strict=True):
            row, arrays = future.result()
            archived = load(item['archive'])
            if (row != {k: v for k, v in item.items() if k != 'archive'} or archived.keys() != arrays.keys()
                    or not all(np.array_equal(archived[k], v, equal_nan=True) for k, v in arrays.items())):
                raise ValueError('The continuous state, receipt or earned charge did not replay')
    if (OUT / 'REPORT.md').read_text(encoding='utf-8') != report(saved['runs']):
        raise ValueError('Report differs')
    print('Replayed actual carried contents, receipt intervention and recurring payments')


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('--verify', action='store_true')
    if parser.parse_args().verify:
        verify()
        return
    provenance = record('run_p7m_recurring_register_renewal')
    if not provenance['tracked_tree_clean']:
        raise SystemExit('Commit the design before evaluating')
    target = OUT / 'artifacts'
    target.mkdir(parents=True, exist_ok=False)
    with ProcessPoolExecutor(max_workers=4) as pool:
        futures = [pool.submit(job, *data, str(target)) for data in inputs()]
        rows = [result.result()[0] for result in futures]
    raw = {'runs': rows, 'provenance': provenance, 'sources': {p: sha(p) for p in SOURCES}}
    (OUT / 'raw.json').write_bytes((json.dumps(raw, indent=2) + '\n').encode())
    (OUT / 'REPORT.md').write_bytes(report(rows).encode())
    print(report(rows))


if __name__ == '__main__':
    main()
