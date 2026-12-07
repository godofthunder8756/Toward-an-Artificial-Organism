"""Replay the source-sensitive cases that returned through two independently chosen probes."""

import json
from unittest.mock import patch

import numpy as np

from audit_p7aw_earnings_continuation import coefficients, read_runs
import run_p7ay_addressed_reliability as addressed


study = addressed.study


def trace(life, parts, controller, monitor, fits, mode, tape, prefix, start, target):
    original, booking, _, ordinary, _ = parts
    state, offer, booked, eligible = addressed.intake(life, original, booking, ordinary, controller, mode)
    if not eligible[target].all():
        raise ValueError('The recorded case did not reproduce eligible paid evidence')
    charge = life.read_witness(state)
    misbound = life.write_witness(state, np.where(target, -charge, charge))
    modified = study.inspect(life, misbound, study.DECIDE, offer['elapsed'])
    np.testing.assert_allclose(np.abs(modified['witness']), np.abs(offer['witness']), rtol=0., atol=4e-6)
    study.signed.check_same(offer, modified, tuple(k for k in offer if k != 'witness'), 'Physical attribution changed the primary offer')
    inherited = controller.inherited(offer, booked, study.DECIDE)
    risk, altered = (addressed.estimate(q, monitor, 'TAGGED') for q in (offer, modified))
    choices = [addressed.select(offer, eligible, inherited, fits['TAGGED'], p) for p in (risk, altered)]
    positions = start + np.flatnonzero(target)
    for choice, key in zip(choices, ('chosen', 'alternative'), strict=True):
        np.testing.assert_array_equal(choice[target], tape[f'{prefix}_{key}'][positions])
    fact, alt = [controller.follow(life, state, booked, choice) for choice in choices]
    own, other = fact[3], alt[3]
    pair = own['bought'] & other['bought'] & (own['address'] != other['address'])
    if not pair[target].all():
        raise ValueError('The enacted case failed to reach two separately selected paid readings')

    actual_state, alternate_state = (life.age(s, study.REEVALUATE) for s in (fact[2], alt[2]))
    a, b = (life.read_witness(s) for s in (actual_state, alternate_state))
    restored = life.write_witness(alternate_state, np.where(target, a, b))
    elapsed = np.ones(len(booked), dtype=int)
    factual_offer, observed, returned = (study.inspect(life, s, study.REEVALUATE, elapsed)
                                         for s in (actual_state, alternate_state, restored))
    study.signed.check_same(observed, returned, tuple(k for k in observed if k != 'witness'),
                            'The source-matched witness changed the later primary offer')
    later_risks = [addressed.estimate(q, monitor, 'TAGGED') for q in (observed, returned)]
    forecast, recovered = (p[:, :, 0] for p in later_risks)
    error = observed['errors'][:, :, 0]
    gain = (np.square(forecast - error) - np.square(recovered - error)).mean(1)
    if (np.abs(forecast - recovered).max(1)[target] < .025).any():
        raise ValueError('The acquired pair failed to return a changed error estimate')
    # Apply the previous learned selector once more at this later common offer.
    inherited_later = controller.inherited(observed, booked, study.REEVALUATE)
    allowed = booked & (observed['balance'] > 0) & (study.evaluator.support(addressed.magnitude(observed))[0] > .95)
    recommendations = [addressed.select(observed, allowed, inherited_later, fits['TAGGED'], p) for p in later_risks]
    final = [controller.step(life, alternate_state, study.REEVALUATE, decision)[1] for decision in recommendations]
    # Test the older learned motor selector with the same round-ten purchase on both sides.
    motor_scores = [study.predict(study.reliance.features(addressed.magnitude(offer), 'ASSESS', p), controller.earlier_motor)
                    for p in (risk, altered)]
    blends = [study.reliance.choose(s, eligible) for s in motor_scores]
    with patch.object(study.reliance, 'PHASE', study.DECIDE):
        motor_traces = [study.reliance.motor_step(life, state, choices[0], study.reliance.WEIGHTS[blend],
                                                 controller.repair, controller.motor)[1] for blend in blends]
    study.signed.check_same(*motor_traces, ('purchase', 'choice', 'routed', 'in_bank', 'raw', 'full_write', 'reference'),
                            'Swapping assessment for the motor changed its fixed paid action')
    return [{'offset': int(life.initial.tape['offset'][0]), 'row': int(i) + start,
             'tag_before': float(offer['witness'][i]), 'balance': int(offer['balance'][i]),
             'initial_choices': [int(choice[i]) for choice in choices],
             'initial_risk': [risk[i, :, 0].tolist(), altered[i, :, 0].tolist()],
             'later_lane': [int(s['address'][i]) for s in (own, other)],
             'later_bank': [int(s['in_bank'][i]) for s in (own, other)],
             'returned_measurements': [float(q['witness'][i]) for q in (factual_offer, observed)],
             'forecast_at_fixed_alternate_offer': [forecast[i].tolist(), recovered[i].tolist()],
             'observed_corrected_error': error[i].tolist(), 'individual_brier_gain': float(gain[i]),
             'next_bank': int(observed['balance'][i]),
             'next_choice': [int(job[i]) for job in recommendations],
             'next_terminal_errors': [t['registered'][i].tolist() for t in final],
             'independent_motor_blends': [int(b[i]) for b in blends],
             'independent_motor_commands': [float(t['command'][i]) for t in motor_traces]}
            for i in np.flatnonzero(target)]


def replay(spec, item):
    args, _, options, parts = study.signed.prepare(*spec[:-4])
    learned, timed, evaluation, dependence = spec[-4:]
    tape = study.FILES.read_file(item['archive'])
    old_fit = coefficients(study.FILES.read_file(dependence['archive']), 'fit', ('ASSESS',))['ASSESS']
    _, _, repair, _, motor = parts
    controller = study.Controller(study.previous.prior_heads(timed), study.previous.recurring.fitted(learned),
                                  study.reliance.inherited_heads(evaluation), old_fit, repair, motor)
    monitor = (coefficients(tape, 'risk', study.evaluator.HEADS), coefficients(tape, 'risk', ('TAGGED',))['TAGGED'])
    fits = coefficients(tape, 'action', addressed.ARMS[:-1])
    found = []
    for law, shifted in study.relay.LAWS:
        modes = study.signed.parent.MODES
        cases = {mode: tape[f'{law}_{mode}_endogenous'] for mode in modes}
        last = max((int(np.flatnonzero(m)[-1]) for m in cases.values() if m.any()), default=-1)
        if last < 0:
            continue
        start = 0
        for life in addressed.samples(args, shifted, addressed.HELD, *options):
            end = start + life.initial.size
            for mode, mask in cases.items():
                target = mask[start:end]
                if target.any():
                    result = trace(life, parts, controller, monitor, fits, mode, tape, f'{law}_{mode}', start, target)
                    found.extend({'seed': args[0], 'law': law, 'booking': mode, **r} for r in result)
            start = end
            if start > last:
                break
    return found


def main():
    results = []
    for spec, run in zip(study.inputs(), read_runs(addressed.OUT), strict=True):
        count = sum(result['endogenous'] for mode in run['result'].values() for result in mode.values())
        if count:
            audited = replay(spec, run)
            if len(audited) != count:
                raise ValueError(f'Expected {count} returns for {run["seed"]}, found {len(audited)}')
            results.extend(audited)
    print(json.dumps(results, indent=2))


if __name__ == '__main__':
    main()
