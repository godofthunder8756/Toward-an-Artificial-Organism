"""Verify simple selective upkeep with a fresh, independently trained raw control."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
from statistics import median

import numpy as np
import torch

import run_p6zz_selective_recurrent_upkeep as source
from tools.provenance import record
from trackc_swap.monitor_forecast import sha


prior, ledger, model, live = source.prior, source.ledger, source.model, source.live
OUT = Path('p7a_fused_threshold_upkeep/held_out')
SOURCES = ('../docs/P7A_FUSED_THRESHOLD_UPKEEP_PROTOCOL.md', 'run_p7a_fused_threshold_upkeep.py',
           str(source.OUT / 'raw.json'), *source.SOURCES)
CONSTANT = ('WRITE', 'SKIP', 'COIN')
LANES = ('FUSED', 'REPLACED', 'RAW_TRAINED', *CONSTANT)
KEEP = source.KEEP


def calibration(development, known_cutoff):
    write, skip = development['WRITE'], development['SKIP']
    use = prior.eligible(write)
    data = source.evidence(write, use)
    target = write['true'][np.flatnonzero(use), write['component'][use]]
    gain = np.square(skip['actual_at_read'][use] - target) - np.square(write['actual_at_read'][use] - target) - source.PRICE
    fused_index = source.threshold_index(data)
    raw_index = source.threshold_index(data | {'estimate': data['raw']})
    if source.choose_threshold(fused_index, gain) != known_cutoff:
        raise ValueError('The fused threshold did not reproduce the earlier development fit')
    raw_cutoff = source.choose_threshold(raw_index, gain)
    return {'fused': known_cutoff, 'raw': raw_cutoff, 'rate': float(np.mean(fused_index <= known_cutoff))}


def policies(fit):
    def threshold(data, raw, cutoff):
        value = data['raw'] if raw else data['estimate']
        return -np.abs(data['reference'] - value) <= cutoff

    return source.policies() | {'FUSED': lambda x: threshold(x, False, fit['fused']),
                                'REPLACED': lambda x: threshold(x, True, fit['fused']),
                                'RAW_TRAINED': lambda x: threshold(x, True, fit['raw']),
                                'COIN': lambda x: x['coin'] < fit['rate']}


def assess(lanes):
    source.check(lanes)
    fused = lanes['FUSED']
    use = prior.eligible(fused)
    target = fused['true'][np.flatnonzero(use), fused['component'][use]]
    stats = {}
    for key, tape in lanes.items():
        state = tape['actual_at_read'][use]
        paid = tape['spent_upkeep']
        loss = np.square(state - target)
        stats[key] = {'target_mse': float(loss.mean()), 'loss': float((loss + source.PRICE * paid[use]).mean()),
                      'state_mse': float(np.square(tape['revised_estimate'][use] - state).mean()),
                      'spend': float(paid[use].mean()),
                      'legacy': float((tape['payoff'].sum(1) - source.upkeep.PRICE * paid).mean()),
                      'recommend': float(tape['choice'].mean())}
    base = stats['FUSED']['loss']
    gains = {key: stats[key]['loss'] - base for key in LANES[1:]}
    flip = float(np.mean(fused['spent_upkeep'][use] != lanes['REPLACED']['spent_upkeep'][use]))
    return {'arms': stats, 'gain': gains, 'decision_flip': flip,
            'selective_gate': min(gains[key] for key in CONSTANT) >= .0008,
            'causal_gate': flip >= .10 and gains['REPLACED'] >= .0004,
            'raw_gate': gains['RAW_TRAINED'] >= .0005}


def job(bundle, pretrained, directory=None):
    torch.set_num_threads(1)
    ((configuration, frozen), witness), original = bundle
    seed = frozen['seed']
    cfg, group, detectors, cutoff, lineage = ledger.references(configuration)
    if any(x['seed'] != seed for x in (witness, original, pretrained)) or any(
            x['lineage'] != lineage for x in (original, frozen, pretrained)):
        raise ValueError('The development cutoff came from a different recurrent carrier')
    files = ledger.online.scheduled.live.live.continued
    reads = live.policy_fit(files.read_file(frozen['archive']))
    variance = model.estimate_prior_variance(model.lane(files.read_file(original['archive']), 'MATCHED', '00'))
    args = (seed, cfg, group, detectors, cutoff, reads)
    development = source.collect(*args, False, range(5050, 5056), variance, source.policies())
    source.check(development)
    fit = calibration(development, pretrained['threshold'])
    row = {'seed': seed, 'lineage': lineage, 'fit': fit, 'result': {}}
    arrays = {'prior_variance': variance}
    for law, shifted in (('MATCHED', False), ('SHIFTED', True)):
        lanes = source.collect(*args, shifted, range(5070, 5075), variance, policies(fit))
        row['result'][law] = assess(lanes)
        arrays.update({f'{law}_{k}_{field}': tape[field] for k, tape in lanes.items() for field in KEEP})
    if directory is not None:
        row['archive'] = files.save_file(directory, seed, 'threshold', arrays)
        print(f'{seed}: fresh threshold comparison completed', flush=True)
    return row, arrays


def inputs():
    rows = json.loads((source.OUT / 'raw.json').read_text(encoding='utf-8'))['runs']
    indexed = {r['seed']: r for r in rows}
    groups = []
    for bundle in prior.inputs():
        ((_, frozen), _), _ = bundle
        groups.append((bundle, indexed[frozen['seed']]))
    return groups


def report(rows):
    text = ['# P7a fused threshold upkeep', '', f'Audited {len(rows)} substrates.', '']
    for law in ('MATCHED', 'SHIFTED'):
        values = [row['result'][law] for row in rows]
        text += [f'## {law}', '', *(f'{g} {sum(r[g] for r in values)}/{len(rows)}.'
                                   for g in ('selective_gate', 'causal_gate', 'raw_gate')), '',
                 '| Lane | Net loss | Target MSE | State MSE | Fraction paid | Legacy net |',
                 '| --- | ---: | ---: | ---: | ---: | ---: |']
        for k in LANES:
            fields = ('loss', 'target_mse', 'state_mse', 'spend', 'legacy')
            text.append(f'| {k} | ' + ' | '.join(f'{median(r["arms"][k][v] for r in values):.6f}' for v in fields) + ' |')
        text += ['', f'Decision changes {median(r["decision_flip"] for r in values):.6f}.', '']
        text += [*(f'Paired net gain against {k} {median(r["gain"][k] for r in values):+.6f}.' for k in LANES[1:]), '']
    return '\n'.join(text)


def verify():
    saved = json.loads((OUT / 'raw.json').read_text(encoding='utf-8'))
    if any(sha(p) != h for p, h in (saved['sources'] | saved['provenance']['modules_sha256']).items()):
        raise ValueError('Source hash mismatch')
    read = ledger.online.scheduled.live.live.continued.read_file
    with ProcessPoolExecutor(max_workers=4) as pool:
        jobs = [pool.submit(job, bundle, candidate) for bundle, candidate in inputs()]
        for future, item in zip(jobs, saved['runs'], strict=True):
            measured, arrays = future.result()
            archived = read(item['archive'])
            if measured != {k: v for k, v in item.items() if k != 'archive'} or not all(
                    np.array_equal(v, archived[k], equal_nan=True) for k, v in arrays.items()):
                raise ValueError('A fresh threshold comparison did not replay')
    if (OUT / 'REPORT.md').read_text(encoding='utf-8') != report(saved['runs']):
        raise ValueError('Report differs')
    print('Replayed fresh selective control and the independently calibrated raw-ADC policy')


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('--verify', action='store_true')
    if parser.parse_args().verify:
        verify()
        return
    provenance = record('run_p7a_fused_threshold_upkeep')
    if not provenance['tracked_tree_clean']:
        raise SystemExit('Commit the design before evaluating')
    artifacts = OUT / 'artifacts'
    artifacts.mkdir(parents=True, exist_ok=False)
    with ProcessPoolExecutor(max_workers=4) as pool:
        jobs = [pool.submit(job, bundle, candidate, str(artifacts)) for bundle, candidate in inputs()]
        rows = [future.result()[0] for future in jobs]
    raw = {'runs': rows, 'provenance': provenance, 'sources': {p: sha(p) for p in SOURCES}}
    (OUT / 'raw.json').write_bytes((json.dumps(raw, indent=2) + '\n').encode())
    (OUT / 'REPORT.md').write_bytes(report(rows).encode())
    print(report(rows))


if __name__ == '__main__':
    main()
