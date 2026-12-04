"""Use a real confirmation of a physical rewrite in the next maintenance choice."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
from statistics import median

import numpy as np
import torch

import run_p6zo_midpoint_coupled_upkeep as parent
from run_p6w_contextual_witness_correction import predict
from tools.provenance import record
from trackc_swap.monitor_forecast import sha


live, ledger, midpoint = parent.live, parent.ledger, parent.midpoint
timed, before = parent.timed, parent.before
OUT = Path('p6zp_closed_midpoint_feedback/discovery')
SOURCES = ('../docs/P6ZP_CLOSED_MIDPOINT_FEEDBACK_PROTOCOL.md', 'run_p6zp_closed_midpoint_feedback.py',
           'test_p6zp_closed_midpoint_feedback.py', *parent.SOURCES)
FORCED = ('00', '01', '10', '11')
ACTIVE = ('FEEDBACK', 'PLAN', 'PHYSICS', 'REPLACED')
KEEP = (*parent.KEEP, 'confirmation', 'command')


def forced():
    def setting(name):
        write, cache = (bool(int(bit)) for bit in name)
        return lambda x: write, lambda x: cache

    return {k: setting(k) for k in FORCED}


def collect(seed, config, grouped, detectors, cutoff, reads, shifted, offsets, lanes):
    results = {k: [] for k in lanes}
    for offset in offsets:
        controls = (seed, offset, config, grouped, detectors, cutoff, reads, shifted)
        donor = midpoint.batch(*controls, None)['current']
        for key, (write, protect) in lanes.items():
            tape = midpoint.batch(*controls, write, donor, protect=protect, write_sd=.085 if shifted else .06,
                                  confirmation_sd=.04 if shifted else .025)
            results[key].append(tape)
    return {k: live.early.concatenate(v) for k, v in results.items()}


def early_inputs(data):
    valid = np.isfinite(data['pulse'])
    complete = data | {'pulse': np.where(valid, data['pulse'], data['prior'])}
    return np.column_stack((parent.features(complete), valid))


def later_inputs(data, feedback):
    planned = data['command']
    confirmed = data['confirmation'] if feedback else planned
    fresh = data['fresh'] if 'fresh' in data else data['remeasured']
    diff = confirmed - planned
    return np.column_stack((early_inputs(data), data['mid_write'], fresh, planned, confirmed, diff, np.abs(diff)))


def variance(data):
    horizon = midpoint.timed.STEP_DECAY
    retained = np.where(data['first_cache'] & ~data['mid_write'], horizon, 1.)
    sigma = np.where(data['precision'], .14, .025)
    fresh = data['fresh'] if 'fresh' in data else data['remeasured']
    return (sigma / retained)**2 * (1. - fresh)


def paired(tapes):
    return np.column_stack([parent.values(tapes[k])[2] for k in FORCED]).reshape(-1, 2, 2)


def fit_second(dev, scores, rows, feedback):
    features = np.concatenate([later_inputs(dev[k], feedback)[rows] for k in ('00', '10')])
    difference = (scores[rows, :, 1] - scores[rows, :, 0]).T.ravel()
    return live.prior.fit(features, difference[:, None])


def realized(dev, scores, model, rows):
    sel = np.flatnonzero(rows)
    targets = []
    for write in (0, 1):
        z = later_inputs(dev[f'{write}0'], True)[rows]
        route = (predict(z, model).ravel() >= 0).astype(int)
        targets.append(scores[sel, write, route])
    return np.column_stack(targets)


def learn(dev):
    panel = dev['00']['batch']
    scores = paired(dev)
    target = np.empty((len(panel), 2))
    for b in np.unique(panel):
        held = panel == b
        model = fit_second(dev, scores, ~held, True)
        target[held] = realized(dev, scores, model, held)
    offered = dev['00']['offered']
    margin = target[offered, 1] - target[offered, 0]
    early = live.prior.fit(early_inputs(dev['00'])[offered], margin[:, None])
    all_rows = np.ones(len(panel), dtype=bool)
    models = {k: fit_second(dev, scores, all_rows, use) for k, use in (('FEEDBACK', True), ('PLAN', False))}
    signal = np.concatenate([variance(dev[k]) for k in ('00', '10')])
    gains = (scores[:, :, 1] - scores[:, :, 0]).T.ravel()
    return early, models, before.choose_threshold(signal, gains)


def policies(early, models, threshold):
    def write(x):
        return predict(early_inputs(x), early).ravel() >= 0.

    def protect(key, feedback):
        return lambda x: predict(later_inputs(x, feedback), models[key]).ravel() >= 0.

    return forced() | {'FEEDBACK': (write, protect('FEEDBACK', True)), 'PLAN': (write, protect('PLAN', False)),
                       'PHYSICS': (write, lambda x: variance(x) <= threshold),
                       'REPLACED': (write, protect('FEEDBACK', False))}


def verify_pairs(lanes):
    initial = lanes['00']
    stable = ('batch', 'target', 'query', 'precision', 'component', 'setting', 'upkeep', 'work', 'active_contacts',
              'history_audit', 'remeasured', 'installed', 'lesion', 'first_drop', 'offered', 'prior', 'cue_read', 'mid_before')
    for path, tape in lanes.items():
        if not live.recurrent.same(initial, tape, stable) or not np.all(tape['active_contacts'] == 5):
            raise ValueError(f'Feedback changed the shared early state or work in {path}')
        write = tape['mid_write']
        route = tape['drop'] != midpoint.contest.CACHE
        if path in FORCED:
            w, c = map(int, path)
            if not np.array_equal(write, initial['offered'] & bool(w)) or not np.all(route == c):
                raise ValueError('Forced write and protection did not run on their declared paths')
        for k in FORCED:
            w, c = map(int, k)
            rows = (write == w) & (route == c)
            branch = lanes[k]
            for field in ('selected', 'spent', 'choice', 'clear', 'payoff'):
                if not np.array_equal(tape[field][rows], branch[field][rows]):
                    raise ValueError(f'The adaptive branch did not reproduce {field} in forced outcome {k}')
            for field in ('mid_after', 'held_state', 'confirmation', 'calibration', 'current', 'answers',
                          'risk_live', 'fault_probability'):
                if not np.allclose(tape[field][rows], branch[field][rows], rtol=0, atol=1e-5):
                    raise ValueError(f'The adaptive branch did not reproduce {field} in forced outcome {k}')


def assess(lanes):
    verify_pairs(lanes)
    arms = {}
    for k, tape in lanes.items():
        utility, fault, joint = parent.values(tape)
        arms[k] = {'joint': float(joint.mean()), 'utility': float(utility.mean()), 'fault_brier': float(fault.mean()),
                   'cache': float(np.mean(tape['drop'] != midpoint.contest.CACHE)), 'write': float(tape['mid_write'].mean()),
                   'repair_rate': float(tape['spent'].mean()), 'legacy_payoff': float(tape['payoff'].sum(1).mean())}
    active, replaced = (lanes[k] for k in ('FEEDBACK', 'REPLACED'))
    for k in ACTIVE[1:]:
        if not np.array_equal(lanes[k]['mid_write'], active['mid_write']):
            raise ValueError('Replacing the confirmation changed the preceding write decision')
    useful = active['mid_write'] & ~active['remeasured']
    flipped = active['drop'] != replaced['drop']
    held_moved = np.abs(active['held_state'][:, 2] - replaced['held_state'][:, 2]) > 1e-5
    diff = parent.values(active)[2] - parent.values(replaced)[2]
    gain = min(arms['FEEDBACK']['joint'] - arms[k]['joint'] for k in ('PLAN', 'PHYSICS'))
    harm = max(max(arms[k]['utility'] - arms['FEEDBACK']['utility'], arms['FEEDBACK']['fault_brier'] - arms[k]['fault_brier'])
               for k in ('PLAN', 'PHYSICS'))
    room = float(paired(lanes).max(axis=(1, 2)).mean())
    if max(v['joint'] for v in arms.values()) > room + 2e-6:
        raise ValueError('The controller exceeded the exact physical branch bound')
    return {'arms': arms, 'gain': gain, 'oracle_room': room - max(arms[k]['joint'] for k in ('PLAN', 'PHYSICS')),
            'flip': float(flipped.mean()), 'confirmation_loss': float(diff.mean()), 'written_unrefreshed': int(useful.sum()),
            'cue_changed': float(held_moved.mean()), 'query_choice_changed': float(np.mean(active['selected'] != replaced['selected'])),
            'repair_changed': float(np.mean(active['spent'] != replaced['spent'])),
            'flip_written': float(flipped[useful].mean()) if useful.any() else None,
            'value_gate': bool(gain >= .0015 and harm <= .002), 'causal_gate': bool(flipped.mean() >= .05 and diff.mean() >= .0005)}


def job(bundle, directory=None):
    torch.set_num_threads(1)
    (source, old), witness = bundle
    seed = old['seed']
    cfg, group, models, cutoff, lineage = ledger.references(source)
    if seed != witness['seed'] or lineage != old['lineage'] or lineage != witness['lineage']:
        raise ValueError('Closed feedback reader lineage differs')
    files = ledger.online.scheduled.live.live.continued
    readers = live.policy_fit(files.read_file(old['archive']))
    dev = collect(seed, cfg, group, models, cutoff, readers, False, range(4920, 4926), forced())
    verify_pairs(dev)
    early, plans, threshold = learn(dev)
    results = {}
    recorded = {f'EARLY_{k}': v for k, v in early.items()}
    recorded.update({f'{mode}_{k}': v for mode, weights in plans.items() for k, v in weights.items()})
    for law, shifted in (('MATCHED', False), ('SHIFTED', True)):
        built = collect(seed, cfg, group, models, cutoff, readers, shifted, range(4930, 4934), policies(early, plans, threshold))
        results[law] = assess(built)
        recorded.update({f'{law}_{lane}_{k}': values[k] for lane, values in built.items() for k in KEEP})
    data = {'seed': seed, 'lineage': lineage, 'threshold': threshold, 'result': results}
    if directory is not None:
        data['archive'] = files.save_file(directory, seed, 'feedback', recorded)
        print(f'{seed}: acquired physical feedback {results["MATCHED"]["value_gate"]} / {results["SHIFTED"]["value_gate"]}', flush=True)
    return data, recorded


def report(rows):
    lines = ['# P6zp closed midpoint feedback', '', f'Audited {len(rows)} substrates.', '']
    for law in ('MATCHED', 'SHIFTED'):
        cases = [r['result'][law] for r in rows]
        lines += [f'## {law}', '', *(f'{k} {sum(c[k] for c in cases)}/{len(cases)}.' for k in ('value_gate', 'causal_gate')),
                  '', '| Lane | Joint | Query utility | Fault Brier | Cache powered | Written |',
                  '| --- | ---: | ---: | ---: | ---: | ---: |']
        for k in (*ACTIVE, *FORCED):
            series = [c['arms'][k] for c in cases]
            lines.append(f'| {k} | ' + ' | '.join(f'{median(s[m] for s in series):.5f}'
                                                     for m in ('joint', 'utility', 'fault_brier', 'cache', 'write')) + ' |')
        lines.append('')
        for k in ('gain', 'oracle_room', 'flip', 'flip_written', 'confirmation_loss', 'cue_changed', 'query_choice_changed', 'repair_changed'):
            data = [c[k] for c in cases if c[k] is not None]
            lines.append(f'{k} {median(data):+.5f}.' if data else f'{k} unavailable.')
        lines.append('')
    return '\n'.join(lines)


def verify():
    raw = json.loads((OUT / 'raw.json').read_text(encoding='utf-8'))
    if any(sha(p) != h for p, h in (raw['sources'] | raw['provenance']['modules_sha256']).items()):
        raise ValueError('Source hash mismatch')
    read = ledger.online.scheduled.live.live.continued.read_file
    with ProcessPoolExecutor(max_workers=4) as pool:
        for (result, tape), expected in zip(pool.map(job, before.inputs()), raw['runs'], strict=True):
            saved = read(expected['archive'])
            if result != {k: v for k, v in expected.items() if k != 'archive'} or not all(
                    np.array_equal(v, saved[k], equal_nan=True) for k, v in tape.items()):
                raise ValueError('Actual midpoint write feedback did not replay')
    if (OUT / 'REPORT.md').read_text(encoding='utf-8') != report(raw['runs']):
        raise ValueError('Report differs')
    print('Replayed live physical write confirmation, subsequent upkeep and all matched routes')


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('--verify', action='store_true')
    if parser.parse_args().verify:
        verify()
        return
    provenance = record('run_p6zp_closed_midpoint_feedback')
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
