"""Learn whether new evidence is worth the earned work that physically acquires it."""

from pathlib import Path
from statistics import median
from unittest.mock import patch

import numpy as np

from audit_p7aw_earnings_continuation import coefficients
import run_p7ba_shared_evaluation_specialists as motor
from tools.engineering_run import run


plan, addressed, study, shared = motor.prior, motor.addressed, motor.study, motor.shared
joint = study.joint
OUT = Path('p7bb_maintenance_information_value/discovery')
SOURCES = ('../docs/P7BB_MAINTENANCE_INFORMATION_VALUE_PROTOCOL.md', 'run_p7bb_maintenance_information_value.py',
           'test_p7bb_maintenance_information_value.py', *motor.SOURCES)
TERMINAL_DEV, LATE_DEV = range(6230, 6238), range(6240, 6248)
MOTOR_DEV, EARLY_DEV = range(6250, 6258), range(6260, 6268)
SCHEDULED, ACQUIRED = range(6270, 6279), range(6280, 6330)
TARGET = 52
ARMS = ('TAGGED', 'SHARED', 'DIRECT', 'TASK_ONLY')
EVIDENCE = ('TAGGED', 'SHARED', 'DIRECT')
VALUE_OF_INFORMATION = .50
DISCOUNT = study.signed.base.DISCOUNT
COUNTS = ('risk', 'switched', 'motor', 'motor_error', 'specialists', 'potential', 'diagnostic',
          'actual', 'returned', 'combined', 'support', 'continuing', 'full_path')


def evidence(arm):
    return 'TAGGED' if arm == 'TASK_ONLY' else arm


def features(phase, quote, monitor, arm, *, stored=None, override=None):
    source = evidence(arm)
    if source == 'DIRECT':
        if phase == study.DECIDE and stored is not None:
            return motor.features(quote, 'DIRECT', None, stored)
        base = study.features(addressed.magnitude(quote), 'DIRECT', None)
        values = np.column_stack((base, addressed.address_features(quote)))
    else:
        if override is None:
            override = addressed.estimate(stored if stored is not None else quote, monitor, source)
        if phase == study.DECIDE and stored is not None:
            return motor.features(quote, source, override, stored)
        values = study.features(quote, 'ASSESS', override)
    if phase != study.DECIDE:
        return np.column_stack((values, quote['last_switch'], quote['last_probe']))
    return values


def decide(phase, quote, booked, eligible, controller, monitor, fit, arm, *, override=None):
    x = features(phase, quote, monitor, arm, override=override)
    inherited = controller.inherited(quote, booked, phase)
    chosen = joint.best(study.predict(x, fit), quote, booked)
    return np.where(eligible, chosen, inherited)


def inspect_next(life, state, trace, previous, phase):
    later = life.age(state, phase)
    elapsed = np.where(trace['bought'], 1, previous['elapsed'] + 1)
    quote = study.inspect(life, later, phase, elapsed)
    quote.update(last_switch=trace['spent'] & (trace['choice'] >= shared.LEFT), last_probe=trace['bought'])
    return later, quote


def spend(life, controller, state, quote, phase, work):
    after, trace = controller.step(life, state, phase, work)
    ready, upcoming = inspect_next(life, after, trace, quote, phase + 1)
    return ready, upcoming, trace


def with_pulse(life, controller, state, funded, payment, initial, pulse, eligible):
    after, trace = motor.actuate(life, controller, state, funded, payment, pulse, eligible)
    ready, quote = inspect_next(life, after, trace, initial, study.MEASURE)
    return after, ready, quote, trace


def exploration(life, stage):
    tape = life.initial.tape
    seed = np.random.SeedSequence([int(tape['offset'][0]), stage, 244613])
    return np.random.default_rng(seed)


def intake(life, parts, controller, context):
    original, booking, _, ordinary, _ = parts
    return addressed.intake(life, original, booking, ordinary, controller, context)


def development_context(life):
    return 'ACQUIRED' if life.initial.tape['offset'][0] % 4 == 3 else 'SCHEDULED'


def initial_exploration(life, state, offer, booked, eligible, controller, rng):
    work = joint.absolute(rng.integers(4, size=len(booked)), offer, booked)
    funded, payment = shared.fund(life, state, study.DECIDE, work)
    pulse = motor.COMMANDS[rng.integers(len(motor.COMMANDS), size=len(booked))]
    return with_pulse(life, controller, state, funded, payment, offer, pulse, eligible)


def train_terminal(lives, parts, controller, monitor):
    batches = []
    for life in lives:
        state, initial, booked, eligible = intake(life, parts, controller, development_context(life))
        rng = exploration(life, study.REEVALUATE)
        _, later, quote, _ = initial_exploration(life, state, initial, booked, eligible, controller, rng)
        action = joint.absolute(rng.integers(4, size=len(booked)), quote, booked)
        ready, final, _ = spend(life, controller, later, quote, study.MEASURE, action)
        use = eligible & (final['balance'] > 0)
        if not use.any():
            continue
        loss = [controller.step(life, ready, study.REEVALUATE, joint.absolute(k, final, booked))[1]['verification']
                for k in plan.OPERATIONS]
        x = {f'x_{arm}': features(study.REEVALUATE, final, monitor, arm)[use] for arm in EVIDENCE}
        batches.append(x | {'task': np.column_stack(loss)[use]})
    data = study.relay.live.early.concatenate(batches)
    ridge = study.chain.study.ridge
    return {arm: ridge(data[f'x_{arm}'], plan.score_costs(data['task'])) for arm in EVIDENCE}, data


def brier(offer, monitor):
    current = addressed.estimate(offer, monitor, 'TAGGED')[:, :, 0]
    return ((current - offer['errors'][:, :, 0]) ** 2).mean(1)


def information(anchor, final, bought, monitor):
    # An action cannot earn information value by making its own primary channel easier to predict.
    substituted = anchor | {'witness': final['witness']}
    return np.where(bought, brier(anchor, monitor) - brier(substituted, monitor), 0.)


def costs(task, information_gain, arm, factor=1.):
    return task if arm == 'TASK_ONLY' else task - factor * VALUE_OF_INFORMATION * information_gain


def terminal_step(life, controller, state, quote, booked, eligible, monitor, terminal, arm):
    action = decide(study.REEVALUATE, quote, booked, eligible, controller, monitor, terminal[evidence(arm)], arm)
    return controller.step(life, state, study.REEVALUATE, action)[1]


def continuation(life, controller, ready, quote, booked, eligible, monitor, terminal, late, arm):
    work = decide(study.MEASURE, quote, booked, eligible, controller, monitor, late[arm], arm)
    final_state, final, probe = spend(life, controller, ready, quote, study.MEASURE, work)
    last = terminal_step(life, controller, final_state, final, booked, eligible, monitor, terminal, arm)
    retained, anchor, _ = spend(life, controller, ready, quote, study.MEASURE, np.zeros_like(work))
    return probe, last, information(anchor, final, probe['bought'], monitor), final_state, final, retained


def train_late(lives, parts, controller, monitor, terminal):
    batches = []
    for life in lives:
        state, initial, booked, eligible = intake(life, parts, controller, development_context(life))
        rng = exploration(life, study.MEASURE)
        _, ready, quote, _ = initial_exploration(life, state, initial, booked, eligible, controller, rng)
        use = eligible & (quote['balance'] > 0)
        if not use.any():
            continue
        alternatives = [spend(life, controller, ready, quote, study.MEASURE, joint.absolute(k, quote, booked))
                        for k in plan.OPERATIONS]
        gain = np.column_stack([information(alternatives[0][1], final, probe['bought'], monitor)
                                for _, final, probe in alternatives])
        losses = {}
        for arm in EVIDENCE:
            records = [(probe, terminal_step(life, controller, begin, final, booked, eligible, monitor, terminal, arm))
                       for begin, final, probe in alternatives]
            losses[f'task_{arm}'] = np.column_stack([study.acquired.value(r) for r in records])[use]
        x = {f'x_{arm}': features(study.MEASURE, quote, monitor, arm)[use] for arm in EVIDENCE}
        batches.append(x | losses | {'information': gain[use]})
    data = study.relay.live.early.concatenate(batches)
    ridge = study.chain.study.ridge
    return {arm: ridge(data[f'x_{evidence(arm)}'], plan.score_costs(costs(data[f'task_{evidence(arm)}'],
                     data['information'], arm, DISCOUNT))) for arm in ARMS}, data


def path_cost(life, controller, first, booked, eligible, monitor, terminal, late, arm):
    _, ready, quote, trace = first
    probe, last, gain, _, _, _ = continuation(life, controller, ready, quote, booked, eligible, monitor, terminal, late, arm)
    return study.acquired.value((trace, probe, last)), gain


def train_motor(lives, parts, controller, monitor, terminal, late):
    batches = []
    for life in lives:
        state, initial, booked, eligible = intake(life, parts, controller, development_context(life))
        if not eligible.any():
            continue
        rng = exploration(life, study.DECIDE)
        work = joint.absolute(rng.integers(4, size=len(booked)), initial, booked)
        funded, payment, quote = motor.funded_quote(life, state, initial, work)
        alternatives = [with_pulse(life, controller, state, funded, payment, initial, np.full(len(booked), pulse), eligible)
                        for pulse in motor.COMMANDS]
        data = {f'x_{arm}': features(study.DECIDE, quote, monitor, arm, stored=initial)[eligible] for arm in EVIDENCE}
        for arm in ARMS:
            outcome = [path_cost(life, controller, first, booked, eligible, monitor, terminal, late, arm)
                       for first in alternatives]
            for key, values in zip(('task', 'information'), zip(*outcome), strict=True):
                data[f'{key}_{arm}'] = np.column_stack(values)[eligible]
        batches.append(data)
    data = study.relay.live.early.concatenate(batches)
    return fit_choices(data), data


def fit_choices(data):
    ridge = study.chain.study.ridge
    return {arm: ridge(data[f'x_{evidence(arm)}'], plan.score_costs(costs(data[f'task_{arm}'],
                       data[f'information_{arm}'], arm, DISCOUNT ** 2))) for arm in ARMS}


def command(quote, initial, monitor, fitted, arm, *, override=None):
    x = features(study.DECIDE, quote, monitor, arm, stored=initial, override=override)
    return motor.pulse_choice(study.predict(x, fitted[arm]))


def train_early(lives, parts, controller, monitor, terminal, late, motors):
    batches = []
    for life in lives:
        state, initial, booked, eligible = intake(life, parts, controller, development_context(life))
        if not eligible.any():
            continue
        data = {f'x_{arm}': features(study.DECIDE, initial, monitor, arm)[eligible] for arm in EVIDENCE}
        for arm in ARMS:
            alternatives = []
            for relative in plan.OPERATIONS:
                work = joint.absolute(relative, initial, booked)
                funded, payment, quote = motor.funded_quote(life, state, initial, work)
                pulse = command(quote, initial, monitor, motors, arm)
                first = with_pulse(life, controller, state, funded, payment, initial, pulse, eligible)
                alternatives.append(path_cost(life, controller, first, booked, eligible, monitor, terminal, late, arm))
            for key, values in zip(('task', 'information'), zip(*alternatives), strict=True):
                data[f'{key}_{arm}'] = np.column_stack(values)[eligible]
        batches.append(data)
    data = study.relay.live.early.concatenate(batches)
    return fit_choices(data), data


def interrupt_paid_record(life, controller, retained, final_state, final, booked, eligible, monitor, terminal, use):
    # Clamping only the write's coordinate leaves the factual purchase and latent wear in place.
    same = np.zeros(len(use), dtype=bool)
    if not use.any():
        return same, same
    delay = final['elapsed']
    stored = life.read_witness(final_state)
    held = life.read_witness(retained)
    cut = life.write_witness(final_state, np.where(use, held, stored))
    rescued = life.write_witness(cut, stored)
    read = plan.sampling.paired_gap_read()
    original, removed, restored = [read(life, s, study.REEVALUATE, delay) for s in (final_state, cut, rescued)]
    fixed = tuple(k for k in original if k != 'witness')
    for candidate in (removed, restored):
        study.signed.check_same(original, candidate, fixed, 'Suppressing the paid record changed terminal primary state')
    for q in (original, removed, restored):
        q.update(last_switch=final['last_switch'], last_probe=final['last_probe'])
    live = addressed.estimate(final, monitor, 'TAGGED')
    base, lost, recovered = [addressed.estimate(q, monitor, 'TAGGED') for q in (original, removed, restored)]
    np.testing.assert_allclose(base, live, atol=4e-6, rtol=0.)
    np.testing.assert_allclose(recovered, live, atol=4e-6, rtol=0.)
    use = use & study.changed_risk(base, lost)
    chosen, changed = [decide(study.REEVALUATE, final, booked, eligible, controller, monitor, terminal['TAGGED'],
                             'TAGGED', override=risk) for risk in (live, lost)]
    present, alternate = [controller.step(life, final_state, study.REEVALUATE, job)[1] for job in (chosen, changed)]
    buys_differ = (present['choice'] != alternate['choice']) & (present['spent'] | alternate['spent'])
    return use, use & buys_differ


def execute(life, parts, controller, monitor, models, context):
    terminal, late, motors, early = models
    state, initial, booked, eligible = intake(life, parts, controller, context)
    outcomes = {}
    for arm in ARMS:
        action = decide(study.DECIDE, initial, booked, eligible, controller, monitor, early[arm], arm)
        funded, payment, quote = motor.funded_quote(life, state, initial, action)
        pulse = command(quote, initial, monitor, motors, arm)
        first = with_pulse(life, controller, state, funded, payment, initial, pulse, eligible)
        outcomes[arm] = first, continuation(life, controller, first[1], first[2], booked, eligible, monitor, terminal, late, arm)
        if arm == 'TAGGED':
            factual_funding = action, funded, payment, quote, pulse

    action, funded, payment, quote, pulse = factual_funding
    (after, _, _, first), (probe, last, _, end_state, end_offer, retained) = outcomes['TAGGED']
    np.testing.assert_array_equal(first['routed'][eligible], quote['motor_lane'][eligible])
    probability = addressed.estimate(initial, monitor, 'TAGGED')
    alternate, restored = plan.source_exchange(life, state, initial, eligible, monitor)
    np.testing.assert_allclose(probability, restored, rtol=0., atol=4e-6)
    np.testing.assert_array_equal(action, decide(study.DECIDE, initial, booked, eligible, controller, monitor,
                                                early['TAGGED'], 'TAGGED', override=restored))
    other_work = decide(study.DECIDE, initial, booked, eligible, controller, monitor, early['TAGGED'], 'TAGGED', override=alternate)
    other_command = command(quote, initial, monitor, motors, 'TAGGED', override=alternate)
    _, motor_only = motor.actuate(life, controller, state, funded, payment, other_command, eligible)
    fixed = ('purchase', 'choice', 'routed', 'in_bank', 'raw', 'full_write', 'reference', 'input_adc')
    study.signed.check_same(first, motor_only, fixed, 'Motor-only change altered the paid upkeep operation')
    other_funded, other_payment = shared.fund(life, state, study.DECIDE, other_work)
    other_after, other_ready, other_quote, allocation_only = with_pulse(life, controller, state, other_funded,
                                                                      other_payment, initial, pulse, eligible)
    np.testing.assert_array_equal(first['command'][eligible], allocation_only['command'][eligible])
    other_late = decide(study.MEASURE, other_quote, booked, eligible, controller, monitor, late['TAGGED'], 'TAGGED')
    _, other_probe = controller.step(life, other_ready, study.MEASURE, other_late)
    risk = eligible & study.changed_risk(probability, alternate)
    switched = risk & ((action >= shared.LEFT) != (other_work >= shared.LEFT))
    moved = risk & shared.differs(first, motor_only, 'command')
    motor_error = moved & shared.differs(first, motor_only, 'registered')
    natural = switched & probe['bought'] & other_probe['bought'] & (probe['address'] != other_probe['address'])
    with (patch.object(study, 'inspect', plan.sampling.paired_gap_read()),
          patch.object(study, 'compare_risks', lambda q, head: addressed.estimate(q, head, 'TAGGED'))):
        possible, returned = study.pair_later_probe(life, controller, after, other_after, switched, monitor)
    support, continuing = interrupt_paid_record(life, controller, retained, end_state, end_offer, booked, eligible, monitor,
                                                terminal, natural & returned)
    specialists = switched & motor_error
    combined = specialists & natural & returned
    output = {'eligible': eligible, 'booked': booked, 'risk': risk, 'switched': switched, 'motor': moved,
              'motor_error': motor_error, 'specialists': specialists, 'potential': possible, 'diagnostic': returned,
              'actual': natural, 'returned': natural & returned, 'combined': combined, 'support': support,
              'continuing': continuing, 'full_path': combined & continuing,
              'first_work': action, 'other_work': other_work, 'factual_probe': probe['choice'],
              'alternate_probe': other_probe['choice'], 'factual_lane': probe['address'], 'alternate_lane': other_probe['address'],
              'first_pulse': first['command'], 'other_pulse': motor_only['command'],
              'probe_bank': probe['in_bank'], 'alternate_probe_bank': other_probe['in_bank'], 'terminal_work': last['choice']}
    for arm, ((_, _, _, now), (reading, final, gain, _, _, _)) in outcomes.items():
        output.update({f'task_{arm}': study.acquired.value((now, reading, final)), f'gain_{arm}': gain,
                       f'error_{arm}': final['registered'], f'probe_{arm}': reading['bought'], f'early_{arm}': now['choice'],
                       f'spend_{arm}': now['spent'].astype(int) + reading['spent'] + final['spent']})
    return output


def assess(data):
    use = data['eligible']
    n = int(use.sum())
    counts = {key: int((use & data[key]).sum()) for key in COUNTS}
    metrics = {key: {arm: float(data[f'{key}_{arm}'][use].mean()) if n else 0. for arm in ARMS}
               for key in ('task', 'gain', 'error', 'probe', 'spend')}
    better = metrics['gain']['TAGGED'] - max(metrics['gain'][arm] for arm in ARMS if arm != 'TAGGED')
    return metrics | counts | {'eligible': n, 'booked': int(data['booked'].sum()), 'value_margin': better,
                              'two_consumers': n >= 35 and counts['specialists'] >= 2,
                              'earned_return': n >= 35 and counts['returned'] >= 2,
                              'same_life': n >= 35 and counts['combined'] >= 1,
                              'continued_maintenance': n >= 35 and counts['full_path'] >= 1,
                              'useful_information': n >= 45 and better >= .0003 and
                              metrics['task']['TAGGED'] <= min(metrics['task'].values()) + .001}


def job(bundle, upstream, inherited, witness, behavior, repair_spec, earlier, booking_spec, prior_study,
        calibration_spec, policy, aged, learned, timed, evaluation, reliance, measured, directory=None):
    args, lineage, options, parts = study.signed.prepare(bundle, upstream, inherited, witness, behavior, repair_spec,
                                                         earlier, booking_spec, prior_study, calibration_spec, policy, aged)
    seed = args[0]
    if any(row['seed'] != seed or row['lineage'] != lineage for row in (learned, timed, evaluation, reliance, measured)):
        raise ValueError('The trained policies and estimator use different carrier lineages')
    _, _, repair, _, old_motor = parts
    previous = coefficients(study.FILES.read_file(reliance['archive']), 'fit', ('ASSESS',))['ASSESS']
    controller = study.Controller(study.previous.prior_heads(timed), study.previous.recurring.fitted(learned),
                                  study.reliance.inherited_heads(evaluation), previous, repair, old_motor)
    source = study.FILES.read_file(measured['archive'])
    monitor = (coefficients(source, 'risk', study.evaluator.HEADS), coefficients(source, 'risk', ('TAGGED',))['TAGGED'])
    archive, models = {}, []
    trainers = (('terminal', TERMINAL_DEV, train_terminal), ('late', LATE_DEV, train_late),
                ('motor', MOTOR_DEV, train_motor), ('early', EARLY_DEV, train_early))
    for stage, offsets, train in trainers:
        fitted, data = train(addressed.samples(args, False, offsets, *options), parts, controller, monitor, *models)
        archive.update({f'{stage}_dev_{k}': v for k, v in data.items()})
        archive.update({f'{stage}_{arm}_{k}': v for arm, fit in fitted.items() for k, v in fit.items()})
        models.append(fitted)
    row = {'seed': seed, 'lineage': lineage, 'result': {}}
    for law, shifted in study.relay.LAWS:
        row['result'][law] = {}
        for mode in study.signed.parent.MODES:
            acquired = mode == 'ACQUIRED'
            lives = addressed.samples(args, shifted, ACQUIRED if acquired else SCHEDULED, *options)

            def stage(life):
                trace = execute(life, parts, controller, monitor, models, mode)
                return trace, trace['eligible']

            data = study.relay.live.early.concatenate(list(plan.sampling.sample_until(lives, stage, TARGET if acquired else np.inf)))
            row['result'][law][mode] = assess(data) | {'offsets': len(np.unique(data['offset']))}
            archive.update({f'{law}_{mode}_{key}': val for key, val in data.items()})
            print(f'{seed} {law} {mode}: {row["result"][law][mode]["eligible"]} eligible information decisions', flush=True)
    if directory is not None:
        row['archive'] = study.FILES.save_file(directory, seed, 'maintenance_information_value', archive)
    return row, archive


def report(rows):
    lines = ['# P7bb learning the value of new reliability evidence', '', f'Audited {len(rows)} substrates.', '']
    for law, _ in study.relay.LAWS:
        for mode in study.signed.parent.MODES:
            cells = [row['result'][law][mode] for row in rows]
            lines += [f'## {law} {mode}', '', *(f'{key} {sum(c[key] for c in cells)}/{len(cells)}.' for key in
                      ('two_consumers', 'earned_return', 'same_life', 'continued_maintenance', 'useful_information')), '']
            lines += [*(f'{key} {sum(c[key] for c in cells)}.' for key in ('offsets', 'booked', 'eligible', *COUNTS)), '']
            lines += [f'Median information margin {median(c["value_margin"] for c in cells):+.6f}.', '']
            for metric in ('task', 'gain', 'error', 'probe', 'spend'):
                lines += [*(f'{metric} {arm} {median(c[metric][arm] for c in cells):.6f}.' for arm in ARMS), '']
    return '\n'.join(lines)


if __name__ == '__main__':
    run('run_p7bb_maintenance_information_value', OUT, SOURCES, plan.inputs, job, report, study.FILES.read_file, __doc__)
