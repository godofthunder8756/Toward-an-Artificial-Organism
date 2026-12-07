"""Combine the independently frozen motor and continuation on the five mechanism cases."""

import json
from unittest.mock import patch

import numpy as np

from audit_p7aw_earnings_continuation import coefficients, read_runs
import run_p7ba_shared_evaluation_specialists as motor


plan, addressed, study = motor.prior, motor.addressed, motor.study


def follow(life, controller, start, quote, booked, eligible, monitor, late, work, pulse):
    funded, payment, _ = motor.funded_quote(life, start, quote, work)
    after, trace = motor.actuate(life, controller, start, funded, payment, pulse, eligible)
    next_state = life.age(after, study.MEASURE)
    delay = np.where(trace['bought'], 1, quote['elapsed'] + 1)
    observed = study.inspect(life, next_state, study.MEASURE, delay)
    observed.update(last_switch=trace['spent'] & (trace['choice'] >= study.shared.LEFT), last_probe=trace['bought'])
    job = plan.late_action(controller, observed, booked, eligible, monitor, late, 'TAGGED')
    _, later = controller.step(life, next_state, study.MEASURE, job)
    return after, trace, later


def compare(life, parts, controller, monitor, early, late, router, motor_fit, mode, condition, archive, start, selected):
    original, booking, _, ordinary, _ = parts
    state, offer, booked, eligible = addressed.intake(life, original, booking, ordinary, controller, mode)
    factual = addressed.estimate(offer, monitor, 'TAGGED')
    alternate, restored = plan.source_exchange(life, state, offer, eligible, monitor)
    np.testing.assert_allclose(restored, factual, atol=4e-6, rtol=0.)
    fit = early if condition == 'routing return' else router
    ordinary = controller.inherited(offer, booked, study.DECIDE)
    choice, other = [addressed.select(offer, eligible, ordinary, fit, probability) for probability in (factual, alternate)]
    rows = start + np.flatnonzero(selected)
    keys = ('early', 'alternative_early') if condition == 'routing return' else ('original_job', 'alternate_job')
    for decision, name in zip((choice, other), keys, strict=True):
        np.testing.assert_array_equal(decision[selected], archive[name][rows])
    funded, payment, quote = motor.funded_quote(life, state, offer, choice)
    choices = [motor.pulse_choice(study.predict(motor.features(quote, 'TAGGED', probability, offer), motor_fit))
               for probability in (factual, alternate)]
    _, substituted = motor.actuate(life, controller, state, funded, payment, choices[1], eligible)
    first, second = [follow(life, controller, state, offer, booked, eligible, monitor, late, work, choices[0])
                     for work in (choice, other)]
    study.signed.check_same(first[1], substituted, ('purchase', 'choice', 'routed', 'in_bank', 'raw', 'full_write', 'reference'),
                            'Changing only the motor estimate altered the paired work')
    np.testing.assert_array_equal(first[1]['command'][eligible], second[1]['command'][eligible])
    switched = (choice >= study.shared.LEFT) != (other >= study.shared.LEFT)
    natural = first[2]['bought'] & second[2]['bought'] & (first[2]['address'] != second[2]['address'])
    with (patch.object(study, 'compare_risks', lambda q, head: addressed.estimate(q, head, 'TAGGED')),
          patch.object(study, 'inspect', plan.sampling.paired_gap_read())):
        matched, changed = study.pair_later_probe(life, controller, first[0], second[0], selected & switched, monitor)
    motor_changed = study.shared.differs(first[1], substituted, 'command')
    motor_error = study.shared.differs(first[1], substituted, 'registered')
    return [{'offset': int(life.initial.tape['offset'][0]), 'archived_case': condition,
             'early': [int(j[i]) for j in (choice, other)],
             'pulse': [float(t['command'][i]) for t in (first[1], substituted)],
             'later': [int(t[2]['choice'][i]) for t in (first, second)],
             'bank': [int(t[2]['in_bank'][i]) for t in (first, second)],
             'lane': [int(t[2]['address'][i]) for t in (first, second)],
             'matched_probes': bool(matched[i]), 'returned_assessment': bool(changed[i]),
             'independent_probe_pair': bool(natural[i]), 'post_repair_error_changed': bool(motor_error[i]),
             'endogenous_return': bool(natural[i] & changed[i]),
             'joint_return': bool(natural[i] & changed[i] & motor_changed[i] & motor_error[i])}
            for i in np.flatnonzero(selected)]


def replay(spec, stages, actuators):
    args, _, options, parts = study.signed.prepare(*spec[:-5])
    learned, timed, evaluation, reliance, measured = spec[-5:]
    _, _, repair, _, inherited_motor = parts
    prior = coefficients(study.FILES.read_file(reliance['archive']), 'fit', ('ASSESS',))['ASSESS']
    controller = study.Controller(study.previous.prior_heads(timed), study.previous.recurring.fitted(learned),
                                  study.reliance.inherited_heads(evaluation), prior, repair, inherited_motor)
    measures, plans, pulses = [study.FILES.read_file(row['archive']) for row in (measured, stages, actuators)]
    monitor = (coefficients(measures, 'risk', study.evaluator.HEADS), coefficients(measures, 'risk', ('TAGGED',))['TAGGED'])
    early = coefficients(plans, 'early', ('COUPLED',))['COUPLED']
    late = coefficients(plans, 'late', ('TAGGED',))
    router = coefficients(measures, 'action', ('TAGGED',))['TAGGED']
    motor_fit = coefficients(pulses, 'fit', ('TAGGED',))['TAGGED']
    found = []
    for law, shifted in study.relay.LAWS:
        for mode in study.signed.parent.MODES:
            prefix = f'{law}_{mode}_'
            for tape, key, label in ((plans, 'endogenous', 'routing return'), (pulses, 'joint', 'shared specialist use')):
                archive = {k[len(prefix):]: v for k, v in tape.items() if k.startswith(prefix)}
                mask = archive[key]
                if not mask.any():
                    continue
                offsets = [int(k) for k in np.unique(archive['offset'][mask])]
                positions = {k: int(np.searchsorted(archive['offset'], k)) for k in offsets}
                for life in addressed.samples(args, shifted, offsets, *options):
                    k = int(life.initial.tape['offset'][0])
                    start = positions[k]
                    end = start + life.initial.size
                    selected = mask[start:end]
                    if selected.any():
                        results = compare(life, parts, controller, monitor, early, late, router, motor_fit, mode,
                                          label, archive, start, selected)
                        found.extend({'seed': args[0], 'law': law, 'booking': mode, **row} for row in results)
                    positions[k] = end
    return found


def main():
    found = []
    for spec, early, new in zip(plan.inputs(), read_runs(plan.OUT), read_runs(motor.OUT), strict=True):
        paths = sum(c['endogenous'] for m in early['result'].values() for c in m.values())
        specialists = sum(c['joint'] for m in new['result'].values() for c in m.values())
        if paths or specialists:
            rows = replay(spec, early, new)
            if len(rows) != paths + specialists:
                raise ValueError('Some archived cases were absent from the combined replay')
            found.extend(rows)
    print(json.dumps(found, indent=2))


if __name__ == '__main__':
    main()
