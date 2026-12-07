"""Replay fully enacted P7aw loops and score the returned forecast at fixed primary input."""

import json

import numpy as np

from audit_p7aw_earnings_continuation import coefficients, read_runs
import run_p7aw_recursive_reliability_routing as study


def check_case(life, parts, controller, monitor, fits, tape, key, start, target, mode):
    original, booking, _, ordinary, _ = parts
    earlier, age, booked, bought, old_value = controller.before_decision(life, original, booking, ordinary, mode)
    intake = life.read_witness(earlier)
    cut = life.write_witness(earlier, np.where(target, old_value, intake))
    actual_state = life.age(earlier, study.DECIDE)
    cut_state = life.age(cut, study.DECIDE)
    primary = study.inspect(life, actual_state, study.DECIDE, age)
    alternative = study.inspect(life, cut_state, study.DECIDE, age)
    study.signed.check_same(primary, alternative, tuple(k for k in primary if k != 'witness'), 'The first cut changed primary evidence')
    normal_risk, modified_risk = (study.compare_risks(o, monitor) for o in (primary, alternative))
    normal_job, modified_job = (study.select(primary, booked, 'ASSESS', fits, p) for p in (normal_risk, modified_risk))
    indices = start + np.flatnonzero(target)
    np.testing.assert_array_equal(normal_job[target], tape[f'{key}_actual_choice'][indices])
    np.testing.assert_array_equal(modified_job[target], tape[f'{key}_alternate_choice'][indices])
    before11, first, after11, second = controller.follow(life, actual_state, booked, normal_job)
    other11, different, changed11, changed_second = controller.follow(life, actual_state, booked, modified_job)
    if np.any(~(bought & second['bought'] & changed_second['bought'] & (second['address'] != changed_second['address']))[target]):
        raise ValueError('The reported case failed to reach two actual purchases')
    reached, loop = study.pair_later_probe(life, controller, before11, other11, target, monitor)
    if not (reached[target].all() and loop[target].all()):
        raise ValueError('The reported case failed the mechanism replay')

    factual_state, alternate_state = (life.age(s, study.REEVALUATE) for s in (after11, changed11))
    factual_witness, alternate_witness = (life.read_witness(s) for s in (factual_state, alternate_state))
    restored = life.write_witness(alternate_state, np.where(target, factual_witness, alternate_witness))
    elapsed = np.ones(len(booked), dtype=int)
    actual_offer, alternate_offer, restored_offer = (study.inspect(life, s, study.REEVALUATE, elapsed)
                                                      for s in (factual_state, alternate_state, restored))
    study.signed.check_same(alternate_offer, restored_offer, tuple(k for k in alternate_offer if k != 'witness'),
                            'Returning the original witness affected primary content or calibration')
    beliefs = [study.compare_risks(o, monitor) for o in (actual_offer, alternate_offer, restored_offer)]
    score_main, score_alt, score_restore = (p[:, :, 0] for p in beliefs)
    change = np.abs(score_alt - score_restore).max(axis=1)
    if np.any(change[target] < .025):
        raise ValueError('The returned measurement did not reproduce a changed evaluation on the acquired path')
    observations = alternate_offer['errors'][:, :, 0]
    gain = np.square(score_alt - observations).mean(1) - np.square(score_restore - observations).mean(1)
    # An exploratory use of the round-ten allocator at the later paired offer.
    choices = [study.select(alternate_offer, booked, 'ASSESS', fits, p) for p in beliefs[1:]]
    outcomes = [controller.step(life, alternate_state, study.REEVALUATE, job)[1] for job in choices]
    offset = int(life.initial.tape['offset'][0])
    return [{'offset': offset, 'row': start + int(i), 'before': [float(intake[i]), float(old_value[i])],
             'decision_bank': int(first['in_bank'][i]), 'decision_costs': [bool(s['spent'][i]) for s in (first, different)],
             'probe_bank': [int(s['in_bank'][i]) for s in (second, changed_second)],
             'probe_lane': [int(s['address'][i]) for s in (second, changed_second)],
             'retained_witness': [float(factual_witness[i]), float(alternate_witness[i])],
             'risk_at_fixed_alternate_offer': [score_alt[i].tolist(), score_restore[i].tolist()],
             'verified_error_at_alternate_offer': observations[i].tolist(),
             'brier_gain_of_restoration': float(gain[i]),
             'last_bank': int(alternate_offer['balance'][i]),
             'last_choices': [int(job[i]) for job in choices],
             'last_error': [s['registered'][i].tolist() for s in outcomes],
             'factual_risk': score_main[i].tolist()} for i in np.flatnonzero(target)]


def audit(spec, run):
    args, _, options, parts = study.signed.prepare(*spec[:-4])
    learned, timed, evaluation, old = spec[-4:]
    memory = study.FILES.read_file(old['archive'])
    old_fit = coefficients(memory, 'fit', ('ASSESS',))['ASSESS']
    _, _, repair, _, motor = parts
    controller = study.Controller(study.previous.prior_heads(timed), study.previous.recurring.fitted(learned),
                                  study.reliance.inherited_heads(evaluation), old_fit, repair, motor)
    tape = study.FILES.read_file(run['archive'])
    monitor = coefficients(tape, 'monitor', study.evaluator.HEADS)
    fits = coefficients(tape, 'value', study.MODELS)
    for law, shifted in study.relay.LAWS:
        modes = study.signed.parent.MODES
        found = {mode: tape[f'{law}_{mode}_endogenous_return'] for mode in modes}
        if not any(mask.any() for mask in found.values()):
            continue
        start = 0
        for life in study.samples(args, shifted, study.HELD, *options):
            end = start + life.initial.size
            for mode, mask in found.items():
                target = mask[start:end]
                if target.any():
                    cases = check_case(life, parts, controller, monitor, fits, tape, f'{law}_{mode}', start, target, mode)
                    for row in cases:
                        yield {'seed': args[0], 'law': law, 'booking': mode, **row}
            start = end


def main():
    results = []
    for spec, run in zip(study.inputs(), read_runs(study.OUT), strict=True):
        count = sum(c['endogenous_return'] for modes in run['result'].values() for c in modes.values())
        if count:
            replay = list(audit(spec, run))
            if len(replay) != count:
                raise ValueError(f'Expected {count} enacted loops for seed {run["seed"]}, found {len(replay)}')
            results.extend(replay)
    print(json.dumps(results, indent=2))


if __name__ == '__main__':
    main()
