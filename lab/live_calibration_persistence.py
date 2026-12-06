"""Paired development check of paid writes sustaining the integrated calibration."""

import json

import numpy as np

import run_p7ar_joint_probe_policy as joint


shared, signed, acquired, recurring = joint.shared, joint.signed, joint.acquired, joint.recurring


def blank_writes(life, states):
    """Carry just the no-renewal record through the original loss and aging operation."""
    record = life.read_store(states[0])
    history = [record]
    for phase, factual in zip(joint.PHASES[1:], states[1:], strict=True):
        carrier = factual | {'state': acquired.routed.write(factual['state'], life.storage, record)}
        record = life.read_store(life.age(carrier, phase))
        history.append(record)
    return history


def finale(life, state, repair, motor, choice, record=None):
    phase = joint.PHASES[-1]
    funded, payment = shared.fund(life, state, phase, choice)
    if record is not None:
        delivered = acquired.routed.write(funded['state'], life.storage, record)
        funded = funded | {'state': delivered}
        payment = payment | {'delivered': record[:, :2], 'full_write': record}
    finish, result = shared.world.world_step(life, funded, phase, payment, repair, motor)
    signed.continuation.balance_check(state, finish, [result])
    return result


def verify_example():
    rows = json.loads((joint.OUT / 'raw.json').read_text(encoding='utf-8'))['runs']
    for index, shifted in ((0, False), (-1, True)):
        *lineage, clock_source = recurring.inputs()[index]
        args, code, options, inputs = signed.prepare(*lineage)
        original, booking, repair, ordinary, motor = inputs
        current = rows[index]
        if current['seed'] != args[0] or current['lineage'] != code:
            raise ValueError('The persistence check used a different fitted carrier')
        tape = joint.FILES.read_file(current['archive'])
        fit = {phase: {name: {k: tape[f'fit_{phase}_{name}_{k}'] for k in ('center', 'scale', 'weights', 'mean')}
                       for name in joint.MODELS} for phase in joint.PHASES}
        clock = recurring.fitted(clock_source)
        counts = np.zeros(4, dtype=int)
        traces = []
        for life in recurring.samples(args, shifted, [4954, 4955], *options):
            initial, booked = acquired.start_life(life, original, booking, repair, ordinary, motor, 'SCHEDULED')
            factual, states = joint.rollout(life, initial, joint.PHASES, booked, 'SIGNED', fit, clock, repair, motor)
            affected = booked & np.stack([r['bought'] for r in factual], axis=1).any(1)
            former = blank_writes(life, states)
            last = factual[-1]
            absent = np.where(affected[:, None], former[-1], last['full_write'])
            cut = finale(life, states[-1], repair, motor, last['choice'], absent)
            restored = finale(life, states[-1], repair, motor, last['choice'], last['full_write'])
            pair = ('choice', 'purchase', 'raw', 'routed', 'bought', 'address', 'adc', 'in_bank', 'world_options')
            signed.check_same(cut, last, pair, 'Halting calibration writes changed paid work or the primary repair input')
            signed.check_same(restored, last, (*pair, 'command', 'world_choice', 'actions', 'registered', 'earned_token'),
                              'Restoring the measured record failed to recover its live uses')
            counts += [int(affected.sum()), int(shared.differs(cut, last, 'command').sum()),
                       int(shared.differs(cut, last, 'actions').sum()), int(shared.differs(cut, last, 'registered').sum())]
            intact_norm = np.column_stack([np.linalg.norm(row['full_write'][affected], axis=1) for row in factual])
            no_write_norm = np.column_stack([np.linalg.norm(record[affected], axis=1) for record in former])
            traces.append(np.stack((intact_norm, no_write_norm), axis=2))
        if not counts[0]:
            raise ValueError('Persistence check reached no genuinely paid writes')
        print(f'{args[0]}, shifted={shifted}: cases, commands, actions, error patterns {counts.tolist()}')
        print('Mean intact and no-write calibration norms by round:', np.concatenate(traces).mean(0).round(6).tolist())


if __name__ == '__main__':
    verify_example()
