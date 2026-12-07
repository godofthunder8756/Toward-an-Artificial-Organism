"""Learn continuous upkeep without assigning repair and renewal to different rounds."""

from pathlib import Path
from statistics import median
from unittest.mock import patch

import numpy as np

from audit_p7aw_earnings_continuation import coefficients, read_runs
from live_continuing_addressed_reliability import samples
from live_paid_assessment_loop import enact_motor, learned, motor_offer, study
from live_stationary_paid_assessment import StationaryAssessment, allocator_features, tagged
import run_p7bc_recurrent_paid_assessment as recurrent
import run_p7bd_horizon_credit_for_maintenance as delayed
from tools.engineering_run import run


OUT = Path('p7be_stationary_spending_and_repair/discovery')
SOURCES = ('../docs/P7BE_STATIONARY_SPENDING_AND_REPAIR_PROTOCOL.md', 'run_p7be_stationary_spending_and_repair.py',
           'test_p7be_stationary_spending_and_repair.py', 'live_stationary_paid_assessment.py',
           str(delayed.OUT / 'raw.json'), *delayed.SOURCES)
MOTOR_DEV, WORK_DEV = range(6520, 6527), range(6530, 6537)
SCHEDULED, ACQUIRED, TARGET = range(6540, 6548), range(6550, 6608), 52
ARMS = ('ASSESS', 'CLOCK', 'DIRECT')
PHASES, DECISIONS = range(10, 21), range(11, 19)
COUNTS = ('funded', 'carried', 'unpaired', 'estimate', 'wire', 'motor', 'motor_error', 'two_consumers', 'probes', 'returned', 'joint')
SUMMARY = ('renewed', 'independent', 'linked', 'repeated_joint')


def inputs():
    trained = {row['seed']: row for row in read_runs(delayed.OUT)}
    return [(*spec, trained[spec[1]['seed']]) for spec in recurrent.inputs()]


def intake(life, parts, controller, mode):
    state, quote, booked, eligible = learned.intake(life, parts, controller, mode)
    return state, quote | {'last_switch': np.zeros(len(booked), dtype=bool), 'last_probe': eligible}, booked, eligible


def development(lives, parts, bootstrap):
    for life in lives:
        state, offer, booked, eligible = intake(life, parts, bootstrap.controller, learned.development_context(life))
        if eligible.any():
            start = 10 + 3 * (int(life.initial.tape['offset'][0]) % 2)
            end = start + 3
            trajectory = bootstrap.rollout(life, state, offer, booked, eligible, range(10, end))
            for frame in trajectory[start - 10:]:
                yield life, frame, booked, eligible


def continuation(life, bootstrap, frame, after, trace, booked, eligible):
    phase = frame.phase + 1
    state, quote = learned.inspect_next(life, after, trace, frame.offer, phase)
    later = bootstrap.rollout(life, state, quote, booked, eligible, range(phase, phase + 2))
    return study.acquired.value((trace, *(row.payment for row in later)))


def fit_motor(lives, parts, bootstrap):
    controller, monitor = bootstrap.controller, bootstrap.monitor
    batches = []
    for life, frame, booked, eligible in development(lives, parts, bootstrap):
        random = learned.exploration(life, frame.phase + 140)
        work = study.joint.absolute(random.integers(len(learned.plan.OPERATIONS), size=len(booked)), frame.offer, booked)
        state, paid, quote = motor_offer(life, frame.state, frame.offer, frame.phase, work)
        assessment = tagged(monitor, frame.offer)
        features = learned.motor.features(quote, 'TAGGED', assessment, frame.offer)
        losses = []
        for pulse in learned.motor.COMMANDS:
            command = np.full(len(booked), pulse)
            after, trace = enact_motor(life, controller, frame.state, frame.phase, state, paid, command, eligible)
            losses.append(continuation(life, bootstrap, frame, after, trace, booked, eligible))
        batches.append({'features': features[eligible], 'loss': np.column_stack(losses)[eligible]})
    data = study.relay.live.early.concatenate(batches)
    return study.chain.study.ridge(data['features'], learned.plan.score_costs(data['loss'])), data


def fit_work(lives, parts, bootstrap, repair):
    controller, monitor = bootstrap.controller, bootstrap.monitor
    batches = []
    for life, frame, booked, eligible in development(lives, parts, bootstrap):
        use = eligible & (frame.offer['balance'] > 0)
        if not use.any():
            continue
        assessment = tagged(monitor, frame.offer)
        losses = []
        for operation in learned.plan.OPERATIONS:
            work = study.joint.absolute(operation, frame.offer, booked)
            state, paid, quote = motor_offer(life, frame.state, frame.offer, frame.phase, work)
            features = learned.motor.features(quote, 'TAGGED', assessment, frame.offer)
            pulse = learned.motor.pulse_choice(study.predict(features, repair))
            after, trace = enact_motor(life, controller, frame.state, frame.phase, state, paid, pulse, eligible)
            losses.append(continuation(life, bootstrap, frame, after, trace, booked, eligible))
        features = {arm: allocator_features(frame.offer, assessment, frame.phase, arm)[use] for arm in ARMS}
        batches.append(features | {'loss': np.column_stack(losses)[use]})
    data = study.relay.live.early.concatenate(batches)
    target = learned.plan.score_costs(data['loss'])
    return {arm: study.chain.study.ridge(data[arm], target) for arm in ARMS}, data


def replay_work(life, controller, frame, state, eligible):
    funded, payment = study.shared.fund(life, state, frame.phase, frame.payment['choice'])
    return enact_motor(life, controller, state, frame.phase, funded, payment, frame.payment['command'], eligible)


def suppress_record(life, controller, frame, state, suppress, eligible):
    ordinary = life.update_witness

    def retain(carrier, payment, path):
        return ordinary(carrier, payment | {'bought': payment['bought'] & ~suppress}, path)

    with patch.object(life, 'update_witness', retain):
        after, trace = replay_work(life, controller, frame, state, eligible)
    fields = ('bought', 'choice', 'spent', 'in_bank', 'routed', 'command', 'earned_token', 'next_balance', 'raw', 'input_adc')
    study.signed.check_same(frame.payment, trace, fields, 'Removing the record changed its funded purchase or immediate repair')
    return after


def older_record(life, policy, first, last, current, funded, eligible):
    from_last = funded & last.payment['bought']
    from_first = np.zeros(len(funded), dtype=bool) if first is None else funded & first.payment['bought'] & ~from_last
    origin = np.where(from_last, last.phase, np.where(from_first, last.phase - 1, -1))
    held = life.read_witness(current.state)
    if not (origin >= 0).any():
        return held, origin
    state = last.state
    if from_first.any():
        previous = suppress_record(life, policy.controller, first, first.state, from_first, eligible)
        earlier = life.read_witness(life.age(previous, last.phase))
        state = life.write_witness(state, np.where(from_first, earlier, life.read_witness(state)))
    retained = suppress_record(life, policy.controller, last, state, from_last, eligible)
    aged = life.read_witness(life.age(retained, current.phase))
    return np.where(origin >= 0, aged, held), origin


def paired_read(life, states, phase, elapsed):
    read = recurrent.paired_observations()
    offers = [read(life, state, phase, elapsed) for state in states]
    fixed = tuple(key for key in offers[0] if key != 'witness')
    n = len(elapsed)
    matched = np.ones(n, dtype=bool)
    for other in offers[1:]:
        for key in fixed:
            same = np.isclose(offers[0][key], other[key], rtol=0., atol=study.signed.PAIR_TOLERANCE)
            matched &= same.reshape(n, -1).all(1)
    return offers, matched


def confirmed_return(life, policy, factual, alternate, different, eligible):
    route = life.pilot[:, :1]
    project, write = study.acquired.routed.project, study.acquired.routed.write
    old, changed = [project(arm.state['state'], route).numpy() for arm in (factual, alternate)]
    wanted = np.where(different[:, None], old, changed)
    changed_state = write(alternate.state['state'], route, wanted)
    life.check_write(alternate.state['state'], changed_state, route, wanted)
    restored, trace = replay_work(life, policy.controller, alternate, alternate.state | {'state': changed_state}, eligible)
    np.testing.assert_array_equal(trace['address'][different], factual.payment['address'][different])
    study.signed.check_same(alternate.payment, trace, ('choice', 'spent', 'in_bank', 'command'),
                            'Matching the paid probe changed its cost or its commanded pulse')

    phase = factual.phase + 1
    fresh_state, alternate_state, restored_state = [life.age(s, phase) for s in (factual.after, alternate.after, restored)]
    fresh, other, matched = [life.read_witness(s) for s in (fresh_state, alternate_state, restored_state)]
    replaced = life.write_witness(alternate_state, np.where(different, matched, other))
    delay = np.where(alternate.payment['bought'], 1, alternate.offer['elapsed'] + 1)
    (original, substitution), paired = paired_read(life, (alternate_state, replaced), phase, delay)
    changed_assessment = study.changed_risk(policy.assess(original), policy.assess(substitution))
    agrees = (np.abs(fresh - matched) < 4e-6) & (np.abs(fresh - other) > .001) & (np.abs(matched - other) > .001)
    return different & paired & agrees & changed_assessment


def intervene(life, policy, history, index, booked, eligible):
    current = history[index]
    n = len(eligible)
    funded = eligible & (current.offer['balance'] > 0)
    origin_frame = history[index - 2] if index >= 2 else None
    donor, origin = older_record(life, policy, origin_frame, history[index - 1], current, funded, eligible)
    output = {key: np.zeros(n, dtype=bool) for key in COUNTS}
    output.update(funded=funded, carried=origin >= 0, source=origin, renewed_at=np.full(n, -1, dtype=np.int8),
                  wire_action=current.payment['choice'], pulse=current.payment['command'], bank=current.offer['balance'],
                  alternative_work=current.payment['choice'], alternative_pulse=current.payment['command'])
    if not output['carried'].any():
        return output
    stored = life.read_witness(current.state)
    cut = life.write_witness(current.state, donor)
    rescued = life.write_witness(cut, stored)
    (original, alternative, recovered), paired = paired_read(life, (current.state, cut, rescued), current.phase, current.offer['elapsed'])
    base, substitute, recovery = [policy.assess(q) for q in (original, alternative, recovered)]
    np.testing.assert_allclose(base, current.assessment, rtol=0., atol=4e-6)
    paired &= (np.abs(recovery - current.assessment) <= 4e-6).all(axis=(1, 2))
    output['unpaired'] = output['carried'] & ~paired
    moved = output['carried'] & paired & study.changed_risk(base, substitute)
    output['estimate'] = moved
    if not moved.any():
        return output

    decreased = np.where(moved[:, None, None], substitute, current.assessment)
    cue = current.offer | {'witness': np.where(moved, alternative['witness'], current.offer['witness'])}
    common = life, current.state, current.offer, current.phase, booked, eligible
    restored_estimate = np.where(moved[:, None, None], recovery, current.assessment)
    restored_cue = current.offer | {'witness': np.where(moved, recovered['witness'], current.offer['witness'])}
    restored_action = policy.step(*common, router=restored_estimate, cue=restored_cue, motor=restored_estimate).payment
    study.signed.check_same(current.payment, restored_action, ('choice', 'command', 'next_balance'),
                            'Restoring the physical record did not recover the original decisions')
    motor_only = policy.step(*common, motor=decreased).payment
    wire_only = policy.step(*common, router=decreased, cue=cue, pulse=current.payment['command'])
    study.signed.check_same(current.payment, motor_only, ('purchase', 'choice', 'routed', 'raw', 'input_adc', 'in_bank'),
                            'The independent motor reading changed the paid action')
    np.testing.assert_array_equal(current.payment['command'][eligible], wire_only.payment['command'][eligible])
    wiring = moved & ((current.payment['choice'] >= study.shared.LEFT) != (wire_only.payment['choice'] >= study.shared.LEFT))
    motor = moved & study.shared.differs(current.payment, motor_only, 'command')
    motor_error = motor & study.shared.differs(current.payment, motor_only, 'registered')
    output.update(wire=wiring, motor=motor, motor_error=motor_error, two_consumers=wiring & motor_error,
                  alternative_work=wire_only.payment['choice'], alternative_pulse=motor_only['command'])
    if not wiring.any():
        return output
    for factual in history[index + 1:index + 3]:
        state, offer = learned.inspect_next(life, wire_only.after, wire_only.payment, wire_only.offer, factual.phase)
        wire_only = policy.step(life, state, offer, factual.phase, booked, eligible)
        first, second = factual.payment, wire_only.payment
        pair = wiring & ~output['returned'] & first['bought'] & second['bought'] & (first['address'] != second['address'])
        output['probes'] |= pair
        if pair.any():
            verified = confirmed_return(life, policy, factual, wire_only, pair, eligible)
            output['returned'] |= verified
            output['renewed_at'][verified] = factual.phase
    output['joint'] = output['returned'] & motor_error
    return output


def chain_links(stages):
    found = {name: np.zeros_like(stages[0]['returned']) for name in SUMMARY}
    for index, (phase, later) in enumerate(zip(DECISIONS, stages, strict=True)):
        found['renewed'] |= later['returned']
        for first in stages[:index]:
            follow = first['returned'] & later['returned'] & (first['renewed_at'] < phase)
            found['independent'] |= follow
            found['linked'] |= follow & (later['source'] == first['renewed_at'])
            found['repeated_joint'] |= follow & first['joint'] & later['joint'] & (later['source'] == first['renewed_at'])
    return found


def evaluate(life, parts, controller, monitor, models, mode):
    state, quote, booked, eligible = intake(life, parts, controller, mode)
    output = {'eligible': eligible, 'booked': booked}
    repair, work = models
    for arm in ARMS:
        policy = StationaryAssessment(controller, monitor, work[arm], repair, arm)
        history = policy.rollout(life, state, quote, booked, eligible, PHASES)
        stages = [intervene(life, policy, history, phase - PHASES[0], booked, eligible) for phase in DECISIONS]
        for phase, result in zip(DECISIONS, stages, strict=True):
            fields = ('source', 'renewed_at', 'wire_action', 'pulse', 'bank', 'alternative_work', 'alternative_pulse')
            output.update({f'{arm}_{phase}_{key}': result[key] for key in (*COUNTS, *fields)})
        output.update({f'{arm}_{key}': v for key, v in chain_links(stages).items()})
        output[f'{arm}_verification'] = study.acquired.value(tuple(x.payment for x in history))
        output[f'{arm}_error'] = history[-1].payment['registered']
        output[f'{arm}_spent'] = sum(x.payment['spent'].astype(int) for x in history)
    return output


def assess(data):
    use = data['eligible']
    n = int(use.sum())
    result = {'eligible': n, 'booked': int(data['booked'].sum())}
    for arm in ARMS:
        fields = {str(p): {k: int((use & data[f'{arm}_{p}_{k}']).sum()) for k in COUNTS} for p in DECISIONS}
        totals = {k: sum(row[k] for row in fields.values()) for k in COUNTS}
        episodes = {k: int((use & data[f'{arm}_{k}']).sum()) for k in SUMMARY}
        metrics = {k: float(data[f'{arm}_{k}'][use].mean()) if n else 0. for k in ('verification', 'error', 'spent')}
        result[arm] = fields | totals | episodes | metrics | {'same_life': n >= 35 and totals['joint'] >= 1,
                                                               'two_returns': n >= 35 and episodes['linked'] >= 1,
                                                               'joint_twice': n >= 35 and episodes['repeated_joint'] >= 1}
    margin = min(result[arm]['verification'] for arm in ('CLOCK', 'DIRECT')) - result['ASSESS']['verification']
    return result | {'gain': margin, 'useful': n >= 45 and margin >= .001}


def job(bundle, upstream, inherited, witness, behavior, repair_spec, earlier, booking_spec, prior_study,
        calibration_spec, policy, aged, acquired, timed, evaluation, reliance, measured, trained, previous, directory=None):
    args, lineage, options, parts = study.signed.prepare(bundle, upstream, inherited, witness, behavior, repair_spec,
                                                         earlier, booking_spec, prior_study, calibration_spec, policy, aged)
    if any(row['seed'] != args[0] or row['lineage'] != lineage for row in (acquired, timed, evaluation, reliance, measured, trained, previous)):
        raise ValueError('The classifier, bootstrap policy and carrier must share a lineage')
    _, _, repair, _, motor = parts
    inherited_motor = coefficients(study.FILES.read_file(reliance['archive']), 'fit', ('ASSESS',))['ASSESS']
    controller = study.Controller(study.previous.prior_heads(timed), study.previous.recurring.fitted(acquired),
                                  study.reliance.inherited_heads(evaluation), inherited_motor, repair, motor)
    measured_data = study.FILES.read_file(measured['archive'])
    monitor = (coefficients(measured_data, 'risk', study.evaluator.HEADS),
               coefficients(measured_data, 'risk', ('TAGGED',))['TAGGED'])
    frozen = study.FILES.read_file(trained['archive'])
    models = tuple(coefficients(frozen, stage, ('TAGGED',)) for stage in ('terminal', 'late', 'motor', 'early'))
    long = coefficients(study.FILES.read_file(previous['archive']), 'fit', ('LONG',))['LONG']
    bootstrap = delayed.substitute_terminal(controller, monitor, models, long)
    repair_fit, motor_tape = fit_motor(samples(args, False, MOTOR_DEV, *options, last_phase=18), parts, bootstrap)
    work_fit, work_tape = fit_work(samples(args, False, WORK_DEV, *options, last_phase=18), parts, bootstrap, repair_fit)
    archive = {f'dev_{name}_{k}': v for name, tape in (('motor', motor_tape), ('work', work_tape)) for k, v in tape.items()}
    archive.update({f'fit_{arm}_{k}': v for arm, model in (work_fit | {'MOTOR': repair_fit}).items() for k, v in model.items()})
    row = {'seed': args[0], 'lineage': lineage, 'result': {}}
    for law, shifted in study.relay.LAWS:
        row['result'][law] = {}
        for context in study.signed.parent.MODES:
            natural = context == 'ACQUIRED'
            cohort = samples(args, shifted, ACQUIRED if natural else SCHEDULED, *options, last_phase=21)

            def score(life):
                records = evaluate(life, parts, controller, monitor, (repair_fit, work_fit), context)
                return records, records['eligible']

            tapes = list(learned.plan.sampling.sample_until(cohort, score, TARGET if natural else np.inf))
            data = study.relay.live.early.concatenate(tapes)
            row['result'][law][context] = assess(data) | {'offsets': len(np.unique(data['offset']))}
            archive.update({f'{law}_{context}_{k}': v for k, v in data.items()})
            print(f'{args[0]} {law} {context}: {row["result"][law][context]["eligible"]} continuous lives', flush=True)
    if directory is not None:
        row['archive'] = study.FILES.save_file(directory, args[0], 'stationary_spending_and_repair', archive)
    return row, archive


def report(rows):
    lines = ['# P7be phase-independent paid assessment', '', f'Audited {len(rows)} substrates.', '']
    for law, _ in study.relay.LAWS:
        for mode in study.signed.parent.MODES:
            values = [r['result'][law][mode] for r in rows]
            lines += [f'## {law} {mode}', '', f'Eligible lives {sum(v["eligible"] for v in values)}.', '',
                      f'Verification {sum(v["useful"] for v in values)}/{len(values)}.',
                      f'Median gain {median(v["gain"] for v in values):+.6f}.', '']
            for arm in ARMS:
                arm_rows = [v[arm] for v in values]
                lines += [f'### {arm}', '', *(f'{key} {sum(r[key] for r in arm_rows)}/{len(values)}.' for key in
                                              ('same_life', 'two_returns', 'joint_twice')), '',
                          *(f'{key} {sum(r[key] for r in arm_rows)}.' for key in (*COUNTS, *SUMMARY)), '',
                          *(f'{key} {median(r[key] for r in arm_rows):.6f}.' for key in ('verification', 'error', 'spent')), '']
    return '\n'.join(lines)


if __name__ == '__main__':
    run('run_p7be_stationary_spending_and_repair', OUT, SOURCES, inputs, job, report, study.FILES.read_file, __doc__)
