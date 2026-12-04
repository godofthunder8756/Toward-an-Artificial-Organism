"""Test learned live midpoint writes and equal-exposure order effects."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
from statistics import median

import numpy as np
import torch

import live_midpoint_upkeep as midpoint
import run_p6zn_route_order_reduction as history
from run_p6w_contextual_witness_correction import predict
from tools.provenance import record
from trackc_swap.monitor_forecast import sha


timed = history.timed
before, live, ledger = timed.before, timed.live, timed.ledger
OUT = Path('p6zo_midpoint_coupled_upkeep/discovery')
SOURCES = ('../docs/P6ZO_MIDPOINT_COUPLED_UPKEEP_PROTOCOL.md', 'run_p6zo_midpoint_coupled_upkeep.py',
           'test_p6zo_midpoint_coupled_upkeep.py', 'live_midpoint_upkeep.py', str(history.OUT / 'raw.json'),
           *history.SOURCES)
CONTROLS = ('BLIND', 'INNOVATION', 'APPLY', 'SKIP')
LANES = ('ACTIVE', *CONTROLS, 'REFLECTED', 'ORDER_APPLY', 'ORDER_SKIP')
KEEP = ('batch', 'target', 'selected', 'answers', 'calibration', 'fault_probability', 'risk_live', 'component',
        'precision', 'query', 'setting', 'lesion', 'prior', 'cue_read', 'offered', 'mid_write', 'pulse', 'hint',
        'reserve', 'first_cache', 'mid_before', 'mid_after', 'held_state', 'payoff', 'true', 'remeasured',
        'drop', 'first_drop', 'active_contacts')


def values(tape):
    utility, fault, combined = before.outcomes(tape)
    cost = midpoint.PRICE * tape['mid_write']
    return utility - cost, fault, combined - cost


def features(context, cue=True):
    difference = context['pulse'] - context['prior']
    x = np.column_stack((context['prior'], context['pulse'], difference, np.abs(difference),
                         context['first_cache'], context['precision'], context['component'], context['hint'],
                         context['reserve'], context['query'], np.eye(len(live.SETTINGS))[context['setting']]))
    if cue:
        signal = context['cue_read'].clip(-1., 1.)
        x = np.column_stack((x, signal, np.abs(signal)))
    return x


def innovation(context):
    noise = np.where(context['precision'], .28, .10)
    return -np.abs(context['pulse'] - context['prior']) / noise


def fit(dev):
    no, yes = (dev[k] for k in ('SKIP', 'APPLY'))
    use = no['offered']
    sample = timed.subset(no, use)
    gain = (values(yes)[2] - values(no)[2])[use]
    models = {k: live.prior.fit(features(sample, cue=include), gain[:, None])
              for k, include in (('ACTIVE', True), ('BLIND', False))}
    return models, before.choose_threshold(innovation(sample), gain)


def controllers(models=None, cutoff=None):
    def always(value):
        return lambda context: value

    initial = {'SKIP': (always(False), False), 'APPLY': (always(True), False)}
    if models is None:
        return initial

    def active(x):
        return predict(features(x), models['ACTIVE']).ravel() >= 0.

    def blind(x):
        return predict(features(x, cue=False), models['BLIND']).ravel() >= 0.

    def reflected(x):
        cue = x['cue_read']
        substitute = np.copysign(np.maximum(.55 - np.abs(cue), 0.), cue)
        return active(x | {'cue_read': substitute})

    return initial | {'ACTIVE': (active, False), 'BLIND': (blind, False),
                      'INNOVATION': (lambda x: innovation(x) <= cutoff, False), 'REFLECTED': (reflected, False),
                      'ORDER_APPLY': (always(True), True), 'ORDER_SKIP': (always(False), True)}


def collect(seed, config, grouped, detectors, cutoff, reads, shifted, offsets, lanes):
    groups = {key: [] for key in lanes}
    for offset in offsets:
        donor = midpoint.batch(seed, offset, config, grouped, detectors, cutoff, reads, shifted, None)['current']
        for key, (rule, reverse) in lanes.items():
            tape = midpoint.batch(seed, offset, config, grouped, detectors, cutoff, reads, shifted, rule, donor, reverse)
            groups[key].append(tape)
    return {k: live.early.concatenate(v) for k, v in groups.items()}


def verify_lanes(lanes):
    no, yes = (lanes[k] for k in ('SKIP', 'APPLY'))
    shared = ('batch', 'query', 'setting', 'target', 'offered', 'reserve', 'component', 'precision', 'remeasured',
              'lesion', 'active_contacts', 'work', 'installed', 'history_audit')
    for k, tape in lanes.items():
        if not live.recurrent.same(no, tape, shared) or not np.all(tape['active_contacts'] == 5):
            raise ValueError(f'A midpoint lane altered the shared physics and budget: {k}')
        if not np.allclose(no['pulse'], tape['pulse'], atol=0., rtol=0., equal_nan=True):
            raise ValueError('A midpoint lane saw a different pilot reference')
        if k.startswith('ORDER_'):
            if not np.array_equal(no['drop'], tape['first_drop']) or not np.array_equal(no['first_drop'], tape['drop']):
                raise ValueError('The reverse order changed the dose of physical protection')
            continue
        if not live.recurrent.same(no, tape, ('first_drop', 'drop', 'mid_before', 'cue_read', 'prior')):
            raise ValueError('The midpoint lane altered pre-write evidence')
        write = tape['mid_write']
        for name in ('selected', 'spent', 'choice', 'clear', 'payoff'):
            expected = ledger.choose(no[name], yes[name], write)
            if not np.array_equal(tape[name], expected):
                raise ValueError(f'A midpoint lane did not reproduce exact outcome {name} in {k}')
        for name in ('answers', 'current', 'calibration', 'risk_live', 'fault_probability', 'held_state'):
            expected = ledger.choose(no[name], yes[name], write)
            if not np.allclose(tape[name], expected, atol=1e-5, rtol=0):
                raise ValueError(f'A midpoint lane did not reproduce numeric outcome {name} in {k}')


def order_test(lanes):
    a, b, no, other = (lanes[k] for k in ('APPLY', 'ORDER_APPLY', 'SKIP', 'ORDER_SKIP'))
    if not np.array_equal(a['mid_write'], b['mid_write']):
        raise ValueError('The forced write orders used different midpoint budgets')
    if any(not np.array_equal(no[k], other[k]) for k in ('selected', 'payoff')) or not np.allclose(
            no['calibration'], other['calibration'], rtol=0, atol=1e-5):
        raise ValueError('The verified count-only baseline no longer holds without a write')
    use = a['mid_write'] & ~a['remeasured']
    if not use.any():
        raise ValueError('No unrefreshed midpoint confirmations were observed')
    rows = np.flatnonzero(use)
    address = a['component'][rows]
    gap = np.abs(a['calibration'][rows, address] - b['calibration'][rows, address])
    moved = float(np.mean(gap >= .01))
    return {'orders_moved': moved, 'order_median_gap': float(np.median(gap)),
            'order_choice_change': float(np.mean(a['selected'][rows] != b['selected'][rows])),
            'order_gate': bool(moved >= .10), 'n_order': int(use.sum())}


def assess(lanes):
    verify_lanes(lanes)
    orders = order_test(lanes)
    reports = {}
    for k, tape in lanes.items():
        utility, fault, joint = values(tape)
        rows = np.flatnonzero(~tape['remeasured'])
        errors = tape['calibration'][rows, tape['component'][rows]] - tape['true'][rows, tape['component'][rows]]
        reports[k] = {'joint': float(joint.mean()), 'utility': float(utility.mean()), 'fault_brier': float(fault.mean()),
                      'calibration_mse': float(np.square(errors).mean()), 'write_rate': float(tape['mid_write'].mean()),
                      'repair_rate': float(tape['spent'].mean()), 'legacy_payoff': float(tape['payoff'].sum(1).mean())}
    active = reports['ACTIVE']
    gain = min(active['joint'] - reports[k]['joint'] for k in CONTROLS)
    harm = max(max(reports[k]['utility'] - active['utility'], active['fault_brier'] - reports[k]['fault_brier']) for k in CONTROLS)
    use = lanes['ACTIVE']['offered']
    change = float(np.mean((lanes['ACTIVE']['mid_write'] != lanes['REFLECTED']['mid_write'])[use]))
    delta = float(np.mean((values(lanes['ACTIVE'])[2] - values(lanes['REFLECTED'])[2])[use]))
    oracle = float(np.maximum(values(lanes['APPLY'])[2], values(lanes['SKIP'])[2]).mean())
    return orders | {'arms': reports, 'gain': gain, 'oracle_room': oracle - max(reports[k]['joint'] for k in CONTROLS),
                     'cue_changes': change, 'cue_value': delta, 'value_gate': bool(gain >= .0015 and harm <= .002),
                     'causal_gate': bool(change >= .05 and delta >= .0005)}


def job(bundle, directory=None):
    torch.set_num_threads(1)
    (source, old), witness = bundle
    seed = old['seed']
    config, grouped, detectors, cutoff, lineage = ledger.references(source)
    if seed != witness['seed'] or lineage != old['lineage'] or lineage != witness['lineage']:
        raise ValueError('Midpoint intervention uses an inconsistent parent reader')
    files = ledger.online.scheduled.live.live.continued
    reads = live.policy_fit(files.read_file(old['archive']))
    dev = collect(seed, config, grouped, detectors, cutoff, reads, False, range(4900, 4908), controllers())
    verify_lanes(dev)
    models, limit = fit(dev)
    result, audit = {}, {f'{lane}_{k}': v for lane, params in models.items() for k, v in params.items()}
    for label, shifted in (('MATCHED', False), ('SHIFTED', True)):
        tapes = collect(seed, config, grouped, detectors, cutoff, reads, shifted, range(4910, 4914), controllers(models, limit))
        result[label] = assess(tapes)
        audit.update({f'{label}_{lane}_{k}': v[k] for lane, v in tapes.items() for k in KEEP})
    row = {'seed': seed, 'lineage': lineage, 'limit': limit, 'result': result}
    if directory is not None:
        row['archive'] = files.save_file(directory, seed, 'midpoint', audit)
        print(f'{seed}: physical order {result["MATCHED"]["order_gate"]} / {result["SHIFTED"]["order_gate"]}', flush=True)
    return row, audit


def report(rows):
    lines = ['# P6zo midpoint-coupled upkeep', '', f'Audited {len(rows)} substrates.', '']
    for label in ('MATCHED', 'SHIFTED'):
        rs = [r['result'][label] for r in rows]
        lines += [f'## {label}', '', *(f'{k} {sum(r[k] for r in rs)}/{len(rs)}.'
                                          for k in ('order_gate', 'value_gate', 'causal_gate')), '',
                  '| Lane | Joint | Query utility | Fault Brier | Calibration MSE | Midpoint write |',
                  '| --- | ---: | ---: | ---: | ---: | ---: |']
        for k in LANES:
            out = [r['arms'][k] for r in rs]
            lines.append(f'| {k} | ' + ' | '.join(f'{median(r[m] for r in out):.5f}'
                                                     for m in ('joint', 'utility', 'fault_brier', 'calibration_mse', 'write_rate')) + ' |')
        lines.append('')
        for k in ('orders_moved', 'order_median_gap', 'order_choice_change', 'gain', 'oracle_room', 'cue_changes', 'cue_value'):
            lines.append(f'{k} {median(r[k] for r in rs):+.5f}.')
        lines.append('')
    return '\n'.join(lines)


def verify():
    raw = json.loads((OUT / 'raw.json').read_text(encoding='utf-8'))
    if any(sha(p) != h for p, h in (raw['sources'] | raw['provenance']['modules_sha256']).items()):
        raise ValueError('Source hash mismatch')
    read = ledger.online.scheduled.live.live.continued.read_file
    with ProcessPoolExecutor(max_workers=4) as pool:
        for (value, arrays), row in zip(pool.map(job, before.inputs()), raw['runs'], strict=True):
            old = read(row['archive'])
            if value != {k: v for k, v in row.items() if k != 'archive'} or not all(
                    np.array_equal(v, old[k], equal_nan=True) for k, v in arrays.items()):
                raise ValueError('The midpoint update or actual effects changed on replay')
    if (OUT / 'REPORT.md').read_text(encoding='utf-8') != report(raw['runs']):
        raise ValueError('Report differs')
    print('Replayed physical midpoint writes, selective retention and equal-exposure order effects')


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('--verify', action='store_true')
    if parser.parse_args().verify:
        verify()
        return
    provenance = record('run_p6zo_midpoint_coupled_upkeep')
    if not provenance['tracked_tree_clean']:
        raise SystemExit('Commit the design before evaluating')
    directory = OUT / 'artifacts'
    directory.mkdir(parents=True, exist_ok=False)
    with ProcessPoolExecutor(max_workers=4) as pool:
        pending = [pool.submit(job, row, str(directory)) for row in before.inputs()]
        rows = [future.result()[0] for future in pending]
    raw = {'runs': rows, 'provenance': provenance, 'sources': {p: sha(p) for p in SOURCES}}
    (OUT / 'raw.json').write_bytes((json.dumps(raw, indent=2) + '\n').encode())
    (OUT / 'REPORT.md').write_bytes(report(rows).encode())
    print(report(rows))


if __name__ == '__main__':
    main()
