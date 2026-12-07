"""Replay the cases in which changed world earnings bought a new reliability record."""

import json

import numpy as np

from audit_p7aw_earnings_continuation import coefficients, read_runs
from live_continuing_addressed_reliability import samples
from live_paid_assessment_loop import learned, study
from live_shared_world_reliance import SharedWorldReliance
from live_stationary_paid_assessment import StationaryAssessment
import run_p7be_stationary_spending_and_repair as upkeep
import run_p7bf_shared_estimate_world_earnings as world


def case(life, loop, parts, mode, phase, mask, archived):
    state, offer, booked, eligible = upkeep.intake(life, parts, loop.controller, mode)
    history = loop.rollout(life, state, offer, booked, eligible, range(10, phase + 2))
    previous, current, following = history[-3:]
    result = world.trace(life, loop, previous, current, following, booked, eligible)
    for key in ('action', 'earned', 'mediated', 'probe', 'feedback', 'other_world', 'other_follow_work', 'joint_feedback'):
        np.testing.assert_array_equal(result[key][mask], archived[key][mask])
    valid, altered, witness, _, _ = world.replace_witness(life, loop, previous, current, mask, eligible)
    assert valid[mask].all()
    risk = np.where(mask[:, None, None], altered, current.assessment)
    cue = current.offer | {'witness': np.where(mask, witness, current.offer['witness'])}
    alternate = loop.step(life, current.state, current.offer, phase, booked, eligible, world=risk, world_cue=cue)
    ready, sensed = learned.inspect_next(life, alternate.after, alternate.payment, current.offer, following.phase)
    after_world = loop.step(life, ready, sensed, following.phase, booked, eligible)
    paired = following, after_world
    from_first = mask & following.payment['bought']
    from_second = mask & after_world.payment['bought']
    returned = world.returned_record(life, loop, following, from_first, eligible)
    returned |= world.returned_record(life, loop, after_world, from_second, eligible)
    assert returned[mask].all()
    return [{'phase': phase, 'assessment_delta': float(np.abs(risk[i] - current.assessment[i]).max()),
             'world_weight': [r.payment['world_weight'][i].tolist() for r in (current, alternate)],
             'world_choice': [int(r.payment['world_choice'][i]) for r in (current, alternate)],
             'actuator': [float(r.payment['command'][i]) for r in (current, alternate)],
             'paid_work': [int(r.payment['choice'][i]) for r in (current, alternate)],
             'earned': [int(r.payment['earned_token'][i]) for r in (current, alternate)],
             'next_balance': [int(r.offer['balance'][i]) for r in paired],
             'next_work': [int(r.payment['choice'][i]) for r in paired],
             'next_probe_lane': [int(r.payment['address'][i]) if r.payment['bought'][i] else None for r in paired]}
            for i in np.flatnonzero(mask)]


def replay(spec, outcome):
    args, _, options, parts = study.signed.prepare(*spec[:-8])
    acquired, timed, evaluation, reliance, measured, _, _, stationary = spec[-8:]
    _, _, repair, _, motor = parts
    previous = coefficients(study.FILES.read_file(reliance['archive']), 'fit', ('ASSESS',))['ASSESS']
    controller = study.Controller(study.previous.prior_heads(timed), study.previous.recurring.fitted(acquired),
                                  study.reliance.inherited_heads(evaluation), previous, repair, motor)
    memory = study.FILES.read_file(measured['archive'])
    monitor = (coefficients(memory, 'risk', study.evaluator.HEADS), coefficients(memory, 'risk', ('TAGGED',))['TAGGED'])
    policy = coefficients(study.FILES.read_file(stationary['archive']), 'fit', ('ASSESS', 'MOTOR'))
    foundation = StationaryAssessment(controller, monitor, policy['ASSESS'], policy['MOTOR'], 'ASSESS')
    tape = study.FILES.read_file(outcome['archive'])
    heads = coefficients(tape, 'fit', ('ASSESS', 'DIRECT'))
    cases = []
    for law, shifted in study.relay.LAWS:
        for mode in study.signed.parent.MODES:
            prefix = f'{law}_{mode}_'
            offsets = tape[prefix + 'offset']
            for arm, fitted in heads.items():
                loop = SharedWorldReliance(foundation, fitted, arm)
                for phase in world.DECISIONS:
                    base = f'{prefix}{arm}_{phase}_'
                    data = {k[len(base):]: v for k, v in tape.items() if k.startswith(base)}
                    selected = data['feedback']
                    wanted = np.unique(offsets[selected]).tolist()
                    starts = {offset: int(np.searchsorted(offsets, offset)) for offset in wanted}
                    for life in samples(args, shifted, wanted, *options, last_phase=20):
                        offset = int(life.initial.tape['offset'][0])
                        first = starts[offset]
                        starts[offset] += life.initial.size
                        batch = slice(first, starts[offset])
                        if selected[batch].any():
                            local = {k: v[batch] for k, v in data.items()}
                            cases.extend({'seed': args[0], 'law': law, 'booking': mode, 'arm': arm, 'offset': offset, **result}
                                         for result in case(life, loop, parts, mode, phase, selected[batch], local))
    return cases


def main():
    found = {r['seed']: r for r in read_runs(world.OUT)}
    cases = []
    for spec in world.inputs():
        row = found[spec[1]['seed']]
        expected = sum(cell[arm]['feedback'] for law in row['result'].values() for cell in law.values() for arm in world.ARMS)
        if expected:
            actual = replay(spec, row)
            if len(actual) != expected:
                raise ValueError('The acquired return count did not reproduce')
            cases.extend(actual)
    print(json.dumps(cases, indent=2))


if __name__ == '__main__':
    main()
