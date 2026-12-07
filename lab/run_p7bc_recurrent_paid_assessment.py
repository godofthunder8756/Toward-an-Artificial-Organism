"""Intervene on evidence paid for in a previous cycle of the same continuing life."""

from pathlib import Path
from unittest.mock import patch

import numpy as np

from audit_p7aw_earnings_continuation import coefficients, read_runs
from live_continuing_addressed_reliability import samples
from live_paid_assessment_loop import AssessmentLoop, learned, study
from tools.engineering_run import run


OUT = Path('p7bc_recurrent_paid_assessment/discovery')
SOURCES = ('../docs/P7BC_RECURRENT_PAID_ASSESSMENT_PROTOCOL.md', 'run_p7bc_recurrent_paid_assessment.py',
           'test_p7bc_recurrent_paid_assessment.py', 'live_continuing_addressed_reliability.py',
           'live_paid_assessment_loop.py', str(learned.OUT / 'raw.json'), *learned.SOURCES)
SCHEDULED, ACQUIRED, TARGET = range(6340, 6349), range(6350, 6406), 52
ARMS = ('TAGGED', 'TASK_ONLY')
COUNTS = ('affordable', 'has_record', 'changed_estimate', 'changed_motor', 'changed_motor_error',
          'changed_wiring', 'two_consumers', 'distinct_probes', 'isolated_return', 'real_return', 'joint_return')
FIRST_REPEAT, SECOND_REPEAT = 13, 16


def inputs():
    trained = {row['seed']: row for row in read_runs(learned.OUT)}
    return [(*spec, trained[spec[1]['seed']]) for spec in learned.plan.inputs()]


def no_new_record(life, controller, frame, suppress, state=None):
    if state is None:
        state = frame.state
    original = life.update_witness

    def retain(carrier, payment, path):
        return original(carrier, payment | {'bought': payment['bought'] & ~suppress}, path)

    with patch.object(life, 'update_witness', retain):
        altered, trace = controller.step(life, state, frame.phase, frame.payment['choice'])
    fixed = ('bought', 'choice', 'spent', 'in_bank', 'routed', 'command', 'earned_token', 'next_balance', 'raw', 'input_adc')
    study.signed.check_same(frame.payment, trace, fixed, 'Diverting a paid record changed contemporaneous work or payment')
    return altered


def earlier_record(life, controller, preceding, last, current, eligible):
    newest = eligible & last.payment['bought']
    preceding_only = eligible & preceding.payment['bought'] & ~newest
    source = np.where(newest, last.phase, np.where(preceding_only, preceding.phase, -1)).astype(np.int8)
    neutral = life.read_witness(current.state)
    if preceding_only.any():
        before = no_new_record(life, controller, preceding, preceding_only)
        aged = life.read_witness(life.age(before, last.phase))
        state = life.write_witness(last.state, np.where(preceding_only, aged, life.read_witness(last.state)))
    else:
        state = last.state
    if newest.any() or preceding_only.any():
        counter = no_new_record(life, controller, last, newest, state)
        value = life.read_witness(life.age(counter, current.phase))
        return np.where(source >= 0, value, neutral), source
    return neutral, source


def paired_observations():
    read = learned.plan.sampling.paired_gap_read()

    def inspect(life, state, phase, elapsed):
        # The independent evaluation labels are not part of the paired policy input.
        return {key: value for key, value in read(life, state, phase, elapsed).items()
                if key not in ('errors', 'reference')}

    return inspect


def assess_carry(life, loop, preceding, last, current, next_round, booked, eligible):
    phase = current.phase
    affordable = eligible & (current.offer['balance'] > 0)
    witness, source = earlier_record(life, loop.controller, preceding, last, current, affordable)
    recorded = source >= 0
    output = {name: np.zeros(len(eligible), dtype=bool) for name in COUNTS}
    output.update(affordable=affordable, has_record=recorded, source=source, work=current.payment['choice'],
                  probe=next_round.payment['choice'], bank=current.offer['balance'],
                  probe_lane=next_round.payment['address'], pulse=current.payment['command'])
    if not recorded.any():
        return output

    stored = life.read_witness(current.state)
    varied = life.write_witness(current.state, witness)
    restored = life.write_witness(varied, stored)
    paired = paired_observations()
    offers = [paired(life, state, phase, current.offer['elapsed']) for state in (current.state, varied, restored)]
    fixed = tuple(k for k in offers[0] if k != 'witness')
    for q in offers[1:]:
        study.signed.check_same(offers[0], q, fixed, 'The evidence carried from the preceding cycle changed primary readings')
    original, cut, rescue = [loop.assess(q) for q in offers]
    np.testing.assert_allclose(original, current.assessment, rtol=0., atol=4e-6)
    np.testing.assert_allclose(rescue, current.assessment, rtol=0., atol=4e-6)
    changed = recorded & study.changed_risk(original, cut)
    output['changed_estimate'] = changed
    if not changed.any():
        return output
    cut = np.where(changed[:, None, None], cut, current.assessment)
    matched = dict(router=rescue, motor=rescue)
    observed = loop.step(life, current.state, current.offer, phase, booked, eligible, **matched).payment
    study.signed.check_same(current.payment, observed, ('choice', 'command', 'next_balance'), 'Restoring the record changed the live actions')
    motor_only = loop.step(life, current.state, current.offer, phase, booked, eligible, motor=cut).payment
    route_only = loop.step(life, current.state, current.offer, phase, booked, eligible, router=cut, pulse=current.payment['command'])
    base = current.payment
    study.signed.check_same(base, motor_only, ('purchase', 'choice', 'routed', 'full_write', 'raw', 'input_adc', 'in_bank'),
                            'The motor intervention altered the paid operation')
    np.testing.assert_array_equal(base['command'][eligible], route_only.payment['command'][eligible])
    moved = changed & study.shared.differs(base, motor_only, 'command')
    repaired = moved & study.shared.differs(base, motor_only, 'registered')
    rewired = changed & ((base['choice'] >= study.shared.LEFT) != (route_only.payment['choice'] >= study.shared.LEFT))
    output.update(changed_motor=moved, changed_motor_error=repaired, changed_wiring=rewired, two_consumers=repaired & rewired)
    if not rewired.any():
        return output

    ready, quote = learned.inspect_next(life, route_only.after, route_only.payment, current.offer, phase + 1)
    alternate = loop.step(life, ready, quote, phase + 1, booked, eligible)
    actual, other = next_round.payment, alternate.payment
    probes = rewired & actual['bought'] & other['bought'] & (actual['address'] != other['address'])
    with patch.multiple(study, MEASURE=phase + 1, REEVALUATE=phase + 2,
                        inspect=paired_observations(), compare_risks=lambda q, _: loop.assess(q)):
        _, diagnostic = study.pair_later_probe(life, loop.controller, current.after, route_only.after, rewired, loop.monitor)
    output.update(distinct_probes=probes, isolated_return=diagnostic, real_return=probes & diagnostic,
                  joint_return=probes & diagnostic & repaired)
    return output


def link_returns(first, second):
    repeated = first['real_return'] & second['real_return']
    linked = repeated & (second['source'] == FIRST_REPEAT + 1)
    return {'two_cycles': repeated, 'linked_cycles': linked, 'two_joint': first['joint_return'] & second['joint_return']}


def evaluate(life, parts, controller, monitor, models, context):
    state, offer, booked, eligible = learned.intake(life, parts, controller, context)
    record = {'eligible': eligible, 'booked': booked}
    for arm in ARMS:
        loop = AssessmentLoop(controller, monitor, models, arm)
        replay = loop.rollout(life, state, offer, booked, eligible, range(10, 19))
        stages = []
        for phase in (FIRST_REPEAT, SECOND_REPEAT):
            left = phase - 12
            carry = assess_carry(life, loop, *replay[left:left + 4], booked, eligible)
            record.update({f'{arm}_{phase}_{k}': v for k, v in carry.items()})
            stages.append(carry)
        record.update({f'{arm}_{k}': v for k, v in link_returns(*stages).items()})
        record[f'{arm}_verification'] = study.acquired.value(tuple(frame.payment for frame in replay))
        record[f'{arm}_terminal'] = replay[-1].payment['registered']
    return record


def assess(data):
    use = data['eligible']
    n = int(use.sum())
    stats = {'eligible': n, 'booked': int(data['booked'].sum())}
    for arm in ARMS:
        statistics = {str(phase): {key: int((data[f'{arm}_{phase}_{key}'] & use).sum()) for key in COUNTS}
                      for phase in (FIRST_REPEAT, SECOND_REPEAT)}
        repeats = sum(statistics[str(phase)]['real_return'] for phase in (FIRST_REPEAT, SECOND_REPEAT))
        both = int((data[f'{arm}_two_cycles'] & use).sum())
        linked = int((data[f'{arm}_linked_cycles'] & use).sum())
        shared = sum(statistics[str(phase)]['joint_return'] for phase in (FIRST_REPEAT, SECOND_REPEAT))
        shared_both = int((data[f'{arm}_two_joint'] & use).sum())
        stats[arm] = statistics | {'return_episodes': repeats, 'same_life_cycles': both, 'same_record_link': linked, 'joint_episodes': shared,
                                  'same_life_joint': shared_both,
                                  'verification': float(data[f'{arm}_verification'][use].mean()) if n else 0.,
                                  'terminal': float(data[f'{arm}_terminal'][use].mean()) if n else 0.,
                                  'returns': n >= 35 and repeats >= 2,
                                  'same_life_two_returns': n >= 35 and both >= 1,
                                  'linked_return': n >= 35 and linked >= 1,
                                  'joint': n >= 35 and shared >= 1,
                                  'same_life_two_joint': n >= 35 and shared_both >= 1}
    return stats


def job(bundle, upstream, inherited, witness, behavior, repair_spec, earlier, booking_spec, prior_study,
        calibration_spec, policy, aged, acquired, timed, evaluation, reliance, measured, trained, directory=None):
    args, lineage, options, parts = study.signed.prepare(bundle, upstream, inherited, witness, behavior, repair_spec,
                                                         earlier, booking_spec, prior_study, calibration_spec, policy, aged)
    seed = args[0]
    if any(row['seed'] != seed or row['lineage'] != lineage for row in (acquired, timed, evaluation, reliance, measured, trained)):
        raise ValueError('The assessor and recurrent controller must use the same physical carrier')
    _, _, repair, _, motor = parts
    previous = coefficients(study.FILES.read_file(reliance['archive']), 'fit', ('ASSESS',))['ASSESS']
    controller = study.Controller(study.previous.prior_heads(timed), study.previous.recurring.fitted(acquired),
                                  study.reliance.inherited_heads(evaluation), previous, repair, motor)
    source = study.FILES.read_file(measured['archive'])
    monitor = (coefficients(source, 'risk', study.evaluator.HEADS), coefficients(source, 'risk', ('TAGGED',))['TAGGED'])
    frozen = study.FILES.read_file(trained['archive'])
    models = tuple(coefficients(frozen, stage, learned.EVIDENCE if stage == 'terminal' else ARMS)
                   for stage in ('terminal', 'late', 'motor', 'early'))
    archive = {}
    row = {'seed': seed, 'lineage': lineage, 'result': {}}
    for law, shifted in study.relay.LAWS:
        row['result'][law] = {}
        for context in study.signed.parent.MODES:
            natural = context == 'ACQUIRED'
            cohort = samples(args, shifted, ACQUIRED if natural else SCHEDULED, *options, last_phase=18)

            def evaluate_life(life):
                record = evaluate(life, parts, controller, monitor, models, context)
                return record, record['eligible']

            collected = list(learned.plan.sampling.sample_until(cohort, evaluate_life, TARGET if natural else np.inf))
            data = study.relay.live.early.concatenate(collected)
            row['result'][law][context] = assess(data) | {'offsets': len(np.unique(data['offset']))}
            archive.update({f'{law}_{context}_{key}': value for key, value in data.items()})
            print(f'{seed} {law} {context}: {row["result"][law][context]["eligible"]} eligible repeated decisions', flush=True)
    if directory is not None:
        row['archive'] = study.FILES.save_file(directory, seed, 'recurrent_paid_assessment', archive)
    return row, archive


def report(rows):
    lines = ['# P7bc causal use of a record carried across repeated maintenance cycles', '', f'Audited {len(rows)} substrates.', '']
    for law, _ in study.relay.LAWS:
        for context in study.signed.parent.MODES:
            cells = [row['result'][law][context] for row in rows]
            lines += [f'## {law} {context}', '', f'Eligible lives {sum(c["eligible"] for c in cells)}.', '']
            for arm in ARMS:
                cases = [c[arm] for c in cells]
                lines += [f'### {arm}', '', *(f'{key} {sum(c[key] for c in cases)}/{len(cases)}.' for key in
                          ('returns', 'same_life_two_returns', 'linked_return', 'joint', 'same_life_two_joint')), '']
                lines += [*(f'{key} {sum(c[key] for c in cases)}.' for key in
                          ('return_episodes', 'same_life_cycles', 'same_record_link', 'joint_episodes', 'same_life_joint')), '']
                for phase in (FIRST_REPEAT, SECOND_REPEAT):
                    lines += [f'Round {phase}', '', *(f'{key} {sum(c[str(phase)][key] for c in cases)}.' for key in COUNTS), '']
    return '\n'.join(lines)


if __name__ == '__main__':
    run('run_p7bc_recurrent_paid_assessment', OUT, SOURCES, inputs, job, report, study.FILES.read_file, __doc__)
