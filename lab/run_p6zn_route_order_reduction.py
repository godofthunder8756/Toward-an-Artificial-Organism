"""Check whether opposite live upkeep orders reduce to the same dose of power."""

import argparse
import json
from pathlib import Path

import numpy as np

import run_p6zl_observable_upkeep_headroom as grouped
from tools.provenance import record
from trackc_swap.monitor_forecast import sha


timed, ledger = grouped.timed, grouped.ledger
OUT = Path('p6zn_route_order_reduction/audit')
SOURCES = ('../docs/P6ZN_ROUTE_ORDER_REDUCTION_PROTOCOL.md', 'run_p6zn_route_order_reduction.py',
           'test_p6zn_route_order_reduction.py', *grouped.SOURCES)
FLOAT = ('held_state', 'calibration', 'cache_read', 'fault_probability', 'risk_live', 'answers')
FIELDS = ('batch', 'query', 'setting', 'target', 'fresh', 'remeasured', 'active_contacts',
          'component', 'precision', 'cue', 'cal_early')
EXACT = ('selected', 'payoff')


def coupling_example(initial, d, amount=.05):
    """In cue/calibration coordinates, test a shear between the two wear intervals."""
    initial = np.asarray(initial, dtype=np.float64)
    cue_loss = np.diag([d, 1.])
    sensor_loss = np.diag([1., d])
    update = np.array([[1., 0.], [amount, 1.]])
    first = initial @ (sensor_loss @ update @ cue_loss).T
    second = initial @ (cue_loss @ update @ sensor_loss).T
    expected = np.column_stack((np.zeros(len(initial)), amount * (1. - d**2) * initial[:, 0]))
    return second - first, expected


def analyze(first, second):
    for key in FIELDS:
        if not np.array_equal(first[key], second[key]):
            raise ValueError(f'Ordering comparison changed declared shared state {key}')
    count = len(first['cue'])
    if not np.array_equal(first['first_drop'], second['drop']) or not np.array_equal(first['drop'], second['first_drop']):
        raise ValueError('Opposite orders are not opposite physical losses')
    selected = (np.arange(count), first['component'])
    d = timed.timed.STEP_DECAY
    initial = np.column_stack((first['cal_early'], first['cue']))
    scale = np.ones_like(initial, dtype=float)
    scale[selected], scale[:, 2] = d, d
    expected = scale * initial
    algebra_error = max(float(np.abs(k['held_state'] - expected).max()) for k in (first, second))
    intermediate = max(float(np.abs(first[k] - second[k]).max()) for k in ('now_cal', 'now_cue'))
    differences = {k: float(np.max(np.abs(first[k] - second[k]))) for k in FLOAT}
    miss = {k: int(np.sum((first[k] != second[k]).reshape(count, -1).any(axis=1))) for k in EXACT}
    miss['binary_answers'] = int(np.sum(((first['answers'] > .5) != (second['answers'] > .5)).any(axis=1)))
    early_pair = np.column_stack((first['cue'], first['cal_early'][selected]))
    obtained, difference = coupling_example(early_pair, d)
    np.testing.assert_allclose(obtained, difference, atol=1e-12, rtol=0.)
    return {'n': count, 'early_difference': intermediate, 'final': differences, 'predicted_projection': algebra_error,
            'discrete_disagreements': miss, 'coupled_max': float(np.abs(obtained).max()),
            'coupled_moved': float(np.mean(np.abs(obtained).max(axis=1) > 1e-5)),
            'reduces': bool(max(differences.values()) <= 1e-5 and algebra_error <= 1e-5 and not any(miss.values()))}


def job(row):
    read = ledger.online.scheduled.live.live.continued.read_file
    data = read(row['archive'])
    outputs = {law: analyze(grouped.get(data, law, '01'), grouped.get(data, law, '10')) for law in ('MATCHED', 'SHIFTED')}
    return {'seed': row['seed'], 'result': outputs}


def report(rows):
    lines = ['# P6zn route-order reduction', '', f'Audited {len(rows)} substrates.', '']
    for label in ('MATCHED', 'SHIFTED'):
        rs = [r['result'][label] for r in rows]
        lines += [f'## {label}', '', f'Reduces {sum(r["reduces"] for r in rs)}/{len(rs)}. '
                  f'Compared {sum(r["n"] for r in rs)} live pairs.', '',
                  f'Maximum intermediate difference {max(r["early_difference"] for r in rs):.8g}.',
                  f'Maximum error against the count-only projection {max(r["predicted_projection"] for r in rs):.8g}.', '',
                  '| Final observable | Maximum difference |', '| --- | ---: |']
        lines += [f'| {k} | {max(r["final"][k] for r in rs):.8g} |' for k in FLOAT]
        lines.append('')
        lines += [f'{k} disagreements {sum(r["discrete_disagreements"][k] for r in rs)}.'
                  for k in (*EXACT, 'binary_answers')]
        lines += [f'Constructive coupling maximum {max(r["coupled_max"] for r in rs):.8g}.', '']
    return '\n'.join(lines)


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('--verify', action='store_true')
    if parser.parse_args().verify:
        raw = json.loads((OUT / 'raw.json').read_text(encoding='utf-8'))
        if any(sha(p) != h for p, h in (raw['sources'] | raw['provenance']['modules_sha256']).items()):
            raise ValueError('Source hash mismatch')
        rows = [job(row) for row in grouped.source_rows()]
        if rows != raw['runs'] or (OUT / 'REPORT.md').read_text(encoding='utf-8') != report(rows):
            raise ValueError('Order comparison changes on replay')
        print('Replayed equal-exposure physical equivalence and the noncommuting construction')
        return
    provenance = record('run_p6zn_route_order_reduction')
    if not provenance['tracked_tree_clean']:
        raise SystemExit('Commit the design before evaluating')
    OUT.mkdir(parents=True, exist_ok=False)
    rows = [job(row) for row in grouped.source_rows()]
    raw = {'runs': rows, 'provenance': provenance, 'sources': {p: sha(p) for p in SOURCES}}
    (OUT / 'raw.json').write_bytes((json.dumps(raw, indent=2) + '\n').encode())
    (OUT / 'REPORT.md').write_bytes(report(rows).encode())
    print(report(rows))


if __name__ == '__main__':
    main()
