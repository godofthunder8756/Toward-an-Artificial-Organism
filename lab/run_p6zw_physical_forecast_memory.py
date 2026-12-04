"""Test recovery of a self-state forecast stored in the actual paid carrier."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
from statistics import median

import numpy as np
import torch

import live_physical_forecast_memory as memory
import run_p6zv_shared_state_consumers as consumers
from tools.provenance import record
from trackc_swap.monitor_forecast import sha


prior, ledger, model, live = consumers.prior, consumers.ledger, consumers.model, consumers.live
OUT = Path('p6zw_physical_forecast_memory/discovery')
SOURCES = ('../docs/P6ZW_PHYSICAL_FORECAST_MEMORY_PROTOCOL.md', 'run_p6zw_physical_forecast_memory.py',
           'test_p6zw_physical_forecast_memory.py', 'live_physical_forecast_memory.py',
           str(consumers.OUT / 'raw.json'), *consumers.SOURCES)
LANES = ('FULL', 'RAW', 'PLANNED', 'REFERENCE', 'FORECAST', 'REPLACED')
CONTROLS = ('RAW', 'PLANNED', 'REFERENCE')
KEEP = (*consumers.fusion.KEEP, 'written_ledger', 'held_ledger', 'forecast_read', 'decoded', 'upkeep')


def collect(seed, cfg, group, detectors, cutoff, reads, shifted, offsets, variance):
    lanes = {k: [] for k in LANES}
    for off in offsets:
        arg = (seed, off, cfg, group, detectors, cutoff, reads, shifted)
        donor = prior.physical.batch(*arg, None)['current']
        for key in LANES:
            lanes[key].append(memory.batch(*arg, variance, key, donor))
    return {k: live.early.concatenate(v) for k, v in lanes.items()}


def assess(lanes):
    full_tape = lanes['FULL']
    shared = ('batch', 'query', 'target', 'setting', 'precision', 'component', 'mid_write', 'work', 'reserve',
              'remeasured', 'amendment', 'confirmation', 'command', 'installed', 'history_audit',
              'read_scale', 'upkeep', 'decoded', 'first_drop', 'drop', 'lesion')
    valid = prior.eligible(full_tape)
    ids = np.flatnonzero(valid)
    selection = (ids, full_tape['component'][ids])
    register = full_tape['mid_after'][selection]
    target = full_tape['true'][selection]
    arms = {}
    for key, tape in lanes.items():
        if (not live.recurrent.same(full_tape, tape, shared) or not np.all(tape['active_contacts'] == 5)
                or not all(np.allclose(full_tape[k], tape[k], atol=4e-6, rtol=0., equal_nan=True)
                           for k in ('raw_adc', 'mid_after', 'held_state'))):
            raise ValueError(f'{key} changed the matched register, exposure, sensing or service history')
        cal = tape['calibration'][selection]
        payload = tape['written_ledger'] - memory.SYMBOL * (tape['upkeep'] - 1)
        query, fault, joint = prior.score(tape)
        arms[key] = {'physical_mse': float(np.square(cal - register).mean()),
                     'target_mse': float(np.square(cal - target).mean()), 'query': float(query.mean()),
                     'fault': float(fault.mean()), 'joint': float(joint.mean()), 'paid_repair': float(tape['spent'].mean()),
                     'legacy': float(tape['payoff'].sum(1).mean()), 'payload_rms': float(np.sqrt(np.square(payload[valid]).mean())),
                     'ledger_rms': float(np.sqrt(np.square(tape['written_ledger']).mean()))}
    full = arms['FULL']
    gain = {k: a['physical_mse'] - full['physical_mse'] for k, a in arms.items() if k != 'FULL'}
    net = {k: full['joint'] - arms[k]['joint'] for k in CONTROLS}
    harm = max(max(arms[k]['query'] - full['query'], full['fault'] - arms[k]['fault']) for k in CONTROLS)
    displacement = float(np.mean(np.abs(full_tape['delivered'][valid] - lanes['REPLACED']['delivered'][valid]) >= .01))
    return {'arms': arms, 'physical_gain': gain, 'joint_gain': net, 'causal_displacement': displacement,
            'state_gate': min(gain['RAW'], gain['FORECAST']) >= .001 and gain['PLANNED'] >= .0002,
            'causal_gate': displacement >= .10 and gain['REPLACED'] >= .0001,
            'task_gate': min(net.values()) >= .001 and harm <= .002}


def job(bundle, directory=None):
    torch.set_num_threads(1)
    ((source, frozen), witness), original = bundle
    seed = frozen['seed']
    cfg, group, detectors, cutoff, lineage = ledger.references(source)
    if any(x['seed'] != seed for x in (witness, original)) or any(x['lineage'] != lineage for x in (original, frozen)):
        raise ValueError('Mismatched frozen carrier inputs')
    files = ledger.online.scheduled.live.live.continued
    reads = live.policy_fit(files.read_file(frozen['archive']))
    variance = model.estimate_prior_variance(model.lane(files.read_file(original['archive']), 'MATCHED', '00'))
    row = {'seed': seed, 'lineage': lineage, 'result': {}}
    arrays = {'prior_variance': variance}
    for law, shifted in (('MATCHED', False), ('SHIFTED', True)):
        lanes = collect(seed, cfg, group, detectors, cutoff, reads, shifted, range(5010, 5015), variance)
        row['result'][law] = assess(lanes)
        arrays.update({f'{law}_{k}_{field}': tape[field] for k, tape in lanes.items() for field in KEEP})
    if directory is not None:
        row['archive'] = files.save_file(directory, seed, 'forecast', arrays)
        print(f'{seed}: physical ledger forecast completed', flush=True)
    return row, arrays


def report(rows):
    lines = ['# P6zw physical forecast memory', '', f'Audited {len(rows)} substrates.', '']
    for law in ('MATCHED', 'SHIFTED'):
        results = [row['result'][law] for row in rows]
        lines += [f'## {law}', '', *(f'{k} {sum(a[k] for a in results)}/{len(rows)}.'
                                    for k in ('state_gate', 'causal_gate', 'task_gate')), '',
                  '| Lane | Physical MSE | Target MSE | Query utility | Fault Brier | Joint | Payload RMS | Ledger RMS |',
                  '| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |']
        for name in LANES:
            fields = ('physical_mse', 'target_mse', 'query', 'fault', 'joint', 'payload_rms', 'ledger_rms')
            lines.append(f'| {name} | ' + ' | '.join(f'{median(z["arms"][name][k] for z in results):.6f}' for k in fields) + ' |')
        lines += ['', f'Causal displacement {median(z["causal_displacement"] for z in results):.6f}.', '']
        for name in LANES[1:]:
            lines.append(f'Paired physical MSE reduction against {name} {median(z["physical_gain"][name] for z in results):+.6f}.')
        lines.append('')
        for name in CONTROLS:
            lines.append(f'Paired joint change against {name} {median(z["joint_gain"][name] for z in results):+.6f}.')
        lines.append('')
    return '\n'.join(lines)


def verify():
    raw = json.loads((OUT / 'raw.json').read_text(encoding='utf-8'))
    if any(sha(p) != h for p, h in (raw['sources'] | raw['provenance']['modules_sha256']).items()):
        raise ValueError('Source hash mismatch')
    read = ledger.online.scheduled.live.live.continued.read_file
    with ProcessPoolExecutor(max_workers=4) as pool:
        for (row, arrays), saved in zip(pool.map(job, prior.inputs()), raw['runs'], strict=True):
            archive = read(saved['archive'])
            if row != {k: v for k, v in saved.items() if k != 'archive'} or not all(
                    np.array_equal(v, archive[k], equal_nan=True) for k, v in arrays.items()):
                raise ValueError('The physical ledger state and live consumer traces did not reproduce')
    if (OUT / 'REPORT.md').read_text(encoding='utf-8') != report(raw['runs']):
        raise ValueError('Report differs')
    print('Replayed the physical ledger memory and both live consumers')


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('--verify', action='store_true')
    if parser.parse_args().verify:
        verify()
        return
    provenance = record('run_p6zw_physical_forecast_memory')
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
