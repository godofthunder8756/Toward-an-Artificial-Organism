"""Test whether a physical self-state forecast improves the existing ADC read."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
from statistics import median

import numpy as np
import torch

import live_late_observer_fusion as fusion
import run_p6zt_shared_sensing_budget as sensing
from tools.provenance import record
from trackc_swap.monitor_forecast import sha


prior, ledger, model, live = sensing.prior, sensing.ledger, sensing.model, sensing.live
OUT = Path('p6zu_late_observer_fusion/discovery')
SOURCES = ('../docs/P6ZU_LATE_OBSERVER_FUSION_PROTOCOL.md', 'run_p6zu_late_observer_fusion.py',
           'test_p6zu_late_observer_fusion.py', 'live_late_observer_fusion.py', str(sensing.OUT / 'raw.json'), *sensing.SOURCES)
LANES = ('FULL', 'RAW', 'PLANNED', 'DIRECT', 'FORECAST', 'TARGET', 'REPLACED')
KEEP = (*prior.KEEP, 'raw_adc', 'delivered', 'read_scale', 'choice', 'spent')


def collect(seed, cfg, group, detectors, cutoff, reads, shifted, offsets, variance):
    lanes = {k: [] for k in LANES}
    for offset in offsets:
        args = (seed, offset, cfg, group, detectors, cutoff, reads, shifted)
        donor = prior.physical.batch(*args, None)['current']
        for mode in LANES:
            lanes[mode].append(fusion.batch(*args, variance, mode, donor))
    return {k: live.early.concatenate(batch) for k, batch in lanes.items()}


def assess(lanes):
    raw = lanes['RAW']
    field = ('batch', 'query', 'target', 'setting', 'precision', 'component', 'offered', 'mid_write', 'work',
             'active_contacts', 'reserve', 'remeasured', 'first_drop', 'drop', 'confirmation', 'command',
             'first_realized', 'history_audit', 'installed', 'lesion', 'prior', 'amendment', 'mid_after',
             'held_state', 'read_scale')
    eligible = prior.eligible(raw)
    ids = np.flatnonzero(eligible)
    addr = raw['component'][ids]
    other = np.ones(raw['calibration'].shape, dtype=bool)
    other[ids, addr] = False
    register = raw['mid_after'][ids, addr]
    target = raw['true'][ids, addr]
    summary = {}
    for k, tape in lanes.items():
        if (not live.recurrent.same(raw, tape, field) or not np.all(tape['active_contacts'] == 5)
                or not np.array_equal(raw['raw_adc'], tape['raw_adc'], equal_nan=True)
                or not np.allclose(raw['calibration'][other], tape['calibration'][other], atol=3e-6, rtol=0.)):
            raise ValueError(f'The terminal estimator changed the physical carrier or an unaddressed read: {k}')
        read = tape['calibration'][ids, addr]
        utility, fault, joint = prior.score(tape)
        summary[k] = {'register_mse': float(np.square(read - register).mean()),
                      'target_mse': float(np.square(read - target).mean()), 'joint': float(joint.mean()),
                      'utility': float(utility.mean()), 'fault_brier': float(fault.mean()),
                      'legacy': float(tape['payoff'].sum(1).mean()), 'repair': float(tape['spent'].mean())}
    full = summary['FULL']
    register_gain = {k: summary[k]['register_mse'] - full['register_mse'] for k in LANES if k != 'FULL'}
    target_gain = summary['RAW']['target_mse'] - full['target_mse']
    joint_gain = full['joint'] - summary['RAW']['joint']
    displacement = float(np.mean(np.abs(lanes['FULL']['delivered'][ids] - lanes['REPLACED']['delivered'][ids]) >= .01))
    choice_rate = float(np.mean(lanes['FULL']['choice'][ids] != lanes['REPLACED']['choice'][ids]))
    return {'arms': summary, 'register_gain': register_gain, 'target_gain': target_gain, 'joint_gain': joint_gain,
            'displacement': displacement, 'choice_rate': choice_rate,
            'estimate_gate': bool(register_gain['RAW'] >= .001 and min(register_gain['PLANNED'], register_gain['FORECAST']) >= .0001),
            'useful_gate': bool(target_gain >= .005 and joint_gain >= -.002),
            'causal_gate': bool(displacement >= .10 and register_gain['REPLACED'] >= .0002)}


def job(bundle, directory=None):
    torch.set_num_threads(1)
    ((source, frozen), witness), original = bundle
    seed = frozen['seed']
    cfg, group, detectors, cutoff, lineage = ledger.references(source)
    if any(x['seed'] != seed for x in (witness, original)) or any(x['lineage'] != lineage for x in (original, frozen)):
        raise ValueError('Mismatched input carrier lineage')
    files = ledger.online.scheduled.live.live.continued
    reads = live.policy_fit(files.read_file(frozen['archive']))
    variance = model.estimate_prior_variance(model.lane(files.read_file(original['archive']), 'MATCHED', '00'))
    row = {'seed': seed, 'lineage': lineage, 'result': {}}
    archive = {'prior_variance': variance}
    for name, shifted in (('MATCHED', False), ('SHIFTED', True)):
        lanes = collect(seed, cfg, group, detectors, cutoff, reads, shifted, range(4980, 4985), variance)
        row['result'][name] = assess(lanes)
        archive.update({f'{name}_{k}_{field}': data[field] for k, data in lanes.items() for field in KEEP})
    if directory is not None:
        row['archive'] = files.save_file(directory, seed, 'fusion', archive)
        print(f'{seed}: fusion completed', flush=True)
    return row, archive


def report(rows):
    lines = ['# P6zu late observer fusion', '', f'Audited {len(rows)} substrates.', '']
    for law in ('MATCHED', 'SHIFTED'):
        measures = [row['result'][law] for row in rows]
        lines += [f'## {law}', '', *(f'{k} {sum(m[k] for m in measures)}/{len(rows)}.'
                                    for k in ('estimate_gate', 'useful_gate', 'causal_gate')), '',
                  '| Lane | Physical state MSE | Target MSE | Joint | Query utility | Fault Brier |',
                  '| --- | ---: | ---: | ---: | ---: | ---: |']
        for k in LANES:
            fields = ('register_mse', 'target_mse', 'joint', 'utility', 'fault_brier')
            lines.append(f'| {k} | ' + ' | '.join(f'{median(m["arms"][k][v] for m in measures):.6f}' for v in fields) + ' |')
        lines += ['', *(f'{k} {median(m[k] for m in measures):+.6f}.'
                        for k in ('target_gain', 'joint_gain', 'displacement', 'choice_rate')), '']
        for k in LANES[1:]:
            lines.append(f'Paired state MSE improvement against {k} {median(m["register_gain"][k] for m in measures):+.6f}.')
        lines.append('')
    return '\n'.join(lines)


def verify():
    raw = json.loads((OUT / 'raw.json').read_text(encoding='utf-8'))
    if any(sha(p) != h for p, h in (raw['sources'] | raw['provenance']['modules_sha256']).items()):
        raise ValueError('Source hash mismatch')
    read = ledger.online.scheduled.live.live.continued.read_file
    with ProcessPoolExecutor(max_workers=4) as pool:
        for (row, arrays), frozen in zip(pool.map(job, prior.inputs()), raw['runs'], strict=True):
            saved = read(frozen['archive'])
            if row != {k: v for k, v in frozen.items() if k != 'archive'} or not all(
                    np.array_equal(v, saved[k], equal_nan=True) for k, v in arrays.items()):
                raise ValueError('The forward observer did not reproduce the archived physical and behavioral results')
    if (OUT / 'REPORT.md').read_text(encoding='utf-8') != report(raw['runs']):
        raise ValueError('Report differs')
    print('Replayed the physical forward observer with all comparators')


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('--verify', action='store_true')
    if parser.parse_args().verify:
        verify()
        return
    provenance = record('run_p6zu_late_observer_fusion')
    if not provenance['tracked_tree_clean']:
        raise SystemExit('Commit the design before evaluating')
    artifacts = OUT / 'artifacts'
    artifacts.mkdir(parents=True, exist_ok=False)
    with ProcessPoolExecutor(max_workers=4) as pool:
        jobs = [pool.submit(job, row, str(artifacts)) for row in prior.inputs()]
        rows = [future.result()[0] for future in jobs]
    raw = {'runs': rows, 'provenance': provenance, 'sources': {p: sha(p) for p in SOURCES}}
    (OUT / 'raw.json').write_bytes((json.dumps(raw, indent=2) + '\n').encode())
    (OUT / 'REPORT.md').write_bytes(report(rows).encode())
    print(report(rows))


if __name__ == '__main__':
    main()
