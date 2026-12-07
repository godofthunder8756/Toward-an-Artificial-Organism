"""Carry paid reliability through a learned change in the next measurement route."""

import json
from pathlib import Path
from statistics import median
from unittest.mock import patch

import numpy as np

import run_p7av_learned_read_reliance as reliance
from run_p6w_contextual_witness_correction import predict
from tools.engineering_run import run


evaluator, previous = reliance.evaluator, reliance.previous
joint, signed, shared = reliance.joint, reliance.signed, reliance.shared
relay, chain, FILES = reliance.relay, reliance.chain, reliance.FILES
acquired = previous.acquired
OUT = Path('p7aw_recursive_reliability_routing/discovery')
SOURCES = ('../docs/P7AW_RECURSIVE_RELIABILITY_ROUTING_PROTOCOL.md', 'run_p7aw_recursive_reliability_routing.py',
           'test_p7aw_recursive_reliability_routing.py', str(reliance.OUT / 'raw.json'), *reliance.SOURCES)
CALIBRATE, DEV, HELD = range(5960, 5965), range(5965, 5970), range(5970, 5978)
DECIDE, MEASURE, REEVALUATE = (10, 11, 12)
MODELS = ('ASSESS', 'DIRECT', 'SIGNED')
ARMS = (*MODELS, 'INHERITED', 'RENEW')


class ContinuingWitness(evaluator.TaggedWitness):
    def __init__(self, initial, axes, seed, offset, shifted, monitor, behavior):
        super().__init__(initial, axes, seed, offset, shifted, monitor, behavior)
        # Continue the plant's original latent noise trajectory without exposing it to a consumer.
        original = np.random.default_rng(np.random.SeedSequence([seed, offset, 96517]))
        shape = (len(self.bias), initial.size)
        regimes = original.random(shape) < .45
        replacements = original.random(shape) < (.26 if shifted else .16)
        unstable = regimes[0].copy()
        for new, replace in zip(regimes[1:], replacements[1:], strict=True):
            unstable = np.where(replace, new, unstable)
        for phase in (DECIDE, MEASURE, REEVALUATE):
            unstable = self.extend(initial, seed, offset, shifted, phase, unstable)

    def extend(self, initial, seed, offset, shifted, phase, unstable):
        rng = np.random.default_rng(np.random.SeedSequence([seed, offset, phase, 172369]))
        cycle = signed.world.base.cycle
        self.schedules.append(cycle.Schedule(initial, seed, offset, shifted, phase))
        size = initial.size
        current, checksum, movement = (.035, .065, .030) if shifted else (.020, .040, .018)
        scale = .025 if shifted else .015
        turnover = .26 if shifted else .16
        high, low = (.205, .025) if shifted else (.17, .02)
        unstable = np.where(rng.random(size) < turnover, rng.random(size) < .45, unstable)
        variance = np.where(unstable, high, low)

        def append(name, value):
            setattr(self, name, np.concatenate((getattr(self, name), value[None]), axis=0))

        noises = (('pre_current', current), ('pre_check', checksum), ('post_adc', current), ('map_noise', .04),
                  ('write_noise', movement), ('aux_noise', checksum), ('actuation', movement),
                  ('receipt_noise', .09 if shifted else .06), ('voltage_noise', .055 if shifted else .04),
                  ('calibration_read', scale), ('independent_noise', .05 if shifted else .035),
                  ('store_noise', .018 if shifted else .012), ('witness_read_noise', scale))
        for name, sd in noises:
            append(name, rng.normal(0., sd, getattr(self, name).shape[1:]))
        append('pilot_noise', rng.normal(size=self.pilot_noise.shape[1:]) * variance[:, None, None])
        append('adc_jitter', rng.normal(size=(size, 2)) * (1.45 * variance[:, None]))
        for name, rate in (('address_lost', .34 if shifted else .26), ('calibration_failure', .30 if shifted else .20),
                           ('witness_loss', .12 if shifted else .08)):
            append(name, rng.random(getattr(self, name).shape[1:]) < rate)
        append('reversed', self.reversed[-1] ^ (rng.random(size) < (.31 if shifted else .23)))
        new_condition = rng.random((size, 2)) < (.33 if shifted else .18)
        bias = rng.normal(0., .22 if shifted else .18, new_condition.shape).clip(-.50, .50)
        gain = 1. + rng.normal(0., .24 if shifted else .21, new_condition.shape).clip(-.37, .48)
        append('bias', np.where(new_condition, bias, self.bias[-1]))
        append('gain', np.where(new_condition, gain, self.gain[-1]))
        target = initial.tape['targets'][:, None, :]
        self.verifier_reference = np.concatenate((self.verifier_reference, target + rng.normal(0., .21 if shifted else .13, target.shape)), axis=1)
        self.verifier_adc = np.concatenate((self.verifier_adc, rng.normal(0., current, target.shape)), axis=1)
        return unstable


def samples(args, shifted, offsets, variance, threshold, prior, monitor, behavior):
    axes = signed.parent.parent.parent.geometry(args)
    for trial in chain.study.sample(args, shifted, offsets, variance, threshold, prior):
        yield ContinuingWitness(trial, axes, args[0], int(trial.tape['offset'][0]), shifted, monitor, behavior)


def inputs():
    rows = json.loads((reliance.OUT / 'raw.json').read_text(encoding='utf-8'))['runs']
    by_seed = {row['seed']: row for row in rows}
    return [(*spec, by_seed[spec[1]['seed']]) for spec in reliance.inputs()]


def inspect(life, state, phase, elapsed):
    offer, reference = acquired.observations(life, state, phase)
    corrected = signed.affine(offer['content'], offer['condition'])
    readings = np.stack((corrected, offer['earlier']), axis=2)
    errors = np.abs(readings - reference[:, :, None]) > previous.ERROR_LIMIT
    return offer | {'elapsed': elapsed, 'corrected': corrected, 'errors': errors, 'reference': reference}


def compare_risks(offer, monitor):
    risk = evaluator.risk(offer, 'SIGNED', monitor)
    risk[:, :, 0] = evaluator.risk(offer, 'DIRECT', monitor)[:, :, 0]
    return risk


def features(offer, arm, probability):
    base = np.column_stack((joint.relative_features(offer, 'SIGNED'), offer['elapsed']))
    if arm == 'SIGNED':
        return base
    if arm == 'DIRECT':
        return np.column_stack((base, evaluator.additions(offer, 'DIRECT'), evaluator.additions(offer, 'SUPPORTED')))
    ports = np.column_stack((offer['port'], 1 - offer['port']))
    selected = probability[np.arange(len(ports))[:, None], ports]
    return np.column_stack((base, selected.reshape(-1, 4), evaluator.reliance(selected)))


class Controller:
    def __init__(self, prior, clock, earlier_monitor, earlier_motor, repair, motor):
        self.prior, self.clock = prior, clock
        self.earlier_monitor, self.earlier_motor = earlier_monitor, earlier_motor
        self.repair, self.motor = repair, motor

    def before_decision(self, life, original, booking, ordinary, context):
        state, booked, elapsed = evaluator.prior_state(life, original, booking, self.repair, ordinary, self.motor,
                                                        self.prior, self.clock, context)
        offer8 = inspect(life, state, 8, elapsed)
        choice8 = self.inherited(offer8, booked, 8)
        risk8 = evaluator.risk(offer8, 'SUPPORTED', self.earlier_monitor)
        values = predict(reliance.features(offer8, 'ASSESS', risk8), self.earlier_motor)
        blend = reliance.choose(values, booked & (elapsed < 4))
        late, trace8 = reliance.motor_step(life, state, choice8, reliance.WEIGHTS[blend], self.repair, self.motor)
        elapsed = np.where(trace8['bought'], 1, elapsed + 1)
        before = life.age(late, 9)
        offer9 = inspect(life, before, 9, elapsed)
        choice9 = self.inherited(offer9, booked, 9)
        after, trace9 = shared.step(life, before, 9, choice9, self.repair, self.motor)
        elapsed = np.where(trace9['bought'], 1, elapsed + 1)
        return after, elapsed, booked, trace9['bought'], life.read_witness(before)

    def inherited(self, offer, booked, phase):
        return joint.choose(offer, min(phase, 9), booked, 'SIGNED', self.prior, self.clock)

    def step(self, life, state, phase, action):
        return shared.step(life, state, phase, action, self.repair, self.motor)

    def follow(self, life, state10, booked, action):
        after, trace = self.step(life, state10, DECIDE, action)
        next_state = life.age(after, MEASURE)
        offer, _ = acquired.observations(life, next_state, MEASURE)
        later_action = self.inherited(offer, booked, MEASURE)
        final, later = self.step(life, next_state, MEASURE, later_action)
        return after, trace, final, later


def calibration(lives, original, booking, ordinary, controller):
    rows = []
    for life in lives:
        state, age, booked, _, _ = controller.before_decision(life, original, booking, ordinary, 'SCHEDULED')
        rows.append(inspect(life, life.age(state, DECIDE), DECIDE, age) | {'booked': booked})
    data = relay.live.early.concatenate(rows)
    fit, _ = evaluator.fit({k: value[data['booked']] for k, value in data.items()})
    return fit, {f'calibrate_{k}': v for k, v in data.items()}


def training(lives, original, booking, ordinary, controller, monitor):
    rows = []
    for life in lives:
        earlier, age, booked, _, _ = controller.before_decision(life, original, booking, ordinary, 'SCHEDULED')
        state = life.age(earlier, DECIDE)
        offer = inspect(life, state, DECIDE, age)
        branches = [controller.follow(life, state, booked, joint.absolute(action, offer, booked))
                    for action in (joint.KEEP, joint.PROTECT, joint.RENEW, joint.SWITCH)]
        costs = np.column_stack([acquired.value((current, later)) for _, current, _, later in branches])
        rows.append(offer | {'eligible': booked & (offer['balance'] > 0), 'losses': costs})
    data = relay.live.early.concatenate(rows)
    eligible = data['eligible']
    probability = compare_risks(data, monitor)
    measured = data['losses'][:, :1] - data['losses'][:, 1:]
    fits = {arm: chain.study.ridge(features(data, arm, probability)[eligible], measured[eligible]) for arm in MODELS}
    return fits, {f'dev_{k}': v for k, v in data.items()}


def select(offer, booked, arm, fit, probability):
    return joint.best(predict(features(offer, arm, probability), fit[arm]), offer, booked)


def changed_risk(first, second, threshold=.025):
    return np.abs(first - second).max(axis=(1, 2)) >= threshold


def pair_later_probe(life, controller, factual, alternate, both, monitor):
    state_a, state_b = (life.age(state, MEASURE) for state in (factual, alternate))
    port_a = acquired.port(life, state_a)
    port_b = acquired.port(life, state_b)
    reached = both & (port_a != port_b) & (state_a['balance'] > 0) & (state_b['balance'] > 0)
    changed = np.zeros(len(port_a), dtype=bool)
    if not reached.any():
        return reached, changed
    action = np.where(reached, shared.RENEW, shared.KEEP)
    new_a, measure_a = controller.step(life, state_a, MEASURE, action)
    new_b, measure_b = controller.step(life, state_b, MEASURE, action)
    if not np.all(measure_a['bought'][reached] & measure_b['bought'][reached]
                  & (measure_a['address'][reached] != measure_b['address'][reached])):
        raise ValueError('The alternate wiring failed to change an equal pair of paid probes')

    contact = life.pilot[:, :1]
    first_port = acquired.routed.project(state_a['state'], contact).numpy()
    second_port = acquired.routed.project(state_b['state'], contact).numpy()
    recoded = np.where(reached[:, None], first_port, second_port)
    restored_port = acquired.routed.write(state_b['state'], contact, recoded)
    life.check_write(state_b['state'], restored_port, contact, recoded)
    restored, repair = controller.step(life, state_b | {'state': restored_port}, MEASURE, action)
    np.testing.assert_array_equal(repair['address'][reached], measure_a['address'][reached])
    new_a, new_b, restored = (life.age(state, REEVALUATE) for state in (new_a, new_b, restored))
    fresh, other, rescued = (life.read_witness(state) for state in (new_a, new_b, restored))
    base = inspect(life, new_b, REEVALUATE, np.ones(len(port_a), dtype=int))
    transplant = life.write_witness(new_b, np.where(reached, rescued, other))
    replaced = inspect(life, transplant, REEVALUATE, base['elapsed'])
    signed.check_same(base, replaced, tuple(k for k in base if k != 'witness'), 'The renewed witness changed primary evidence')
    unchanged_a = np.abs(fresh - rescued) < 4e-6
    different = (np.abs(fresh - other) > .001) & (np.abs(rescued - other) > .001)
    changed = reached & unchanged_a & different & changed_risk(compare_risks(base, monitor), compare_risks(replaced, monitor))
    return reached, changed


def execute(life, original, booking, ordinary, controller, monitor, fits, context):
    earlier, age, booked, bought, held = controller.before_decision(life, original, booking, ordinary, context)
    intact_record = life.read_witness(earlier)
    interrupted = life.write_witness(earlier, np.where(bought, held, intact_record))
    restored = life.write_witness(interrupted, intact_record)
    state, cut, rescue = (life.age(start, DECIDE) for start in (earlier, interrupted, restored))
    offer, alternate, recovered = (inspect(life, branch, DECIDE, age) for branch in (state, cut, rescue))
    signed.check_same(offer, alternate, tuple(k for k in offer if k != 'witness'), 'Interrupting evidence changed the primary offer')
    posterior, substitute, rescued = (compare_risks(data, monitor) for data in (offer, alternate, recovered))
    np.testing.assert_allclose(posterior, rescued, rtol=0., atol=4e-6)
    choices = {arm: select(offer, booked, arm, fits, posterior) for arm in MODELS}
    choices.update(INHERITED=controller.inherited(offer, booked, DECIDE),
                   RENEW=joint.absolute(joint.RENEW, offer, booked))
    altered = select(offer, booked, 'ASSESS', fits, substitute)
    np.testing.assert_array_equal(select(offer, booked, 'ASSESS', fits, rescued), choices['ASSESS'])
    arms = {arm: controller.follow(life, state, booked, decision) for arm, decision in choices.items()}

    # Replay the different decision with the intact physical witness to identify the routing path alone.
    changed, _, _, later = controller.follow(life, state, booked, altered)
    factual, _, _, original_later = arms['ASSESS']
    funded = bought & booked & (offer['balance'] > 0)
    risk_move = funded & changed_risk(posterior, substitute)
    switches = (altered >= shared.LEFT) != (choices['ASSESS'] >= shared.LEFT)
    if np.any(switches & ~funded):
        raise ValueError('Removing a purchased witness influenced an unpaired switch')
    redirect, recurrence = pair_later_probe(life, controller, factual, changed, risk_move & switches, monitor)
    actual_redirect = (risk_move & switches & original_later['bought'] & later['bought']
                       & (original_later['address'] != later['address']))
    changed_data = shared.differs(later, original_later, 'registered')

    # Separate use of the same risks by the older learned motor, at one common enacted expenditure.
    def motor_trial(signal):
        scores = predict(reliance.features(offer, 'ASSESS', signal), controller.earlier_motor)
        option = reliance.choose(scores, funded)
        trial, payment = shared.fund(life, state, DECIDE, choices['ASSESS'])
        base = signed.motor_step

        def consumer(carrier, prepared, phase, paid, evidence, read, reference, *models):
            weight = np.where(paid['path'], 0., reliance.WEIGHTS[option])
            combined = (1. - weight) * read + weight * evidence['earlier']
            return base(carrier, prepared, phase, paid, evidence, combined, reference, *models)

        with patch.object(signed, 'motor_step', consumer):
            after, trace = shared.world.world_step(life, trial, DECIDE, payment, controller.repair, controller.motor)
        signed.continuation.balance_check(state, after, [trace])
        return trace

    original_motor, alternate_motor = (motor_trial(value) for value in (posterior, substitute))
    pairs = ('purchase', 'choice', 'routed', 'in_bank', 'raw', 'full_write', 'reference')
    signed.check_same(original_motor, alternate_motor, pairs, 'The isolated motor estimate altered the paired purchase')
    motor_change = shared.differs(original_motor, alternate_motor, 'command') & risk_move
    return {'booked': booked, 'funded': funded, 'risk': risk_move, 'switch': switches, 'probe': redirect,
            'endogenous_probe': actual_redirect, 'return': recurrence, 'endogenous_return': recurrence & actual_redirect,
            'motor': motor_change, 'risk_error': offer['errors'], 'baseline_risk': evaluator.risk(offer, 'SIGNED', monitor),
            'joint': motor_change & switches, 'error': changed_data, 'original_risk': posterior, 'cut_risk': substitute,
            'actual_choice': choices['ASSESS'], 'alternate_choice': altered,
            'actual_later_address': original_later['address'], 'alternate_later_address': later['address'],
            **{f'loss_{arm}': acquired.value((earlier, later)) for arm, (_, earlier, _, later) in arms.items()},
            **{f'error_{arm}': detail['registered'] for arm, (_, _, _, detail) in arms.items()}}


def assess(data):
    funded, booked = data['funded'], data['booked']
    n = int(funded.sum())
    keys = ('risk', 'switch', 'probe', 'endogenous_probe', 'return', 'endogenous_return', 'motor', 'joint', 'error')
    counts = {key: int((funded & data[key]).sum()) for key in keys}
    target = data['risk_error'][funded, :, 0]
    gain_risk = (float(np.square(data['baseline_risk'][funded, :, 0] - target).mean())
                 - float(np.square(data['original_risk'][funded, :, 0] - target).mean())) if n else 0.
    loss = {arm: float(data[f'loss_{arm}'][booked].mean()) if booked.any() else 0. for arm in ARMS}
    error = {arm: float(data[f'error_{arm}'][booked].mean()) if booked.any() else 0. for arm in ARMS}
    gain = min(v for arm, v in loss.items() if arm != 'ASSESS') - loss['ASSESS']
    return {'booked': int(booked.sum()), 'funded': n, **counts, 'loss': loss, 'final': error, 'gain': gain, 'gain_risk': gain_risk,
            'evaluates': n >= 25 and counts['risk'] >= .10 * n,
            'redirects': n >= 25 and counts['switch'] >= .05 * n and counts['probe'] >= 2,
            'closes': n >= 25 and counts['return'] >= 2 and counts['endogenous_return'] >= 1,
            'specialists': n >= 25 and counts['joint'] >= 2,
            'useful': n >= 35 and gain >= .001 and error['ASSESS'] <= min(error.values())}


def job(bundle, upstream, inherited, witness, behavior, repair_spec, earlier, booking_spec, prior_study,
        calibration_spec, policy, aged, learned, timed, evaluation, reliance_record, directory=None):
    args, lineage, options, parts = signed.prepare(bundle, upstream, inherited, witness, behavior, repair_spec,
                                                   earlier, booking_spec, prior_study, calibration_spec, policy, aged)
    seed = args[0]
    if any(row['seed'] != seed or row['lineage'] != lineage for row in (learned, timed, evaluation, reliance_record)):
        raise ValueError('The continued carrier inherited outputs from a different substrate')
    original, booking, repair, ordinary, motor = parts
    memory = FILES.read_file(reliance_record['archive'])
    old_motor = {key: memory[f'fit_ASSESS_{key}'] for key in ('center', 'scale', 'weights', 'mean')}
    controller = Controller(previous.prior_heads(timed), previous.recurring.fitted(learned),
                            reliance.inherited_heads(evaluation), old_motor, repair, motor)
    monitor, arrays = calibration(samples(args, False, CALIBRATE, *options), original, booking, ordinary, controller)
    fit, training_data = training(samples(args, False, DEV, *options), original, booking, ordinary, controller, monitor)
    arrays.update(training_data)
    for name, head in (('monitor', monitor), ('value', fit)):
        arrays.update({f'{name}_{arm}_{key}': v for arm, model in head.items() for key, v in model.items()})
    result = {'seed': seed, 'lineage': lineage, 'result': {}}
    for law, shifted in relay.LAWS:
        result['result'][law] = {}
        for context in signed.parent.MODES:
            cases = [execute(life, original, booking, ordinary, controller, monitor, fit, context)
                     for life in samples(args, shifted, HELD, *options)]
            data = relay.live.early.concatenate(cases)
            result['result'][law][context] = assess(data)
            arrays.update({f'{law}_{context}_{k}': v for k, v in data.items()})
    if directory is not None:
        result['archive'] = FILES.save_file(directory, seed, 'recursive_reliability_routing', arrays)
        print(f'{seed}: continued evaluation, wiring and new paid measurement evaluated', flush=True)
    return result, arrays


def report(rows):
    lines = ['# P7aw paid reliability, routing and renewed evaluation', '', f'Audited {len(rows)} substrates.', '']
    for law, _ in relay.LAWS:
        for context in signed.parent.MODES:
            parts = [row['result'][law][context] for row in rows]
            lines += [f'## {law} {context}', '', *(f'{key} {sum(row[key] for row in parts)}/{len(parts)}.'
                       for key in ('evaluates', 'redirects', 'closes', 'specialists', 'useful')), '']
            counts = ('booked', 'funded', 'risk', 'switch', 'probe', 'endogenous_probe', 'return', 'endogenous_return',
                      'motor', 'joint', 'error')
            lines += [*(f'{key} {sum(p[key] for p in parts)}.' for key in counts), '',
                      f'Median verification gain {median(p["gain"] for p in parts):+.6f}.',
                      f'Median signed-risk Brier gain {median(p["gain_risk"] for p in parts):+.6f}.', '']
            for metric in ('loss', 'final'):
                lines += [*(f'{metric} {arm} {median(p[metric][arm] for p in parts):.6f}.' for arm in ARMS), '']
    return '\n'.join(lines)


if __name__ == '__main__':
    run('run_p7aw_recursive_reliability_routing', OUT, SOURCES, inputs, job, report, FILES.read_file, __doc__)
