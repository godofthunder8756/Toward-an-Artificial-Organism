"""Estimate where physical maintenance of a witness has value at a fixed power quota."""

import argparse
import json
from pathlib import Path
from statistics import median

import numpy as np

import run_p6zh_live_coherent_witness as previous
from run_p6w_contextual_witness_correction import predict
from tools.provenance import record
from trackc_swap.monitor_forecast import SEEDS, sha


live, ledger = previous.live, previous.ledger
OUT = Path('p6zi_selective_witness_upkeep/audit')
SOURCES = ('../docs/P6ZI_SELECTIVE_WITNESS_UPKEEP_PROTOCOL.md', 'run_p6zi_selective_witness_upkeep.py',
           'test_p6zi_selective_witness_upkeep.py', str(previous.OUT / 'raw.json'), *previous.SOURCES)
CONTROLS = ('AMPLITUDE', 'CONTEXT', 'YOKE')
ARMS = ('LEARNED', *CONTROLS, 'SWAPPED', 'ORACLE', 'ALWAYS', 'HALT')


def get(archive, law, lane):
    prefix = f'{law}_{lane}_'
    return {k.removeprefix(prefix): v for k, v in archive.items() if k.startswith(prefix)}


def decode(active, halt):
    fixed = ('batch', 'query', 'setting', 'target', 'upkeep', 'work')
    if not previous.memory.recurrent.same(active, halt, fixed):
        raise ValueError('The two live paths have different prior context')
    if not np.allclose(active['written'], halt['written'], atol=1e-6, rtol=0.):
        raise ValueError('Interruption changed the original stored code')
    first_order = active['answers'] > .5
    if not np.array_equal(first_order, halt['answers'] > .5):
        raise ValueError('Power changed the first-order answers')
    correct = first_order == active['target'][:, None]
    price, defer = live.SETTINGS[active['setting']].T
    value = np.column_stack((correct[:, 0], correct[:, 1] - price, defer))
    rows = np.arange(len(value))
    paid, unpaid = (value[rows, x['selected']] for x in (active, halt))
    legacy = np.column_stack((active['payoff'].sum(1), halt['payoff'].sum(1)))
    context = np.column_stack((active['query'], np.eye(3)[active['upkeep']], np.eye(len(live.SETTINGS))[active['setting']]))
    return {'raw': active['written'], 'context': context, 'power': paid, 'halt': unpaid, 'difference': paid - unpaid,
            'legacy': legacy, 'batch': active['batch'], 'stratum': 3 * active['query'] + active['upkeep']}


def expanded(data, code):
    return np.column_stack((data['context'], code, np.abs(code)))


def paired_fit(data, rows):
    ruled = expanded(data, data['raw'])
    return [ledger.prior.fit(v[rows], data['difference'][rows, None]) for v in (ruled, data['context'])]


def half_quota(batch, scores):
    picks = {name: np.zeros(len(batch), dtype=bool) for name in scores}
    for b in np.unique(batch):
        rows = np.flatnonzero(batch == b)
        for name, value in scores.items():
            order = np.argsort(-value[rows], kind='stable')[:len(rows) // 2]
            picks[name][rows[order]] = True
    return picks


def allocate(seed, matched, data):
    group = data['batch']
    partner = ledger.uncertainty.swap(seed, group, data['stratum'])
    if not np.array_equal(group, group[partner]) or not np.array_equal(data['stratum'], data['stratum'][partner]):
        raise ValueError('The code swap crossed the declared early context')
    scores = {k: np.zeros(len(group)) for k in ('LEARNED', 'CONTEXT', 'SWAPPED')}
    full = expanded(data, data['raw'])
    swapped = expanded(data, data['raw'][partner])
    for b in np.unique(group):
        use = group == b
        main, blind = paired_fit(matched, matched['batch'] != b)
        scores['LEARNED'][use] = predict(full[use], main).ravel()
        scores['SWAPPED'][use] = predict(swapped[use], main).ravel()
        scores['CONTEXT'][use] = predict(data['context'][use], blind).ravel()
    scores.update({'AMPLITUDE': np.abs(data['raw']), 'ORACLE': data['difference'],
                   'YOKE': np.random.default_rng(seed + 85680).random(len(group))})
    chosen = half_quota(group, scores)
    chosen.update({'ALWAYS': np.ones(len(group), dtype=bool), 'HALT': np.zeros(len(group), dtype=bool)})
    report = {}
    for k, active in chosen.items():
        report[k] = {'utility': float(np.where(active, data['power'], data['halt']).mean()),
                     'original_payoff': float(np.where(active, data['legacy'][:, 0], data['legacy'][:, 1]).mean()),
                     'power': float(active.mean())}
    best = max(report[k]['utility'] for k in CONTROLS)
    measured = report['LEARNED']['utility']
    gap = report['ORACLE']['utility'] - best
    if report['ORACLE']['utility'] + 1e-12 < max(report[k]['utility'] for k in (*CONTROLS, 'LEARNED', 'SWAPPED')):
        raise ValueError('A prospective allocation exceeded the exact quota bound')
    changed = float(np.mean(chosen['LEARNED'] != chosen['SWAPPED']))
    result = {'arms': report, 'gain': float(measured - best), 'oracle_headroom': float(gap), 'grant_change': changed,
              'gate': bool(measured - best >= .001 and changed >= .05)}
    return result, {f'{k}_powered': v for k, v in chosen.items()} | {f'{k}_score': v for k, v in scores.items()}


def job(row, directory=None):
    files = ledger.online.scheduled.live.live.continued
    tape = files.read_file(row['archive'])
    data = {c: decode(get(tape, c, 'LIVE'), get(tape, c, 'HALT')) for c in ('MATCHED', 'SHIFTED')}
    outcomes, traces = {}, {}
    for c, rows in data.items():
        outcomes[c], v = allocate(row['seed'], data['MATCHED'], rows)
        traces.update({f'{c}_{k}': z for k, z in v.items()})
    result = {'seed': row['seed'], 'lineage': row['lineage'], 'result': outcomes}
    if directory is not None:
        result['archive'] = files.save_file(directory, row['seed'], 'selective', traces)
    return result, traces


def source_rows():
    rows = json.loads((previous.OUT / 'raw.json').read_text(encoding='utf-8'))['runs']
    if tuple(r['seed'] for r in rows) != SEEDS:
        raise ValueError('Live witness archive incomplete')
    return rows


def report(rows):
    lines = ['# P6zi selective witness upkeep', '', f'Audited {len(rows)} substrates.', '']
    for label in ('MATCHED', 'SHIFTED'):
        trials = [r['result'][label] for r in rows]
        lines += [f'## {label}', '', f'Exploratory gate {sum(r["gate"] for r in trials)}/{len(trials)}.', '',
                  '| Lane | Utility | Original payoff | Powered |', '| --- | ---: | ---: | ---: |']
        for k in ARMS:
            values = [r['arms'][k] for r in trials]
            lines.append(f'| {k} | ' + ' | '.join(f'{median(v[m] for v in values):.5f}'
                                                     for m in ('utility', 'original_payoff', 'power')) + ' |')
        lines.append('')
        for k in ('gain', 'oracle_headroom', 'grant_change'):
            lines.append(f'{k} {median(r[k] for r in trials):+.5f}.')
        lines.append('')
    return '\n'.join(lines)


def verify():
    raw = json.loads((OUT / 'raw.json').read_text(encoding='utf-8'))
    if any(sha(p) != h for p, h in (raw['sources'] | raw['provenance']['modules_sha256']).items()):
        raise ValueError('Source hash mismatch')
    read = ledger.online.scheduled.live.live.continued.read_file
    for row, original in zip(source_rows(), raw['runs'], strict=True):
        result, arrays = job(row)
        saved = read(original['archive'])
        if result != {k: v for k, v in original.items() if k != 'archive'} or not all(
                np.array_equal(v, saved[k]) for k, v in arrays.items()):
            raise ValueError('Matched-quota allocation differs on replay')
    if (OUT / 'REPORT.md').read_text(encoding='utf-8') != report(raw['runs']):
        raise ValueError('Report differs')
    print('Replayed held-batch power assignment and exact utility bounds')


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('--verify', action='store_true')
    if parser.parse_args().verify:
        verify()
        return
    provenance = record('run_p6zi_selective_witness_upkeep')
    if not provenance['tracked_tree_clean']:
        raise SystemExit('Commit the design before evaluating')
    directory = OUT / 'artifacts'
    directory.mkdir(parents=True, exist_ok=False)
    rows = [job(row, directory)[0] for row in source_rows()]
    raw = {'runs': rows, 'provenance': provenance, 'sources': {p: sha(p) for p in SOURCES}}
    (OUT / 'raw.json').write_bytes((json.dumps(raw, indent=2) + '\n').encode())
    (OUT / 'REPORT.md').write_bytes(report(rows).encode())
    print(report(rows))


if __name__ == '__main__':
    main()
