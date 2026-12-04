"""Test one paid forecast's causal path to distinct consumers and actual upkeep."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
from statistics import median

import numpy as np
import torch

import live_powered_forecast_conjunction as circuit
import run_p7a_fused_threshold_upkeep as source
from tools.provenance import record
from trackc_swap.monitor_forecast import sha


prior, ledger, model, live = source.prior, source.ledger, source.model, source.live
OUT = Path('p7b_powered_forecast_conjunction/discovery')
SOURCES = ('../docs/P7B_POWERED_FORECAST_CONJUNCTION_PROTOCOL.md', 'run_p7b_powered_forecast_conjunction.py',
           'live_powered_forecast_conjunction.py', 'test_p7b_powered_forecast_conjunction.py',
           str(source.OUT / 'raw.json'), *source.SOURCES)
LANES = ('POWERED', 'CUT', 'RESCUE', 'POWERED_RAW', 'CUT_RAW', 'UNGATED')
KEEP = ('batch', 'component', 'precision', 'target', 'true', 'setting', 'query', 'lesion', 'mid_write', 'amendment',
        'held_state', 'active_contacts', 'first', 'installed', 'raw', 'current', 'calibration', 'answers', 'selected',
        'fault_probability', 'choice', 'clear', 'payoff',
        'raw_adc', 'analog_written', 'analog_held', 'digital_written', 'digital_held', 'decoded', 'sensor', 'forecast_read',
        'delivered', 'before_upkeep', 'actual_at_read', 'revised_estimate', 'integrity_residual', 'integrity_alarm',
        'encoded_prediction', 'forecast_input', 'confirmation_input', 'closing_scale',
        'legacy_risk_before', 'risk', 'spent_upkeep', 'recurrent_work', 'powered_analog')


def collect(seed, cfg, group, detectors, cutoff, reads, shifted, offsets, variance, threshold):
    def schedule(data):
        return -np.abs(data['reference'] - data['estimate']) <= threshold

    lanes = {k: [] for k in LANES}
    for off in offsets:
        args = (seed, off, cfg, group, detectors, cutoff, reads, shifted)
        donor = prior.physical.batch(*args, None)['current']
        for key in LANES:
            rescue = lanes['POWERED'][-1]['forecast_read'] if key == 'RESCUE' else None
            lanes[key].append(circuit.batch(*args, variance, schedule, donor, key, rescue))
    return {k: live.early.concatenate(v) for k, v in lanes.items()}


def check(lanes):
    powered = lanes['POWERED']
    use = prior.eligible(powered)
    exact = ('batch', 'component', 'precision', 'target', 'true', 'setting', 'query', 'lesion', 'mid_write', 'remeasured',
             'work', 'active_contacts', 'first_drop', 'drop', 'confirmation', 'amendment', 'decoded', 'upkeep', 'history_audit',
             'first', 'installed')
    continuous = ('held_state', 'raw_adc', 'read_scale', 'digital_written', 'digital_held', 'analog_written',
                  'new_reference', 'before_upkeep', 'closing_scale', 'raw', 'current')
    viewed = ('calibration', 'answers', 'fault_probability', 'delivered', 'actual_at_read', 'revised_estimate',
              'legacy_risk_before')
    decisions = ('selected', 'integrity_alarm', 'spent_upkeep', 'choice', 'recurrent_work')
    for key, tape in lanes.items():
        if (not live.recurrent.same(powered, tape, exact)
                or not all(np.allclose(powered[k], tape[k], atol=6e-6, rtol=0., equal_nan=True) for k in continuous)):
            raise ValueError(f'Power intervention {key} changed an earlier transition, digit or other sensor')
        if not np.array_equal(tape['recurrent_work'][:, [0, 2, 3]], powered['recurrent_work'][:, [0, 2, 3]]):
            raise ValueError(f'{key} changed the allocated observations or contact work')
        old = tape['legacy_risk_before'][use] < circuit.GATE
        alarm = tape['integrity_alarm'][use] & (key != 'UNGATED')
        if not np.array_equal(old & ~alarm, tape['risk'][use] < circuit.GATE):
            raise ValueError('The actual report interface did not execute its integrity gate')
    for a, b, gate in (('POWERED', 'RESCUE', True), ('POWERED_RAW', 'CUT_RAW', True), ('POWERED', 'UNGATED', False)):
        one, two = lanes[a], lanes[b]
        discrete = (*decisions, 'payoff', 'clear') if gate else decisions
        floats = (*viewed, 'risk') if gate else viewed
        if (not live.recurrent.same(one, two, discrete)
                or not all(np.allclose(one[k], two[k], atol=1e-5, rtol=0., equal_nan=True) for k in floats)
                or not np.allclose(one['integrity_residual'], two['integrity_residual'], atol=5e-5, rtol=0., equal_nan=True)):
            raise ValueError(f'{a} and {b} differ outside their intended matched intervention')


def assess(lanes):
    check(lanes)
    powered, cut = lanes['POWERED'], lanes['CUT']
    use = prior.eligible(powered)
    labels = powered['true'][np.flatnonzero(use), powered['component'][use]]
    stats = {}
    for key, tape in lanes.items():
        estimate = np.square(tape['delivered'][use] - tape['before_upkeep'][use])
        future = np.square(tape['actual_at_read'][use] - labels)
        query, fault, _ = prior.score(tape)
        stats[key] = {'estimate_mse': float(estimate.mean()), 'target_mse': float(future.mean()),
                      'net_maintenance_loss': float((future + .006 * tape['spent_upkeep'][use]).mean()),
                      'query': float(query.mean()), 'fault_brier': float(fault.mean()),
                      'report': float(np.mean(tape['risk'][use] < circuit.GATE)),
                      'upkeep': float(tape['spent_upkeep'][use].mean()), 'legacy': float(tape['payoff'].sum(1).mean())}
    changes = {
        'query_flip': float(np.mean(powered['selected'][use] != cut['selected'][use])),
        'report_flip': float(np.mean((powered['risk'][use] < circuit.GATE) != (cut['risk'][use] < circuit.GATE))),
        'upkeep_flip': float(np.mean(powered['spent_upkeep'][use] != cut['spent_upkeep'][use])),
        'fault_shift': float(np.mean(np.abs(powered['fault_probability'][use] - cut['fault_probability'][use]) >= .005)),
        'gate_flip': float(np.mean((powered['risk'][use] < circuit.GATE) != (lanes['UNGATED']['risk'][use] < circuit.GATE))),
    }
    gain = stats['CUT']['estimate_mse'] - stats['POWERED']['estimate_mse']
    return {'arms': stats, 'estimate_gain': gain, **changes, 'representation_gate': gain >= .001,
            'joint_gate': changes['query_flip'] >= .01 and changes['report_flip'] >= .01 and changes['upkeep_flip'] >= .08,
            'integrity_gate': changes['gate_flip'] >= .01}


def job(bundle, threshold, directory=None):
    torch.set_num_threads(1)
    ((configuration, frozen), witness), original = bundle
    seed = frozen['seed']
    cfg, group, detectors, cutoff, lineage = ledger.references(configuration)
    if any(x['seed'] != seed for x in (witness, original, threshold)) or any(
            x['lineage'] != lineage for x in (original, frozen, threshold)):
        raise ValueError('The retained forecast policy came from a different substrate')
    files = ledger.online.scheduled.live.live.continued
    reads = live.policy_fit(files.read_file(frozen['archive']))
    variance = model.estimate_prior_variance(model.lane(files.read_file(original['archive']), 'MATCHED', '00'))
    row = {'seed': seed, 'lineage': lineage, 'threshold': threshold['fit']['fused'], 'result': {}}
    arrays = {'prior_variance': variance}
    for law, shifted in (('MATCHED', False), ('SHIFTED', True)):
        lanes = collect(seed, cfg, group, detectors, cutoff, reads, shifted, range(5080, 5085), variance, row['threshold'])
        row['result'][law] = assess(lanes)
        arrays.update({f'{law}_{k}_{field}': tape[field] for k, tape in lanes.items() for field in KEEP})
    if directory is not None:
        row['archive'] = files.save_file(directory, seed, 'conjunction', arrays)
        print(f'{seed}: paid forecast and live consumers completed', flush=True)
    return row, arrays


def inputs():
    raw = json.loads((source.OUT / 'raw.json').read_text(encoding='utf-8'))['runs']
    indexed = {r['seed']: r for r in raw}
    pairs = []
    for bundle in prior.inputs():
        ((_, frozen), _), _ = bundle
        pairs.append((bundle, indexed[frozen['seed']]))
    return pairs


def report(rows):
    report = ['# P7b powered forecast conjunction', '', f'Audited {len(rows)} substrates.', '']
    for law in ('MATCHED', 'SHIFTED'):
        values = [r['result'][law] for r in rows]
        report += [f'## {law}', '', *(f'{k} {sum(v[k] for v in values)}/{len(rows)}.'
                                     for k in ('representation_gate', 'joint_gate', 'integrity_gate')), '',
                   '| Lane | State MSE | Target MSE | Net maintenance loss | Query utility | Fault Brier | Report | Upkeep | Legacy |',
                   '| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |']
        for k in LANES:
            fields = ('estimate_mse', 'target_mse', 'net_maintenance_loss', 'query', 'fault_brier', 'report', 'upkeep', 'legacy')
            report.append(f'| {k} | ' + ' | '.join(f'{median(v["arms"][k][m] for v in values):.6f}' for m in fields) + ' |')
        report += ['', *(f'{k} {median(v[k] for v in values):+.6f}.' for k in
                         ('estimate_gain', 'query_flip', 'report_flip', 'upkeep_flip', 'fault_shift', 'gate_flip')), '']
    return '\n'.join(report)


def verify():
    saved = json.loads((OUT / 'raw.json').read_text(encoding='utf-8'))
    if any(sha(p) != h for p, h in (saved['sources'] | saved['provenance']['modules_sha256']).items()):
        raise ValueError('Source hash mismatch')
    read = ledger.online.scheduled.live.live.continued.read_file
    with ProcessPoolExecutor(max_workers=4) as pool:
        jobs = [pool.submit(job, bundle, cutoff) for bundle, cutoff in inputs()]
        for future, item in zip(jobs, saved['runs'], strict=True):
            measured, arrays = future.result()
            archived = read(item['archive'])
            if measured != {k: v for k, v in item.items() if k != 'archive'} or not all(
                    np.array_equal(v, archived[k], equal_nan=True) for k, v in arrays.items()):
                raise ValueError('The paid forecast and actual consumer paths did not replay')
    if (OUT / 'REPORT.md').read_text(encoding='utf-8') != report(saved['runs']):
        raise ValueError('Report differs')
    print('Replayed powered forecast isolation, rescue, both consumers and paid upkeep')


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('--verify', action='store_true')
    if parser.parse_args().verify:
        verify()
        return
    provenance = record('run_p7b_powered_forecast_conjunction')
    if not provenance['tracked_tree_clean']:
        raise SystemExit('Commit the design before evaluating')
    artifacts = OUT / 'artifacts'
    artifacts.mkdir(parents=True, exist_ok=False)
    with ProcessPoolExecutor(max_workers=4) as pool:
        jobs = [pool.submit(job, bundle, cutoff, str(artifacts)) for bundle, cutoff in inputs()]
        rows = [future.result()[0] for future in jobs]
    raw = {'runs': rows, 'provenance': provenance, 'sources': {p: sha(p) for p in SOURCES}}
    (OUT / 'raw.json').write_bytes((json.dumps(raw, indent=2) + '\n').encode())
    (OUT / 'REPORT.md').write_bytes(report(rows).encode())
    print(report(rows))


if __name__ == '__main__':
    main()
