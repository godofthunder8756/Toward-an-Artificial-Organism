"""Learn and perturb an independently stored estimate of a corrected read's reliability."""

import json
from copy import copy
from pathlib import Path
from statistics import median
from unittest.mock import patch

import numpy as np

import run_p7ar_joint_probe_policy as joint
from run_p6w_contextual_witness_correction import predict
from tools.engineering_run import run


shared, signed, acquired, recurring = joint.shared, joint.signed, joint.acquired, joint.recurring
relay, chain, FILES = joint.relay, joint.chain, joint.FILES
OUT = Path('p7as_calibration_reliability/discovery')
SOURCES = ('../docs/P7AS_CALIBRATION_RELIABILITY_PROTOCOL.md', 'run_p7as_calibration_reliability.py',
           'test_p7as_calibration_reliability.py', str(joint.OUT / 'raw.json'), *joint.SOURCES)
DEV, HELD = range(5880, 5886), range(5890, 5897)
PHASE, ERROR_LIMIT = 8, .23
MODELS = ('WITNESS', 'SIGNED', 'RAW')


def split_scatter(samples, path):
    difference = samples[:, [0, 2]] - samples[:, [1, 3]]
    variance = np.square(difference).sum(axis=(1, 2)) / (4 * np.maximum(1, path.sum(1)))
    return np.log1p(20. * np.sqrt(variance))


class WitnessCarrier(recurring.ExtendedProbe):
    def __init__(self, initial, axes, seed, offset, shifted, monitor, behavior, *, variable=True):
        super().__init__(initial, axes, seed, offset, shifted, monitor, behavior)
        self.witness = self.pilot[:, 1:]
        rng = np.random.default_rng(np.random.SeedSequence([seed, offset, 96517]))
        shape = (len(self.bias), initial.size)
        unstable = rng.random(shape) < .45
        renew = rng.random(shape) < (.26 if shifted else .16)
        for index in range(1, len(unstable)):
            unstable[index] = np.where(renew[index], unstable[index], unstable[index - 1])
        high, low = (.205, .025) if shifted else (.17, .02)
        variance = np.where(unstable, high, low) if variable else np.full(shape, np.sqrt(.45 * high**2 + .55 * low**2))
        self.pilot_noise = rng.normal(size=self.pilot_noise.shape) * variance[:, :, None, None]
        self.adc_jitter = rng.normal(size=self.independent_noise.shape) * (1.45 * variance[:, :, None])
        self.witness_read_noise = rng.normal(0., .025 if shifted else .015, shape)
        self.witness_loss = rng.random(shape) < (.12 if shifted else .08)
        self.challenge = rng.choice((-1., 1.), size=(initial.size, 2)) * .42

    def read_witness(self, carrier):
        return acquired.routed.project(carrier['state'], self.witness).numpy()[:, 0]

    def write_witness(self, carrier, value):
        before = carrier['state']
        updated = acquired.routed.write(before, self.witness, np.asarray(value)[:, None])
        self.check_write(before, updated, self.witness, np.asarray(value)[:, None])
        before_record, after_record = self.read_store(carrier), self.read_store(carrier | {'state': updated})
        if not np.allclose(before_record, after_record, rtol=0., atol=1e-8):
            raise ValueError('Writing a reliability witness also altered the ordinary signed calibration')
        return carrier | {'state': updated}

    def launch(self, *args):
        start, booked = super().launch(*args)
        return self.write_witness(start, np.zeros(len(booked))), booked

    def age(self, carrier, phase):
        aged = super().age(carrier, phase)
        return self.write_witness(aged, self.read_witness(carrier) * .87 * ~self.witness_loss[phase - 5])

    def update_witness(self, carrier, payment, path):
        scatter = split_scatter(payment['adc'], path)
        if not np.any(payment['bought']):
            return carrier
        held = np.where(payment['bought'], scatter, self.read_witness(carrier))
        return self.write_witness(carrier, held)

    def calibrate(self, aged, phase, action, model, *, cut=None):
        hold, payment = super().calibrate(aged, phase, action, model, cut=cut)
        if cut is not None:
            payment_for_witness = payment | {'bought': payment['bought'] & ~cut}
        else:
            payment_for_witness = payment
        path = np.broadcast_to(payment['bought'][:, None], (len(action), 2))
        return self.update_witness(hold, payment_for_witness, path), payment

    def probe_lane(self, aged, phase, enabled):
        hold, payment = super().probe_lane(aged, phase, enabled)
        return self.update_witness(hold, payment, payment['path']), payment

    def sense(self, carrier, phase):
        offer, independent = super().sense(carrier, phase)
        index = phase - 5
        return offer | {'content': offer['content'] + self.adc_jitter[index],
                        'witness': self.read_witness(carrier) + self.witness_read_noise[index]}, independent


def inputs():
    runs = json.loads((joint.OUT / 'raw.json').read_text(encoding='utf-8'))['runs']
    lookup = {row['seed']: row for row in runs}
    return [(*prior, lookup[prior[1]['seed']]) for prior in recurring.inputs()]


def prior_heads(learned):
    tape = FILES.read_file(learned['archive'])
    return {phase: {name: {key: tape[f'fit_{phase}_{name}_{key}'] for key in ('center', 'scale', 'weights', 'mean')}
                    for name in joint.MODELS} for phase in joint.PHASES}


def samples(args, shifted, offsets, variance, threshold, prior, monitor, behavior, *, variable=True):
    axes = signed.parent.parent.parent.geometry(args)
    for trial in chain.study.sample(args, shifted, offsets, variance, threshold, prior):
        yield WitnessCarrier(trial, axes, args[0], int(trial.tape['offset'][0]), shifted, monitor, behavior, variable=variable)


def inspect(life, state, phase, elapsed):
    offer, check = acquired.observations(life, state, phase)
    corrected = signed.affine(offer['content'], offer['condition'])
    return offer | {'elapsed': elapsed, 'corrected': corrected, 'error': np.abs(corrected - check) > ERROR_LIMIT}


def features(offer, model):
    first = signed.features(offer, 'RAW')
    common = (first, np.abs(offer['content'] - offer['earlier']), offer['port'], offer['balance'], offer['elapsed'])
    if model == 'RAW':
        return np.column_stack(common)
    calibrated = (*common, offer['condition'], offer['corrected'], np.abs(offer['corrected'] - offer['earlier']))
    if model == 'SIGNED':
        return np.column_stack(calibrated)
    return np.column_stack((*calibrated, offer['witness'], offer['witness'] * offer['elapsed'],
                            offer['witness'][:, None] * np.abs(offer['corrected'] - offer['earlier'])))


def risk(offer, model, fits):
    return predict(features(offer, model), fits[model]).clip(.01, .99)


def start_life(life, original, booking, repair, ordinary, motor, context):
    state, booked = acquired.start_life(life, original, booking, repair, ordinary, motor, context)
    elapsed = np.where(life.read_witness(state) > 1e-8, 1, 4)
    return state, booked, elapsed


def prior_state(life, original, booking, repair, ordinary, motor, carrier, clock, context):
    state, booked, elapsed = start_life(life, original, booking, repair, ordinary, motor, context)
    for phase in (6, 7):
        offer, _ = acquired.observations(life, state, phase)
        action = joint.choose(offer, phase, booked, 'SIGNED', carrier, clock)
        updated, row = shared.step(life, state, phase, action, repair, motor)
        state = life.age(updated, phase + 1)
        elapsed = np.where(row['bought'], 1, elapsed + 1)
    return state, booked, elapsed


def train(lives, original, booking, repair, ordinary, motor, carrier, clock):
    records = []
    for life in lives:
        state, booked, elapsed = prior_state(life, original, booking, repair, ordinary, motor, carrier, clock, 'SCHEDULED')
        records.append(inspect(life, state, PHASE, elapsed) | {'booked': booked})
    data = relay.live.early.concatenate(records)
    eligible = data['booked']
    fits = {model: chain.study.ridge(features(data, model)[eligible], data['error'][eligible].astype(float)) for model in MODELS}
    alarm = data['error'][eligible].mean(0).clip(.18, .72)
    arrays = {f'dev_{k}': v for k, v in data.items()} | {'alarm': alarm}
    arrays.update({f'fit_{name}_{k}': v for name, fit in fits.items() for k, v in fit.items()})
    return fits, alarm, arrays


def exchange(offer, booked, record):
    replacement = record.copy()
    same = (np.minimum(offer['elapsed'], 4), offer['balance'])
    for age in np.unique(same[0]):
        for bank in np.unique(same[1]):
            peer = booked & (same[0] == age) & (same[1] == bank)
            replacement[peer] = np.roll(record[peer], 1)
    return replacement


def motor_use(life, state, phase, choice, probability, repair, motor):
    funded, payment = shared.fund(life, state, phase, choice)
    original_step = signed.motor_step

    def reliability_step(carrier, funded_state, period, paid, offer, reading, reference, *models):
        weight = np.where(paid['path'], 0., probability)
        adjusted = (1. - weight) * reading + weight * offer['earlier']
        return original_step(carrier, funded_state, period, paid, offer, adjusted, reference, *models)

    with patch.object(signed, 'motor_step', reliability_step):
        final, trace = shared.world.world_step(life, funded, phase, payment, repair, motor)
    signed.continuation.balance_check(state, final, [trace])
    return trace


def execute(life, original, booking, repair, ordinary, motor, carrier, clock, fits, alarm, context):
    state, booked, elapsed = prior_state(life, original, booking, repair, ordinary, motor, carrier, clock, context)
    offer = inspect(life, state, PHASE, elapsed)
    scores = {model: risk(offer, model, fits) for model in MODELS}
    value = life.read_witness(state)
    alternate = life.write_witness(state, exchange(offer, booked, value))
    read = inspect(life, alternate, PHASE, elapsed)
    primary = ('content', 'earlier', 'condition', 'corrected', 'error', 'balance', 'port')
    signed.check_same(read, offer, primary, 'Witness exchange altered the signed estimate, primary input or resources')
    replacement = risk(read, 'WITNESS', fits)
    restored = inspect(life, life.write_witness(alternate, value), PHASE, elapsed)
    np.testing.assert_allclose(risk(restored, 'WITNESS', fits), scores['WITNESS'], rtol=0., atol=4e-6)

    challenged = copy(life)
    challenged.adc_jitter = life.adc_jitter.copy()
    challenged.adc_jitter[PHASE - 5] += life.challenge
    product = inspect(challenged, state, PHASE, elapsed)
    signed.check_same(product, offer, ('witness', 'condition', 'balance', 'port'), 'A primary-sensor perturbation changed the internal witness')
    actual_alarm = scores['WITNESS'] >= alarm
    challenged_alarm = risk(product, 'WITNESS', fits) >= alarm

    choice = joint.choose(offer, PHASE, booked, 'SIGNED', carrier, clock)
    intact = motor_use(life, state, PHASE, choice, scores['WITNESS'], repair, motor)
    swapped = motor_use(life, state, PHASE, choice, replacement, repair, motor)
    rescue = motor_use(life, state, PHASE, choice, risk(restored, 'WITNESS', fits), repair, motor)
    fixed = ('choice', 'purchase', 'routed', 'in_bank', 'raw', 'reference', 'full_write')
    signed.check_same(swapped, intact, fixed, 'Reliance changed the preceding primary data, purchase or repair address')
    signed.check_same(rescue, intact, (*fixed, 'command', 'registered', 'actions', 'earned_token'),
                      'Restoring the internal witness failed to recover the original action')
    changed = shared.differs(intact, swapped, 'registered')
    commands = shared.differs(intact, swapped, 'command')
    if np.any((changed | commands) & ~booked):
        raise ValueError('The witness effect escaped its paired booking cohort')
    return {'booked': booked, 'eligible': booked & (elapsed < 4), 'error': offer['error'], 'alarm': actual_alarm,
            'witness': offer['witness'], 'altered': replacement, 'alarm_change': ((replacement >= alarm) != actual_alarm).any(1),
            'primary_only': ((product['error'] != offer['error']) & (challenged_alarm == actual_alarm)).any(1),
            'challenged_error': product['error'], 'challenged_alarm': challenged_alarm,
            'command_change': commands, 'data_change': changed, 'intact_error': intact['registered'],
            'altered_error': swapped['registered'], **scores}


def assess(data):
    use, booked = data['eligible'], data['booked']
    count = int(use.sum())
    y = data['error'][use]
    loss = {model: float(np.square(data[model][use] - y).mean()) if count else 0. for model in MODELS}
    gain = min(loss['SIGNED'], loss['RAW']) - loss['WITNESS']
    alarm, error = data['alarm'][use], data['error'][use]
    counts = {key: int(data[key][use].sum()) for key in ('alarm_change', 'primary_only', 'command_change', 'data_change')}
    false_alarm = int(np.sum(alarm & ~error))
    missed = int(np.sum(error & ~alarm))
    return {'booked': int(booked.sum()), 'eligible': count, 'brier': loss, 'gain': gain, 'false_alarm': false_alarm,
            'missed': missed, **counts,
            'predicts': count >= 25 and gain >= .002,
            'dissociates': count >= 25 and counts['alarm_change'] >= .05 * count and counts['primary_only'] >= .10 * count
                           and false_alarm >= 2 and missed >= 2,
            'motor_use': count >= 25 and counts['command_change'] >= .03 * count and counts['data_change'] >= 1}


def job(bundle, upstream, inherited, witness, behavior, repair_spec, earlier, booking_spec, previous,
        calibration, policy, aged, learned, timed, directory=None):
    args, lineage, options, shared_inputs = signed.prepare(bundle, upstream, inherited, witness, behavior, repair_spec, earlier,
                                                            booking_spec, previous, calibration, policy, aged)
    seed = args[0]
    if any(row['seed'] != seed or row['lineage'] != lineage for row in (learned, timed)):
        raise ValueError('The reliability assay inherited a different carrier')
    carrier, clock = prior_heads(timed), recurring.fitted(learned)
    fit, alarm, arrays = train(samples(args, False, DEV, *options), *shared_inputs, carrier, clock)
    row = {'seed': seed, 'lineage': lineage, 'result': {}}
    for law, shifted in relay.LAWS:
        row['result'][law] = {}
        for context in signed.parent.MODES:
            data = relay.live.early.concatenate([execute(life, *shared_inputs, carrier, clock, fit, alarm, context)
                                                 for life in samples(args, shifted, HELD, *options)])
            row['result'][law][context] = assess(data)
            arrays.update({f'{law}_{context}_{k}': v for k, v in data.items()})
    clean_fit, clean_alarm, clean_arrays = train(samples(args, False, DEV, *options, variable=False), *shared_inputs, carrier, clock)
    constant = relay.live.early.concatenate([execute(life, *shared_inputs, carrier, clock, clean_fit, clean_alarm, 'SCHEDULED')
                                             for life in samples(args, False, HELD, *options, variable=False)])
    row['constant_variance'] = assess(constant)
    arrays.update({f'constant_fit_{k}': v for k, v in clean_arrays.items()})
    arrays.update({f'constant_held_{k}': v for k, v in constant.items()})
    if directory is not None:
        row['archive'] = FILES.save_file(directory, seed, 'calibration_reliability', arrays)
        print(f'{seed}: independent reliability forecast and paired sensor-use interventions evaluated', flush=True)
    return row, arrays


def report(rows):
    lines = ['# P7as internal evaluation of a signed calibration', '', f'Audited {len(rows)} substrates.', '']
    for law, _ in relay.LAWS:
        for context in signed.parent.MODES:
            checks = [row['result'][law][context] for row in rows]
            lines += [f'## {law} {context}', '', *(f'{key} {sum(z[key] for z in checks)}/{len(checks)}.'
                       for key in ('predicts', 'dissociates', 'motor_use')), '', '| Model | Held Brier loss |', '| --- | ---: |']
            lines += [f'| {name} | {median(r["brier"][name] for r in checks):.6f} |' for name in MODELS]
            counts = ('booked', 'eligible', 'alarm_change', 'primary_only', 'false_alarm', 'missed', 'command_change', 'data_change')
            lines += ['', *(f'{key} {sum(r[key] for r in checks)}.' for key in counts), '',
                      f'Median Brier gain over both controls {median(r["gain"] for r in checks):+.6f}.', '']
    constant = [r['constant_variance'] for r in rows]
    lines += ['## Constant-variance scheduled comparison', '', f'Prediction gate {sum(r["predicts"] for r in constant)}/{len(rows)}.',
              f'Median Brier gain {median(r["gain"] for r in constant):+.6f}.', '']
    return '\n'.join(lines)


if __name__ == '__main__':
    run('run_p7as_calibration_reliability', OUT, SOURCES, inputs, job, report, FILES.read_file, __doc__)
