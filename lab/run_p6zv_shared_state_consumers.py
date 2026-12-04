"""Relearn both live specialist consumers on the same physically maintained state."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
from statistics import median

import numpy as np
import torch

import live_shared_state_consumers as consumers
import run_p6zu_late_observer_fusion as fusion
from tools.provenance import record
from trackc_swap.monitor_forecast import sha


prior, ledger, model, live = fusion.prior, fusion.ledger, fusion.model, fusion.live
OUT = Path('p6zv_shared_state_consumers/discovery')
SOURCES = ('../docs/P6ZV_SHARED_STATE_CONSUMERS_PROTOCOL.md', 'run_p6zv_shared_state_consumers.py',
           'live_shared_state_consumers.py', str(fusion.OUT / 'raw.json'), *fusion.SOURCES)
VIEWS = ('FULL', 'RAW', 'PLANNED', 'TARGET')
CONTROLS = VIEWS[1:]
LANES = (*VIEWS, 'FROZEN_FULL', 'REPLACED')
KEEP = (*fusion.KEEP, 'risk_live', 'fit_fault', 'fit_query', 'fault_anchor', 'query_anchor')


def collect(seed, cfg, group, detectors, cutoff, reads, shifted, offsets, variance, fitted=None):
    keys = VIEWS if fitted is None else LANES
    lanes = {k: [] for k in keys}
    for offset in offsets:
        args = (seed, offset, cfg, group, detectors, cutoff, reads, shifted)
        donor = prior.physical.batch(*args, None)['current']
        for key in keys:
            mode = 'FULL' if key == 'FROZEN_FULL' else key
            fit_key = 'FULL' if key == 'REPLACED' else key
            reader = None if fitted is None else fitted.get(fit_key)
            lanes[key].append(consumers.batch(*args, variance, mode, donor, reader))
    return {k: live.early.concatenate(traces) for k, traces in lanes.items()}


def check(lanes):
    anchor = lanes['FULL']
    common = ('batch', 'query', 'target', 'setting', 'precision', 'component', 'offered', 'mid_write', 'work',
              'active_contacts', 'reserve', 'remeasured', 'confirmation', 'command', 'first_realized',
              'history_audit', 'installed', 'lesion', 'prior', 'amendment', 'mid_after', 'held_state', 'read_scale')
    for key, tape in lanes.items():
        if (not live.recurrent.same(anchor, tape, common) or not np.all(tape['active_contacts'] == 5)
                or not np.array_equal(anchor['raw_adc'], tape['raw_adc'], equal_nan=True)):
            raise ValueError(f'Matched specialist {key} changed the common body, acquisition or physical work')
    if 'FROZEN_FULL' in lanes and not live.recurrent.same(
            anchor, lanes['FROZEN_FULL'], ('fit_fault', 'fit_query', 'fault_anchor', 'query_anchor', 'answers', 'calibration')):
        raise ValueError('Fitting the specialists changed their own input evidence or answer mechanisms')


def assess(lanes):
    check(lanes)
    arms = {}
    for key, tape in lanes.items():
        utility, fault, joint = prior.score(tape)
        query_error = (tape['answers'] > .5) != tape['target'][:, None]
        arms[key] = {'fault': float(fault.mean()), 'query': float(utility.mean()), 'joint': float(joint.mean()),
                     'query_brier': float(np.square(tape['risk_live'] - query_error).mean()),
                     'repair': float(tape['spent'].mean()), 'legacy': float(tape['payoff'].sum(1).mean())}
    full = arms['FULL']
    brier_gain = min(arms[k]['fault'] - full['fault'] for k in CONTROLS)
    query_gain = min(full['query'] - arms[k]['query'] for k in CONTROLS)
    joint_gain = min(full['joint'] - arms[k]['joint'] for k in CONTROLS)
    eligible = prior.eligible(lanes['FULL'])
    flips = float(np.mean(lanes['FULL']['selected'][eligible] != lanes['REPLACED']['selected'][eligible]))
    substitution = full['joint'] - arms['REPLACED']['joint']
    specialist_gate = bool(brier_gain >= .001 and query_gain >= -.002)
    return {'arms': arms, 'fault_gain': brier_gain, 'query_gain': query_gain, 'joint_gain': joint_gain,
            'switch_rate': flips, 'confirmation_value': substitution, 'specialist_gate': specialist_gate,
            'joint_gate': specialist_gate and joint_gain >= .001, 'causal_gate': flips >= .01 and substitution >= .0005}


def job(bundle, directory=None):
    torch.set_num_threads(1)
    ((source, frozen), witness), original = bundle
    seed = frozen['seed']
    cfg, group, detectors, cutoff, lineage = ledger.references(source)
    if any(x['seed'] != seed for x in (witness, original)) or any(x['lineage'] != lineage for x in (original, frozen)):
        raise ValueError('Mismatched physical and learning sources')
    files = ledger.online.scheduled.live.live.continued
    reads = live.policy_fit(files.read_file(frozen['archive']))
    variance = model.estimate_prior_variance(model.lane(files.read_file(original['archive']), 'MATCHED', '00'))
    args = (seed, cfg, group, detectors, cutoff, reads)
    development = collect(*args, False, range(4990, 4996), variance)
    check(development)
    fitted = {k: consumers.fit(v) for k, v in development.items()}
    row = {'seed': seed, 'lineage': lineage, 'result': {}}
    arrays = {'prior_variance': variance}
    for k, weights in fitted.items():
        arrays.update({f'{k}_{head}_{term}': value for head in ('fault', 'query') for term, value in weights[head].items()})
    for name, shifted in (('MATCHED', False), ('SHIFTED', True)):
        lanes = collect(*args, shifted, range(5000, 5005), variance, fitted)
        row['result'][name] = assess(lanes)
        arrays.update({f'{name}_{k}_{field}': tape[field] for k, tape in lanes.items() for field in KEEP})
    if directory is not None:
        row['archive'] = files.save_file(directory, seed, 'consumers', arrays)
        print(f'{seed}: paired specialist readers completed', flush=True)
    return row, arrays


def report(rows):
    lines = ['# P6zv shared maintained state and its live consumers', '', f'Audited {len(rows)} substrates.', '']
    for law in ('MATCHED', 'SHIFTED'):
        outcomes = [row['result'][law] for row in rows]
        lines += [f'## {law}', '', *(f'{k} {sum(r[k] for r in outcomes)}/{len(rows)}.'
                                    for k in ('specialist_gate', 'joint_gate', 'causal_gate')), '',
                  '| Lane | Fault Brier | Query utility | Query Brier | Joint | Repair rate | Legacy |',
                  '| --- | ---: | ---: | ---: | ---: | ---: | ---: |']
        for a in LANES:
            fields = ('fault', 'query', 'query_brier', 'joint', 'repair', 'legacy')
            lines.append(f'| {a} | ' + ' | '.join(f'{median(r["arms"][a][k] for r in outcomes):.6f}' for k in fields) + ' |')
        lines += ['', *(f'{k} {median(r[k] for r in outcomes):+.6f}.' for k in
                        ('fault_gain', 'query_gain', 'joint_gain', 'switch_rate', 'confirmation_value')), '']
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
                raise ValueError('The specialist states or outputs failed to reproduce')
    if (OUT / 'REPORT.md').read_text(encoding='utf-8') != report(raw['runs']):
        raise ValueError('Report differs')
    print('Replayed fitted specialist readers and the physical replacement')


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('--verify', action='store_true')
    if parser.parse_args().verify:
        verify()
        return
    provenance = record('run_p6zv_shared_state_consumers')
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
