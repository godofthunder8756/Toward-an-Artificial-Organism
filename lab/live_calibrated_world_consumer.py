"""Let the inherited world policy read through the carrier's measured calibration."""

from unittest.mock import patch

import numpy as np

import run_p7ao_acquired_probe_routing as acquired


signed = acquired.signed


def world_step(life, funded, phase, purchase, repair, motor, *, world_record=None, motor_record=None,
               calibrated=True, separate=False):
    """Keep the repair input intact and give the separate world policy a calibrated read."""
    observation, reference = life.sense(funded, phase)
    own_record = observation['condition']
    calibration = own_record if world_record is None else np.asarray(world_record)
    motor_input = own_record if motor_record is None else np.asarray(motor_record)
    if calibration.shape != own_record.shape or motor_input.shape != own_record.shape:
        raise ValueError('Each consumer needs the same signed calibration shape as the carrier')
    motor_reading = signed.affine(observation['content'], motor_input)
    mapping = signed.world.base.evidence.mapping
    original_offer, original_execute = mapping.offer, mapping.execute
    captured = {}

    def world_offer(trial, state, gap, risk):
        previous = original_offer(trial, state, gap, risk)
        index = phase - signed.PHASES[0]
        primary = previous['content']
        physical_read = primary if separate else life.transfer(primary.clip(-signed.READ_LIMIT, signed.READ_LIMIT), index)
        decoded = signed.affine(physical_read, calibration) if calibrated and not separate else physical_read
        captured.update(world_raw=physical_read, world_read=decoded, world_risk=risk, world_options=previous['feasible'])
        return previous | {'content': decoded}

    def world_execute(trial, state, data, risk, fitted):
        result = original_execute(trial, state, data, risk, fitted)
        captured['world_choice'] = result['choice']
        return result

    with patch.object(mapping, 'offer', world_offer), patch.object(mapping, 'execute', world_execute):
        state, trace = signed.motor_step(life, funded, phase, purchase, observation, motor_reading, reference, repair, motor)
    if not captured:
        raise ValueError('The separate world action did not receive the physical sensor reading')
    return state, trace | captured


def verify_example():
    specs = signed.continuation.counterfactual.inputs()
    changed_actions = 0
    for spec, shifted in ((specs[0], False), (specs[-1], True)):
        args, _, settings, shared = signed.prepare(*spec)
        original, booking, repair, ordinary, motor = shared
        counts = np.zeros(5, dtype=int)
        for life in acquired.samples(args, shifted, [4948, 4949], *settings):
            aged, booked = acquired.start_life(life, original, booking, repair, ordinary, motor, 'SCHEDULED')
            first_offer, _ = acquired.observations(life, aged, 6)
            opposite = np.where(first_offer['port'] == 0, acquired.RIGHT, acquired.LEFT)
            choice = acquired.affordable(opposite, first_offer, booked)
            record_sources = []
            cut_choice = choice >= acquired.LEFT
            for intervention in ({}, {'cut': cut_choice}):
                earlier, current = acquired.purchase(life, aged, 6, choice, repair, motor, **intervention)
                later, probe = acquired.follow(life, earlier, 7, booked, repair, motor, probe=True)
                signed.continuation.balance_check(aged, later, [current, probe])
                record_sources.append((life.age(later, 8), current, probe))
            start, first, probe = record_sources[0]
            alternate, cut, other = record_sources[1]
            signed.check_same(first, cut, ('command', 'registered', 'earned_token', 'next_balance'),
                              'Changing the source port also changed the first repair')
            reached = probe['bought'] & other['bought'] & (probe['address'] != other['address'])
            original_record = life.sense(start, 8)[0]['condition']
            alternate_record = life.sense(alternate, 8)[0]['condition']
            shared_record = np.where(reached[:, None], alternate_record, original_record)
            untouched = np.full(len(booked), signed.cell.SAVE, dtype=np.int8)
            funded, purchase = life.calibrate(start, 8, untouched, 'AFFINE')
            intact, main = world_step(life, funded, 8, purchase, repair, motor)
            changed, intervention = world_step(life, funded, 8, purchase, repair, motor, world_record=shared_record)
            for final, trace in ((intact, main), (changed, intervention)):
                signed.continuation.balance_check(start, final, [trace])
            paired = ('raw', 'command', 'actual', 'purchase', 'spent', 'routed', 'world_raw', 'world_options', 'world_risk')
            signed.check_same(main, intervention, paired, 'The alternate world estimate altered the earlier repair or available options')
            actual_change = (main['actions'] != intervention['actions']).reshape(len(booked), -1).any(1)
            error_change = (main['registered'] != intervention['registered']).any(1)
            payment_change = main['earned_token'] != intervention['earned_token']
            if np.any((actual_change | error_change | payment_change) & ~reached):
                raise ValueError('The world-only calibration change affected an unpaired trial')
            counts += [int(reached.sum()), int(np.sum((np.abs(main['world_read'] - intervention['world_read']) > 1e-6).any(1))),
                       int(actual_change.sum()), int(error_change.sum()), int(payment_change.sum())]
        if counts[0] == 0:
            raise ValueError('The preflight did not reach any paired paid probes')
        names = ('paired_probe', 'world_read', 'world_action', 'data_error', 'payment')
        print(f'{args[0]}, shifted={shifted}: {dict(zip(names, counts.tolist(), strict=True))}')
        changed_actions += counts[2]
    if changed_actions == 0:
        raise ValueError('The preflight did not exercise the live world action')


if __name__ == '__main__':
    verify_example()
