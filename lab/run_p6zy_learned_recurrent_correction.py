"""Learn second-write control from measured physical counterfactuals."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
from statistics import median

import numpy as np
import torch

import live_recurrent_gain_control as control
import run_p6zx_recurrent_observer_upkeep as source
from run_p6w_contextual_witness_correction import predict
from tools.provenance import record
from trackc_swap.monitor_forecast import sha


prior, ledger, model, live = source.prior, source.ledger, source.model, source.live
OUT = Path('p6zy_learned_recurrent_correction/discovery')
SOURCES = ('../docs/P6ZY_LEARNED_RECURRENT_CORRECTION_PROTOCOL.md', 'run_p6zy_learned_recurrent_correction.py',
           'live_recurrent_gain_control.py', str(source.OUT / 'raw.json'), *source.SOURCES)
FORCED = tuple(f'GAIN_{i}' for i in range(len(control.GAINS)))
CONTROLS = ('RAW_FEATURES', 'ANALYTIC', FORCED[control.DEFAULT])
LANES = ('LEARNED', 'RAW_FEATURES', 'ANALYTIC', 'REPLACED', *FORCED)
KEEP = (*source.KEEP, 'gain_code', 'gain_raw', 'gain_ledger')


def features(data, raw_feature=False):
    state = data['raw'] if raw_feature else data['estimate']
    innovation = data['reference'] - state
    disagreement = data['raw'] - data['carried']
    return np.column_stack((state, data['reference'], data['raw'], data['carried'], data['scale'], data['precision'],
                            innovation, np.abs(innovation), disagreement, np.abs(disagreement),
                            innovation * disagreement, innovation * data['scale'], innovation * data['precision']))


def context(tape, use):
    return {k: tape[field][use] for k, field in (
        ('estimate', 'slot8_estimate'), ('reference', 'new_reference'), ('raw', 'gain_raw'),
        ('carried', 'gain_ledger'), ('scale', 'read_scale'), ('precision', 'precision'))}


def strata(data):
    return 2 * data['precision'].astype(int) + (data['scale'] < .99)


def reference_variance(data):
    return np.where(data['precision'], .18, .08)**2


def fit(dev):
    base = dev[FORCED[control.DEFAULT]]
    use = prior.eligible(base)
    data = context(base, use)
    labels = base['true'][np.flatnonzero(use), base['component'][use]]
    cost = np.column_stack([np.square(dev[k]['actual_at_read'][use] - labels) for k in FORCED])
    advantage = cost[:, [control.DEFAULT]] - cost
    fits = {key: live.prior.fit(features(data, key == 'RAW_FEATURES'), advantage) for key in ('LEARNED', 'RAW_FEATURES')}
    inv = data['reference'] - data['estimate']
    group = strata(data)
    n = np.bincount(group, minlength=4)
    center = (np.bincount(group, weights=inv, minlength=4) + 24 * inv.mean()) / (n + 24)
    excess = np.square(inv - center[group]) - reference_variance(data)
    variance = (np.bincount(group, weights=excess, minlength=4) + 24 * excess.mean()) / (n + 24)
    return fits, variance.clip(.02**2, .85**2)


def policies(fits=None, variances=None):
    forced = {name: lambda data, code=i: code for i, name in enumerate(FORCED)}
    if fits is None:
        return forced

    def learner(data, key, replace=False):
        return predict(features(data, key == 'RAW_FEATURES' or replace), fits[key]).argmax(1)

    def analytic(data):
        prior_var = variances[strata(data)]
        gain = prior_var / (prior_var + reference_variance(data))
        return np.abs(gain[:, None] - control.GAINS).argmin(1)

    return forced | {'LEARNED': lambda x: learner(x, 'LEARNED'), 'RAW_FEATURES': lambda x: learner(x, 'RAW_FEATURES'),
                     'ANALYTIC': analytic, 'REPLACED': lambda x: learner(x, 'LEARNED', replace=True)}


def collect(seed, cfg, group, detectors, cutoff, reads, shifted, offsets, variance, routes):
    lanes = {k: [] for k in routes}
    for off in offsets:
        args = (seed, off, cfg, group, detectors, cutoff, reads, shifted)
        donor = prior.physical.batch(*args, None)['current']
        for name, select in routes.items():
            lanes[name].append(control.batch(*args, variance, select, donor))
    return {k: live.early.concatenate(v) for k, v in lanes.items()}


def check(lanes):
    base = lanes[FORCED[control.DEFAULT]]
    use = prior.eligible(base)
    common = ('batch', 'query', 'target', 'work', 'active_contacts', 'mid_write', 'remeasured', 'first_drop', 'drop',
              'calibration', 'selected', 'spent', 'history_audit', 'read_scale', 'closing_scale', 'recurrent_work')
    measurements = ('new_reference', 'before_upkeep', 'gain_raw', 'gain_ledger', 'slot8_estimate')
    fields = ('issued', 'after_upkeep', 'encoded_prediction', 'actual_at_read', 'forecast_input',
              'confirmation_input', 'revised_estimate', 'choice', 'clear', 'risk', 'payoff')
    forced = {field: np.stack([lanes[k][field] for k in FORCED]) for field in fields}
    idx = np.arange(len(use))
    for key, tape in lanes.items():
        if (not live.recurrent.same(base, tape, common) or not np.array_equal(use, tape['gain_code'] >= 0)
                or not all(np.array_equal(base[k], tape[k], equal_nan=True) for k in measurements)):
            raise ValueError(f'{key} changed the common evidence, original decision or meter')
        choices = tape['gain_code'].clip(0)
        if not all(np.allclose(tape[k], forced[k][choices, idx], equal_nan=True, atol=4e-6, rtol=0.) for k in fields):
            raise ValueError(f'{key} differs from its corresponding actual physical branch')


def assess(lanes):
    check(lanes)
    core = lanes['LEARNED']
    valid = prior.eligible(core)
    labels = core['true'][np.flatnonzero(valid), core['component'][valid]]
    arms = {}
    for key, tape in lanes.items():
        states = tape['actual_at_read'][valid]
        error = np.square(states - labels)
        read_error = np.square(tape['revised_estimate'][valid] - states)
        arms[key] = {'target_mse': float(error.mean()), 'state_mse': float(read_error.mean()),
                     'legacy': float(tape['payoff'].sum(1).mean()), 'recommend': float(tape['choice'].mean()),
                     'gain': float(control.GAINS[tape['gain_code'][valid]].mean())}
    result = arms['LEARNED']
    best = min(arms[k]['target_mse'] for k in CONTROLS)
    replaced = arms['REPLACED']['target_mse'] - result['target_mse']
    changes = float(np.mean(core['gain_code'][valid] != lanes['REPLACED']['gain_code'][valid]))
    realized = float(np.mean(np.abs(core['actual_at_read'][valid] - lanes['REPLACED']['actual_at_read'][valid]) >= .01))
    ideal = np.minimum.reduce([np.square(lanes[k]['actual_at_read'][valid] - labels) for k in FORCED]).mean()
    return {'arms': arms, 'gain': best - result['target_mse'], 'replacement_loss': replaced,
            'decisions_changed': changes, 'realized_changed': realized, 'oracle_room': float(best - ideal),
            'value_gate': best - result['target_mse'] >= .001, 'causal_gate': changes >= .10 and replaced >= .0005}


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
    args = (seed, cfg, group, detectors, cutoff, reads)
    dev = collect(*args, False, range(5030, 5036), variance, policies())
    check(dev)
    fits, analytic_var = fit(dev)
    row = {'seed': seed, 'lineage': lineage, 'result': {}}
    arrays = {'prior_variance': variance, 'analytic_variance': analytic_var}
    arrays.update({f'{key}_{k}': v for key, fitted in fits.items() for k, v in fitted.items()})
    for law, shifted in (('MATCHED', False), ('SHIFTED', True)):
        lanes = collect(*args, shifted, range(5040, 5044), variance, policies(fits, analytic_var))
        row['result'][law] = assess(lanes)
        arrays.update({f'{law}_{k}_{field}': tape[field] for k, tape in lanes.items() for field in KEEP})
    if directory is not None:
        row['archive'] = files.save_file(directory, seed, 'gain', arrays)
        print(f'{seed}: learned correction at matched work completed', flush=True)
    return row, arrays


def report(rows):
    lines = ['# P6zy learned recurrent correction', '', f'Audited {len(rows)} substrates.', '']
    for law in ('MATCHED', 'SHIFTED'):
        results = [row['result'][law] for row in rows]
        lines += [f'## {law}', '', *(f'{k} {sum(a[k] for a in results)}/{len(rows)}.' for k in ('value_gate', 'causal_gate')), '',
                  '| Lane | Target MSE | Revised state MSE | Legacy | Recommend | Mean gain |',
                  '| --- | ---: | ---: | ---: | ---: | ---: |']
        for key in LANES:
            fields = ('target_mse', 'state_mse', 'legacy', 'recommend', 'gain')
            lines.append(f'| {key} | ' + ' | '.join(f'{median(z["arms"][key][k] for z in results):.6f}' for k in fields) + ' |')
        lines += ['', *(f'{k} {median(z[k] for z in results):+.6f}.' for k in
                        ('gain', 'replacement_loss', 'decisions_changed', 'realized_changed', 'oracle_room')), '']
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
                raise ValueError('Learned gains or physically matched upkeep trajectories did not replay')
    if (OUT / 'REPORT.md').read_text(encoding='utf-8') != report(raw['runs']):
        raise ValueError('Report differs')
    print('Replayed acquired gains and their live physical outcome branches')


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('--verify', action='store_true')
    if parser.parse_args().verify:
        verify()
        return
    provenance = record('run_p6zy_learned_recurrent_correction')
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
