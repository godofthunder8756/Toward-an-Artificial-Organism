"""Test where a purchased protection pulse should go in a recurrent carrier."""

from pathlib import Path
from statistics import median
from unittest.mock import patch

import numpy as np

from audit_p7aw_earnings_continuation import coefficients
from audit_p7bg_earned_trace import foundation_for, next_offer
from live_paid_witness_protection import samples
from live_shared_world_reliance import SharedWorldReliance, world_read
from live_stationary_paid_assessment import StationaryAssessment
import run_p7bi_earned_reserve_preflight as reserve
from tools.engineering_run import run


previous = reserve.previous
world, upkeep, study = previous.world, previous.upkeep, previous.study
OUT = Path('p7bj_paid_witness_protection/discovery')
SOURCES = ('../docs/P7BJ_PAID_WITNESS_PROTECTION_PROTOCOL.md', 'run_p7bj_paid_witness_protection.py',
           'live_paid_witness_protection.py', 'test_p7bj_paid_witness_protection.py', str(reserve.OUT / 'raw.json'), *reserve.SOURCES)
ARMS = ('WITNESS', 'DUMMY', 'DATA')
SCHEDULED, ACQUIRED = range(6900, 6906), range(6910, 6968)
TARGET = 44
COUNTS = ('carried', 'supported', 'paired', 'risk', 'action', 'earned', 'bank', 'original_probe',
          'alternate_probe', 'initial_wire', 'initial_motor', 'three_consumers', 'renewed_wiring',
          'address_return', 'timing_return', 'strict_address', 'strict_timing', 'protection_risk',
          'protection_action', 'protection_probe', 'protection_address', 'protection_timing')
PATHS = ('action', 'earned', 'original_probe', 'address_return', 'timing_return', 'strict_address', 'strict_timing',
         'protection_address', 'protection_timing')


def hold_write(life, cut):
    update = life.update_witness

    def retained(carrier, payment, path):
        return update(carrier, payment | {'bought': payment['bought'] & ~cut}, path)

    return retained


def cut_intake(life, controller, parts, context, booked, eligible):
    original, booking, _, ordinary, _ = parts
    step = study.shared.step

    def alternative(carrier, state, phase, work, *args, **kwargs):
        if phase != 9:
            return step(carrier, state, phase, work, *args, **kwargs)
        with patch.object(life, 'update_witness', hold_write(life, eligible)):
            return step(carrier, state, phase, work, *args, **kwargs)

    with patch.object(study.shared, 'step', alternative):
        after, _, same_booked, bought, _ = controller.before_decision(life, original, booking, ordinary, context)
    np.testing.assert_array_equal(same_booked, booked)
    np.testing.assert_array_equal(bought[eligible], True)
    return life.read_witness(life.age(after, upkeep.PHASES[0]))


def source_after(life, loop, frame, donor, source, support, eligible):
    fresh = eligible & frame.payment['bought']
    current = life.read_witness(frame.state)
    held = life.write_witness(frame.state, np.where(eligible & ~fresh, donor, current))
    with world_read(frame.offer['earlier'], frame.payment['world_weight'], eligible), \
            patch.object(life, 'update_witness', hold_write(life, fresh)):
        later, control = upkeep.replay_work(life, loop.controller, frame, held, eligible)
    fields = ('choice', 'command', 'bought', 'raw', 'input_adc', 'earned_token', 'next_balance', 'witness_protected')
    study.signed.check_same(frame.payment, control, fields, 'The record intervention changed fixed work or earnings')
    witness = life.read_witness(life.age(later, frame.phase + 1))
    renewed = np.where(fresh, frame.phase, source)
    protection = np.where(fresh, False, support | frame.payment['witness_protected'])
    return witness, renewed, protection


def without_protection(life, loop, frame, donor, protected, remains, eligible):
    actual = life.read_witness(life.age(frame.after, frame.phase + 1))
    if not remains.any():
        return actual
    shadow = np.where(protected & ~frame.payment['bought'], donor, life.read_witness(frame.state))
    held = life.write_witness(frame.state, shadow)
    with world_read(frame.offer['earlier'], frame.payment['world_weight'], eligible), patch.object(life, 'protection', 'DUMMY'):
        after, payment = upkeep.replay_work(life, loop.controller, frame, held, eligible)
    fields = ('choice', 'command', 'bought', 'raw', 'input_adc', 'earned_token', 'next_balance')
    study.signed.check_same(frame.payment, payment, fields, 'Diverting witness protection changed contemporaneous work')
    return np.where(remains, life.read_witness(life.age(after, frame.phase + 1)), actual)


def earned_probe(life, loop, current, alternate, later, booked, eligible, earned):
    ready, quote = next_offer(life, alternate)
    other = loop.step(life, ready, quote, current.phase + 1, booked, eligible)
    balances = later.offer['balance'], other.offer['balance']
    choices = later.payment['choice'], other.payment['choice']
    crossed = (world.choice_at_balance(loop, other, balances[0], booked, eligible),
               world.choice_at_balance(loop, later, balances[1], booked, eligible))
    bank = world.bank_mediates(earned, *balances, *choices, *crossed)
    permits = bank & (later.payment['bought'] != other.payment['bought'])
    advantage = current.payment['earned_token'] > alternate.payment['earned_token']
    original = world.returned_record(life, loop, later, permits & later.payment['bought'] & advantage, eligible)
    opposite = world.returned_record(life, loop, other, permits & other.payment['bought'] & ~advantage, eligible)
    return bank, original, opposite


def protection_path(life, loop, current, later, booked, eligible, unprotected, supported):
    empty = np.zeros_like(eligible)
    if not supported.any():
        return empty, empty, empty
    witness = life.read_witness(current.state)
    held = life.write_witness(current.state, np.where(supported, unprotected, witness))
    (_, cut), paired = upkeep.paired_read(life, (current.state, held), current.phase, current.offer['elapsed'])
    estimate = loop.assess(cut)
    use = supported & paired & study.changed_risk(current.assessment, estimate)
    if not use.any():
        return use, empty, empty
    risk = np.where(use[:, None, None], estimate, current.assessment)
    cue = current.offer | {'witness': np.where(use, cut['witness'], current.offer['witness'])}
    alternative = loop.step(life, current.state, current.offer, current.phase, booked, eligible, world=risk, world_cue=cue)
    fields = ('choice', 'command', 'world_options', 'world_raw', 'world_risk', 'in_bank', 'actual', 'routed')
    study.signed.check_same(current.payment, alternative.payment, fields, 'The protection contrast changed maintenance')
    action = use & study.shared.differs(current.payment, alternative.payment, 'world_choice')
    action &= study.shared.differs(current.payment, alternative.payment, 'actions')
    earned = action & (current.payment['earned_token'] > alternative.payment['earned_token'])
    if not earned.any():
        return use, action, empty
    _, paid, _ = earned_probe(life, loop, current, alternative, later, booked, eligible, earned)
    return use, action, paid


def feedback(life, loop, history, index, booked, eligible, donor, source, protected, unprotected):
    current, later = history[index:index + 2]
    phase = current.phase
    carried = eligible & (source >= 9)
    result = dict.fromkeys(COUNTS, np.zeros_like(eligible))
    result.update(carried=carried, supported=carried & protected, source=source)
    if not carried.any():
        return result
    intact = life.read_witness(current.state)
    held = life.write_witness(current.state, np.where(carried, donor, intact))
    rescue = life.write_witness(held, intact)
    (_, cut, restored), paired = upkeep.paired_read(life, (current.state, held, rescue), phase, current.offer['elapsed'])
    risk = loop.assess(cut)
    np.testing.assert_allclose(loop.assess(restored), current.assessment, rtol=0., atol=4e-6)
    paired &= carried
    use = paired & study.changed_risk(current.assessment, risk)
    result.update(paired=paired, risk=use)
    if not use.any():
        return result
    call = (life, current.state, current.offer, phase, booked, eligible)
    changed_risk = np.where(use[:, None, None], risk, current.assessment)
    cue = current.offer | {'witness': np.where(use, cut['witness'], current.offer['witness'])}
    restored_cue = current.offer | {'witness': np.where(use, restored['witness'], current.offer['witness'])}
    back = loop.step(*call, world=loop.assess(restored), world_cue=restored_cue).payment
    study.signed.check_same(current.payment, back, ('choice', 'command', 'world_weight', 'world_choice', 'earned_token'),
                            'Restoring the carried record did not recover the original decisions')
    altered = loop.step(*call, world=changed_risk, world_cue=cue)
    fixed = ('choice', 'command', 'world_options', 'world_raw', 'world_risk', 'in_bank', 'actual', 'routed', 'witness_protected')
    study.signed.check_same(current.payment, altered.payment, fixed, 'The world-only cut changed maintenance')
    first, other = current.payment, altered.payment
    action = use & study.shared.differs(first, other, 'world_choice') & study.shared.differs(first, other, 'actions')
    earned = action & study.shared.differs(first, other, 'earned_token')
    result.update(action=action, earned=earned)
    if not action.any():
        return result
    read = current.payment['world_weight']
    motor = loop.step(*call, motor=changed_risk, override_weights=read).payment
    wire = loop.step(*call, cue=cue, pulse=first['command'], override_weights=read).payment
    study.signed.check_same(first, motor, ('choice', 'spent', 'full_write', 'input_adc', 'in_bank'),
                            'The motor-only reading changed paid work')
    np.testing.assert_array_equal(first['command'][eligible], wire['command'][eligible])
    motor_hit = action & study.shared.differs(first, motor, 'command')
    errors = [np.abs(r['actual'] - r['target']) > .18 for r in (first, motor)]
    motor_hit &= (errors[0] != errors[1]).any(1)
    left = study.shared.LEFT
    wire_hit = action & ((first['choice'] >= left) != (wire['choice'] >= left))
    joint = wire_hit & motor_hit
    result.update(initial_wire=wire_hit, initial_motor=motor_hit, three_consumers=joint)
    if not earned.any():
        return result

    bank, original, opposite = earned_probe(life, loop, current, altered, later, booked, eligible, earned)
    returned = previous.received(life, loop, history, phase, original, booked, eligible)
    second_motor = joint & returned['motor_error']
    support_risk, support_action, support_probe = protection_path(life, loop, current, later, booked, eligible,
                                                                unprotected, protected & earned)
    return result | {'bank': bank, 'original_probe': original, 'alternate_probe': opposite,
                     'renewed_wiring': returned['wire'], 'address_return': returned['address'],
                     'timing_return': returned['observed'], 'strict_address': second_motor & returned['address'],
                     'strict_timing': second_motor & returned['observed'], 'protection_risk': support_risk,
                     'protection_action': support_action, 'protection_probe': original & support_probe,
                     'protection_address': support_probe & returned['address'],
                     'protection_timing': support_probe & returned['observed']}


def evaluate(life, context, parts, loop):
    state, quote, booked, eligible = upkeep.intake(life, parts, loop.controller, context)
    initial = cut_intake(life, loop.controller, parts, context, booked, eligible) if eligible.any() else life.read_witness(state)
    data = {'eligible': eligible, 'booked': booked}
    life.eligible = eligible
    for arm in ARMS:
        life.protection = arm
        history = loop.rollout(life, state, quote, booked, eligible, upkeep.PHASES)
        donor, origin, protected = initial, np.where(eligible, 9, -1), np.zeros_like(eligible)
        unprotected = life.read_witness(state)
        for index, frame in enumerate(history[:7]):
            if index:
                observed = feedback(life, loop, history, index, booked, eligible, donor, origin, protected, unprotected)
                data.update({f'{arm}_{frame.phase}_{k}': v for k, v in observed.items()})
            if eligible.any() and index < 6:
                donor, origin, remains = source_after(life, loop, frame, donor, origin, protected, eligible)
                if arm == 'WITNESS':
                    unprotected = without_protection(life, loop, frame, unprotected, protected, remains, eligible)
                protected = remains
        for key in ('utility', 'earned_token', 'spent', 'witness_protected'):
            data[f'{arm}_{key}'] = sum(frame.payment[key].astype(float) for frame in history)
        data[f'{arm}_loss'] = study.acquired.value(tuple(frame.payment for frame in history))
    life.protection = 'DATA'
    return data


def assess(data):
    eligible = data['eligible']
    count = int(eligible.sum())
    result = {'eligible': count}
    for arm in ARMS:
        events = {k: np.stack([data[f'{arm}_{phase}_{k}'] for phase in previous.previous.DECISIONS]) & eligible for k in COUNTS}
        ages = np.stack([phase - data[f'{arm}_{phase}_source'] for phase in previous.previous.DECISIONS])
        whole = {k: int(v.sum()) for k, v in events.items()}
        delayed = {k: int((v & (ages >= 2)).sum()) for k, v in events.items()}
        passed = {k: count >= 35 and bool((events[k] & (ages >= 2)).any()) for k in PATHS}
        averages = {k: float(data[f'{arm}_{k}'][eligible].mean()) if count else 0.
                    for k in ('utility', 'earned_token', 'spent', 'witness_protected', 'loss')}
        result[arm] = {'all': whole, 'delayed': delayed, 'passes': passed, **averages}
    return result


def job(spec, world_fit, body_fit, directory=None):
    args, options, parts, foundation = foundation_for(spec, world_fit)
    if body_fit['lineage'] != world_fit['lineage']:
        raise ValueError('The inherited world and body policies belong to different carriers')
    work = coefficients(study.FILES.read_file(body_fit['archive']), 'fit', ('IMMEDIATE',))['IMMEDIATE']
    reader = coefficients(study.FILES.read_file(world_fit['archive']), 'fit', ('LONG',))['LONG']
    body = StationaryAssessment(foundation.controller, foundation.monitor, work, foundation.repair_model, 'DIRECT')
    loop = SharedWorldReliance(body, reader, 'ASSESS')
    row = {'seed': args[0], 'lineage': world_fit['lineage'], 'result': {}}
    archive = {}
    for law, shifted in study.relay.LAWS:
        row['result'][law] = {}
        for context in study.signed.parent.MODES:
            natural = context == 'ACQUIRED'
            lives = samples(args, shifted, ACQUIRED if natural else SCHEDULED, *options, last_phase=21)

            def score(life):
                data = evaluate(life, context, parts, loop)
                return data, data['eligible']

            sections = list(previous.learned.plan.sampling.sample_until(lives, score, TARGET if natural else np.inf))
            data = study.relay.live.early.concatenate(sections)
            row['result'][law][context] = assess(data) | {'offsets': len(np.unique(data['offset']))}
            archive.update({f'{law}_{context}_{k}': v for k, v in data.items()})
            print(f'{args[0]} {law} {context}: {row["result"][law][context]["eligible"]} eligible lives', flush=True)
    if directory is not None:
        row['archive'] = study.FILES.save_file(directory, args[0], 'paid_witness_protection', archive)
    return row, archive


def report(rows):
    lines = ['# P7bj paid protection of a physical reliability record', '', f'Audited {len(rows)} substrates.', '']
    for law, _ in study.relay.LAWS:
        for context in study.signed.parent.MODES:
            cells = [r['result'][law][context] for r in rows]
            lines += [f'## {law} {context}', '', f'Eligible lives {sum(r["eligible"] for r in cells)}.', '']
            for arm in ARMS:
                arms = [r[arm] for r in cells]
                lines += [f'### {arm}', '', '| Link | All offers | Older records |', '| --- | ---: | ---: |',
                          *(f'| {key} | {sum(r["all"][key] for r in arms)} | {sum(r["delayed"][key] for r in arms)} |' for key in COUNTS), '',
                          *(f'{key} on {sum(r["passes"][key] for r in arms)}/{len(arms)} substrates with older records.' for key in PATHS), '',
                          *(f'{key} {median(r[key] for r in arms):.6f}.' for key in ('utility', 'earned_token', 'spent', 'witness_protected', 'loss')), '']
    return '\n'.join(lines)


if __name__ == '__main__':
    run('run_p7bj_paid_witness_protection', OUT, SOURCES, reserve.inputs, job, report, study.FILES.read_file, __doc__)
