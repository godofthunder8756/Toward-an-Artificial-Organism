"""Audit which source of physical evidence limits the signed correction."""

import argparse
import json
from pathlib import Path
from statistics import median

import numpy as np

import run_p6zr_signed_observer_self_correction as correction
from tools.provenance import record
from trackc_swap.monitor_forecast import SEEDS, sha


model, ledger = correction.model, correction.ledger
physical = correction.physical
OUT = Path('p6zs_correction_evidence_limits/audit')
SOURCES = ('../docs/P6ZS_CORRECTION_EVIDENCE_LIMITS_PROTOCOL.md', 'run_p6zs_correction_evidence_limits.py',
           'test_p6zs_correction_evidence_limits.py', str(correction.OUT / 'raw.json'), *correction.SOURCES)
ARMS = ('NONE', 'ORDINARY', 'STATE_PROVIDED', 'TARGET_PROVIDED', 'BOTH_PROVIDED', 'EXACT_READ')


def streams(seed, tape, shifted):
    amendment = np.empty(len(tape['batch']), dtype=np.float32)
    late_noise = np.empty_like(amendment)
    for b in np.unique(tape['batch']):
        rows = np.flatnonzero(tape['batch'] == b)
        n = len(rows)
        component, precision, noise = physical.contest.manifest(seed, int(b), n, shifted)
        if not np.array_equal(tape['component'][rows], component) or not np.array_equal(tape['precision'][rows], precision):
            raise ValueError('The late read stream does not correspond to its archived physical component')
        late_noise[rows] = noise[np.arange(n), component]
        rng = np.random.default_rng(np.random.SeedSequence([seed, int(b), 85763]))
        rng.normal(0., .085 if shifted else .06, n)
        rng.normal(0., .04 if shifted else .025, n)
        amendment[rows] = rng.normal(0., .04 if shifted else .025, n)
    return amendment, late_noise


def apply(state, proposed, actuator, read):
    increment = proposed.clip(-physical.MAX_INCREMENT, physical.MAX_INCREMENT).astype(np.float32)
    actual = (state + increment + np.where(increment != 0., actuator, 0.)).clip(-.85, .85)
    return actual, (actual + read).clip(-.85, .85)


def assess(seed, archive, label, shifted):
    old = model.lane(archive, label, 'NONE')
    measured = model.lane(archive, label, 'ALL_SELF_MODEL')
    valid = correction.eligible(old)
    rows = np.flatnonzero(valid)
    component = old['component'][rows]
    sample = model.feedback.timed.subset(old, valid)
    theta = old['true'][rows, component]
    expected = model.estimate_offset(sample, archive['prior_variance'])
    state = old['first_realized'][rows]
    inferred = model.estimated_state(sample['command'], sample['confirmation'], sample['mid_write'])[0]
    actuator, late = streams(seed, old, shifted)
    decay = np.where(old['drop'][rows] == component + 2, model.STEP_DECAY, 1.)
    error = late[rows] / decay
    increments = {'NONE': np.zeros(len(rows)), 'ORDINARY': expected - inferred, 'STATE_PROVIDED': expected - state,
                  'TARGET_PROVIDED': theta - inferred, 'BOTH_PROVIDED': theta - state, 'EXACT_READ': expected - inferred}
    actual, effective = {}, {}
    for k, requested in increments.items():
        actual[k], effective[k] = apply(state, requested, actuator[rows], np.zeros_like(error) if k == 'EXACT_READ' else error)
    if not (np.allclose(actual['ORDINARY'], measured['mid_after'][rows, component], rtol=0, atol=1e-5)
            and np.allclose(effective['ORDINARY'], measured['calibration'][rows, component], rtol=0, atol=1e-5)
            and np.allclose(effective['NONE'], old['calibration'][rows, component], rtol=0, atol=1e-5)):
        raise ValueError('The archived signed correction or late measurement did not replay')
    errors = {k: {'physical': float(np.square(actual[k] - theta).mean()),
                  'read': float(np.square(effective[k] - theta).mean())} for k in ARMS}
    baseline = errors['ORDINARY']['read']
    state_gain = baseline - errors['STATE_PROVIDED']['read']
    target_gain = baseline - errors['TARGET_PROVIDED']['read']
    result = {'n': len(rows), 'errors': errors, 'state_estimation_mse': float(np.square(inferred - state).mean()),
              'target_estimation_mse': float(np.square(expected - theta).mean()), 'state_gain': state_gain,
              'target_gain': target_gain, 'read_gain': baseline - errors['EXACT_READ']['read'],
              'target_gate': bool(target_gain >= .01 and target_gain >= 2. * max(state_gain, 0.))}
    return result, {f'{k}_effective': v for k, v in effective.items()} | {f'{k}_physical': v for k, v in actual.items()}


def job(row, directory=None):
    files = ledger.online.scheduled.live.live.continued
    data = files.read_file(row['archive'])
    result, trace = {}, {}
    for label, shifted in (('MATCHED', False), ('SHIFTED', True)):
        result[label], arrays = assess(row['seed'], data, label, shifted)
        trace.update({f'{label}_{k}': v for k, v in arrays.items()})
    output = {'seed': row['seed'], 'result': result}
    if directory is not None:
        output['archive'] = files.save_file(directory, row['seed'], 'limits', trace)
    return output, trace


def inputs():
    rows = json.loads((correction.OUT / 'raw.json').read_text(encoding='utf-8'))['runs']
    if tuple(r['seed'] for r in rows) != SEEDS:
        raise ValueError('Complete physical signed correction archive required')
    return rows


def report(rows):
    lines = ['# P6zs correction evidence limits', '', f'Audited {len(rows)} substrates.', '']
    for label in ('MATCHED', 'SHIFTED'):
        data = [r['result'][label] for r in rows]
        lines += [f'## {label}', '', f'Target criterion {sum(r["target_gate"] for r in data)}/{len(rows)}.', '',
                  '| Evidence | Physical coordinate MSE | Late read MSE |', '| --- | ---: | ---: |']
        for k in ARMS:
            v = [r['errors'][k] for r in data]
            lines.append(f'| {k} | {median(x["physical"] for x in v):.6f} | {median(x["read"] for x in v):.6f} |')
        lines += ['', *(f'{k} {median(r[k] for r in data):+.6f}.' for k in (
            'state_estimation_mse', 'target_estimation_mse', 'state_gain', 'target_gain', 'read_gain')), '']
    return '\n'.join(lines)


def verify():
    raw = json.loads((OUT / 'raw.json').read_text(encoding='utf-8'))
    if any(sha(p) != h for p, h in (raw['sources'] | raw['provenance']['modules_sha256']).items()):
        raise ValueError('Source hash mismatch')
    reader = ledger.online.scheduled.live.live.continued.read_file
    for row, expected in zip(inputs(), raw['runs'], strict=True):
        value, trace = job(row)
        stored = reader(expected['archive'])
        if value != {k: v for k, v in expected.items() if k != 'archive'} or not all(
                np.array_equal(v, stored[k]) for k, v in trace.items()):
            raise ValueError('Evidence limits or physical observations did not replay')
    if (OUT / 'REPORT.md').read_text(encoding='utf-8') != report(raw['runs']):
        raise ValueError('Report differs')
    print('Replayed the physical amendment and isolated error sources')


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('--verify', action='store_true')
    if parser.parse_args().verify:
        verify()
        return
    provenance = record('run_p6zs_correction_evidence_limits')
    if not provenance['tracked_tree_clean']:
        raise SystemExit('Commit the design before evaluating')
    box = OUT / 'artifacts'
    box.mkdir(parents=True, exist_ok=False)
    rows = [job(row, box)[0] for row in inputs()]
    raw = {'runs': rows, 'provenance': provenance, 'sources': {p: sha(p) for p in SOURCES}}
    (OUT / 'raw.json').write_bytes((json.dumps(raw, indent=2) + '\n').encode())
    (OUT / 'REPORT.md').write_bytes(report(rows).encode())
    print(report(rows))


if __name__ == '__main__':
    main()
