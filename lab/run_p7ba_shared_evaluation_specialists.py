"""Learn physical repair independently of paid routing while sharing its reliability estimate."""

from pathlib import Path
from statistics import median
from unittest.mock import patch

import numpy as np

from audit_p7aw_earnings_continuation import coefficients
import run_p7az_coordinated_probe_learning as prior
from tools.engineering_run import run


study, addressed, shared = prior.study, prior.addressed, prior.shared
OUT = Path('p7ba_shared_evaluation_specialists/discovery')
SOURCES = ('../docs/P7BA_SHARED_EVALUATION_SPECIALISTS_PROTOCOL.md', 'run_p7ba_shared_evaluation_specialists.py',
           'test_p7ba_shared_evaluation_specialists.py', *prior.SOURCES)
DEV, SCHEDULED, ACQUIRED = range(6160, 6167), range(6170, 6178), range(6180, 6220)
TARGET = 40
COMMANDS = np.array([0., -.09, .09, -.18, .18])
MODELS = ('TAGGED', 'SHARED', 'SIGNED', 'DIRECT')
ARMS = (*MODELS, 'INHERITED')


def funded_quote(life, state, quote, work):
    funded, payment = shared.fund(life, state, study.DECIDE, work)
    delay = np.where(payment['bought'], 0, quote['elapsed'])
    current = study.inspect(life, funded, study.DECIDE, delay)
    prepared, _ = life.quote(funded, study.DECIDE)
    code = study.acquired.routed.project(prepared, life.contacts).numpy()[:, 0]
    lane = (.8 * code + life.map_noise[study.DECIDE] > 0.).astype(np.int8)
    current.update(motor_lane=lane, last_work=work, fresh=payment['bought'])
    return funded, payment, current


def features(offer, arm, probability, stored):
    base = study.features(offer, 'SIGNED', probability)
    lane = offer['motor_lane']
    work = offer['last_work']
    base = np.column_stack((base, lane, work == shared.RENEW, work >= shared.LEFT, work == shared.PROTECT))
    if arm == 'DIRECT':
        return np.column_stack((base, study.evaluator.additions(addressed.magnitude(stored), 'DIRECT'),
                                addressed.address_features(stored)))
    order = np.column_stack((lane, 1 - lane))
    aligned = probability[np.arange(len(lane))[:, None], order]
    return np.column_stack((base, aligned.reshape(-1, 4), study.evaluator.reliance(aligned)))


def pulse_choice(gains):
    scores = np.column_stack((np.zeros(len(gains)), gains))
    return COMMANDS[np.argmax(np.where(np.abs(scores) > 1e-6, scores, 0.), axis=1)]


def actuate(life, controller, state, funded, payment, chosen, eligible):
    if chosen is None:
        final, trace = shared.world.world_step(life, funded, study.DECIDE, payment, controller.repair, controller.motor)
    else:
        module = study.signed.world.base.evidence.parent
        ordinary = life.step

        def dispatch(*args, **kwargs):
            old = module.commands

            def selected(data, mode, fitted):
                return np.where(eligible, chosen, old(data, mode, fitted))

            with patch.object(module, 'commands', selected):
                return ordinary(*args, **kwargs)

        with patch.object(life, 'step', dispatch):
            final, trace = shared.world.world_step(life, funded, study.DECIDE, payment, controller.repair, controller.motor)
        np.testing.assert_allclose(trace['command'][eligible], chosen[eligible], rtol=0., atol=1e-10)
    study.signed.continuation.balance_check(state, final, [trace])
    return final, trace


def continue_motor(life, controller, state, funded, payment, booked, chosen, eligible):
    final, trace = actuate(life, controller, state, funded, payment, chosen, eligible)
    later = life.age(final, study.MEASURE)
    quote, _ = study.acquired.observations(life, later, study.MEASURE)
    work = controller.inherited(quote, booked, study.MEASURE)
    _, next_trace = controller.step(life, later, study.MEASURE, work)
    return final, trace, next_trace


def choose_work(offer, eligible, booked, controller, routing, risk):
    inherited = controller.inherited(offer, booked, study.DECIDE)
    return addressed.select(offer, eligible, inherited, routing, risk)


def train_motor(lives, parts, controller, monitor, routing):
    original, booking, _, ordinary, _ = parts
    batches = []
    for life in lives:
        state, stored, booked, eligible = addressed.intake(life, original, booking, ordinary, controller, 'SCHEDULED')
        if not eligible.any():
            continue
        prior_risk = {arm: addressed.estimate(stored, monitor, arm) for arm in MODELS[:-1]}
        operation = choose_work(stored, eligible, booked, controller, routing, prior_risk['TAGGED'])
        funded, payment, quote = funded_quote(life, state, stored, operation)
        losses = []
        for pulse in COMMANDS:
            _, now, later = continue_motor(life, controller, state, funded, payment, booked, np.full(len(booked), pulse), eligible)
            np.testing.assert_array_equal(now['routed'][eligible], quote['motor_lane'][eligible])
            losses.append(study.acquired.value((now, later)))
        matrix = {f'x_{arm}': features(quote, arm, prior_risk.get(arm), stored)[eligible] for arm in MODELS}
        batches.append(matrix | {'loss': np.column_stack(losses)[eligible]})
    data = study.relay.live.early.concatenate(batches)
    benefit = prior.score_costs(data['loss'])
    fitted = {arm: study.chain.study.ridge(data[f'x_{arm}'], benefit) for arm in MODELS}
    return fitted, {f'dev_{key}': value for key, value in data.items()}


def execute(life, parts, controller, monitor, routing, models, context):
    original, booking, _, ordinary, _ = parts
    state, stored, booked, eligible = addressed.intake(life, original, booking, ordinary, controller, context)
    probability = {arm: addressed.estimate(stored, monitor, arm) for arm in MODELS[:-1]}
    work = choose_work(stored, eligible, booked, controller, routing, probability['TAGGED'])
    alternate, restored = prior.source_exchange(life, state, stored, eligible, monitor)
    np.testing.assert_allclose(probability['TAGGED'], restored, rtol=0., atol=4e-6)
    np.testing.assert_array_equal(work, choose_work(stored, eligible, booked, controller, routing, restored))
    other_work = choose_work(stored, eligible, booked, controller, routing, alternate)

    funded, payment, quote = funded_quote(life, state, stored, work)
    commands = {arm: pulse_choice(study.predict(features(quote, arm, probability.get(arm), stored), models[arm]))
                for arm in MODELS}
    outcomes = {arm: continue_motor(life, controller, state, funded, payment, booked, command, eligible)
                for arm, command in (commands | {'INHERITED': None}).items()}
    factual_state, first, following = outcomes['TAGGED']
    np.testing.assert_array_equal(first['routed'][eligible], quote['motor_lane'][eligible])
    different = pulse_choice(study.predict(features(quote, 'TAGGED', alternate, stored), models['TAGGED']))
    _, motor_only = actuate(life, controller, state, funded, payment, different, eligible)
    fixed = ('purchase', 'choice', 'routed', 'in_bank', 'raw', 'full_write', 'reference', 'input_adc')
    study.signed.check_same(first, motor_only, fixed, 'Motor-only assessment changed the physical upkeep operation')
    moved = study.shared.differs(first, motor_only, 'command') & eligible

    alternate_funded, alternate_payment = shared.fund(life, state, study.DECIDE, other_work)
    other_state, allocation_only, other_probe = continue_motor(life, controller, state, alternate_funded,
                                                                 alternate_payment, booked, commands['TAGGED'], eligible)
    np.testing.assert_allclose(first['command'][eligible], allocation_only['command'][eligible], rtol=0., atol=1e-10)
    source_changed = eligible & study.changed_risk(probability['TAGGED'], alternate)
    switch = (work >= shared.LEFT) != (other_work >= shared.LEFT)
    natural = source_changed & switch & following['bought'] & other_probe['bought'] & (following['address'] != other_probe['address'])
    with (patch.object(study, 'inspect', prior.sampling.paired_gap_read()),
          patch.object(study, 'compare_risks', lambda offer, received: addressed.estimate(offer, received, 'TAGGED'))):
        possible, returned = study.pair_later_probe(life, controller, factual_state, other_state, source_changed & switch, monitor)
    return {'eligible': eligible, 'booked': booked, 'risk': source_changed, 'motor': moved, 'switch': switch,
            'joint': moved & switch, 'probe': possible, 'natural': natural, 'return': returned,
            'endogenous': returned & natural, 'combined_return': returned & natural & moved,
            'changed_motor_error': study.shared.differs(first, motor_only, 'registered'),
            'original_job': work, 'alternate_job': other_work, 'original_pulse': first['command'],
            'alternate_pulse': motor_only['command'], 'actual_later_lane': following['address'],
            'alternate_later_lane': other_probe['address'],
            **{f'loss_{arm}': study.acquired.value((trace, probe)) for arm, (_, trace, probe) in outcomes.items()},
            **{f'error_{arm}': probe['registered'] for arm, (_, _, probe) in outcomes.items()}}


def assess(data):
    use = data['eligible']
    n = int(use.sum())
    counts = {key: int((use & data[key]).sum()) for key in ('risk', 'motor', 'switch', 'joint', 'probe', 'natural',
                                                            'return', 'endogenous', 'combined_return', 'changed_motor_error')}
    losses = {arm: float(data[f'loss_{arm}'][use].mean()) if n else 0. for arm in ARMS}
    errors = {arm: float(data[f'error_{arm}'][use].mean()) if n else 0. for arm in ARMS}
    gain = min(losses[arm] for arm in ARMS if arm != 'TAGGED') - losses['TAGGED']
    return {'eligible': n, 'booked': int(data['booked'].sum()), **counts, 'loss': losses, 'final': errors, 'gain': gain,
            'motor_use': n >= 25 and counts['motor'] >= .05 * n and counts['changed_motor_error'] >= 1,
            'specialists': n >= 25 and counts['joint'] >= 2,
            'returns': n >= 25 and counts['return'] >= 2 and counts['endogenous'] >= 1,
            'both_and_return': n >= 25 and counts['combined_return'] >= 1,
            'useful': n >= 35 and gain >= .001 and errors['TAGGED'] <= min(errors.values())}


def job(bundle, upstream, inherited, witness, behavior, repair_spec, earlier, booking_spec, prior_study,
        calibration_spec, policy, aged, learned, timed, evaluation, reliance, measured, directory=None):
    args, lineage, options, parts = study.signed.prepare(bundle, upstream, inherited, witness, behavior, repair_spec,
                                                         earlier, booking_spec, prior_study, calibration_spec, policy, aged)
    seed = args[0]
    if any(row['seed'] != seed or row['lineage'] != lineage for row in (learned, timed, evaluation, reliance, measured)):
        raise ValueError('The audited policies use different carrier lineages')
    _, _, repair, _, motor = parts
    earlier_motor = coefficients(study.FILES.read_file(reliance['archive']), 'fit', ('ASSESS',))['ASSESS']
    controller = study.Controller(study.previous.prior_heads(timed), study.previous.recurring.fitted(learned),
                                  study.reliance.inherited_heads(evaluation), earlier_motor, repair, motor)
    source = study.FILES.read_file(measured['archive'])
    monitor = (coefficients(source, 'risk', study.evaluator.HEADS), coefficients(source, 'risk', ('TAGGED',))['TAGGED'])
    routing = coefficients(source, 'action', ('TAGGED',))['TAGGED']
    models, archive = train_motor(addressed.samples(args, False, DEV, *options), parts, controller, monitor, routing)
    archive.update({f'fit_{arm}_{key}': v for arm, model in models.items() for key, v in model.items()})
    row = {'seed': seed, 'lineage': lineage, 'result': {}}
    for law, shifted in study.relay.LAWS:
        row['result'][law] = {}
        for mode in study.signed.parent.MODES:
            acquired = mode == 'ACQUIRED'
            lives = addressed.samples(args, shifted, ACQUIRED if acquired else SCHEDULED, *options)

            def stage(life):
                row = execute(life, parts, controller, monitor, routing, models, mode)
                return row, row['eligible']

            data = study.relay.live.early.concatenate(list(prior.sampling.sample_until(lives, stage, TARGET if acquired else np.inf)))
            row['result'][law][mode] = assess(data) | {'offsets': len(np.unique(data['offset']))}
            archive.update({f'{law}_{mode}_{key}': value for key, value in data.items()})
            print(f'{seed} {law} {mode}: {row["result"][law][mode]["eligible"]} eligible shared decisions', flush=True)
    if directory is not None:
        row['archive'] = study.FILES.save_file(directory, seed, 'shared_evaluation_specialists', archive)
    return row, archive


def report(rows):
    lines = ['# P7ba independent consumers of the same error assessment', '', f'Audited {len(rows)} substrates.', '']
    for law, _ in study.relay.LAWS:
        for mode in study.signed.parent.MODES:
            cells = [r['result'][law][mode] for r in rows]
            lines += [f'## {law} {mode}', '', *(f'{key} {sum(c[key] for c in cells)}/{len(cells)}.'
                       for key in ('motor_use', 'specialists', 'returns', 'both_and_return', 'useful')), '']
            fields = ('offsets', 'booked', 'eligible', 'risk', 'motor', 'switch', 'joint', 'probe', 'natural', 'return',
                      'endogenous', 'combined_return', 'changed_motor_error')
            lines += [*(f'{key} {sum(c[key] for c in cells)}.' for key in fields), '',
                      f'Median verification gain {median(c["gain"] for c in cells):+.6f}.', '']
            for metric in ('loss', 'final'):
                lines += [*(f'{metric} {arm} {median(c[metric][arm] for c in cells):.6f}.' for arm in ARMS), '']
    return '\n'.join(lines)


if __name__ == '__main__':
    run('run_p7ba_shared_evaluation_specialists', OUT, SOURCES, prior.inputs, job, report, study.FILES.read_file, __doc__)
