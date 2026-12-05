"""Cut and restore paid support before the source-specific correction."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
from statistics import median
from unittest.mock import patch

import numpy as np
import torch

import run_p7e_matched_self_world_disturbance as source
from tools.provenance import record
from trackc_swap.monitor_forecast import sha


prior, ledger, model, live = source.prior, source.ledger, source.model, source.live
power = source.live_test.power
OUT = Path('p7f_powered_source_attribution/discovery')
SOURCES = ('../docs/P7F_POWERED_SOURCE_ATTRIBUTION_PROTOCOL.md', 'run_p7f_powered_source_attribution.py',
           str(source.OUT / 'raw.json'), *source.SOURCES)
LANES = ('POWERED', 'CUT', 'RESCUE', 'POWERED_RAW', 'CUT_RAW')
KEEP = (*source.KEEP, 'forecast_read', 'raw_adc', 'powered_analog', 'recurrent_work', 'delivered', 'integrity_alarm')


def collect(seed, cfg, group, detectors, cutoff, reads, shifted, offsets, variance, threshold, policy):
    lanes = {k: [[], []] for k in LANES}
    original = power.batch
    for off in offsets:
        args = (seed, off, cfg, group, detectors, cutoff, reads, shifted)
        donor = prior.physical.batch(*args, None)['current']
        for k in LANES:
            for index, is_internal in enumerate((False, True)):
                restore = lanes['POWERED'][index][-1]['forecast_read'] if k == 'RESCUE' else None

                def reroute(*args):
                    return original(*args[:-1], k, restore)

                with patch.object(power, 'batch', reroute):
                    executed = source.live_test.batch(*args, variance, threshold, donor, is_internal, policy)
                lanes[k][index].append(executed)
    return {k: [live.early.concatenate(slices) for slices in cases] for k, cases in lanes.items()}


def check(lanes):
    reference = lanes['POWERED'][0]
    exact = ('batch', 'component', 'target', 'mid_write', 'remeasured', 'decoded', 'installed', 'source_work', 'history_audit')
    early = ('analog_written', 'digital_held', 'raw_adc', 'held_state')
    behavior = ('selected', 'choice', 'clear', 'payoff', 'integrity_alarm', 'spent_upkeep', 'repaired_body')
    sensor = ('delivered', 'risk', *source.OBSERVED, 'before_shock', 'after_shock', 'after_body', 'after_external')
    for k, pair in lanes.items():
        if not np.array_equal(pair[0]['difference'], pair[1]['difference'], equal_nan=True):
            raise ValueError('The alternative causes did not share their residual transcript')
        for i, tape in enumerate(pair):
            if (not live.recurrent.same(reference, tape, exact) or not np.all(tape['internal'] == i)
                    or not np.array_equal(tape['recurrent_work'][:, [0, 2, 3]], reference['recurrent_work'][:, [0, 2, 3]])
                    or not all(np.allclose(reference[f], tape[f], rtol=0., atol=6e-6, equal_nan=True) for f in early)):
                raise ValueError(f'The matched support case {k} changed early state or available work')
    for a, b in (('POWERED', 'RESCUE'), ('POWERED_RAW', 'CUT_RAW')):
        for first, second in zip(lanes[a], lanes[b], strict=True):
            if (not live.recurrent.same(first, second, behavior)
                    or not all(np.allclose(first[f], second[f], rtol=0., atol=2e-5, equal_nan=True) for f in sensor)):
                raise ValueError(f'{a} to {b} changed outputs outside the declared forecast edge')


def assess(lanes):
    check(lanes)
    values = {name: live.early.concatenate(pair) for name, pair in lanes.items()}
    powered, cut = values['POWERED'], values['CUT']
    use = prior.eligible(powered)
    arms = {}
    for k, tape in values.items():
        body = np.square(tape['after_body'][use] - tape['before_shock'][use])
        world = np.square(tape['after_external'][use] - tape['world_target'][use])
        arms[k] = {'accuracy': float(np.mean(tape['repaired_body'][use] == tape['internal'][use])),
                   'body_mse': float(body.mean()), 'world_mse': float(world.mean()), 'joint_mse': float((body + world).mean()),
                   'upkeep': float(tape['spent_upkeep'][use].mean()), 'report': float(np.mean(tape['risk'][use] < power.GATE))}
    route = powered['repaired_body'][use] != cut['repaired_body'][use]
    report = (powered['risk'][use] < power.GATE) != (cut['risk'][use] < power.GATE)
    upkeep = powered['spent_upkeep'][use] != cut['spent_upkeep'][use]
    query = powered['selected'][use] != cut['selected'][use]
    action, integrity, care = (float(x.mean()) for x in (route, report, upkeep))
    gain = arms['POWERED']['accuracy'] - arms['CUT']['accuracy']
    loss = arms['CUT']['joint_mse'] - arms['POWERED']['joint_mse']
    return {'arms': arms, 'source_flip': action, 'report_flip': integrity, 'upkeep_flip': care,
            'query_flip': float(query.mean()), 'overlap': int(np.sum(route & report & upkeep)),
            'accuracy_gain': gain, 'error_gain': loss,
            'path_gate': action >= .05 and integrity >= .01 and care >= .08,
            'value_gate': gain >= .02 and loss >= .001}


def job(bundle, policy, fitted, directory=None):
    torch.set_num_threads(1)
    ((configuration, frozen), witness), original = bundle
    seed = frozen['seed']
    cfg, group, detectors, cutoff, lineage = ledger.references(configuration)
    if any(x['seed'] != seed for x in (witness, original, policy, fitted)) or any(
            x['lineage'] != lineage for x in (original, frozen, policy, fitted)):
        raise ValueError('The powered source classifier came from another carrier')
    files = ledger.online.scheduled.live.live.continued
    reads = live.policy_fit(files.read_file(frozen['archive']))
    variance = model.estimate_prior_variance(model.lane(files.read_file(original['archive']), 'MATCHED', '00'))
    archive = files.read_file(fitted['archive'])
    fit = {k.removeprefix('FULL_'): v for k, v in archive.items() if k.startswith('FULL_')}
    policy_rule = source.policies({'FULL': fit})['FULL']
    row = {'seed': seed, 'lineage': lineage, 'result': {}}
    arrays = {}
    for law, shifted in (('MATCHED', False), ('SHIFTED', True)):
        lanes = collect(seed, cfg, group, detectors, cutoff, reads, shifted, range(5140, 5144), variance, policy['threshold'], policy_rule)
        row['result'][law] = assess(lanes)
        arrays.update({f'{law}_{k}_{i}_{f}': tape[f] for k, pair in lanes.items() for i, tape in enumerate(pair) for f in KEEP})
    if directory is not None:
        row['archive'] = files.save_file(directory, seed, 'powered', arrays)
        print(f'{seed}: powered source action and complete reroutes evaluated', flush=True)
    return row, arrays


def inputs():
    rows = json.loads((source.OUT / 'raw.json').read_text(encoding='utf-8'))['runs']
    indexed = {row['seed']: row for row in rows}
    return [(bundle, policy, indexed[policy['seed']]) for bundle, policy in source.inputs()]


def report(rows):
    lines = ['# P7f powered source attribution', '', f'Audited {len(rows)} substrates.', '']
    for law in ('MATCHED', 'SHIFTED'):
        values = [row['result'][law] for row in rows]
        lines += [f'## {law}', '', *(f'{k} {sum(v[k] for v in values)}/{len(rows)}.' for k in ('path_gate', 'value_gate')), '',
                  '| Arm | Accuracy | Body MSE | World MSE | Joint MSE | Upkeep | Report |', '| --- | ---: | ---: | ---: | ---: | ---: | ---: |']
        for k in LANES:
            fields = ('accuracy', 'body_mse', 'world_mse', 'joint_mse', 'upkeep', 'report')
            lines.append(f'| {k} | ' + ' | '.join(f'{median(v["arms"][k][m] for v in values):.6f}' for m in fields) + ' |')
        lines += ['', *(f'{k} {median(v[k] for v in values):+.6f}.' for k in
                        ('source_flip', 'report_flip', 'upkeep_flip', 'query_flip', 'accuracy_gain', 'error_gain')),
                  f'Individual lives with all three changes {sum(v["overlap"] for v in values)}.', '']
    return '\n'.join(lines)


def verify():
    saved = json.loads((OUT / 'raw.json').read_text(encoding='utf-8'))
    if any(sha(p) != h for p, h in (saved['sources'] | saved['provenance']['modules_sha256']).items()):
        raise ValueError('Source hash mismatch')
    read = ledger.online.scheduled.live.live.continued.read_file
    with ProcessPoolExecutor(max_workers=4) as pool:
        jobs = [pool.submit(job, *args) for args in inputs()]
        for future, item in zip(jobs, saved['runs'], strict=True):
            actual, arrays = future.result()
            archived = read(item['archive'])
            if actual != {k: v for k, v in item.items() if k != 'archive'} or not all(
                    np.array_equal(v, archived[k], equal_nan=True) for k, v in arrays.items()):
                raise ValueError('The restored dependency of the source action did not replay')
    if (OUT / 'REPORT.md').read_text(encoding='utf-8') != report(saved['runs']):
        raise ValueError('Report differs')
    print('Replayed the paid contact, matched causes, rescue and both raw bypasses')


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('--verify', action='store_true')
    if parser.parse_args().verify:
        verify()
        return
    provenance = record('run_p7f_powered_source_attribution')
    if not provenance['tracked_tree_clean']:
        raise SystemExit('Commit the design before evaluating')
    destination = OUT / 'artifacts'
    destination.mkdir(parents=True, exist_ok=False)
    with ProcessPoolExecutor(max_workers=4) as pool:
        jobs = [pool.submit(job, *data, str(destination)) for data in inputs()]
        rows = [future.result()[0] for future in jobs]
    raw = {'runs': rows, 'provenance': provenance, 'sources': {p: sha(p) for p in SOURCES}}
    (OUT / 'raw.json').write_bytes((json.dumps(raw, indent=2) + '\n').encode())
    (OUT / 'REPORT.md').write_bytes(report(rows).encode())
    print(report(rows))


if __name__ == '__main__':
    main()
