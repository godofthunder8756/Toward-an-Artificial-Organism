"""Infer actual observer state and test its prospective value after a noisy write."""

import argparse
import json
from pathlib import Path
from statistics import median

import numpy as np

import run_p6zp_closed_midpoint_feedback as feedback
from tools.provenance import record
from trackc_swap.monitor_forecast import SEEDS, sha


live, ledger = feedback.live, feedback.ledger
OUT = Path('p6zq_physical_postwrite_model/audit')
SOURCES = ('../docs/P6ZQ_PHYSICAL_POSTWRITE_MODEL_PROTOCOL.md', 'run_p6zq_physical_postwrite_model.py',
           'test_p6zq_physical_postwrite_model.py', str(feedback.OUT / 'raw.json'), *feedback.SOURCES)
CONTROLS = ('PLANNED', 'PHYSICS', 'LIVE')
ARMS = ('SELF_MODEL', *CONTROLS, 'REPLACED')
ACTUATOR = .06
CONFIRMATION = .025
STEP_DECAY = feedback.midpoint.timed.STEP_DECAY
NODES, WEIGHTS = np.polynomial.hermite.hermgauss(24)


def lane(archive, label, which):
    prefix = f'{label}_{which}_'
    return {k.removeprefix(prefix): v for k, v in archive.items() if k.startswith(prefix)}


def estimated_state(command, confirmation, written, observed=True):
    actuator = written * ACTUATOR**2
    gain = actuator / (actuator + CONFIRMATION**2)
    actual = command + gain * (confirmation - command) if observed else command
    variance = actuator * (1. - gain) if observed else actuator
    return actual, variance


def nominal_pulse_noise(tape):
    return np.where(tape['precision'], .28, .10)


def group(tape):
    return 4 * tape['precision'] + 2 * tape['first_cache'] + tape['reserve']


def estimate_prior_variance(tape):
    offered = tape['offered']
    difference = np.square(tape['pulse'][offered] - tape['prior'][offered]) - nominal_pulse_noise(tape)[offered]**2
    strata = group(tape)[offered].astype(int)
    n = np.bincount(strata, minlength=8)
    risk = (np.bincount(strata, weights=difference, minlength=8) + 24 * difference.mean()) / (n + 24)
    return risk.clip(.02**2, .85**2)


def estimate_offset(tape, prior_variance):
    prior = tape['prior']
    observed = np.where(tape['offered'], tape['pulse'], prior)
    v = prior_variance[group(tape).astype(int)]
    gain = v / (v + nominal_pulse_noise(tape)**2)
    return np.clip(prior + gain * (observed - prior), -.85, .85)


def bounded_mse(mean, variance, true_estimate):
    reads = mean[:, None] + np.sqrt(2 * variance)[:, None] * NODES
    return np.square(reads.clip(-.85, .85) - true_estimate[:, None]) @ WEIGHTS / np.sqrt(np.pi)


def predicted_sensor_gain(tape, prior_variance, mode):
    observed = mode != 'PLANNED'
    mu, var = estimated_state(tape['command'], tape['confirmation'], tape['mid_write'], observed)
    if mode == 'REPLACED':
        mu = tape['command']
    target = estimate_offset(tape, prior_variance)
    prior_decay = np.where(tape['first_cache'] & ~tape['mid_write'], STEP_DECAY, 1.)
    sigma = np.where(tape['precision'], .14, .025) / prior_decay
    kept = bounded_mse(mu, var + sigma**2, target)
    lost = bounded_mse(mu, var + (sigma / STEP_DECAY)**2, target)
    return np.where(tape['remeasured'], 0., lost - kept)


def collect_plans(matched, held):
    targets = feedback.paired(matched)
    batch = matched['00']['batch']
    tape = held['FEEDBACK']
    group_id = tape['batch']
    answer = {k: np.zeros(len(group_id), dtype=bool) for k in ('SELF_MODEL', 'PLANNED', 'REPLACED')}
    for b in np.unique(group_id):
        train = batch != b
        use = group_id == b
        variance = estimate_prior_variance(feedback.timed.subset(matched['00'], train))
        y = (targets[train, :, 1] - targets[train, :, 0]).T.ravel()
        threshold = {}
        for k in ('SELF_MODEL', 'PLANNED'):
            index = np.concatenate([predicted_sensor_gain(feedback.timed.subset(matched[p], train), variance, k) for p in ('00', '10')])
            threshold[k] = feedback.before.choose_threshold(index, y)
        subset = feedback.timed.subset(tape, use)
        for k in answer:
            signal = predicted_sensor_gain(subset, variance, k)
            answer[k][use] = signal <= threshold['SELF_MODEL' if k == 'REPLACED' else k]
    answer['PHYSICS'] = held['PHYSICS']['drop'] != feedback.midpoint.contest.CACHE
    answer['LIVE'] = tape['drop'] != feedback.midpoint.contest.CACHE
    return answer


def scores(tapes, routes):
    selected = tapes['FEEDBACK']['mid_write'].astype(int)
    row = np.arange(len(selected))
    options = np.stack([feedback.parent.values(tapes[k]) for k in feedback.FORCED], axis=-1)
    query, brier, total = options.reshape(3, len(row), 2, 2)
    value = {}
    for k, decisions in routes.items():
        index = decisions.astype(int)
        value[k] = {'joint': float(total[row, selected, index].mean()), 'utility': float(query[row, selected, index].mean()),
                    'fault_brier': float(brier[row, selected, index].mean()), 'cache_rate': float(decisions.mean())}
    for archived, path in (('FEEDBACK', 'LIVE'), ('PHYSICS', 'PHYSICS')):
        if not np.array_equal(tapes[archived]['mid_write'], selected):
            raise ValueError('The comparison does not share the actual write policy')
        direct = feedback.parent.values(tapes[archived])[2]
        if not np.allclose(direct, total[row, selected, routes[path].astype(int)], atol=1e-5, rtol=0):
            raise ValueError('Archived policy does not reproduce its live second branch')
    return value


def reconstruction(tape):
    active = tape['mid_write']
    if not active.any():
        return {'rows': 0, 'command_mse': None, 'raw_mse': None, 'model_mse': None, 'relative': None, 'gate': False}
    rows = np.flatnonzero(active)
    actual = tape['mid_after'][rows, tape['component'][rows]]
    sent = tape['command'][rows]
    raw = tape['confirmation'][rows]
    estimate, _ = estimated_state(sent, raw, active[rows])
    command = float(np.square(sent - actual).mean())
    model = float(np.square(estimate - actual).mean())
    gain = 1. - model / command if command > 0. else 0.
    return {'rows': len(rows), 'command_mse': command, 'raw_mse': float(np.square(raw - actual).mean()),
            'model_mse': model, 'relative': gain, 'gate': bool(gain >= .30)}


def job(row, directory=None):
    files = ledger.online.scheduled.live.live.continued
    archive = files.read_file(row['archive'])
    tapes = {law: {k: lane(archive, law, k) for k in (*feedback.FORCED, 'FEEDBACK', 'PHYSICS')}
             for law in ('MATCHED', 'SHIFTED')}
    output, saved = {}, {}
    for law, data in tapes.items():
        paths = collect_plans(tapes['MATCHED'], data)
        values = scores(data, paths)
        h = reconstruction(data['FEEDBACK'])
        active = values['SELF_MODEL']
        gain = min(active['joint'] - values[k]['joint'] for k in CONTROLS)
        harm = max(max(values[k]['utility'] - active['utility'], active['fault_brier'] - values[k]['fault_brier']) for k in CONTROLS)
        moves = float(np.mean(paths['SELF_MODEL'] != paths['REPLACED']))
        loss = active['joint'] - values['REPLACED']['joint']
        output[law] = {'arms': values, 'physical_estimate': h, 'gain': gain, 'moves': moves, 'replacement_loss': loss,
                       'value_gate': bool(gain >= .0015 and harm <= .002), 'causal_gate': bool(moves >= .05 and loss >= .0005)}
        saved.update({f'{law}_{k}': v for k, v in paths.items()})
    result = {'seed': row['seed'], 'lineage': row['lineage'], 'result': output}
    if directory is not None:
        result['archive'] = files.save_file(directory, row['seed'], 'postwrite', saved)
    return result, saved


def inputs():
    rows = json.loads((feedback.OUT / 'raw.json').read_text(encoding='utf-8'))['runs']
    if tuple(r['seed'] for r in rows) != SEEDS:
        raise ValueError('Incomplete midpoint feedback archive')
    return rows


def report(rows):
    lines = ['# P6zq physical post-write self-model', '', f'Audited {len(rows)} substrates.', '']
    for law in ('MATCHED', 'SHIFTED'):
        cases = [r['result'][law] for r in rows]
        estimates = [c['physical_estimate'] for c in cases]
        lines += [f'## {law}', '', f'Reconstruction criterion {sum(k["gate"] for k in estimates)}/{len(rows)}.',
                  *(f'{k} {sum(c[k] for c in cases)}/{len(rows)}.' for k in ('value_gate', 'causal_gate')),
                  '', '| State observation | Reconstruction MSE |', '| --- | ---: |']
        for key in ('command_mse', 'raw_mse', 'model_mse', 'relative'):
            present = [r[key] for r in estimates if r[key] is not None]
            val = f'{median(present):.6f}' if present else 'unavailable'
            lines.append(f'| {key} | {val} |')
        lines += ['', '| Policy | Joint | Query utility | Fault Brier | Cache protection |', '| --- | ---: | ---: | ---: | ---: |']
        for k in ARMS:
            outcomes = [r['arms'][k] for r in cases]
            vals = ('joint', 'utility', 'fault_brier', 'cache_rate')
            lines.append(f'| {k} | ' + ' | '.join(f'{median(r[m] for r in outcomes):.5f}' for m in vals) + ' |')
        lines += ['', *(f'{k} {median(r[k] for r in cases):+.5f}.' for k in ('gain', 'moves', 'replacement_loss')), '']
    return '\n'.join(lines)


def verify():
    raw = json.loads((OUT / 'raw.json').read_text(encoding='utf-8'))
    if any(sha(p) != h for p, h in (raw['sources'] | raw['provenance']['modules_sha256']).items()):
        raise ValueError('Source hash mismatch')
    read = ledger.online.scheduled.live.live.continued.read_file
    for row, expected in zip(inputs(), raw['runs'], strict=True):
        value, tape = job(row)
        saved = read(expected['archive'])
        if value != {k: v for k, v in expected.items() if k != 'archive'} or not all(
                np.array_equal(v, saved[k]) for k, v in tape.items()):
            raise ValueError('Physical estimation or protection choices changed on replay')
    if (OUT / 'REPORT.md').read_text(encoding='utf-8') != report(raw['runs']):
        raise ValueError('Report differs')
    print('Replayed the physical state estimates and prospective upkeep from paired live branches')


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('--verify', action='store_true')
    if parser.parse_args().verify:
        verify()
        return
    provenance = record('run_p6zq_physical_postwrite_model')
    if not provenance['tracked_tree_clean']:
        raise SystemExit('Commit the design before evaluating')
    directory = OUT / 'artifacts'
    directory.mkdir(parents=True, exist_ok=False)
    rows = [job(row, directory)[0] for row in inputs()]
    raw = {'runs': rows, 'provenance': provenance, 'sources': {p: sha(p) for p in SOURCES}}
    (OUT / 'raw.json').write_bytes((json.dumps(raw, indent=2) + '\n').encode())
    (OUT / 'REPORT.md').write_bytes(report(rows).encode())
    print(report(rows))


if __name__ == '__main__':
    main()
