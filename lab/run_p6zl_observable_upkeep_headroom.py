"""Calculate temporal, observable-class bounds on physical upkeep decisions."""

import argparse
import json
from pathlib import Path
from statistics import median

import numpy as np

import run_p6zk_timed_witness_upkeep as timed
from tools.provenance import record
from trackc_swap.monitor_forecast import SEEDS, sha


ledger = timed.ledger
OUT = Path('p6zl_observable_upkeep_headroom/audit')
SOURCES = ('../docs/P6ZL_OBSERVABLE_UPKEEP_HEADROOM_PROTOCOL.md', 'run_p6zl_observable_upkeep_headroom.py',
           'test_p6zl_observable_upkeep_headroom.py', str(timed.OUT / 'raw.json'), *timed.SOURCES)
CONTROLS = ('PHYSICS', 'STATIC', 'OVERRIDE')
ARMS = ('CUE', 'PHYSICS', 'REFLECTED', 'LEARNED_LIVE', 'STATIC', 'OVERRIDE')
SHRINK = 24.


def cells(tape, level, reflect=False):
    reserve = tape['reserve'].astype(int)
    base = np.column_stack((tape['precision'], reserve, reserve * (tape['hint'] > 0.)))
    if level == 'PHYSICS':
        return base
    c = tape['cue']
    magnitude = np.maximum(.55 - np.abs(c), 0.) if reflect else np.abs(c)
    extra = np.column_stack((c >= 0., magnitude >= .35))
    if level == 'PRICE':
        extra = np.column_stack((extra, tape['setting']))
    return np.column_stack((base, extra)).astype(int)


def grouped(key):
    return ((tuple(row), (key == row).all(axis=1)) for row in np.unique(key, axis=0))


def exact(scores, key, fresh, timing=True):
    """Choose one initial route per group and one continuation per later observation."""
    plan = np.empty((len(scores), 2), dtype=np.int8)
    for _, member in grouped(key):
        if not timing:
            values = scores[member].sum(axis=0)
            route = int(values[1, 1] > values[0, 0])
            plan[member] = route
            continue
        seen = member & fresh
        unseen = member & ~fresh
        values = np.stack((scores[unseen].sum(axis=0), scores[seen].sum(axis=0)))
        first = int(values.max(axis=2).sum(axis=0).argmax())
        plan[member, 0] = first
        plan[unseen, 1] = values[0, first].argmax()
        plan[seen, 1] = values[1, first].argmax()
    return plan


def selected(scores, route):
    return scores[np.arange(len(scores)), route[:, 0], route[:, 1]]


class Table:
    def __init__(self, key, fresh, scores):
        self.pool = scores.mean(axis=0)
        self.stats = {}
        for width in (0, 3, key.shape[1]):
            for cell, member in grouped(key[:, :width]):
                observed = member & fresh
                other = member & ~fresh
                self.stats[cell] = (np.asarray([other.sum(), observed.sum()]),
                                    np.stack((scores[other].sum(axis=0), scores[observed].sum(axis=0))))

    def expectations(self, key):
        count, total = self.stats[()]
        average = (total + SHRINK * self.pool) / (count[:, None, None] + SHRINK)
        fresh = (count[1] + SHRINK / 2.) / (count.sum() + SHRINK)
        for cell in dict.fromkeys((key[:3], key)):
            if cell in self.stats:
                count, total = self.stats[cell]
                average = (total + SHRINK * average) / (count[:, None, None] + SHRINK)
                fresh = (count[1] + SHRINK * fresh) / (count.sum() + SHRINK)
        return average, np.array([1. - fresh, fresh])

    def choose(self, key, fresh):
        plan = np.empty((len(key), 2), dtype=np.int8)
        for cell, member in grouped(key):
            average, mass = self.expectations(cell)
            first = int((mass @ average.max(axis=2)).argmax())
            subsequent = average[:, first].argmax(axis=1)
            plan[member, 0] = first
            plan[member, 1] = subsequent[fresh[member].astype(int)]
        return plan


def get(archive, law, lane):
    prefix = f'{law}_{lane}_'
    return {k.removeprefix(prefix): v for k, v in archive.items() if k.startswith(prefix)}


def load(archive, law):
    tapes = {k: get(archive, law, k) for k in (*timed.ACTIVE, *timed.FORCED)}
    base = tapes['00']
    if any(not np.array_equal(base[k], arm[k]) for arm in tapes.values()
           for k in ('batch', 'fresh', 'precision', 'reserve', 'cue', 'setting', 'hint')):
        raise ValueError('The archived routes no longer agree on pre-protection observations')
    components = np.stack([timed.before.outcomes(tapes[k]) for k in timed.FORCED], axis=-1)
    utility, fault, score = (v.reshape(-1, 2, 2) for v in components)
    return tapes, base, utility, fault, score


def assess(matched, data):
    _, training, _, _, treatment = matched
    tapes, held, utility, fault, total = data
    fresh = held['fresh']
    plans = {k: np.empty((len(fresh), 2), dtype=np.int8) for k in ARMS[:3]}
    for b in np.unique(held['batch']):
        fit = training['batch'] != b
        use = held['batch'] == b
        for kind in ('PHYSICS', 'CUE'):
            model = Table(cells(training, kind)[fit], training['fresh'][fit], treatment[fit])
            plans[kind][use] = model.choose(cells(held, kind)[use], fresh[use])
            if kind == 'CUE':
                plans['REFLECTED'][use] = model.choose(cells(held, kind, reflect=True)[use], fresh[use])
    for k, method in (('LEARNED_LIVE', 'LEARNED'), ('STATIC', 'STATIC'), ('OVERRIDE', 'OVERRIDE')):
        x = tapes[method]
        plans[k] = np.column_stack((x['first_drop'] != timed.timed.contest.CACHE,
                                    x['drop'] != timed.timed.contest.CACHE)).astype(np.int8)
        expected = timed.before.outcomes(x)[2]
        if not np.allclose(selected(total, plans[k]), expected, atol=1e-5, rtol=0.):
            raise ValueError(f'Archive does not reproduce live control {method}')
    bounds = {k: exact(total, cells(held, k), fresh) for k in ('PHYSICS', 'CUE', 'PRICE')}
    bounds['STATIC'] = exact(total, cells(held, 'PRICE'), fresh, timing=False)
    oracle = {k: float(selected(total, route).mean()) for k, route in bounds.items()}
    oracle['INDIVIDUAL'] = float(total.max(axis=(1, 2)).mean())
    for smaller, bigger in (('PHYSICS', 'CUE'), ('CUE', 'PRICE'), ('PRICE', 'INDIVIDUAL'), ('STATIC', 'PRICE')):
        if oracle[smaller] > oracle[bigger] + 1e-12:
            raise ValueError('Exact grouped classes lost their declared nesting')
    metrics = {}
    for k, route in plans.items():
        metrics[k] = {'joint': float(selected(total, route).mean()), 'query': float(selected(utility, route).mean()),
                      'fault_brier': float(selected(fault, route).mean()), 'switch': float((route[:, 0] != route[:, 1]).mean())}
    for name in ('PHYSICS', 'CUE'):
        if metrics[name]['joint'] > oracle[name] + 1e-12:
            raise ValueError('A prospective table exceeded the exact bound on its class')
    active = metrics['CUE']
    gain = min(active['joint'] - metrics[k]['joint'] for k in CONTROLS)
    harm = max(max(metrics[k]['query'] - active['query'], active['fault_brier'] - metrics[k]['fault_brier']) for k in CONTROLS)
    changed = float(np.mean((plans['CUE'] != plans['REFLECTED']).any(axis=1)))
    loss = active['joint'] - metrics['REFLECTED']['joint']
    result = {'arms': metrics, 'bounds': oracle, 'gain': gain, 'moved': changed, 'loss': loss,
              'gate': bool(gain >= .0015 and harm <= .002), 'causal_gate': bool(changed >= .05 and loss >= .0005),
              'mean_occupancy': {k: len(fresh) / len(np.unique(cells(held, k), axis=0)) for k in ('PHYSICS', 'CUE', 'PRICE')}}
    archive = {f'{k}_route': v for k, v in plans.items()} | {f'{k}_bound_route': v for k, v in bounds.items()}
    return result, archive


def source_rows():
    out = json.loads((timed.OUT / 'raw.json').read_text(encoding='utf-8'))['runs']
    if tuple(r['seed'] for r in out) != SEEDS:
        raise ValueError('Complete live timed archive required')
    return out


def job(row, directory=None):
    files = ledger.online.scheduled.live.live.continued
    archive = files.read_file(row['archive'])
    matched = load(archive, 'MATCHED')
    scores, paths = {}, {}
    for law, data in (('MATCHED', matched), ('SHIFTED', load(archive, 'SHIFTED'))):
        scores[law], arrays = assess(matched, data)
        paths.update({f'{law}_{k}': v for k, v in arrays.items()})
    result = {'seed': row['seed'], 'lineage': row['lineage'], 'result': scores}
    if directory is not None:
        result['archive'] = files.save_file(directory, row['seed'], 'observable', paths)
    return result, paths


def report(rows):
    lines = ['# P6zl observable upkeep headroom', '', f'Audited {len(rows)} substrates.', '']
    for law in ('MATCHED', 'SHIFTED'):
        trials = [r['result'][law] for r in rows]
        lines += [f'## {law}', '', f'Joint gate {sum(t["gate"] for t in trials)}/{len(trials)}. '
                  f'Causal value {sum(t["causal_gate"] for t in trials)}/{len(trials)}.', '',
                  '| Policy | Joint | Query utility | Fault Brier | Route switch |', '| --- | ---: | ---: | ---: | ---: |']
        for k in ARMS:
            out = [t['arms'][k] for t in trials]
            lines.append(f'| {k} | ' + ' | '.join(f'{median(v[m] for v in out):.5f}'
                                                     for m in ('joint', 'query', 'fault_brier', 'switch')) + ' |')
        lines += ['', '| Restricted oracle | Joint | Advisory room over override |', '| --- | ---: | ---: |']
        for k in ('STATIC', 'PHYSICS', 'CUE', 'PRICE', 'INDIVIDUAL'):
            lines.append(f'| {k} | {median(t["bounds"][k] for t in trials):.5f} '
                         f'| {median(t["bounds"][k] - t["arms"]["OVERRIDE"]["joint"] for t in trials):+.5f} |')
        lines += ['', f'Prospective paired gain {median(t["gain"] for t in trials):+.5f}.',
                  f'Route changes on cue reflection {median(t["moved"] for t in trials):.2%}.',
                  f'Cue reflection loss {median(t["loss"] for t in trials):+.5f}.', '']
    return '\n'.join(lines)


def verify():
    raw = json.loads((OUT / 'raw.json').read_text(encoding='utf-8'))
    if any(sha(p) != h for p, h in (raw['sources'] | raw['provenance']['modules_sha256']).items()):
        raise ValueError('Source hash mismatch')
    read = ledger.online.scheduled.live.live.continued.read_file
    for row, expected in zip(source_rows(), raw['runs'], strict=True):
        value, tape = job(row)
        saved = read(expected['archive'])
        if value != {k: v for k, v in expected.items() if k != 'archive'} or not all(
                np.array_equal(v, saved[k]) for k, v in tape.items()):
            raise ValueError('Prospective tables or nested oracle bounds did not replay')
    if (OUT / 'REPORT.md').read_text(encoding='utf-8') != report(raw['runs']):
        raise ValueError('Report differs')
    print('Replayed exact contextual bounds and held-batch prospective allocation')


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('--verify', action='store_true')
    if parser.parse_args().verify:
        verify()
        return
    provenance = record('run_p6zl_observable_upkeep_headroom')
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
