"""Train world-query and own-actuation integrity readers on the shared forecast."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
from statistics import median

import numpy as np
import torch

import live_acquired_powered_specialists as readers
import run_p7b_powered_forecast_conjunction as source
from tools.provenance import record
from trackc_swap.monitor_forecast import sha


prior, ledger, model, live = source.prior, source.ledger, source.model, source.live
OUT = Path('p7c_acquired_powered_specialists/discovery')
SOURCES = ('../docs/P7C_ACQUIRED_POWERED_SPECIALISTS_PROTOCOL.md', 'run_p7c_acquired_powered_specialists.py',
           'live_acquired_powered_specialists.py', str(source.OUT / 'raw.json'), *source.SOURCES)
LANES = ('TRAINED', 'FROZEN', 'RAW', 'ADC_INTEGRITY', 'CUT', 'RESCUE')
KEEP = (*source.KEEP, 'fit_query', 'query_anchor', 'integrity_full', 'integrity_adc', 'integrity_probability', 'query_risk')


def collect(seed, cfg, group, detectors, cutoff, reads, shifted, offsets, variance, threshold, fits=None):
    def schedule(data):
        return -np.abs(data['reference'] - data['estimate']) <= threshold

    lanes = {k: [] for k in LANES if fits is not None or k in ('TRAINED', 'RAW')}
    modes = {'RAW': 'POWERED_RAW', 'CUT': 'CUT', 'RESCUE': 'RESCUE'}
    for off in offsets:
        args = (seed, off, cfg, group, detectors, cutoff, reads, shifted)
        donor = prior.physical.batch(*args, None)['current']
        for key in lanes:
            fit = None if fits is None or key == 'FROZEN' else fits['RAW' if key == 'RAW' else 'TRAINED']
            restore = lanes['TRAINED'][-1]['forecast_read'] if key == 'RESCUE' else None
            lanes[key].append(readers.batch(*args, variance, schedule, donor, modes.get(key, 'POWERED'),
                                            fit_query=None if fit is None else fit['query'], fit_integrity=fit,
                                            adc_only=key in ('RAW', 'ADC_INTEGRITY'), restore=restore))
    return {k: live.early.concatenate(v) for k, v in lanes.items()}


def check(lanes):
    core = lanes['TRAINED']
    shared = ('batch', 'component', 'precision', 'target', 'true', 'setting', 'query', 'lesion', 'mid_write',
              'active_contacts', 'first', 'installed', 'confirmation', 'amendment', 'decoded', 'history_audit')
    for key, tape in lanes.items():
        if (not live.recurrent.same(core, tape, shared)
                or not all(np.allclose(core[k], tape[k], atol=6e-6, rtol=0., equal_nan=True)
                           for k in ('held_state', 'raw_adc', 'analog_written', 'digital_held', 'before_upkeep'))
                or not np.array_equal(tape['recurrent_work'][:, [0, 2, 3]], core['recurrent_work'][:, [0, 2, 3]])):
            raise ValueError(f'Reader {key} changed physical history or the sensing opportunity')
    if 'ADC_INTEGRITY' in lanes:
        exact = ('selected', 'spent_upkeep', 'recurrent_work', 'choice')
        detail = ('calibration', 'delivered', 'encoded_prediction', 'actual_at_read', 'revised_estimate',
                  'forecast_input', 'confirmation_input', 'legacy_risk_before', 'query_risk', 'fit_query')
        for name in ('ADC_INTEGRITY', 'RESCUE'):
            tape = lanes[name]
            if not live.recurrent.same(core, tape, exact) or not all(
                    np.allclose(core[k], tape[k], atol=2e-5, rtol=0., equal_nan=True) for k in detail):
                raise ValueError(f'{name} changed a path outside its declared intervention')
        rescue = lanes['RESCUE']
        if not live.recurrent.same(core, rescue, ('integrity_alarm', 'payoff', 'clear')) or not np.allclose(
                core['risk'], rescue['risk'], atol=2e-5, rtol=0.):
            raise ValueError('Restoring the powered forecast did not restore the true outcomes')
        frozen = lanes['FROZEN']
        if (not live.recurrent.same(core, frozen, ('spent_upkeep', 'recurrent_work'))
                or not all(np.allclose(core[k], frozen[k], atol=3e-6, rtol=0., equal_nan=True)
                           for k in ('encoded_prediction', 'actual_at_read', 'forecast_input', 'confirmation_input'))):
            raise ValueError('Fitting the two readouts changed their physical integrity comparison')


def assess(lanes):
    check(lanes)
    trained, cut = lanes['TRAINED'], lanes['CUT']
    use = prior.eligible(trained)
    disagreement = (trained['answers'][:, 0] > .5) != (trained['answers'][:, 1] > .5)
    stats = {}
    for k, tape in lanes.items():
        slipped = readers.prediction_slip(tape, use)
        alarm = tape['integrity_alarm'][use]
        loss = np.where(slipped, ~alarm, .25 * alarm)
        p = tape['integrity_probability'][use]
        utility, _, _ = prior.score(tape)
        stats[k] = {'query': float(utility.mean()), 'conflict_query': float(utility[disagreement].mean()) if disagreement.any() else None,
                    'integrity_loss': float(loss.mean()), 'brier': None if k == 'FROZEN' else float(np.square(p - slipped).mean()),
                    'slip': float(slipped.mean()), 'report': float(np.mean(tape['risk'][use] < source.circuit.GATE)),
                    'upkeep': float(tape['spent_upkeep'][use].mean()), 'legacy': float(tape['payoff'].sum(1).mean())}
    full = stats['TRAINED']
    qc = min(full['query'] - stats[k]['query'] for k in ('FROZEN', 'RAW'))
    brier = stats['ADC_INTEGRITY']['brier'] - full['brier']
    integrity = min(stats[k]['integrity_loss'] - full['integrity_loss'] for k in ('FROZEN', 'ADC_INTEGRITY'))
    flips = {'query_flip': float(np.mean(trained['selected'][use] != cut['selected'][use])),
             'report_flip': float(np.mean((trained['risk'][use] < source.circuit.GATE) != (cut['risk'][use] < source.circuit.GATE))),
             'upkeep_flip': float(np.mean(trained['spent_upkeep'][use] != cut['spent_upkeep'][use]))}
    query_gate = qc >= .001
    integrity_gate = min(brier, integrity) >= .001
    joint = query_gate and integrity_gate and flips['query_flip'] >= .01 and flips['report_flip'] >= .01 and flips['upkeep_flip'] >= .08
    return {'arms': stats, 'query_gain': qc, 'integrity_gain': integrity, 'brier_gain': brier, **flips,
            'query_gate': query_gate, 'integrity_gate': integrity_gate, 'joint_gate': joint}


def job(bundle, policy, directory=None):
    torch.set_num_threads(1)
    ((configuration, frozen), witness), original = bundle
    seed = frozen['seed']
    cfg, group, detectors, cutoff, lineage = ledger.references(configuration)
    if any(x['seed'] != seed for x in (witness, original, policy)) or any(x['lineage'] != lineage for x in (original, frozen, policy)):
        raise ValueError('Mismatched specialist training hardware')
    files = ledger.online.scheduled.live.live.continued
    reads = live.policy_fit(files.read_file(frozen['archive']))
    variance = model.estimate_prior_variance(model.lane(files.read_file(original['archive']), 'MATCHED', '00'))
    args = (seed, cfg, group, detectors, cutoff, reads)
    threshold = policy['threshold']
    dev = collect(*args, False, range(5090, 5095), variance, threshold)
    check(dev)
    fits = {k: readers.learn(tape) for k, tape in dev.items()}
    row = {'seed': seed, 'lineage': lineage, 'result': {}}
    arrays = {'prior_variance': variance}
    for k, weights in fits.items():
        arrays[f'{k}_anchor'] = np.array(weights['anchor'])
        for head in ('query', 'integrity_full', 'integrity_adc'):
            arrays.update({f'{k}_{head}_{term}': v for term, v in weights[head].items()})
    for law, shifted in (('MATCHED', False), ('SHIFTED', True)):
        lanes = collect(*args, shifted, range(5100, 5105), variance, threshold, fits)
        row['result'][law] = assess(lanes)
        arrays.update({f'{law}_{k}_{field}': tape[field] for k, tape in lanes.items() for field in KEEP})
    if directory is not None:
        row['archive'] = files.save_file(directory, seed, 'specialists', arrays)
        print(f'{seed}: acquired independent specialist decisions completed', flush=True)
    return row, arrays


def inputs():
    rows = json.loads((source.OUT / 'raw.json').read_text(encoding='utf-8'))['runs']
    indexed = {r['seed']: r for r in rows}
    pairs = []
    for bundle in prior.inputs():
        ((_, frozen), _), _ = bundle
        pairs.append((bundle, indexed[frozen['seed']]))
    return pairs


def report(rows):
    lines = ['# P7c acquired specialists on the paid forecast', '', f'Audited {len(rows)} substrates.', '']
    for law in ('MATCHED', 'SHIFTED'):
        values = [row['result'][law] for row in rows]
        lines += [f'## {law}', '', *(f'{k} {sum(v[k] for v in values)}/{len(rows)}.'
                                    for k in ('query_gate', 'integrity_gate', 'joint_gate')), '',
                  '| Arm | Query utility | Conflicting-answer utility | Integrity loss | Brier | Report | Upkeep | Legacy |',
                  '| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |']
        fields = ('query', 'conflict_query', 'integrity_loss', 'brier', 'report', 'upkeep', 'legacy')
        for k in LANES:
            cols = []
            for field in fields:
                known = [v['arms'][k][field] for v in values if v['arms'][k][field] is not None]
                cols.append(f'{median(known):.6f}' if known else '—')
            lines.append(f'| {k} | ' + ' | '.join(cols) + ' |')
        lines += ['', *(f'{k} {median(v[k] for v in values):+.6f}.' for k in
                        ('query_gain', 'integrity_gain', 'brier_gain', 'query_flip', 'report_flip', 'upkeep_flip')), '']
    return '\n'.join(lines)


def verify():
    saved = json.loads((OUT / 'raw.json').read_text(encoding='utf-8'))
    if any(sha(p) != h for p, h in (saved['sources'] | saved['provenance']['modules_sha256']).items()):
        raise ValueError('Source hash mismatch')
    read = ledger.online.scheduled.live.live.continued.read_file
    with ProcessPoolExecutor(max_workers=4) as pool:
        jobs = [pool.submit(job, bundle, policy) for bundle, policy in inputs()]
        for future, item in zip(jobs, saved['runs'], strict=True):
            measured, arrays = future.result()
            archived = read(item['archive'])
            if measured != {k: v for k, v in item.items() if k != 'archive'} or not all(
                    np.array_equal(v, archived[k], equal_nan=True) for k, v in arrays.items()):
                raise ValueError('Acquired specialists did not reproduce the actual gated decisions')
    if (OUT / 'REPORT.md').read_text(encoding='utf-8') != report(saved['runs']):
        raise ValueError('Report differs')
    print('Replayed both acquired specialists, their separate report and the paid upkeep path')


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('--verify', action='store_true')
    if parser.parse_args().verify:
        verify()
        return
    provenance = record('run_p7c_acquired_powered_specialists')
    if not provenance['tracked_tree_clean']:
        raise SystemExit('Commit the design before evaluating')
    artifacts = OUT / 'artifacts'
    artifacts.mkdir(parents=True, exist_ok=False)
    with ProcessPoolExecutor(max_workers=4) as pool:
        jobs = [pool.submit(job, bundle, policy, str(artifacts)) for bundle, policy in inputs()]
        rows = [future.result()[0] for future in jobs]
    raw = {'runs': rows, 'provenance': provenance, 'sources': {p: sha(p) for p in SOURCES}}
    (OUT / 'raw.json').write_bytes((json.dumps(raw, indent=2) + '\n').encode())
    (OUT / 'REPORT.md').write_bytes(report(rows).encode())
    print(report(rows))


if __name__ == '__main__':
    main()
