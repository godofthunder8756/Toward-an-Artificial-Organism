"""Acquire a two-stage physical routing policy from realized paired trajectories."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
from statistics import median

import numpy as np
import torch

import live_timed_upkeep as timed
import run_p6zj_competing_witness_upkeep as before
from run_p6w_contextual_witness_correction import predict
from tools.provenance import record
from trackc_swap.monitor_forecast import sha


live, ledger = before.live, before.ledger
OUT = Path('p6zk_timed_witness_upkeep/discovery')
SOURCES = ('../docs/P6ZK_TIMED_WITNESS_UPKEEP_PROTOCOL.md', 'run_p6zk_timed_witness_upkeep.py',
           'test_p6zk_timed_witness_upkeep.py', 'live_timed_upkeep.py', str(before.OUT / 'raw.json'), *before.SOURCES)
FORCED = ('00', '01', '10', '11')
ACTIVE = ('LEARNED', 'STATIC', 'OVERRIDE', 'HIDDEN')
KEEP = (*before.TRACE, 'first_drop', 'now_cal', 'now_cue', 'prior_cache', 'fresh', 'held_state')


def fixed():
    def path(key):
        first, second = (bool(int(v)) for v in key)
        return lambda x: first, lambda x: second

    return {key: path(key) for key in FORCED}


def collect(seed, config, grouped, detectors, cutoff, reads, shifted, offsets, rules):
    lanes = {k: [] for k in rules}
    for off in offsets:
        healthy = timed.batch(seed, off, config, grouped, detectors, cutoff, reads, shifted, None)
        for key, modes in rules.items():
            tape = timed.batch(seed, off, config, grouped, detectors, cutoff, reads, shifted, modes, healthy['current'])
            lanes[key].append(tape)
    return {k: live.early.concatenate(v) for k, v in lanes.items()}


def late_inputs(context, hidden=False):
    fresh = np.zeros_like(context['fresh']) if hidden else context['fresh']
    return np.column_stack((timed.contest.features(context), context['now_cal'], np.abs(context['now_cal']),
                            context['now_cue'], np.abs(context['now_cue']), context['prior_cache'], fresh))


def paired(lanes):
    result = np.column_stack([before.outcomes(lanes[k])[2] for k in FORCED])
    return result.reshape(len(result), 2, 2)


def second_fit(paths, scores, rows):
    z = np.concatenate([late_inputs(paths[k])[rows] for k in ('00', '10')])
    difference = (scores[rows, :, 1] - scores[rows, :, 0]).T.reshape(-1)
    return live.prior.fit(z, difference[:, None])


def realized_continuation(paths, scores, model, rows):
    y = []
    ids = np.flatnonzero(rows)
    for first in (0, 1):
        second = predict(late_inputs(paths[f'{first}0'])[rows], model).ravel() >= 0.
        y.append(scores[ids, first, second.astype(int)])
    return np.column_stack(y)


def subset(tape, rows):
    return {k: v[rows] for k, v in tape.items()}


def learn(dev):
    scores = paired(dev)
    base = dev['00']
    batch = base['batch']
    held_value = np.zeros((len(batch), 2))
    static_names = ('FULL', 'BLIND', 'RISK', 'WITNESS', 'CALIBRATION')
    candidate_value = {k: np.empty(len(batch)) for k in static_names}
    for b in np.unique(batch):
        held = batch == b
        fit = second_fit(dev, scores, ~held)
        held_value[held] = realized_continuation(dev, scores, fit, held)
        static_data = {'WITNESS': subset(dev['11'], ~held), 'CALIBRATION': subset(dev['00'], ~held)}
        static = before.policies(*before.fit(static_data))
        rows = np.flatnonzero(held)
        static_features = subset(base, held)
        for k in static_names:
            action = np.broadcast_to(static[k](static_features, rows), rows.shape).astype(int)
            candidate_value[k][held] = scores[rows, action, action]
    first_y = held_value[:, 1] - held_value[:, 0]
    first_fit = live.prior.fit(timed.contest.features(base), first_y[:, None])
    later_fit = second_fit(dev, scores, np.ones(len(batch), bool))
    strongest = max(static_names, key=lambda name: candidate_value[name].mean())
    models, limit = before.fit({'WITNESS': dev['11'], 'CALIBRATION': dev['00']})
    return first_fit, later_fit, strongest, models, limit


def allocation(first_fit, later_fit, strongest, models, limit):
    simple = before.policies(models, limit)[strongest]

    def static(x):
        return simple(x, None)

    def override(x):
        return x['prior_cache'] | x['fresh']

    def first(x):
        return predict(timed.contest.features(x), first_fit).ravel() >= 0.

    def later(x):
        return predict(late_inputs(x), later_fit).ravel() >= 0.

    def hidden(x):
        return predict(late_inputs(x, hidden=True), later_fit).ravel() >= 0.

    return fixed() | {'LEARNED': (first, later), 'STATIC': (static, lambda x: x['prior_cache']),
                      'OVERRIDE': (static, override), 'HIDDEN': (first, hidden)}


def check(lanes):
    initial = lanes['00']
    stable = ('batch', 'target', 'query', 'precision', 'component', 'setting', 'upkeep', 'work', 'active_contacts',
              'history_audit', 'remeasured', 'fresh', 'installed', 'lesion')
    for path, tape in lanes.items():
        for key in stable:
            if not np.array_equal(initial[key], tape[key]):
                raise ValueError(f'Timed route changed the shared field {key} in {path}')
        if not np.all(tape['active_contacts'] == 5):
            raise ValueError('The timed route changed the shared work constraint')
        first = tape['first_drop'] != timed.contest.CACHE
        second = tape['drop'] != timed.contest.CACHE
        if not np.array_equal(first, tape['prior_cache']):
            raise ValueError('The early protection record does not match the later state')
        for k, forced in lanes.items():
            if k not in FORCED:
                continue
            i, j = map(int, k)
            use = (first == i) & (second == j)
            if path == k and not use.all():
                raise ValueError('A forced two-stage trajectory used the wrong route')
            for key in ('selected', 'spent', 'choice', 'clear', 'payoff'):
                if not np.array_equal(tape[key][use], forced[key][use]):
                    raise ValueError(f'Timed mixed path did not reproduce {key} in forced branch {k}')
            for key in ('calibration', 'current', 'answers', 'risk_live', 'held_state', 'fault_probability'):
                if not np.allclose(tape[key][use], forced[key][use], rtol=0, atol=1e-5):
                    raise ValueError(f'Timed mixed path did not reproduce {key} in forced branch {k}')
            if not np.array_equal(tape['answers'][use] > .5, forced['answers'][use] > .5):
                raise ValueError('A timed route changed a forced first-order binary answer')


def summarize(lanes):
    check(lanes)
    metrics = {}
    for name, tape in lanes.items():
        q, f, combined = before.outcomes(tape)
        first = tape['first_drop'] != timed.contest.CACHE
        second = tape['drop'] != timed.contest.CACHE
        metrics[name] = {'joint': float(combined.mean()), 'utility': float(q.mean()), 'fault_brier': float(f.mean()),
                         'switch_rate': float((first != second).mean()), 'cache_first': float(first.mean()),
                         'cache_second': float(second.mean()), 'legacy_payoff': float(tape['payoff'].sum(1).mean()),
                         'repair_rate': float(tape['spent'].mean())}
    oracular = float(paired(lanes).max(axis=(1, 2)).mean())
    if max(v['joint'] for v in metrics.values()) > oracular + 2e-6:
        raise ValueError('Timed live outcomes exceed the four-branch oracle')
    learned = metrics['LEARNED']
    rivals = (metrics['STATIC'], metrics['OVERRIDE'])
    gain = min(learned['joint'] - r['joint'] for r in rivals)
    harm = max(max(r['utility'] - learned['utility'], learned['fault_brier'] - r['fault_brier']) for r in rivals)
    if not np.array_equal(lanes['LEARNED']['first_drop'], lanes['HIDDEN']['first_drop']):
        raise ValueError('The late intervention moved an earlier decision')
    moved = float(np.mean(lanes['LEARNED']['drop'] != lanes['HIDDEN']['drop']))
    hide_loss = learned['joint'] - metrics['HIDDEN']['joint']
    return {'arms': metrics, 'gain': gain, 'oracle_room': oracular - max(r['joint'] for r in rivals),
            'moved': moved, 'hide_loss': hide_loss, 'gate': bool(gain >= .0015 and harm <= .002),
            'causal_gate': bool(moved >= .05 and hide_loss >= .0005)}


def job(bundle, directory=None):
    torch.set_num_threads(1)
    (source, old), inherited = bundle
    seed = old['seed']
    config, grouped, detectors, cutoff, lineage = ledger.references(source)
    if seed != inherited['seed'] or old['lineage'] != inherited['lineage'] or lineage != old['lineage']:
        raise ValueError('Timed upkeep source lineage differs')
    files = ledger.online.scheduled.live.live.continued
    reads = live.policy_fit(files.read_file(old['archive']))
    dev = collect(seed, config, grouped, detectors, cutoff, reads, False, range(4880, 4886), fixed())
    check(dev)
    first, second, static, models, limit = learn(dev)
    trace = {f'{label}_{k}': v for label, fit in (('FIRST', first), ('SECOND', second)) for k, v in fit.items()}
    trace.update({f'STATIC_{mode}_{k}': v for mode, fit in models.items() for k, v in fit.items()})
    results = {}
    for label, shifted in (('MATCHED', False), ('SHIFTED', True)):
        tapes = collect(seed, config, grouped, detectors, cutoff, reads, shifted, range(4890, 4894),
                        allocation(first, second, static, models, limit))
        results[label] = summarize(tapes)
        trace.update({f'{label}_{key}_{k}': tape[k] for key, tape in tapes.items() for k in KEEP})
    row = {'seed': seed, 'lineage': lineage, 'static_policy': static, 'threshold': limit, 'result': results}
    if directory is not None:
        row['archive'] = files.save_file(directory, seed, 'timed', trace)
        print(f'{seed}: timed value {results["MATCHED"]["gate"]} / {results["SHIFTED"]["gate"]}', flush=True)
    return row, trace


def report(rows):
    lines = ['# P6zk timed witness upkeep', '', f'Audited {len(rows)} substrates.', '']
    for label in ('MATCHED', 'SHIFTED'):
        trials = [r['result'][label] for r in rows]
        lines += [f'## {label}', '', f'Joint gate {sum(t["gate"] for t in trials)}/{len(trials)}. '
                  f'Causal value {sum(t["causal_gate"] for t in trials)}/{len(trials)}.', '',
                  '| Lane | Joint | Query utility | Fault Brier | Switch rate | First cache | Second cache |',
                  '| --- | ---: | ---: | ---: | ---: | ---: | ---: |']
        for name in (*ACTIVE, *FORCED):
            arms = [t['arms'][name] for t in trials]
            fields = ('joint', 'utility', 'fault_brier', 'switch_rate', 'cache_first', 'cache_second')
            lines.append(f'| {name} | ' + ' | '.join(f'{median(r[k] for r in arms):.5f}' for k in fields) + ' |')
        lines.append('')
        for k in ('gain', 'oracle_room', 'moved', 'hide_loss'):
            lines.append(f'{k} {median(t[k] for t in trials):+.5f}.')
        lines.append('')
    return '\n'.join(lines)


def verify():
    raw = json.loads((OUT / 'raw.json').read_text(encoding='utf-8'))
    if any(sha(p) != h for p, h in (raw['sources'] | raw['provenance']['modules_sha256']).items()):
        raise ValueError('Source hash mismatch')
    read = ledger.online.scheduled.live.live.continued.read_file
    with ProcessPoolExecutor(max_workers=4) as pool:
        for (value, tape), expected in zip(pool.map(job, before.inputs()), raw['runs'], strict=True):
            saved = read(expected['archive'])
            if value != {k: v for k, v in expected.items() if k != 'archive'} or not all(
                    np.array_equal(v, saved[k]) for k, v in tape.items()):
                raise ValueError('The live timed allocation did not replay')
    if (OUT / 'REPORT.md').read_text(encoding='utf-8') != report(raw['runs']):
        raise ValueError('Report differs')
    print('Replayed paired timed upkeep, held-fold continuation, and live sensor evidence')


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('--verify', action='store_true')
    if parser.parse_args().verify:
        verify()
        return
    provenance = record('run_p6zk_timed_witness_upkeep')
    if not provenance['tracked_tree_clean']:
        raise SystemExit('Commit the design before evaluating')
    directory = OUT / 'artifacts'
    directory.mkdir(parents=True, exist_ok=False)
    with ProcessPoolExecutor(max_workers=4) as pool:
        pending = [pool.submit(job, row, str(directory)) for row in before.inputs()]
        rows = [future.result()[0] for future in pending]
    raw = {'runs': rows, 'provenance': provenance, 'sources': {p: sha(p) for p in SOURCES}}
    (OUT / 'raw.json').write_bytes((json.dumps(raw, indent=2) + '\n').encode())
    (OUT / 'REPORT.md').write_bytes(report(rows).encode())
    print(report(rows))


if __name__ == '__main__':
    main()
