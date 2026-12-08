"""Measure recurrence of the better paid action over independent futures at a fixed offer."""

from copy import copy
from pathlib import Path
from unittest.mock import patch

import numpy as np

from audit_p7aw_earnings_continuation import coefficients, read_runs
from audit_p7bg_earned_trace import foundation_for, next_offer
from live_route_conditioned_probe import RouteConditionedProbe
from live_shared_world_reliance import SharedWorldReliance
from live_stationary_paid_assessment import StationaryAssessment, allocator_features
import run_p7bl_probe_protection_preflight as screen
from run_p7bm_self_evaluation_preflight import assessment_features
from tools.engineering_run import run


trial = screen.trial
OUT = Path('p7bn_future_noise_forks/development')
SOURCES = ('../docs/P7BN_FUTURE_NOISE_FORKS_PROTOCOL.md', 'run_p7bn_future_noise_forks.py',
           'test_p7bn_future_noise_forks.py', 'run_p7bl_probe_protection_preflight.py',
           str(trial.OUT / 'raw.json'), *trial.SOURCES)
OFFSETS = range(7120, 7125)
PHASES = range(10, 17)
MIN_PHASE = 12
DRAWS = 24
ROW_MINIMUM = 30
MARGIN = .001
TOLERANCE = 1e-6
PHASE_ARRAYS = ('pre_current', 'pre_check', 'post_adc', 'map_noise', 'write_noise', 'aux_noise',
                'actuation', 'receipt_noise', 'voltage_noise', 'calibration_read', 'independent_noise',
                'store_noise', 'witness_read_noise', 'pilot_noise', 'adc_jitter', 'address_lost',
                'calibration_failure', 'witness_loss', 'reversed', 'bias', 'gain')
VERIFIER_ARRAYS = ('verifier_reference', 'verifier_adc')


def lane_regimes(life, seed, offset, shifted, phase):
    shape = (MIN_PHASE - 4, life.initial.size, 2)
    original = np.random.default_rng(np.random.SeedSequence([seed, offset, 120893]))
    turnover = .26 if shifted else .16
    bouts = original.random(shape) < .45
    replacements = original.random(shape) < turnover
    unstable = bouts[0]
    for fresh, replace in zip(bouts[1:], replacements[1:], strict=True):
        unstable = np.where(replace, fresh, unstable)
    for at in range(MIN_PHASE + 1, phase + 1):
        rng = np.random.default_rng(np.random.SeedSequence([seed, offset, 120893, at]))
        unstable = np.where(rng.random(unstable.shape) < turnover, rng.random(unstable.shape) < .45, unstable)
    return unstable


def fork(life, seed, offset, shifted, phase, unstable):
    """Replace only the next transition and preserve the realized latent state at phase."""
    replacement = copy(life)
    remaining = len(life.schedules) - phase - 1
    if phase < MIN_PHASE or remaining < 1:
        raise ValueError('The fork requires a completed decision and the native next offer')
    replacement.schedules = life.schedules[:phase + 1]
    for name in PHASE_ARRAYS:
        setattr(replacement, name, getattr(life, name)[:-remaining])
    for name in VERIFIER_ARRAYS:
        setattr(replacement, name, getattr(life, name)[:, :-remaining])
    next_phase = phase + 1
    replacement.extend(life.initial, seed, offset, shifted, next_phase, np.zeros(life.initial.size, bool))
    rng = np.random.default_rng(np.random.SeedSequence([seed, offset, 120893, next_phase]))
    turnover = .26 if shifted else .16
    next_regime = np.where(rng.random(unstable.shape) < turnover, rng.random(unstable.shape) < .45, unstable)
    high, low = (.205, .025) if shifted else (.17, .02)
    sigma = np.where(next_regime, high, low)
    replacement.pilot_noise[-1] = rng.normal(size=life.pilot_noise.shape[1:]) * sigma[:, None, :]
    replacement.adc_jitter[-1] = 1.45 * rng.normal(size=sigma.shape) * sigma
    return replacement


def native_check(life, native, frame):
    missing = len(life.schedules) - len(native.schedules)
    for name in PHASE_ARRAYS:
        original = getattr(life, name)
        np.testing.assert_array_equal(original[:len(original) - missing], getattr(native, name), err_msg=name)
    for name in VERIFIER_ARRAYS:
        original = getattr(life, name)
        np.testing.assert_array_equal(original[:, :original.shape[1] - missing], getattr(native, name), err_msg=name)
    for key, value in vars(native.schedules[-1]).items():
        np.testing.assert_array_equal(value, getattr(life.schedules[frame.phase + 1], key))
    _, current = next_offer(life, frame)
    _, replay = next_offer(native, frame)
    trial.study.signed.check_same(current, replay, tuple(current), 'Native fork changed the next offer')


def treatment(life, loop, frame, booked, eligible, use):
    actions = (trial.study.joint.RENEW, trial.study.joint.PROTECT)
    renew, protect = [trial.previous.work_branch(life, loop, frame, action, booked, eligible) for action in actions]
    with patch.object(life, 'protection', 'DUMMY'):
        dummy = trial.previous.work_branch(life, loop, frame, actions[1], booked, eligible)
    controls = ('choice', 'purchase', 'spent', 'in_bank', 'command', 'routed', 'earned_token', 'next_balance', 'input_adc')
    trial.study.signed.check_same(protect.payment, dummy.payment, controls, 'Diverting protection changed physical work')
    np.testing.assert_array_equal(renew.payment['bought'][use], True)
    np.testing.assert_array_equal(protect.payment['witness_protected'][use], True)
    np.testing.assert_array_equal(dummy.payment['witness_protected'][use], False)
    for branch in (renew, protect):
        np.testing.assert_array_equal(branch.payment['spent'][use], 1)
    unwritten = trial.carrier.world.no_write(life, loop, renew, eligible & renew.payment['bought'], eligible)
    return ((renew, unwritten, True), (protect, dummy.after, False))


def measure(life, loop, interventions):
    values, paired = [], []
    for intact, control, transplant in interventions:
        state, quote = next_offer(life, intact)
        phase = intact.phase + 1
        cut = life.age(control, phase)
        if transplant:
            cut = life.write_witness(state, life.read_witness(cut))
        (actual, removed), valid = trial.upkeep.paired_read(life, (state, cut), phase, quote['elapsed'])
        np.testing.assert_allclose(actual['witness'], quote['witness'], rtol=0., atol=4e-6)
        values.append(trial.information_gain(loop, quote, removed))
        paired.append(valid)
    return np.column_stack(values), paired[0] & paired[1]


def collect(life, loop, parts, seed, shifted):
    state, quote, booked, eligible = trial.upkeep.intake(life, parts, loop.controller, 'SCHEDULED')
    life.eligible, life.protection = eligible, 'WITNESS'
    offset = int(life.initial.tape['offset'][0])
    taped = []
    for frame in loop.rollout(life, state, quote, booked, eligible, PHASES):
        use = eligible & frame.offer['last_switch'] & (frame.offer['balance'] > 0)
        if frame.phase < MIN_PHASE or not use.any():
            continue
        unstable = lane_regimes(life, seed, offset, shifted, frame.phase)
        native_check(life, fork(life, seed, offset, shifted, frame.phase, unstable), frame)
        branches = treatment(life, loop, frame, booked, eligible, use)
        observed, paired = measure(life, loop, branches)
        sampled = np.empty((len(use), DRAWS, 2))
        for draw in range(DRAWS):
            nonce = np.random.SeedSequence([seed, offset, frame.phase, draw, 832763]).generate_state(1)[0]
            future = fork(life, seed, int(nonce), shifted, frame.phase, unstable)
            values, reliable = measure(future, loop, branches)
            paired &= reliable
            sampled[:, draw] = values
        chosen = use & paired
        features = allocator_features(frame.offer, frame.assessment, frame.phase, 'DIRECT')
        intact, contrast = assessment_features(frame.offer, frame.assessment, loop.assess)
        taped.append({'offset': np.full(chosen.sum(), offset), 'phase': np.full(chosen.sum(), frame.phase),
                      'batch_row': np.flatnonzero(chosen), 'native': observed[chosen], 'draws': sampled[chosen],
                      'raw_cues': features[chosen], 'intact_risk': intact[chosen], 'risk_contrast': contrast[chosen]})
    return taped


def assess(data):
    draws = data['draws']
    first, second = np.split(draws, 2, axis=1)
    selected_from = first.mean(1)
    test = second.mean(1)
    diff, other = selected_from[:, 0] - selected_from[:, 1], test[:, 0] - test[:, 1]
    compared = (np.abs(diff) > TOLERANCE) & (np.abs(other) > TOLERANCE)
    fixed = selected_from.mean(0).argmax()
    indices = np.arange(len(draws))
    actual = test[indices, selected_from.argmax(1)]
    direct = test[indices, data['native'].argmax(1)]
    control = test[:, fixed]
    mean_gap = float((actual - control).mean())
    return {'offers': len(draws), 'nonzero': int(compared.sum()), 'agreed': int(((diff > 0) == (other > 0))[compared].sum()),
            'native_choice_gain': float(direct.mean()), 'expected_choice_gain': float(actual.mean()),
            'fixed_gain': float(control.mean()), 'margin': mean_gap, 'fixed_action': int(fixed),
            'passes': len(draws) >= ROW_MINIMUM and mean_gap >= MARGIN}


def inputs():
    fitted = {r['seed']: r for r in read_runs(trial.OUT)}
    return [(*spec, fitted[spec[1]['seed']]) for spec in trial.inputs()]


def job(spec, world_fit, body_fit, outcome, directory=None):
    args, options, parts, base = foundation_for(spec, world_fit)
    if (outcome['lineage'], body_fit['lineage']) != (world_fit['lineage'], world_fit['lineage']):
        raise ValueError('The archived fits have different physical lineages')
    read = trial.study.FILES.read_file
    work = coefficients(read(body_fit['archive']), 'fit', ('IMMEDIATE',))['IMMEDIATE']
    reader = coefficients(read(world_fit['archive']), 'fit', ('LONG',))['LONG']
    base = StationaryAssessment(base.controller, base.monitor, work, base.repair_model, 'DIRECT')
    fit = coefficients(read(outcome['archive']), 'fit', ('POOLED',))['POOLED']
    body = RouteConditionedProbe(base, fit, 0., outcome['scale'])
    loop = SharedWorldReliance(body, reader, 'ASSESS')
    row = {'seed': args[0], 'result': {}}
    archive = {}
    for law, shifted in trial.study.relay.LAWS:
        lives = trial.carrier.samples(args, shifted, OFFSETS, *options, last_phase=17)
        batches = [batch for life in lives for batch in collect(life, loop, parts, args[0], shifted)]
        data = trial.study.relay.live.early.concatenate(batches)
        row['result'][law] = assess(data)
        archive.update({f'{law}_{k}': v for k, v in data.items()})
        print(f'{args[0]} {law} {len(data["draws"])} replayed offers', flush=True)
    if directory is not None:
        row['archive'] = trial.study.FILES.save_file(directory, args[0], 'future_noise_forks', archive)
    return row, archive


def report(rows):
    lines = ['# P7bn future noise at the same paid offer', '', '| Law | Offers | Split agreement | Native choice | Fork average choice | Fixed action | Mean gain margin | Substrates passing |',
             '| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |']
    for law, _ in trial.study.relay.LAWS:
        scores = [row['result'][law] for row in rows]
        offers = sum(x['offers'] for x in scores)
        agreement = sum(x['agreed'] for x in scores) / max(1, sum(x['nonzero'] for x in scores))
        means = [sum(x['offers'] * x[k] for x in scores) / offers
                 for k in ('native_choice_gain', 'expected_choice_gain', 'fixed_gain', 'margin')]
        lines.append(f'| {law} | {offers} | {agreement:.1%} | ' + ' | '.join(f'{x:+.6f}' for x in means)
                     + f' | {sum(x["passes"] for x in scores)}/{len(scores)} |')
    return '\n'.join(lines) + '\n'


if __name__ == '__main__':
    run('run_p7bn_future_noise_forks', OUT, SOURCES, inputs, job, report, trial.study.FILES.read_file, __doc__)
