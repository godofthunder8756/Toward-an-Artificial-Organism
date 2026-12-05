"""Learn and physically respond to the cause of a matched residual."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
from statistics import median

import numpy as np
import torch

import live_matched_self_world_disturbance as live_test
import run_p7b_powered_forecast_conjunction as source
from live_shared_state_consumers import coherent
from tools.provenance import record
from trackc_swap.monitor_forecast import sha


prior, ledger, model, live = source.prior, source.ledger, source.model, source.live
OUT = Path('p7e_matched_self_world_disturbance/discovery')
SOURCES = ('../docs/P7E_MATCHED_SELF_WORLD_DISTURBANCE_PROTOCOL.md', 'run_p7e_matched_self_world_disturbance.py',
           'live_matched_self_world_disturbance.py', str(source.OUT / 'raw.json'), *source.SOURCES)
LEARNED = ('FULL', 'RESIDUAL', 'BODY_ADC')
LANES = (*LEARNED, 'ANALYTIC', 'REPLACED')
OBSERVED = ('difference', 'body_adc', 'body_prediction', 'world_prediction')
KEEP = (*OBSERVED, 'before_shock', 'after_shock', 'world_target', 'before_external', 'after_external', 'after_body',
        'issued_delta', 'repaired_body', 'internal', 'source_work', 'batch', 'component', 'target', 'choice', 'risk',
        'selected', 'payoff', 'actual_at_read', 'spent_upkeep', 'analog_written', 'analog_held')


def features(data, mode):
    e = data['difference']
    columns = (e, np.abs(e), np.square(e))
    if mode == 'RESIDUAL':
        return np.column_stack(columns)
    adc = data['body_adc']
    columns = (*columns, adc, np.abs(adc), e * adc)
    if mode == 'BODY_ADC':
        return np.column_stack(columns)
    self, other = data['body_prediction'], data['world_prediction']
    innovation = adc - self
    shift = live_test.predicted_shift(data)
    return np.column_stack((*columns, self, other, innovation, shift, np.abs(innovation), innovation * shift,
                            np.abs(innovation + shift) - np.abs(innovation)))


def policies(fits=None):
    if fits is None:
        return {'ANALYTIC': live_test.analytic}

    def learned(data, key):
        x = features(data, key)
        return coherent.predict(x, np.full(len(x), .5), fits[key]) > .5

    return {k: lambda d, k=k: learned(d, k) for k in LEARNED} | {
        'ANALYTIC': live_test.analytic,
        'REPLACED': lambda d: learned(d | {'body_prediction': d['world_prediction']}, 'FULL')}


def collect(seed, cfg, group, detectors, cutoff, reads, shifted, offsets, variance, threshold, routes):
    lanes = {k: [[], []] for k in routes}
    for offset in offsets:
        args = (seed, offset, cfg, group, detectors, cutoff, reads, shifted)
        donor = prior.physical.batch(*args, None)['current']
        for key, policy in routes.items():
            for index, internal in enumerate((False, True)):
                lanes[key][index].append(live_test.batch(*args, variance, threshold, donor, internal, policy))
    return {k: [live.early.concatenate(v) for v in arms] for k, arms in lanes.items()}


def check(lanes):
    base = lanes['ANALYTIC'][0]
    exact = ('batch', 'component', 'target', 'mid_write', 'remeasured', 'selected', 'choice', 'risk', 'payoff', 'spent_upkeep',
             'history_audit', 'source_work')
    common = ('before_shock', 'before_external', 'body_prediction', 'world_prediction', 'issued_delta', 'analog_written', 'analog_held')
    for key, arms in lanes.items():
        for internal, tape in enumerate(arms):
            before = ('body_adc', 'world_target', 'after_shock')
            if (not live.recurrent.same(base, tape, exact) or not np.all(tape['internal'] == internal)
                    or not np.array_equal(base['difference'], tape['difference'], equal_nan=True)
                    or not all(np.allclose(base[k], tape[k], rtol=0., atol=4e-6, equal_nan=True) for k in common)
                    or not all(np.array_equal(lanes['ANALYTIC'][internal][k], tape[k], equal_nan=True) for k in before)):
                raise ValueError(f'{key} changed a matched observation or earlier act')
        if key == 'RESIDUAL' and not np.array_equal(arms[0]['repaired_body'], arms[1]['repaired_body']):
            raise ValueError('The residual-only route received source information through its ADC')


def fit(dev):
    check(dev)
    all_rows = live.early.concatenate(dev['ANALYTIC'])
    use = prior.eligible(all_rows)
    signals = {k: all_rows[k][use] for k in OBSERVED}
    labels = all_rows['internal'][use]
    return {k: coherent.fit(features(signals, k), np.full(len(labels), .5), labels, np.ones(len(labels))) for k in LEARNED}


def assess(lanes):
    check(lanes)
    arms, decisions = {}, {}
    for key, trials in lanes.items():
        tape = live.early.concatenate(trials)
        use = prior.eligible(tape)
        decisions[key] = tape['repaired_body'][use]
        body = np.square(tape['after_body'][use] - tape['before_shock'][use])
        world = np.square(tape['after_external'][use] - tape['world_target'][use])
        accuracy = np.mean(tape['repaired_body'][use] == tape['internal'][use])
        arms[key] = {'accuracy': float(accuracy), 'body_mse': float(body.mean()), 'world_mse': float(world.mean()),
                     'joint_mse': float((body + world).mean())}
    if arms['RESIDUAL']['accuracy'] != .5:
        raise ValueError('The prior-balanced residual-only decision exceeded chance in the matched design')
    full = arms['FULL']
    accuracy_gain = min(full['accuracy'] - arms[k]['accuracy'] for k in LEARNED[1:])
    error_gain = min(arms[k]['joint_mse'] - full['joint_mse'] for k in LEARNED[1:])
    causal_accuracy = full['accuracy'] - arms['REPLACED']['accuracy']
    flips = float(np.mean(decisions['FULL'] != decisions['REPLACED']))
    return {'arms': arms, 'accuracy_gain': accuracy_gain, 'error_gain': error_gain, 'causal_accuracy': causal_accuracy,
            'flip': flips, 'analytic_accuracy': full['accuracy'] - arms['ANALYTIC']['accuracy'],
            'analytic_mse': arms['ANALYTIC']['joint_mse'] - full['joint_mse'],
            'source_gate': accuracy_gain >= .05 and error_gain >= .001, 'causal_gate': flips >= .10 and causal_accuracy >= .02}


def job(bundle, policy, directory=None):
    torch.set_num_threads(1)
    ((configuration, frozen), witness), original = bundle
    seed = frozen['seed']
    cfg, group, detectors, cutoff, lineage = ledger.references(configuration)
    if any(x['seed'] != seed for x in (witness, original, policy)) or any(x['lineage'] != lineage for x in (original, frozen, policy)):
        raise ValueError('The source attribution assay inherited the wrong hardware')
    files = ledger.online.scheduled.live.live.continued
    reads = live.policy_fit(files.read_file(frozen['archive']))
    variance = model.estimate_prior_variance(model.lane(files.read_file(original['archive']), 'MATCHED', '00'))
    args = (seed, cfg, group, detectors, cutoff, reads)
    threshold = policy['threshold']
    fits = fit(collect(*args, False, range(5120, 5124), variance, threshold, policies()))
    row = {'seed': seed, 'lineage': lineage, 'result': {}}
    arrays = {f'{k}_{param}': v for k, weights in fits.items() for param, v in weights.items()}
    for law, shifted in (('MATCHED', False), ('SHIFTED', True)):
        lanes = collect(*args, shifted, range(5130, 5134), variance, threshold, policies(fits))
        row['result'][law] = assess(lanes)
        arrays.update({f'{law}_{mode}_{i}_{field}': tape[field]
                       for mode, arms in lanes.items() for i, tape in enumerate(arms) for field in KEEP})
    if directory is not None:
        row['archive'] = files.save_file(directory, seed, 'attribution', arrays)
        print(f'{seed}: matched source attribution and targeted upkeep completed', flush=True)
    return row, arrays


def inputs():
    data = json.loads((source.OUT / 'raw.json').read_text(encoding='utf-8'))['runs']
    indexed = {r['seed']: r for r in data}
    return [(bundle, indexed[policy['seed']]) for bundle, policy in source.inputs()]


def report(rows):
    lines = ['# P7e matched self–world disturbance', '', f'Audited {len(rows)} substrates.', '']
    for law in ('MATCHED', 'SHIFTED'):
        values = [row['result'][law] for row in rows]
        lines += [f'## {law}', '', *(f'{k} {sum(v[k] for v in values)}/{len(rows)}.' for k in ('source_gate', 'causal_gate')), '',
                  '| Arm | Attribution accuracy | Body MSE | World MSE | Joint MSE |', '| --- | ---: | ---: | ---: | ---: |']
        for k in LANES:
            fields = ('accuracy', 'body_mse', 'world_mse', 'joint_mse')
            lines.append(f'| {k} | ' + ' | '.join(f'{median(v["arms"][k][f] for v in values):.6f}' for f in fields) + ' |')
        lines += ['', *(f'{k} {median(v[k] for v in values):+.6f}.' for k in
                        ('accuracy_gain', 'error_gain', 'causal_accuracy', 'flip', 'analytic_accuracy', 'analytic_mse')), '']
    return '\n'.join(lines)


def verify():
    saved = json.loads((OUT / 'raw.json').read_text(encoding='utf-8'))
    if any(sha(p) != h for p, h in (saved['sources'] | saved['provenance']['modules_sha256']).items()):
        raise ValueError('Source hash mismatch')
    read = ledger.online.scheduled.live.live.continued.read_file
    with ProcessPoolExecutor(max_workers=4) as pool:
        jobs = [pool.submit(job, *args) for args in inputs()]
        for future, item in zip(jobs, saved['runs'], strict=True):
            measured, arrays = future.result()
            archived = read(item['archive'])
            if measured != {k: v for k, v in item.items() if k != 'archive'} or not all(
                    np.array_equal(v, archived[k], equal_nan=True) for k, v in arrays.items()):
                raise ValueError('The physical source distinction did not replay')
    if (OUT / 'REPORT.md').read_text(encoding='utf-8') != report(saved['runs']):
        raise ValueError('Report differs')
    print('Replayed indistinguishable residuals and both paid physical action targets')


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('--verify', action='store_true')
    if parser.parse_args().verify:
        verify()
        return
    provenance = record('run_p7e_matched_self_world_disturbance')
    if not provenance['tracked_tree_clean']:
        raise SystemExit('Commit the design before evaluating')
    output = OUT / 'artifacts'
    output.mkdir(parents=True, exist_ok=False)
    with ProcessPoolExecutor(max_workers=4) as pool:
        rows = [f.result()[0] for f in [pool.submit(job, *data, str(output)) for data in inputs()]]
    raw = {'runs': rows, 'provenance': provenance, 'sources': {p: sha(p) for p in SOURCES}}
    (OUT / 'raw.json').write_bytes((json.dumps(raw, indent=2) + '\n').encode())
    (OUT / 'REPORT.md').write_bytes(report(rows).encode())
    print(report(rows))


if __name__ == '__main__':
    main()
