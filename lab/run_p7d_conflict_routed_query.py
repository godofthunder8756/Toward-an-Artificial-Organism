"""Route one acquired live specialist only when its candidate answers conflict."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
from statistics import median
from unittest.mock import patch

import numpy as np
import torch

import run_p7c_acquired_powered_specialists as source
from tools.provenance import record
from trackc_swap.monitor_forecast import sha


prior, ledger, model, live = source.prior, source.ledger, source.model, source.live
OUT = Path('p7d_conflict_routed_query/discovery')
SOURCES = ('../docs/P7D_CONFLICT_ROUTED_QUERY_PROTOCOL.md', 'run_p7d_conflict_routed_query.py',
           str(source.OUT / 'raw.json'), *source.SOURCES)
LANES = ('ROUTED', 'ALWAYS', 'ORIGINAL_QUERY', 'RAW_ROUTED', 'CUT', 'RESCUE')
KEEP = source.KEEP


def conflict(answers):
    return (answers[:, 0] > .5) != (answers[:, 1] > .5)


def routed_readout(answers, original, adjusted):
    return np.where(conflict(answers)[:, None], adjusted, original)


def weights(saved, key):
    fit = {'anchor': float(saved[f'{key}_anchor'])}
    for head in ('query', 'integrity_full', 'integrity_adc'):
        prefix = f'{key}_{head}_'
        fit[head] = {k.removeprefix(prefix): v for k, v in saved.items() if k.startswith(prefix)}
    return fit


def collect(seed, cfg, group, detectors, cutoff, reads, shifted, offsets, variance, threshold, fits):
    def schedule(data):
        return -np.abs(data['reference'] - data['estimate']) <= threshold

    lanes = {k: [] for k in LANES}
    modes = {'RAW_ROUTED': 'POWERED_RAW', 'CUT': 'CUT', 'RESCUE': 'RESCUE'}
    reader = source.readers
    original = reader.query_readout
    for off in offsets:
        args = (seed, off, cfg, group, detectors, cutoff, reads, shifted)
        donor = prior.physical.batch(*args, None)['current']
        for key in LANES:
            route = original if key == 'ALWAYS' else routed_readout
            fit = fits['RAW' if key == 'RAW_ROUTED' else 'TRAINED']
            query = None if key == 'ORIGINAL_QUERY' else fit['query']
            restore = lanes['ROUTED'][-1]['forecast_read'] if key == 'RESCUE' else None
            with patch.object(reader, 'query_readout', route):
                lanes[key].append(reader.batch(*args, variance, schedule, donor, modes.get(key, 'POWERED'),
                                               fit_query=query, fit_integrity=fit, adc_only=key == 'RAW_ROUTED', restore=restore))
    return {k: live.early.concatenate(v) for k, v in lanes.items()}


def assess(lanes):
    routed, always, original = (lanes[k] for k in ('ROUTED', 'ALWAYS', 'ORIGINAL_QUERY'))
    cut, rescue = lanes['CUT'], lanes['RESCUE']
    source.check({'TRAINED': routed, **{k: v for k, v in lanes.items() if k != 'ROUTED'}})
    mask = conflict(routed['answers'])
    expected = np.where(mask[:, None], always['query_risk'], original['query_risk'])
    if (not np.array_equal(routed['query_risk'], expected)
            or not np.array_equal(routed['selected'][~mask], original['selected'][~mask])
            or not live.recurrent.same(routed, rescue, ('selected', 'choice', 'integrity_alarm', 'spent_upkeep', 'payoff'))
            or not np.allclose(routed['risk'], rescue['risk'], rtol=0., atol=2e-5)):
        raise ValueError('Selective query dispatch or paired rescue did not reach the actual choices')
    use = prior.eligible(routed)
    values = {}
    for key, tape in lanes.items():
        utility, _, _ = prior.score(tape)
        estimate_error = np.square(tape['delivered'][use] - tape['before_upkeep'][use])
        net = tape['payoff'].sum(1) - .001 * tape['spent_upkeep']
        values[key] = {'query': float(utility.mean()), 'conditional': float(utility[mask].mean()) if mask.any() else None,
                       'legacy': float(net.mean()), 'report': float(np.mean(tape['risk'][use] < source.source.circuit.GATE)),
                       'upkeep': float(tape['spent_upkeep'][use].mean()), 'state_mse': float(estimate_error.mean())}
    diff = min(values['ROUTED']['conditional'] - values[k]['conditional'] for k in ('ORIGINAL_QUERY', 'RAW_ROUTED')) if mask.any() else 0.
    overall = values['ROUTED']['query'] - values['ORIGINAL_QUERY']['query']
    votes = float(np.mean(routed['selected'][mask] != cut['selected'][mask])) if mask.any() else 0.
    reports = float(np.mean((routed['risk'][use] < source.source.circuit.GATE) != (cut['risk'][use] < source.source.circuit.GATE)))
    spend = float(np.mean(routed['spent_upkeep'][use] != cut['spent_upkeep'][use]))
    count = int(mask.sum())
    return {'arms': values, 'conflict_count': count, 'conditional_gain': diff, 'whole_trial_gain': overall,
            'query_flip': votes, 'report_flip': reports, 'upkeep_flip': spend,
            'utility_gate': count >= 20 and diff >= .003 and overall >= -.001,
            'conditional_causal_gate': count >= 20 and votes >= .05 and reports >= .01 and spend >= .08}


def job(bundle, threshold, archived, directory=None):
    torch.set_num_threads(1)
    ((configuration, frozen), witness), original = bundle
    seed = frozen['seed']
    cfg, group, detectors, cutoff, lineage = ledger.references(configuration)
    if any(x['seed'] != seed for x in (witness, original, threshold, archived)) or any(
            x['lineage'] != lineage for x in (original, frozen, threshold, archived)):
        raise ValueError('The archived specialists belonged to a different recurrent system')
    files = ledger.online.scheduled.live.live.continued
    reads = live.policy_fit(files.read_file(frozen['archive']))
    stored = files.read_file(archived['archive'])
    variance = stored['prior_variance']
    fits = {k: weights(stored, k) for k in ('TRAINED', 'RAW')}
    row = {'seed': seed, 'lineage': lineage, 'result': {}}
    arrays = {}
    for law, shifted in (('MATCHED', False), ('SHIFTED', True)):
        lanes = collect(seed, cfg, group, detectors, cutoff, reads, shifted, range(5110, 5115), variance, threshold['threshold'], fits)
        row['result'][law] = assess(lanes)
        arrays.update({f'{law}_{k}_{field}': tape[field] for k, tape in lanes.items() for field in KEEP})
    if directory is not None:
        row['archive'] = files.save_file(directory, seed, 'conflict', arrays)
        print(f'{seed}: routed specialist and upkeep completed', flush=True)
    return row, arrays


def inputs():
    results = json.loads((source.OUT / 'raw.json').read_text(encoding='utf-8'))['runs']
    indexed = {r['seed']: r for r in results}
    return [(bundle, threshold, indexed[threshold['seed']]) for bundle, threshold in source.inputs()]


def report(rows):
    lines = ['# P7d conflict-routed world specialist', '', f'Audited {len(rows)} substrates.', '']
    for law in ('MATCHED', 'SHIFTED'):
        values = [row['result'][law] for row in rows]
        lines += [f'## {law}', '', *(f'{k} {sum(v[k] for v in values)}/{len(rows)}.'
                                    for k in ('utility_gate', 'conditional_causal_gate')), '',
                  '| Arm | Query utility | Conflict utility | Report | Upkeep | State MSE | Legacy net |',
                  '| --- | ---: | ---: | ---: | ---: | ---: | ---: |']
        fields = ('query', 'conditional', 'report', 'upkeep', 'state_mse', 'legacy')
        for k in LANES:
            cols = []
            for field in fields:
                values_present = [v['arms'][k][field] for v in values if v['arms'][k][field] is not None]
                cols.append(f'{median(values_present):.6f}' if values_present else '—')
            lines.append(f'| {k} | ' + ' | '.join(cols) + ' |')
        lines += ['', *(f'{k} {median(v[k] for v in values):+.6f}.' for k in
                        ('conflict_count', 'conditional_gain', 'whole_trial_gain', 'query_flip', 'report_flip', 'upkeep_flip')), '']
    return '\n'.join(lines)


def verify():
    saved = json.loads((OUT / 'raw.json').read_text(encoding='utf-8'))
    if any(sha(p) != h for p, h in (saved['sources'] | saved['provenance']['modules_sha256']).items()):
        raise ValueError('Source hash mismatch')
    read = ledger.online.scheduled.live.live.continued.read_file
    with ProcessPoolExecutor(max_workers=4) as pool:
        jobs = [pool.submit(job, *data) for data in inputs()]
        for future, item in zip(jobs, saved['runs'], strict=True):
            actual, arrays = future.result()
            archived = read(item['archive'])
            if actual != {k: v for k, v in item.items() if k != 'archive'} or not all(
                    np.array_equal(v, archived[k], equal_nan=True) for k, v in arrays.items()):
                raise ValueError('The conflict routing and distinct live behavior did not replay')
    if (OUT / 'REPORT.md').read_text(encoding='utf-8') != report(saved['runs']):
        raise ValueError('Report differs')
    print('Replayed the observed conflict route, physical forecast and distinct decisions')


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('--verify', action='store_true')
    if parser.parse_args().verify:
        verify()
        return
    provenance = record('run_p7d_conflict_routed_query')
    if not provenance['tracked_tree_clean']:
        raise SystemExit('Commit the design before evaluating')
    artifacts = OUT / 'artifacts'
    artifacts.mkdir(parents=True, exist_ok=False)
    with ProcessPoolExecutor(max_workers=4) as pool:
        jobs = [pool.submit(job, *data, str(artifacts)) for data in inputs()]
        rows = [future.result()[0] for future in jobs]
    raw = {'runs': rows, 'provenance': provenance, 'sources': {p: sha(p) for p in SOURCES}}
    (OUT / 'raw.json').write_bytes((json.dumps(raw, indent=2) + '\n').encode())
    (OUT / 'REPORT.md').write_bytes(report(rows).encode())
    print(report(rows))


if __name__ == '__main__':
    main()
