"""Show the interventions in acquired returns and independently joint returns."""

import json

import numpy as np

from audit_p7aw_earnings_continuation import coefficients, read_runs
from live_continuing_addressed_reliability import samples
from live_paid_assessment_loop import AssessmentLoop, learned, study
import run_p7bc_recurrent_paid_assessment as recurring


def case(life, loop, parts, booking, phase, selected, expected):
    state, offer, booked, eligible = learned.intake(life, parts, loop.controller, booking)
    history = loop.rollout(life, state, offer, booked, eligible, range(10, phase + 2))
    early, prior, current, following = history[-4:]
    replay = recurring.assess_carry(life, loop, early, prior, current, following, booked, eligible)
    for key in ('source', 'joint_return', 'real_return'):
        np.testing.assert_array_equal(replay[key][selected], expected[key][selected])
    donor, origin = recurring.earlier_record(life, loop.controller, early, prior, current, selected)
    state = life.write_witness(current.state, donor)
    read = recurring.paired_observations()
    original, cut = [read(life, s, phase, current.offer['elapsed']) for s in (current.state, state)]
    study.signed.check_same(original, cut, tuple(k for k in original if k != 'witness'), 'The held case changed primary observations')
    signal = np.where(selected[:, None, None], loop.assess(cut), current.assessment)
    motor = loop.step(life, current.state, current.offer, phase, booked, eligible, motor=signal)
    allocator = loop.step(life, current.state, current.offer, phase, booked, eligible, router=signal, pulse=current.payment['command'])
    state, offer = learned.inspect_next(life, allocator.after, allocator.payment, current.offer, phase + 1)
    alternative_probe = loop.step(life, state, offer, phase + 1, booked, eligible)
    return [{'offset': int(life.initial.tape['offset'][0]), 'repeat': phase, 'source': int(origin[i]),
             'bank': int(current.offer['balance'][i]), 'joint': bool(replay['joint_return'][i]),
             'assessment_delta': float(np.abs(current.assessment[i] - signal[i]).max()),
             'actual_and_alternate_work': [int(r.payment['choice'][i]) for r in (current, allocator)],
             'actual_and_alternate_pulse': [float(r.payment['command'][i]) for r in (current, motor)],
             'actual_and_alternate_motor_error': [r.payment['registered'][i].tolist() for r in (current, motor)],
             'next_banks': [int(r.payment['in_bank'][i]) for r in (following, alternative_probe)],
             'next_lanes': [int(r.payment['address'][i]) for r in (following, alternative_probe)]}
            for i in np.flatnonzero(selected)]


def replay(spec, result):
    args, _, options, parts = study.signed.prepare(*spec[:-6])
    acquired, timed, evaluation, reliance, measured, trained = spec[-6:]
    _, _, repair, _, motor = parts
    prior = coefficients(study.FILES.read_file(reliance['archive']), 'fit', ('ASSESS',))['ASSESS']
    controller = study.Controller(study.previous.prior_heads(timed), study.previous.recurring.fitted(acquired),
                                  study.reliance.inherited_heads(evaluation), prior, repair, motor)
    measured_arrays = study.FILES.read_file(measured['archive'])
    monitor = (coefficients(measured_arrays, 'risk', study.evaluator.HEADS), coefficients(measured_arrays, 'risk', ('TAGGED',))['TAGGED'])
    frozen = study.FILES.read_file(trained['archive'])
    models = tuple(coefficients(frozen, key, learned.EVIDENCE if key == 'terminal' else recurring.ARMS)
                   for key in ('terminal', 'late', 'motor', 'early'))
    observations = study.FILES.read_file(result['archive'])
    found = []
    for law, shifted in study.relay.LAWS:
        for booking in study.signed.parent.MODES:
            offsets = observations[f'{law}_{booking}_offset']
            for arm in recurring.ARMS:
                loop = AssessmentLoop(controller, monitor, models, arm)
                for phase in (recurring.FIRST_REPEAT, recurring.SECOND_REPEAT):
                    prefix = f'{law}_{booking}_{arm}_{phase}_'
                    data = {k[len(prefix):]: v for k, v in observations.items() if k.startswith(prefix)}
                    use = data['joint_return'] | ((booking == 'ACQUIRED') & data['real_return'])
                    chosen = np.unique(offsets[use]).tolist()
                    cursor = {k: int(np.searchsorted(offsets, k)) for k in chosen}
                    for life in samples(args, shifted, chosen, *options, last_phase=18):
                        k = int(life.initial.tape['offset'][0])
                        start = cursor[k]
                        cursor[k] += life.initial.size
                        rows = slice(start, cursor[k])
                        if use[rows].any():
                            cases = case(life, loop, parts, booking, phase, use[rows], {name: v[rows] for name, v in data.items()})
                            found.extend({'seed': args[0], 'law': law, 'booking': booking, 'arm': arm, **row} for row in cases)
    return found


def main():
    archived = {r['seed']: r for r in read_runs(recurring.OUT)}
    found = []
    for spec in recurring.inputs():
        result = archived[spec[1]['seed']]
        expected = sum(cell[arm]['return_episodes' if mode == 'ACQUIRED' else 'joint_episodes']
                       for law in result['result'].values() for mode, cell in law.items() for arm in recurring.ARMS)
        if expected:
            cases = replay(spec, result)
            if len(cases) != expected:
                raise ValueError('An archived qualifying return is missing')
            found.extend(cases)
    print(json.dumps(found, indent=2))


if __name__ == '__main__':
    main()
