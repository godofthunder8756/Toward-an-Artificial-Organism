"""Learn where to spend finite sensing work on the observer's actual state."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
from statistics import median

import numpy as np
import torch

import live_shared_sensing as sensors
import run_p6zs_correction_evidence_limits as evidence
from run_p6w_contextual_witness_correction import predict
from tools.provenance import record
from trackc_swap.monitor_forecast import sha


prior = evidence.correction
live, ledger, model = prior.live, prior.ledger, prior.model
OUT = Path('p6zt_shared_sensing_budget/discovery')
SOURCES = ('../docs/P6ZT_SHARED_SENSING_BUDGET_PROTOCOL.md', 'run_p6zt_shared_sensing_budget.py',
           'test_p6zt_shared_sensing_budget.py', 'live_shared_sensing.py', str(evidence.OUT / 'raw.json'), *evidence.SOURCES)
CONTROLS = ('BLIND', 'VARIANCE', 'REFERENCE', 'READ')
LANES = ('FULL', *CONTROLS, 'REPLACED', 'NONE')
KEEP = (*prior.KEEP, 'measurement_route', 'extra_reads')


def outcomes(tape):
    utility, fault, joint = prior.score(tape)
    cost = sensors.PRICE * tape['extra_reads']
    return utility - cost, fault, joint - cost


def variance_gain(tape, variance):
    source = variance[model.group(tape).astype(int)]
    noise = model.nominal_pulse_noise(tape)**2
    with_one = source * noise / (source + noise)
    with_two = source * noise / (2. * source + noise)
    scale = np.where(tape['first_cache'], 1., model.STEP_DECAY)
    final_noise = np.where(tape['precision'], .14, .025) / scale
    return with_one - with_two - .5 * final_noise**2


def features(tape, variance, use_confirmation):
    target = model.estimate_offset(tape, variance)
    x = np.column_stack((target, tape['command'], target - tape['command'], tape['prior'],
                         tape['pulse'] - tape['prior'], np.abs(tape['pulse'] - tape['prior']),
                         tape['precision'], tape['first_cache'], tape['reserve'], tape['component'], tape['query'],
                         np.eye(len(live.SETTINGS))[tape['setting']], variance_gain(tape, variance)))
    if use_confirmation:
        innovation = tape['confirmation'] - tape['command']
        state, _ = model.estimated_state(tape['command'], tape['confirmation'], np.ones(len(x), bool))
        x = np.column_stack((x, innovation, np.abs(innovation), target - state, np.abs(target - state)))
    return x


def fitted(dev, variances):
    a, b = dev['REFERENCE'], dev['READ']
    eligible = prior.eligible(a)
    context = prior.feedback.timed.subset(a, eligible)
    benefit = (outcomes(a)[2] - outcomes(b)[2])[eligible]
    models = {k: live.prior.fit(features(context, variances, k == 'FULL'), benefit[:, None]) for k in ('FULL', 'BLIND')}
    limit = -prior.feedback.before.choose_threshold(-variance_gain(context, variances), benefit)
    return models, limit


def rules(variances, models=None, limit=None):
    forced = {'READ': lambda x: sensors.READ, 'REFERENCE': lambda x: sensors.REFERENCE}
    if models is None:
        return forced

    def use(data, name):
        signal = predict(features(data, variances, name == 'FULL'), models[name]).ravel()
        return np.where(signal >= 0., sensors.REFERENCE, sensors.READ)

    return forced | {'FULL': lambda x: use(x, 'FULL'), 'BLIND': lambda x: use(x, 'BLIND'),
                     'VARIANCE': lambda x: np.where(variance_gain(x, variances) >= limit, sensors.REFERENCE, sensors.READ),
                     'REPLACED': lambda x: use(x | {'confirmation': x['command']}, 'FULL'), 'NONE': lambda x: sensors.OMIT}


def collect(seed, cfg, grouped, detectors, cutoff, reads, shifted, offsets, variances, lane_rules):
    lanes = {k: [] for k in lane_rules}
    for offset in offsets:
        args = (seed, offset, cfg, grouped, detectors, cutoff, reads, shifted)
        donor = prior.physical.batch(*args, None)['current']
        for name, allocate in lane_rules.items():
            lanes[name].append(sensors.batch(*args, variances, allocate, donor))
    return {k: live.early.concatenate(v) for k, v in lanes.items()}


def check(lanes):
    early = lanes['READ']
    reference = lanes['REFERENCE']
    shared = ('batch', 'query', 'target', 'setting', 'precision', 'component', 'offered', 'mid_write', 'work',
              'active_contacts', 'reserve', 'remeasured', 'first_drop', 'drop', 'confirmation', 'command',
              'first_realized', 'history_audit', 'installed', 'lesion', 'prior')
    eligible = prior.eligible(early)
    for key, tape in lanes.items():
        if (not np.all(tape['active_contacts'] == 5) or not live.recurrent.same(early, tape, shared)
                or not np.array_equal(tape['extra_reads'], eligible & (key != 'NONE'))):
            raise ValueError(f'The sensing allocator did not preserve the matched opportunity and work: {key}')
        if key == 'NONE':
            continue
        ref = tape['measurement_route'] == sensors.REFERENCE
        for field in ('selected', 'spent', 'payoff', 'choice', 'clear', 'amendment'):
            if not np.array_equal(tape[field], ledger.choose(early[field], reference[field], ref)):
                raise ValueError(f'The allocated route differs from its actual branch field {field}: {key}')
        for field in ('answers', 'current', 'calibration', 'fault_probability', 'risk_live', 'held_state', 'mid_after'):
            if not np.allclose(tape[field], ledger.choose(early[field], reference[field], ref), atol=1e-5, rtol=0.):
                raise ValueError(f'The allocated route differs from its physical branch field {field}: {key}')


def assess(lanes):
    check(lanes)
    arms = {}
    for key, tape in lanes.items():
        utility, fault, joint = outcomes(tape)
        ids = np.flatnonzero(prior.eligible(tape))
        selected = (ids, tape['component'][ids])
        mse = np.square(tape['calibration'][selected] - tape['true'][selected]).mean()
        arms[key] = {'joint': float(joint.mean()), 'query': float(utility.mean()), 'fault_brier': float(fault.mean()),
                     'mse': float(mse), 'reference_rate': float(np.mean(tape['measurement_route'][ids] == sensors.REFERENCE)),
                     'repair': float(tape['spent'].mean()), 'legacy': float(tape['payoff'].sum(1).mean())}
    full = arms['FULL']
    better = min(full['joint'] - arms[k]['joint'] for k in CONTROLS)
    harm = max(max(arms[k]['query'] - full['query'], full['fault_brier'] - arms[k]['fault_brier']) for k in CONTROLS)
    read = lanes['FULL']
    eligible = prior.eligible(read)
    move = float(np.mean(read['measurement_route'][eligible] != lanes['REPLACED']['measurement_route'][eligible]))
    value = full['joint'] - arms['REPLACED']['joint']
    possible = np.maximum(outcomes(lanes['READ'])[2], outcomes(lanes['REFERENCE'])[2]).mean()
    if max(arms[k]['joint'] for k in (*CONTROLS, 'FULL', 'REPLACED')) > possible + 2e-6:
        raise ValueError('A funded policy exceeded the actual branch bound')
    return {'arms': arms, 'gain': better, 'flip': move, 'confirmation_value': value,
            'oracle_room': float(possible - max(arms[k]['joint'] for k in CONTROLS)),
            'value_gate': bool(better >= .0015 and harm <= .002), 'causal_gate': bool(move >= .05 and value >= .0005)}


def job(bundle, directory=None):
    torch.set_num_threads(1)
    ((source, frozen), witness), original = bundle
    seed = frozen['seed']
    cfg, grouped, detectors, cutoff, lineage = ledger.references(source)
    if (seed != original['seed'] or seed != witness['seed'] or lineage != original['lineage'] or lineage != frozen['lineage']):
        raise ValueError('Shared sensing study sources differ from the frozen live carrier')
    files = ledger.online.scheduled.live.live.continued
    reads = live.policy_fit(files.read_file(frozen['archive']))
    variances = model.estimate_prior_variance(model.lane(files.read_file(original['archive']), 'MATCHED', '00'))
    dev = collect(seed, cfg, grouped, detectors, cutoff, reads, False, range(4960, 4966), variances, rules(variances))
    check(dev)
    models, limit = fitted(dev, variances)
    result = {}
    arrays = {'prior_variances': variances}
    arrays.update({f'{mode}_{k}': v for mode, fit in models.items() for k, v in fit.items()})
    for label, shifted in (('MATCHED', False), ('SHIFTED', True)):
        lanes = collect(seed, cfg, grouped, detectors, cutoff, reads, shifted, range(4970, 4974), variances,
                        rules(variances, models, limit))
        result[label] = assess(lanes)
        arrays.update({f'{label}_{k}_{name}': tape[name] for k, tape in lanes.items() for name in KEEP})
    row = {'seed': seed, 'lineage': lineage, 'variance_threshold': limit, 'result': result}
    if directory is not None:
        row['archive'] = files.save_file(directory, seed, 'sensing', arrays)
        print(f'{seed}: sensing value {result["MATCHED"]["value_gate"]} / {result["SHIFTED"]["value_gate"]}', flush=True)
    return row, arrays


def report(rows):
    lines = ['# P6zt shared sensing budget', '', f'Audited {len(rows)} substrates.', '']
    for label in ('MATCHED', 'SHIFTED'):
        series = [r['result'][label] for r in rows]
        lines += [f'## {label}', '', *(f'{k} {sum(a[k] for a in series)}/{len(series)}.' for k in ('value_gate', 'causal_gate')),
                  '', '| Lane | Joint | Query utility | Fault Brier | Calibration MSE | Extra reference rate |',
                  '| --- | ---: | ---: | ---: | ---: | ---: |']
        for a in LANES:
            stats = [r['arms'][a] for r in series]
            fields = ('joint', 'query', 'fault_brier', 'mse', 'reference_rate')
            lines.append(f'| {a} | ' + ' | '.join(f'{median(t[k] for t in stats):.5f}' for k in fields) + ' |')
        lines += ['', *(f'{k} {median(r[k] for r in series):+.5f}.' for k in ('gain', 'flip', 'confirmation_value', 'oracle_room')), '']
    return '\n'.join(lines)


def verify():
    raw = json.loads((OUT / 'raw.json').read_text(encoding='utf-8'))
    if any(sha(p) != h for p, h in (raw['sources'] | raw['provenance']['modules_sha256']).items()):
        raise ValueError('Source hash mismatch')
    read = ledger.online.scheduled.live.live.continued.read_file
    with ProcessPoolExecutor(max_workers=4) as pool:
        for (result, arrays), row in zip(pool.map(job, prior.inputs()), raw['runs'], strict=True):
            saved = read(row['archive'])
            if result != {k: v for k, v in row.items() if k != 'archive'} or not all(
                    np.array_equal(v, saved[k], equal_nan=True) for k, v in arrays.items()):
                raise ValueError('The measured resource and physical outcomes did not replay')
    if (OUT / 'REPORT.md').read_text(encoding='utf-8') != report(raw['runs']):
        raise ValueError('Report differs')
    print('Replayed the shared sensing budget and both physically distinct measurements')


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('--verify', action='store_true')
    if parser.parse_args().verify:
        verify()
        return
    provenance = record('run_p6zt_shared_sensing_budget')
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
