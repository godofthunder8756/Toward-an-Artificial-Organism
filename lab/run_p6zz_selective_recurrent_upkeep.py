"""Learn whether to actuate in the actual recurrent self-maintenance loop."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
from statistics import median

import numpy as np
import torch

import live_selective_recurrent_upkeep as upkeep
import run_p6zy_learned_recurrent_correction as source
from run_p6w_contextual_witness_correction import predict
from run_p6zj_competing_witness_upkeep import choose_threshold
from tools.provenance import record
from trackc_swap.monitor_forecast import sha


prior, ledger, model, live = source.prior, source.ledger, source.model, source.live
OUT = Path('p6zz_selective_recurrent_upkeep/discovery')
SOURCES = ('../docs/P6ZZ_SELECTIVE_RECURRENT_UPKEEP_PROTOCOL.md', 'run_p6zz_selective_recurrent_upkeep.py',
           'live_selective_recurrent_upkeep.py', str(source.OUT / 'raw.json'), *source.SOURCES)
PRICE = .006
CONTROLS = ('RAW_FEATURES', 'THRESHOLD', 'COIN', 'WRITE', 'SKIP')
LANES = ('LEARNED', *CONTROLS, 'REPLACED')
KEEP = (*source.source.KEEP, 'spent_upkeep', 'schedule_raw', 'schedule_ledger')


def evidence(tape, available):
    entries = ('slot8_estimate', 'new_reference', 'schedule_raw', 'schedule_ledger', 'read_scale', 'precision')
    return {k: tape[v][available] for k, v in zip(('estimate', 'reference', 'raw', 'carried', 'scale', 'precision'), entries, strict=True)}


def threshold_index(data):
    return -np.abs(data['reference'] - data['estimate'])


def fitted(dev):
    write, skip = dev['WRITE'], dev['SKIP']
    use = prior.eligible(write)
    observations = evidence(write, use)
    target = write['true'][np.flatnonzero(use), write['component'][use]]
    gain = np.square(skip['actual_at_read'][use] - target) - np.square(write['actual_at_read'][use] - target) - PRICE
    fits = {k: live.prior.fit(source.features(observations, k == 'RAW_FEATURES'), gain[:, None])
            for k in ('LEARNED', 'RAW_FEATURES')}
    threshold = choose_threshold(threshold_index(observations), gain)
    coin_rate = float(np.mean(predict(source.features(observations), fits['LEARNED']).ravel() > 0.))
    return fits, threshold, coin_rate


def policies(fits=None, threshold=None, coin_rate=None):
    forced = {'WRITE': lambda data: True, 'SKIP': lambda data: False}
    if fits is None:
        return forced

    def learner(data, name, replaced=False):
        x = source.features(data, name == 'RAW_FEATURES' or replaced)
        return predict(x, fits[name]).ravel() > 0.

    return forced | {'LEARNED': lambda x: learner(x, 'LEARNED'), 'RAW_FEATURES': lambda x: learner(x, 'RAW_FEATURES'),
                     'REPLACED': lambda x: learner(x, 'LEARNED', replaced=True),
                     'THRESHOLD': lambda x: threshold_index(x) <= threshold, 'COIN': lambda x: x['coin'] < coin_rate}


def collect(seed, cfg, group, detectors, cutoff, reads, shifted, offsets, variance, schedules):
    lanes = {k: [] for k in schedules}
    for off in offsets:
        args = (seed, off, cfg, group, detectors, cutoff, reads, shifted)
        donor = prior.physical.batch(*args, None)['current']
        for key, schedule in schedules.items():
            lanes[key].append(upkeep.batch(*args, variance, schedule, donor))
    return {k: live.early.concatenate(v) for k, v in lanes.items()}


def check(lanes):
    full, skip = lanes['WRITE'], lanes['SKIP']
    valid = prior.eligible(full)
    if not np.array_equal(full['spent_upkeep'], valid) or skip['spent_upkeep'].any():
        raise ValueError('The forced arms did not apply the declared physical actuator branches')
    common = ('batch', 'query', 'target', 'work', 'active_contacts', 'mid_write', 'remeasured', 'first_drop', 'drop',
              'calibration', 'selected', 'spent', 'history_audit', 'read_scale', 'closing_scale')
    measurements = ('new_reference', 'before_upkeep', 'schedule_raw', 'schedule_ledger', 'slot8_estimate')
    fields = ('issued', 'after_upkeep', 'encoded_prediction', 'actual_at_read', 'forecast_input',
              'confirmation_input', 'revised_estimate', 'choice', 'clear', 'risk', 'payoff', 'recurrent_work')
    for key, tape in lanes.items():
        spent = tape['spent_upkeep']
        if (not live.recurrent.same(full, tape, common) or np.any(spent & ~valid)
                or not np.array_equal(tape['recurrent_work'][:, 1], spent)
                or not all(np.array_equal(full[k], tape[k], equal_nan=True) for k in measurements)):
            raise ValueError(f'{key} changed the opportunity or pre-action evidence')
        if not all(np.allclose(tape[k], ledger.choose(skip[k], full[k], spent), equal_nan=True, atol=4e-6, rtol=0.)
                   for k in fields):
            raise ValueError(f'{key} did not reproduce the actual no-write or write branch')


def assess(lanes):
    check(lanes)
    self = lanes['LEARNED']
    use = prior.eligible(self)
    target = self['true'][np.flatnonzero(use), self['component'][use]]
    all_losses = {}
    stats = {}
    for key, tape in lanes.items():
        actual = tape['actual_at_read'][use]
        error = np.square(actual - target)
        loss = error + PRICE * tape['spent_upkeep'][use]
        legacy = tape['payoff'].sum(1) - upkeep.PRICE * tape['spent_upkeep']
        all_losses[key] = loss
        stats[key] = {'loss': float(loss.mean()), 'target_mse': float(error.mean()),
                      'state_mse': float(np.square(tape['revised_estimate'][use] - actual).mean()),
                      'spend': float(tape['spent_upkeep'][use].mean()), 'legacy': float(legacy.mean()),
                      'recommend': float(tape['choice'].mean())}
    ceiling = float(np.minimum(all_losses['WRITE'], all_losses['SKIP']).mean())
    best = min(stats[k]['loss'] for k in CONTROLS)
    net = stats['LEARNED']['loss']
    change = float(np.mean(self['spent_upkeep'][use] != lanes['REPLACED']['spent_upkeep'][use]))
    counterfactual = stats['REPLACED']['loss'] - net
    return {'arms': stats, 'gain': best - net, 'oracle_room': best - ceiling, 'causal_gain': counterfactual,
            'decision_flip': change, 'value_gate': best - net >= .0008, 'causal_gate': change >= .10 and counterfactual >= .0004}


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
    dev = collect(*args, False, range(5050, 5056), variance, policies())
    check(dev)
    fits, threshold, coin = fitted(dev)
    row = {'seed': seed, 'lineage': lineage, 'threshold': threshold, 'coin_rate': coin, 'result': {}}
    arrays = {'prior_variance': variance}
    arrays.update({f'{name}_{k}': v for name, weights in fits.items() for k, v in weights.items()})
    for law, shifted in (('MATCHED', False), ('SHIFTED', True)):
        lanes = collect(*args, shifted, range(5060, 5065), variance, policies(fits, threshold, coin))
        row['result'][law] = assess(lanes)
        arrays.update({f'{law}_{k}_{field}': tape[field] for k, tape in lanes.items() for field in KEEP})
    if directory is not None:
        row['archive'] = files.save_file(directory, seed, 'selective', arrays)
        print(f'{seed}: selective physical upkeep completed', flush=True)
    return row, arrays


def report(rows):
    lines = ['# P6zz selective recurrent upkeep', '', f'Audited {len(rows)} substrates.', '']
    for law in ('MATCHED', 'SHIFTED'):
        results = [row['result'][law] for row in rows]
        lines += [f'## {law}', '', *(f'{k} {sum(a[k] for a in results)}/{len(rows)}.' for k in ('value_gate', 'causal_gate')), '',
                  '| Lane | Net maintenance loss | Target MSE | State MSE | Fraction paid | Legacy net | Recommend |',
                  '| --- | ---: | ---: | ---: | ---: | ---: | ---: |']
        for k in LANES:
            fields = ('loss', 'target_mse', 'state_mse', 'spend', 'legacy', 'recommend')
            lines.append(f'| {k} | ' + ' | '.join(f'{median(z["arms"][k][v] for z in results):.6f}' for v in fields) + ' |')
        lines += ['', *(f'{k} {median(z[k] for z in results):+.6f}.' for k in ('gain', 'causal_gain', 'decision_flip', 'oracle_room')), '']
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
                raise ValueError('Selective actuator spend, next estimate or recommendations did not replay')
    if (OUT / 'REPORT.md').read_text(encoding='utf-8') != report(raw['runs']):
        raise ValueError('Report differs')
    print('Replayed selective physical upkeep, work and live readback')


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('--verify', action='store_true')
    if parser.parse_args().verify:
        verify()
        return
    provenance = record('run_p6zz_selective_recurrent_upkeep')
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
