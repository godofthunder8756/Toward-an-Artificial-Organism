"""Test one physical recirculation of the self-state estimate and repair."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
from statistics import median

import numpy as np
import torch

import live_recurrent_observer_upkeep as circuit
import run_p6zw_physical_forecast_memory as source
from tools.provenance import record
from trackc_swap.monitor_forecast import sha


prior, ledger, model, live = source.prior, source.ledger, source.model, source.live
OUT = Path('p6zx_recurrent_observer_upkeep/discovery')
SOURCES = ('../docs/P6ZX_RECURRENT_OBSERVER_UPKEEP_PROTOCOL.md', 'run_p6zx_recurrent_observer_upkeep.py',
           'test_p6zx_recurrent_observer_upkeep.py', 'live_recurrent_observer_upkeep.py',
           str(source.OUT / 'raw.json'), *source.SOURCES)
ACTION = ('RAW_ACTION', 'LEDGER_ACTION', 'NO_ACTION')
READ = ('PREDICTION_ONLY', 'CONFIRMATION_ONLY')
LANES = ('FULL', *ACTION, *READ)
KEEP = (*source.KEEP, 'risk', 'slot8_estimate', 'new_reference', 'issued', 'before_upkeep', 'after_upkeep',
        'encoded_prediction', 'actual_at_read', 'forecast_input', 'confirmation_input', 'revised_estimate',
        'recurrent_work', 'closing_scale')


def collect(seed, cfg, group, detectors, cutoff, reads, shifted, offsets, variance):
    lanes = {k: [] for k in LANES}
    for off in offsets:
        args = (seed, off, cfg, group, detectors, cutoff, reads, shifted)
        donor = prior.physical.batch(*args, None)['current']
        for key in LANES:
            lanes[key].append(circuit.batch(*args, variance, key, donor))
    return {k: live.early.concatenate(v) for k, v in lanes.items()}


def assess(lanes):
    base = lanes['FULL']
    valid = prior.eligible(base)
    addr = (np.flatnonzero(valid), base['component'][valid])
    target = base['true'][addr]
    shared = ('batch', 'query', 'target', 'work', 'active_contacts', 'mid_write', 'remeasured', 'first_drop', 'drop',
              'calibration', 'selected', 'spent', 'decoded', 'risk_live', 'history_audit', 'read_scale', 'closing_scale')
    physical = ('issued', 'after_upkeep', 'encoded_prediction', 'actual_at_read', 'forecast_input',
                'confirmation_input', 'recurrent_work')
    arms = {}
    for mode, tape in lanes.items():
        if (not live.recurrent.same(base, tape, shared) or not np.array_equal(base['new_reference'], tape['new_reference'], equal_nan=True)
                or not np.array_equal(base['before_upkeep'], tape['before_upkeep'], equal_nan=True)):
            raise ValueError(f'The closing lane {mode} changed the original decision or sensed target')
        if mode in READ and not all(np.array_equal(base[k], tape[k], equal_nan=True) for k in physical):
            raise ValueError(f'The slot 9 readout ablation changed physical outcomes in {mode}')
        target_mse = np.square(tape['actual_at_read'][valid] - target).mean()
        estimate_mse = np.square(tape['revised_estimate'][valid] - tape['actual_at_read'][valid]).mean()
        net = tape['payoff'].sum(1) - circuit.PRICE * tape['recurrent_work'][:, 1]
        arms[mode] = {'target_mse': float(target_mse), 'estimate_mse': float(estimate_mse),
                      'legacy_net': float(net.mean()), 'recommend': float(tape['choice'].mean()),
                      'signed_rms': float(np.sqrt(np.square(tape['issued'][valid]).mean()))}
    actual_delta = np.abs(base['after_upkeep'][valid] - lanes['RAW_ACTION']['after_upkeep'][valid])
    issued_delta = np.abs(base['issued'][valid] - lanes['RAW_ACTION']['issued'][valid])
    write_flip, command_flip = float(np.mean(actual_delta >= .01)), float(np.mean(issued_delta >= .01))
    update = float(np.mean(np.abs(base['revised_estimate'][valid] - lanes['PREDICTION_ONLY']['revised_estimate'][valid]) >= .01))
    recommendations = float(np.mean(base['choice'][valid] != lanes['PREDICTION_ONLY']['choice'][valid]))
    reports = float(np.mean((base['risk'][valid] < .2) != (lanes['PREDICTION_ONLY']['risk'][valid] < .2)))
    act_gain = {k: arms[k]['target_mse'] - arms['FULL']['target_mse'] for k in ACTION}
    read_gain = {k: arms[k]['estimate_mse'] - arms['FULL']['estimate_mse'] for k in READ}
    return {'arms': arms, 'actual_displacement': write_flip, 'command_displacement': command_flip,
            'read_displacement': update, 'recommendation_change': recommendations, 'report_change': reports,
            'action_gain': act_gain, 'read_gain': read_gain,
            'action_gate': min(write_flip, command_flip) >= .20,
            'upkeep_gate': min(act_gain.values()) >= .002,
            'read_gate': min(read_gain.values()) >= .001 and update >= .20}


def job(bundle, directory=None):
    torch.set_num_threads(1)
    ((configuration, frozen), witness), original = bundle
    seed = frozen['seed']
    cfg, group, detectors, cutoff, lineage = ledger.references(configuration)
    if any(x['seed'] != seed for x in (witness, original)) or any(x['lineage'] != lineage for x in (original, frozen)):
        raise ValueError('Mismatched frozen carrier inputs')
    files = ledger.online.scheduled.live.live.continued
    reads = live.policy_fit(files.read_file(frozen['archive']))
    variance = model.estimate_prior_variance(model.lane(files.read_file(original['archive']), 'MATCHED', '00'))
    row = {'seed': seed, 'lineage': lineage, 'result': {}}
    arrays = {'prior_variance': variance}
    for law, shifted in (('MATCHED', False), ('SHIFTED', True)):
        lanes = collect(seed, cfg, group, detectors, cutoff, reads, shifted, range(5020, 5024), variance)
        row['result'][law] = assess(lanes)
        arrays.update({f'{law}_{k}_{field}': tape[field] for k, tape in lanes.items() for field in KEEP})
    if directory is not None:
        row['archive'] = files.save_file(directory, seed, 'recirculation', arrays)
        print(f'{seed}: recurrent upkeep completed', flush=True)
    return row, arrays


def report(rows):
    lines = ['# P6zx recurrent observer upkeep', '', f'Audited {len(rows)} substrates.', '']
    for law in ('MATCHED', 'SHIFTED'):
        results = [row['result'][law] for row in rows]
        lines += [f'## {law}', '', *(f'{k} {sum(a[k] for a in results)}/{len(rows)}.'
                                    for k in ('action_gate', 'upkeep_gate', 'read_gate')), '',
                  '| Lane | Maintained target MSE | Revised state MSE | Legacy net | Recommend | Command RMS |',
                  '| --- | ---: | ---: | ---: | ---: | ---: |']
        for key in LANES:
            fields = ('target_mse', 'estimate_mse', 'legacy_net', 'recommend', 'signed_rms')
            lines.append(f'| {key} | ' + ' | '.join(f'{median(z["arms"][key][k] for z in results):.6f}' for k in fields) + ' |')
        lines += ['', *(f'{k} {median(z[k] for z in results):.6f}.' for k in
                        ('command_displacement', 'actual_displacement', 'read_displacement', 'recommendation_change', 'report_change')), '']
        for measure, lanes in (('action_gain', ACTION), ('read_gain', READ)):
            for name in lanes:
                lines.append(f'{measure} against {name} {median(z[measure][name] for z in results):+.6f}.')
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
                raise ValueError('The recurrent upkeep, sensing or live recommendations did not replay')
    if (OUT / 'REPORT.md').read_text(encoding='utf-8') != report(raw['runs']):
        raise ValueError('Report differs')
    print('Replayed both physical actions, causal controls and the subsequent live recommendation')


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('--verify', action='store_true')
    if parser.parse_args().verify:
        verify()
        return
    provenance = record('run_p6zx_recurrent_observer_upkeep')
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
