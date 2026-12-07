"""Test the shared estimate through a separate world decision, earnings and renewal."""

from pathlib import Path
from statistics import median
from unittest.mock import patch

import numpy as np

from audit_p7aw_earnings_continuation import coefficients, read_runs
from live_continuing_addressed_reliability import samples
from live_paid_assessment_loop import learned, study
from live_shared_world_reliance import SharedWorldReliance, WEIGHTS, characteristics, world_read
from live_stationary_paid_assessment import StationaryAssessment, allocator_features
import run_p7be_stationary_spending_and_repair as upkeep
from tools.engineering_run import run


OUT = Path('p7bf_shared_estimate_world_earnings/discovery')
SOURCES = ('../docs/P7BF_SHARED_ESTIMATE_WORLD_EARNINGS_PROTOCOL.md', 'run_p7bf_shared_estimate_world_earnings.py',
           'test_p7bf_shared_estimate_world_earnings.py', 'live_shared_world_reliance.py', str(upkeep.OUT / 'raw.json'),
           *upkeep.SOURCES)
DEVELOP, SCHEDULED, ACQUIRED = range(6610, 6617), range(6620, 6628), range(6630, 6688)
TARGET = 52
ARMS = ('ASSESS', 'DIRECT', 'FIXED')
PHASES, DECISIONS = range(10, 20), range(11, 18)
COUNTS = ('source', 'paired', 'risk', 'read', 'action', 'earned', 'mediated', 'probe', 'feedback',
          'allocator', 'motor', 'motor_error', 'three', 'joint_feedback')


def inputs():
    fitted = {row['seed']: row for row in read_runs(upkeep.OUT)}
    return [(*spec, fitted[spec[1]['seed']]) for spec in upkeep.inputs()]


def train(lives, parts, baseline):
    batches = []
    driver = SharedWorldReliance(baseline, None, 'FIXED')
    for life in lives:
        state, offer, booked, eligible = upkeep.intake(life, parts, baseline.controller, learned.development_context(life))
        if not eligible.any():
            continue
        history = driver.rollout(life, state, offer, booked, eligible, range(10, 16))
        for frame in history[::2]:
            scores = []
            for weight in WEIGHTS:
                override = np.broadcast_to(weight, frame.offer['earlier'].shape)
                with world_read(frame.offer['earlier'], override, eligible):
                    _, outcome = upkeep.replay_work(life, baseline.controller, frame, frame.state, eligible)
                scores.append(outcome['utility'])
            features = {arm: characteristics(frame.offer, frame.assessment, arm)[eligible] for arm in ARMS[:-1]}
            batches.append(features | {'utility': np.column_stack(scores)[eligible]})
    data = study.relay.live.early.concatenate(batches)
    gains = data['utility'][:, 1:] - data['utility'][:, :1]
    return {arm: study.chain.study.ridge(data[arm], gains) for arm in ARMS[:-1]}, data


def no_write(life, loop, frame, selected, eligible):
    ordinary = life.update_witness

    def suppress(carrier, payment, path):
        return ordinary(carrier, payment | {'bought': payment['bought'] & ~selected}, path)

    with (world_read(frame.offer['earlier'], frame.payment['world_weight'], eligible),
          patch.object(life, 'update_witness', suppress)):
        after, trace = upkeep.replay_work(life, loop.controller, frame, frame.state, eligible)
    fixed = ('purchase', 'in_bank', 'command', 'choice', 'world_choice', 'earned_token', 'next_balance', 'raw', 'input_adc')
    study.signed.check_same(frame.payment, trace, fixed, 'Holding the paid witness altered contemporaneous work, behavior or earnings')
    return after


def replace_witness(life, loop, previous, current, use, eligible):
    held = no_write(life, loop, previous, use, eligible)
    state, _ = learned.inspect_next(life, held, previous.payment, previous.offer, previous.phase + 1)
    stored = life.read_witness(current.state)
    donor = np.where(use, life.read_witness(state), stored)
    cut = life.write_witness(current.state, donor)
    restored = life.write_witness(cut, stored)
    (actual, altered, recovered), valid = upkeep.paired_read(life, (current.state, cut, restored), current.phase, current.offer['elapsed'])
    real, substitute, rescue = [loop.assess(q) for q in (actual, altered, recovered)]
    np.testing.assert_allclose(real, current.assessment, rtol=0., atol=4e-6)
    valid &= (np.abs(rescue - current.assessment) < 4e-6).all(axis=(1, 2))
    return use & valid, substitute, altered['witness'], rescue, recovered['witness']


def choice_at_balance(loop, frame, balance, booked, eligible):
    quote = frame.offer | {'balance': balance}
    base = loop.foundation
    values = study.predict(allocator_features(quote, frame.assessment, frame.phase, base.arm), base.allocator)
    work = study.joint.best(values, quote, booked)
    return np.where(eligible, work, base.controller.inherited(quote, booked, frame.phase))


def bank_mediates(earned, bank, alternate_bank, first, second, rescue, exchange):
    return earned & (bank != alternate_bank) & (first != second) & (first == rescue) & (second == exchange)


def returned_record(life, loop, frame, mask, eligible):
    if not mask.any():
        return mask
    after_cut = no_write(life, loop, frame, mask, eligible)
    phase = frame.phase + 1
    actual, alternate = [life.age(v, phase) for v in (frame.after, after_cut)]
    factual_record = life.read_witness(actual)
    match = np.where(mask, life.read_witness(alternate), factual_record)
    transplanted = life.write_witness(actual, match)
    elapsed = np.where(frame.payment['bought'], 1, frame.offer['elapsed'] + 1)
    (offer, removed), paired = upkeep.paired_read(life, (actual, transplanted), phase, elapsed)
    return mask & paired & study.changed_risk(loop.assess(offer), loop.assess(removed))


def trace(life, loop, previous, current, following, booked, eligible):
    paid = eligible & previous.payment['bought']
    output = {key: np.zeros(len(eligible), dtype=bool) for key in COUNTS}
    output.update(source=paid, actual_work=current.payment['choice'], other_work=current.payment['choice'],
                  first_earned=current.payment['earned_token'], other_earned=current.payment['earned_token'],
                  follow_work=following.payment['choice'], other_follow_work=following.payment['choice'],
                  factual_probe=np.zeros(len(eligible), dtype=bool), actual_world=current.payment['world_choice'],
                  other_world=current.payment['world_choice'])
    if not paid.any():
        return output

    valid, substitute, witness, restored, restored_witness = replace_witness(life, loop, previous, current, paid, eligible)
    interest = valid & study.changed_risk(current.assessment, substitute)
    output.update(paired=valid, risk=interest)
    if not interest.any() or loop.arm == 'FIXED':
        return output

    signal = np.where(interest[:, None, None], substitute, current.assessment)
    cue = current.offer | {'witness': np.where(interest, witness, current.offer['witness'])}
    again = np.where(interest[:, None, None], restored, current.assessment)
    restored_cue = current.offer | {'witness': np.where(interest, restored_witness, current.offer['witness'])}
    same_offer = life, current.state, current.offer, current.phase, booked, eligible
    rescue = loop.step(*same_offer, world=again, world_cue=restored_cue).payment
    study.signed.check_same(current.payment, rescue, ('choice', 'world_weight', 'world_choice', 'earned_token', 'next_balance'),
                            'Restoring the acquired witness failed to recover the world behavior')
    variant = loop.step(*same_offer, world=signal, world_cue=cue)
    original, altered = current.payment, variant.payment
    fixed = ('choice', 'purchase', 'world_options', 'world_raw', 'world_risk', 'command', 'actual', 'routed', 'in_bank')
    study.signed.check_same(original, altered, fixed, 'The world-only estimate altered repair, paid work or the available world actions')
    read = interest & (np.abs(original['world_input'] - altered['world_input']) > 1e-6).any(1)
    action = read & study.shared.differs(original, altered, 'world_choice') & study.shared.differs(original, altered, 'actions')
    earned = action & study.shared.differs(original, altered, 'earned_token')
    output.update(read=read, action=action, earned=earned, other_earned=altered['earned_token'], other_world=altered['world_choice'])
    if not action.any():
        return output

    weight = current.payment['world_weight']
    motor_only = loop.step(*same_offer, motor=signal, override_weights=weight).payment
    allocator_only = loop.step(*same_offer, router=signal, pulse=current.payment['command'], override_weights=weight).payment
    study.signed.check_same(original, motor_only, ('choice', 'spent', 'full_write', 'input_adc', 'in_bank'),
                            'The motor-only estimate changed the paid action')
    np.testing.assert_array_equal(original['command'][eligible], allocator_only['command'][eligible])
    motor_changed = action & study.shared.differs(original, motor_only, 'command')
    first_error, second_error = [np.abs(r['actual'] - r['target']) > .18 for r in (original, motor_only)]
    motor_error = motor_changed & (first_error != second_error).any(1)
    allocation = action & study.shared.differs(original, allocator_only, 'choice')
    output.update(allocator=allocation, motor=motor_changed, motor_error=motor_error, three=action & motor_error & allocation,
                  other_work=allocator_only['choice'])
    if not earned.any():
        return output

    phase = current.phase + 1
    ready, quote = learned.inspect_next(life, variant.after, altered, current.offer, phase)
    later = loop.step(life, ready, quote, phase, booked, eligible)
    bank, alternate_bank = [r.offer['balance'] for r in (following, later)]
    a, b = [r.payment['choice'] for r in (following, later)]
    rescue_bank = choice_at_balance(loop, later, bank, booked, eligible)
    substitute_bank = choice_at_balance(loop, following, alternate_bank, booked, eligible)
    mediated = bank_mediates(earned, bank, alternate_bank, a, b, rescue_bank, substitute_bank)
    probes = mediated & (following.payment['bought'] != later.payment['bought'])
    actual_bought = probes & following.payment['bought']
    factual = returned_record(life, loop, following, actual_bought, eligible)
    alternate = returned_record(life, loop, later, probes & later.payment['bought'], eligible)
    feedback = factual | alternate
    return output | {'mediated': mediated, 'probe': probes, 'feedback': feedback, 'factual_probe': factual,
                     'joint_feedback': feedback & output['three'], 'other_follow_work': b}


def evaluate(life, parts, foundation, fits, context):
    state, quote, booked, eligible = upkeep.intake(life, parts, foundation.controller, context)
    output = {'eligible': eligible, 'booked': booked}
    for arm in ARMS:
        loop = SharedWorldReliance(foundation, fits.get(arm), arm)
        history = loop.rollout(life, state, quote, booked, eligible, PHASES)
        events = []
        for phase in DECISIONS:
            i = phase - PHASES[0]
            row = trace(life, loop, *history[i - 1:i + 2], booked, eligible)
            events.append(row)
            output.update({f'{arm}_{phase}_{k}': v for k, v in row.items()})
        chains = [a['factual_probe'] & b['feedback'] for a, b in zip(events, events[2:])]
        output[f'{arm}_linked'] = np.logical_or.reduce(chains)
        for key, target in (('payoff', 'utility'), ('earned', 'earned_token'), ('cost', 'spent')):
            output[f'{arm}_{key}'] = sum(r.payment[target].astype(float) for r in history)
        output[f'{arm}_error'] = history[-1].payment['registered']
    return output


def assess(data):
    eligible = data['eligible']
    n = int(eligible.sum())
    rows = {'booked': int(data['booked'].sum()), 'eligible': n}
    for arm in ARMS:
        cells = {key: sum(int((eligible & data[f'{arm}_{phase}_{key}']).sum()) for phase in DECISIONS) for key in COUNTS}
        linked = int((eligible & data[f'{arm}_linked']).sum())
        metrics = {k: float(data[f'{arm}_{k}'][eligible].mean()) if n else 0. for k in ('payoff', 'earned', 'cost', 'error')}
        rows[arm] = cells | metrics | {'linked': linked, 'separate': n >= 35 and cells['action'] >= 3,
                                       'live_ledger': n >= 35 and cells['mediated'] >= 2, 'closes': n >= 35 and cells['feedback'] >= 1,
                                       'same_life': n >= 35 and cells['joint_feedback'] >= 1, 'repeats': n >= 35 and linked >= 1}
    gain = rows['ASSESS']['payoff'] - max(rows[arm]['payoff'] for arm in ARMS[1:])
    return rows | {'gain': gain, 'useful': n >= 45 and gain >= .01}


def job(bundle, upstream, inherited, witness, behavior, repair_spec, earlier, booking_spec, prior_study,
        calibration_spec, policy, aged, acquired, timed, evaluation, reliance, measured, trained, previous, stationary, directory=None):
    args, lineage, options, parts = study.signed.prepare(bundle, upstream, inherited, witness, behavior, repair_spec,
                                                         earlier, booking_spec, prior_study, calibration_spec, policy, aged)
    known = (acquired, timed, evaluation, reliance, measured, trained, previous, stationary)
    if any(r['seed'] != args[0] or r['lineage'] != lineage for r in known):
        raise ValueError('The world policy uses a different physical carrier from its prior decisions')
    _, _, repair, _, motor = parts
    inherited_motor = coefficients(study.FILES.read_file(reliance['archive']), 'fit', ('ASSESS',))['ASSESS']
    controller = study.Controller(study.previous.prior_heads(timed), study.previous.recurring.fitted(acquired),
                                  study.reliance.inherited_heads(evaluation), inherited_motor, repair, motor)
    measurement = study.FILES.read_file(measured['archive'])
    monitor = (coefficients(measurement, 'risk', study.evaluator.HEADS), coefficients(measurement, 'risk', ('TAGGED',))['TAGGED'])
    frozen = coefficients(study.FILES.read_file(stationary['archive']), 'fit', ('ASSESS', 'MOTOR'))
    foundation = StationaryAssessment(controller, monitor, frozen['ASSESS'], frozen['MOTOR'], 'ASSESS')
    fits, data = train(samples(args, False, DEVELOP, *options, last_phase=18), parts, foundation)
    archive = {f'dev_{k}': v for k, v in data.items()}
    archive.update({f'fit_{arm}_{k}': v for arm, fit in fits.items() for k, v in fit.items()})
    row = {'seed': args[0], 'lineage': lineage, 'result': {}}
    for law, shifted in study.relay.LAWS:
        row['result'][law] = {}
        for context in study.signed.parent.MODES:
            natural = context == 'ACQUIRED'
            cohort = samples(args, shifted, ACQUIRED if natural else SCHEDULED, *options, last_phase=20)

            def score(life):
                tape = evaluate(life, parts, foundation, fits, context)
                return tape, tape['eligible']

            tapes = list(learned.plan.sampling.sample_until(cohort, score, TARGET if natural else np.inf))
            combined = study.relay.live.early.concatenate(tapes)
            row['result'][law][context] = assess(combined) | {'offsets': len(np.unique(combined['offset']))}
            archive.update({f'{law}_{context}_{k}': v for k, v in combined.items()})
            print(f'{args[0]} {law} {context}: {row["result"][law][context]["eligible"]} live world decisions', flush=True)
    if directory is not None:
        row['archive'] = study.FILES.save_file(directory, args[0], 'shared_estimate_world_earnings', archive)
    return row, archive


def report(rows):
    lines = ['# P7bf shared estimate from world choice to paid upkeep', '', f'Audited {len(rows)} substrates.', '']
    for law, _ in study.relay.LAWS:
        for context in study.signed.parent.MODES:
            cells = [r['result'][law][context] for r in rows]
            lines += [f'## {law} {context}', '', f'Eligible lives {sum(c["eligible"] for c in cells)}.', '',
                      f'Payoff comparison {sum(c["useful"] for c in cells)}/{len(cells)}.',
                      f'Median payoff difference {median(c["gain"] for c in cells):+.6f}.', '']
            for arm in ARMS:
                values = [c[arm] for c in cells]
                lines += [f'### {arm}', '', *(f'{k} {sum(c[k] for c in values)}/{len(values)}.' for k in
                          ('separate', 'live_ledger', 'closes', 'same_life', 'repeats')), '',
                          *(f'{k} {sum(c[k] for c in values)}.' for k in (*COUNTS, 'linked')), '',
                          *(f'{k} {median(c[k] for c in values):.6f}.' for k in ('payoff', 'earned', 'cost', 'error')), '']
    return '\n'.join(lines)


if __name__ == '__main__':
    run('run_p7bf_shared_estimate_world_earnings', OUT, SOURCES, inputs, job, report, study.FILES.read_file, __doc__)
