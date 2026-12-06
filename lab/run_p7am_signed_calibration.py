"""Calibrate the primary read circuit with four earned reference samples."""

from pathlib import Path
from statistics import median

import numpy as np
import torch

import run_p7al_repeated_paid_calibration_feedback as continuation
from run_p6w_contextual_witness_correction import predict
from tools.engineering_run import run


parent = continuation.parent
base, cell, world = continuation.base, continuation.cell, continuation.world
relay, chain, FILES = continuation.relay, continuation.chain, continuation.FILES
OUT = Path('p7am_signed_calibration/discovery')
SOURCES = ('../docs/P7AM_SIGNED_CALIBRATION_PROTOCOL.md', 'run_p7am_signed_calibration.py',
           'test_p7am_signed_calibration.py', *continuation.SOURCES)
PHASES = continuation.PHASES
FRESH_ROUNDS = (5, 7)
LEVELS = np.array([-.25, -.25, .25, .25])
MODELS = ('SIGNED', 'MAGNITUDE', 'ONE_LEVEL', 'RAW')
ARMS = (*MODELS, 'AFFINE', 'SAVE')
CONTROLS = ('MAGNITUDE', 'ONE_LEVEL', 'RAW', 'SAVE')
DEV = range(5760, 5765)
HELD = range(5770, 5777)
PAIR_TOLERANCE = 4e-6
READ_LIMIT = 1.5


def gain_and_offset(samples):
    lo = samples[:, :2].mean(1)
    hi = samples[:, 2:].mean(1)
    return np.column_stack(((hi + lo) / 2., (hi - lo) / .50 - 1.))


def affine(content, calibration):
    offset, gain_shift = np.split(calibration, 2, axis=1)
    return ((content - offset) / (1. + gain_shift).clip(.55, 1.65)).clip(-READ_LIMIT, READ_LIMIT)


def features(offer, model):
    raw, prior, calibration = (offer[k] for k in ('content', 'earlier', 'condition'))
    common = (raw, prior, raw - prior, offer['gap'], offer['history'])
    if model == 'RAW':
        return np.column_stack(common)
    if model == 'ONE_LEVEL':
        return np.column_stack((*common, calibration[:, :2], raw * calibration[:, :2]))
    offset, gain = np.split(calibration, 2, axis=1)
    predictor = affine(raw, calibration) - raw if model == 'SIGNED' else offset * (prior - raw)
    return np.column_stack((*common, offset, gain, raw * gain, predictor))


class SignedCalibration(continuation.LongCalibration):
    def __init__(self, initial, axes, seed, offset, shifted, monitor, behavior):
        super().__init__(initial, axes, seed, offset, shifted, monitor, behavior)
        self.storage = torch.cat((self.pending, self.condition), dim=1)
        rng = np.random.default_rng(np.random.SeedSequence([seed, offset, 87201]))
        shape = (len(PHASES), initial.size, 2)
        bias = rng.normal(0., .22 if shifted else .18, shape).clip(-.50, .50)
        deviation = rng.normal(0., .24 if shifted else .21, shape).clip(-.37, .48)
        turnover = rng.random(shape) < (.33 if shifted else .18)
        for i in range(1, len(PHASES)):
            bias[i] = np.where(turnover[i], bias[i], bias[i - 1])
            deviation[i] = np.where(turnover[i], deviation[i], deviation[i - 1])
        self.bias = bias
        self.gain = 1. + deviation
        self.independent_noise = rng.normal(0., .05 if shifted else .035, shape)
        self.store_noise = rng.normal(0., .018 if shifted else .012, (*shape[:2], 4))

    def launch(self, *args):
        start, booked, _ = super().launch(*args)
        state = world.live.write(start['state'], self.storage, np.zeros((len(booked), 4)))
        return start | {'state': state}, booked

    def age(self, carrier, phase):
        i = phase - PHASES[0]
        old = self.read_store(carrier)
        surviving = cell.DECAY * old * np.tile(~self.calibration_failure[i], (1, 2))
        return carrier | {'state': world.live.write(carrier['state'], self.storage, surviving)}

    def read_store(self, carrier):
        return world.live.projection(carrier['state'], self.storage).numpy()

    def transfer(self, signal, i):
        return self.gain[i] * signal + self.bias[i]

    def sense(self, carrier, phase):
        i = phase - PHASES[0]
        source = super().observe(carrier, phase)
        main = source['content']
        condition = self.read_store(carrier) + self.store_noise[i]
        observed = source | {'content': self.transfer(main.clip(-READ_LIMIT, READ_LIMIT), i),
                             'earlier': source['earlier'].clip(-READ_LIMIT, READ_LIMIT), 'condition': condition}
        # This independently noisy reading is only an outcome and a development label.
        primary_noise = self.schedules[phase].current * (self.initial.scale / carrier['scale'])
        reference = (main - primary_noise).clip(-READ_LIMIT, READ_LIMIT) + self.independent_noise[i]
        return observed, reference

    def calibrate(self, aged, phase, action, model, *, cut=None):
        bought = action == cell.REFRESH
        spent = action != cell.SAVE
        if np.any(spent & (aged['balance'] < 1)) or not np.isin(action, (cell.SAVE, cell.PROTECT, cell.REFRESH)).all():
            raise ValueError('Reference or protection pulse attempted without earned power')
        diverted = bought & cut if cut is not None else np.zeros_like(bought)
        i = phase - PHASES[0]
        old = self.read_store(aged)
        payment = {'purchase': action, 'bought': bought, 'spent': spent, 'in_bank': aged['balance']}
        if not np.any(bought):
            return aged, payment | {'delivered': old[:, :2], 'full_write': old, 'adc': np.zeros_like(self.pilot_noise[i])}
        levels = np.full_like(LEVELS, .25) if model == 'ONE_LEVEL' else LEVELS
        original = aged['state']
        pulse_scale = aged['scale']
        idle = world.live.projection(original, self.pilot).numpy()
        samples = []
        for j, level in enumerate(levels):
            voltage = np.where(bought[:, None], level * pulse_scale, idle)
            pulse = world.live.write(original, self.pilot, voltage)
            signal = world.live.projection(pulse, self.pilot).numpy() / pulse_scale
            noise = self.pilot_noise[i, :, j]
            samples.append(self.transfer(signal, i) + noise)
        adc = np.stack(samples, axis=1)
        if model == 'MAGNITUDE':
            magnitude = np.sqrt(np.square(adc - levels[None, :, None]).mean(1))
            receipt = np.column_stack((magnitude, np.zeros_like(magnitude)))
        elif model == 'ONE_LEVEL':
            residual = adc.mean(1) - levels[0]
            receipt = np.column_stack((residual, np.zeros_like(residual)))
        else:
            receipt = gain_and_offset(adc)
        held = np.where((bought & ~diverted)[:, None], receipt, old)
        active = original
        for section in (slice(0, 2), slice(2, 4)):
            active = world.live.write(active, self.storage[:, section], held[:, section])
            # Reuse the disconnected pilot contact between calibration reads.
            sink = np.where(diverted[:, None], receipt[:, section], idle)
            active = world.live.write(active, self.pilot, sink)
            if not np.allclose(world.live.projection(active, self.pilot).numpy(), sink, rtol=0., atol=1e-8):
                raise ValueError('A diverted write did not reach the disconnected pilot')
        funded = aged | {'state': active, 'balance': aged['balance'] - bought.astype(np.int8)}
        controlled = {'data': world.live.projection(active, self.initial.contacts).numpy(), 'live': self.read_store(funded)}
        expected = {'data': world.live.projection(original, self.initial.contacts).numpy(), 'live': held}
        if not base.same(controlled, expected, tuple(expected)):
            distances = {k: float(np.abs(controlled[k] - expected[k]).max()) for k in expected}
            raise ValueError(f'A paid calibration write missed its contact or altered the data {distances}')
        return funded, payment | {'delivered': held[:, :2], 'full_write': held, 'adc': np.where(bought[:, None, None], adc, 0.)}


def samples(args, shifted, offsets, variance, threshold, prior, monitor, behavior):
    axes = parent.parent.parent.geometry(args)
    for trial in chain.study.sample(args, shifted, offsets, variance, threshold, prior):
        yield SignedCalibration(trial, axes, args[0], int(trial.tape['offset'][0]), shifted, monitor, behavior)


def scheduled_purchase(carrier, phase, eligible, model):
    due = phase in FRESH_ROUNDS and model != 'SAVE'
    return np.where(due & eligible & (carrier['balance'] > 0), cell.REFRESH, cell.SAVE).astype(np.int8)


def correct(offer, model, fitted):
    raw = offer['content']
    if model == 'AFFINE':
        return affine(raw, offer['condition'])
    if model == 'SAVE':
        model = 'RAW'
    return (raw + predict(features(offer, model), fitted[model]).clip(-.65, .65)).clip(-READ_LIMIT, READ_LIMIT)


def motor_step(life, funded, phase, purchase, offer, corrected, reference, repair, motor):
    rows = len(corrected)
    direct = offer | {'content': corrected}
    state, outcome = life.act_prepared(funded, phase, purchase, direct, np.zeros(rows, dtype=np.int8),
                                      np.zeros_like(corrected), repair, motor)
    if not base.same({'held': life.read_store(state)}, {'held': purchase['full_write']}, ('held',)):
        raise ValueError('The repair changed the persistent calibration')
    return state, outcome | {'raw': offer['content'], 'corrected': corrected, 'reference': reference,
                             'input_adc': offer['condition'], 'read_loss': np.square(corrected - reference).mean(1)}


def round_step(life, state, phase, booked, model, fitted, repair, motor):
    aged = life.age(state, phase)
    paid = scheduled_purchase(aged, phase, booked, model)
    funded, purchase = life.calibrate(aged, phase, paid, model)
    offer, reference = life.sense(funded, phase)
    reading = correct(offer, model, fitted[phase])
    return motor_step(life, funded, phase, purchase, offer, reading, reference, repair, motor)


def train(lives, original, booking, repair, ordinary, motor):
    rows = {(phase, arm): [] for phase in PHASES for arm in MODELS}
    for life in lives:
        state, booked = life.launch(original, booking, repair, ordinary, 'SCHEDULED')
        stores = dict.fromkeys(MODELS, life.read_store(state))
        for phase in PHASES:
            paired = {}
            for model in MODELS:
                recorded = world.live.write(state['state'], life.storage, stores[model])
                aged = life.age(state | {'state': recorded}, phase)
                choice = scheduled_purchase(aged, phase, booked, model)
                funded, purchase = life.calibrate(aged, phase, choice, model)
                offer, reference = life.sense(funded, phase)
                stores[model] = life.read_store(funded)
                paired[model] = offer, reference
                if model == 'RAW':
                    raw_funded, raw_payment = funded, purchase
            raw, raw_reference = paired['RAW']
            for model, (offer, reference) in paired.items():
                fixed = ('content', 'earlier', 'gap', 'balance', 'history')
                check_same(offer | {'reference': reference}, raw | {'reference': raw_reference}, (*fixed, 'reference'),
                           'Calibration learners did not receive matched data, funds and targets')
                common = raw | {'condition': offer['condition']}
                observed = features(common, model)
                rows[phase, model].append({'x': observed[booked], 'delta': (raw_reference - raw['content'])[booked]})
            state, _ = motor_step(life, raw_funded, phase, raw_payment, raw, raw['content'], raw_reference, repair, motor)
    fitted, archive = {phase: {} for phase in PHASES}, {}
    for (phase, model), parts in rows.items():
        data = relay.live.early.concatenate(parts)
        fitted[phase][model] = chain.study.ridge(data['x'], data['delta'])
        archive.update({f'fit_{phase}_{model}_{k}': v for k, v in fitted[phase][model].items()})
        archive.update({f'dev_{phase}_{model}_{k}': v for k, v in data.items()})
    return fitted, archive


def check_same(actual, expected, keys, message):
    changed = [k for k in keys if not np.allclose(actual[k], expected[k], rtol=0., atol=PAIR_TOLERANCE)]
    if changed:
        raise ValueError(f'{message}: {changed}')


def execute(life, original, booking, repair, ordinary, motor, fitted, context):
    start, booked = life.launch(original, booking, repair, ordinary, context)
    arms = {}
    for model in ARMS:
        state, arms[model] = start, []
        for phase in PHASES:
            state, trace = round_step(life, state, phase, booked, model, fitted, repair, motor)
            arms[model].append(trace)
        continuation.balance_check(start, state, arms[model])

    immediate, later = arms['SIGNED'][:2]
    phase = PHASES[0]
    target = booked & immediate['bought']
    aged = life.age(start, phase)
    diverted, payment = life.calibrate(aged, phase, immediate['purchase'], 'SIGNED', cut=target)
    held, independent = life.sense(diverted, phase)
    altered_reading = correct(held, 'SIGNED', fitted[phase])
    _, cut = motor_step(life, diverted, phase, payment, held, altered_reading, independent, repair, motor)
    fixed = ('purchase', 'spent', 'in_bank', 'raw', 'routed', 'adc', 'reference')
    check_same(cut, immediate, fixed, 'The calibration diversion changed the actual effort, route or first-order input')

    restored = diverted | {'state': world.live.write(diverted['state'], life.storage, immediate['full_write'])}
    rescued, label = life.sense(restored, phase)
    _, recovery = motor_step(life, restored, phase, payment | {'delivered': immediate['delivered'],
                                                                'full_write': immediate['full_write']},
                             rescued, correct(rescued, 'SIGNED', fitted[phase]), label, repair, motor)
    outputs = ('corrected', 'command', 'actions', 'registered', 'earned_token', 'next_balance')
    check_same(recovery, immediate, outputs, 'Reinstating the calibration failed to restore the original repair')

    # Hold the paid round's actual repair and payment fixed to isolate the carried record later.
    resumed, paired = motor_step(life, diverted, phase, payment, held, immediate['corrected'], independent, repair, motor)
    check_same(paired, immediate, (*fixed, *outputs), 'The delayed-only cut changed the current repair or payment')
    _, delay_cut = round_step(life, resumed, PHASES[1], booked, 'SIGNED', fitted, repair, motor)
    check_same(delay_cut, later, fixed, 'The delayed-only cut changed the offered primary reading, route or purchase')
    resumed = resumed | {'state': world.live.write(resumed['state'], life.storage, immediate['full_write'])}
    _, delay_rescue = round_step(life, resumed, PHASES[1], booked, 'SIGNED', fitted, repair, motor)
    check_same(delay_rescue, later, (*fixed, *outputs), 'Restoring the carried calibration failed to restore the later repair')
    moved, delayed = cut['command'] != immediate['command'], delay_cut['command'] != later['command']
    observed = (cut['registered'] != immediate['registered']).any(1)
    delayed_error = (delay_cut['registered'] != later['registered']).any(1)
    if np.any((moved | delayed | observed | delayed_error) & ~target):
        raise ValueError('Calibration changed a case outside the physically diverted writes')

    outputs = ('verification', 'registered', 'read_loss', 'raw', 'corrected', 'command', 'earned_token', 'in_bank',
               'purchase', 'adc', 'full_write')
    collected = {model: {k: np.stack([row[k] for row in records], axis=1) for k in outputs}
                 for model, records in arms.items()}
    audit = {'booked': booked, 'target': target, 'moved': moved, 'delayed': delayed, 'changed_error': observed,
             'delayed_error': delayed_error, 'cut_command': cut['command'], 'cut_error': cut['registered'],
             'delayed_command': delay_cut['command'], 'delayed_target': delay_cut['registered']}
    return collected | {'input': audit}


def assess(archive):
    audit = archive['input']
    use, target = audit['booked'], audit['target']
    booked, paid = int(use.sum()), int(target.sum())
    ledger = {}
    for model in ARMS:
        a = archive[model]
        fields = {'reading': a['read_loss'][target, 0], 'aged': a['read_loss'][target, 1],
                  'verify': a['verification'][use], 'terminal': a['registered'][use, -1],
                  'payments': a['earned_token'][use], 'refresh': a['purchase'][use] == cell.REFRESH}
        ledger[model] = {key: float(value.mean()) if value.size else 0. for key, value in fields.items()}
    worth = {key: min(ledger[model][key] for model in CONTROLS) - ledger['SIGNED'][key]
             for key in ('reading', 'aged', 'verify', 'terminal')}
    worth['affine_reading'] = ledger['AFFINE']['reading'] - ledger['SIGNED']['reading']
    worth['affine_verify'] = ledger['AFFINE']['verify'] - ledger['SIGNED']['verify']
    counts = {key: int(audit[key].sum()) for key in ('moved', 'delayed', 'changed_error', 'delayed_error')}
    return {'booked': booked, 'paid': paid, 'arms': ledger, **worth, **counts,
            'measurement': paid >= 25 and worth['reading'] >= .0025,
            'causal': paid >= 25 and counts['moved'] >= .20 * paid and counts['delayed'] >= .10 * paid
                      and counts['changed_error'] >= .03 * paid and counts['delayed_error'] >= .02 * paid,
            'continuity': booked >= 35 and worth['verify'] >= .003 and worth['terminal'] >= .01,
            'over_affine': paid >= 25 and worth['affine_reading'] >= .0025 and worth['affine_verify'] >= .003}


def prepare(bundle, upstream, inherited, witness, behavior, repair_spec, earlier, booking_spec, previous,
            calibration, policy, aged):
    args, lineage, variance, threshold, prior = relay.prepared(bundle, upstream, inherited)
    seed = args[0]
    if any(entry['seed'] != seed or entry['lineage'] != lineage for entry in
           (witness, behavior, repair_spec, earlier, booking_spec, previous, calibration, policy, aged)):
        raise ValueError('Signed calibration inherited inputs from a different carrier')
    monitor, _ = chain.closure.weights_of(witness)
    repair, ranks = base.history.parent.models(repair_spec)
    motor = parent.parent.parent.archive_motor(previous)
    booking = cell.bookings.fit_as_inherited(booking_spec)
    development = parent.timing.parent.inherited_fit(earlier)

    def ordinary(life, state, phase):
        return base.decide(life.quote(state, phase)[1], phase, 'CHECK', development)

    options = (variance, threshold, prior, monitor, chain.weights_of(behavior))
    return args, lineage, options, (ranks['LEARNED'], booking, repair, ordinary, motor)


def job(bundle, upstream, inherited, witness, behavior, repair_spec, earlier, booking_spec, previous,
        calibration, policy, aged, directory=None):
    args, lineage, options, shared = prepare(bundle, upstream, inherited, witness, behavior, repair_spec, earlier,
                                              booking_spec, previous, calibration, policy, aged)
    fitted, arrays = train(samples(args, False, DEV, *options), *shared)
    seed = args[0]
    row = {'seed': seed, 'lineage': lineage, 'result': {}}
    for law, shifted in relay.LAWS:
        row['result'][law] = {}
        for context in parent.MODES:
            trials = [execute(life, *shared, fitted, context)
                      for life in samples(args, shifted, HELD, *options)]
            merged = {model: relay.live.early.concatenate([trial[model] for trial in trials]) for model in trials[0]}
            row['result'][law][context] = assess(merged)
            arrays.update({f'{law}_{context}_{model}_{k}': v for model, traces in merged.items() for k, v in traces.items()})
    if directory is not None:
        row['archive'] = FILES.save_file(directory, seed, 'signed_calibration', arrays)
        print(f'{seed}: signed and work-matched reference calibrations exercised on the live repair plant', flush=True)
    return row, arrays


def report(rows):
    lines = ['# P7am paid signed calibration', '', f'Audited {len(rows)} substrates.', '']
    for law, _ in relay.LAWS:
        for context in parent.MODES:
            trials = [r['result'][law][context] for r in rows]
            lines += [f'## {law} {context}', '', *(f'{k} {sum(r[k] for r in trials)}/{len(rows)}.'
                      for k in ('measurement', 'causal', 'continuity', 'over_affine')), '',
                      '| Policy | Fresh read loss | Aged read loss | Continuing verification loss | Final error | Earned | Refresh |',
                      '| --- | ---: | ---: | ---: | ---: | ---: | ---: |']
            for model in ARMS:
                fields = ('reading', 'aged', 'verify', 'terminal', 'payments', 'refresh')
                values = [median(r['arms'][model][k] for r in trials) for k in fields]
                lines.append(f'| {model} | ' + ' | '.join(f'{v:.6f}' for v in values) + ' |')
            lines += ['', *(f'{k} {sum(r[k] for r in trials)}.' for k in ('booked', 'paid', 'moved', 'delayed', 'changed_error', 'delayed_error')),
                      '', *(f'{k} {median(r[k] for r in trials):+.6f}.'
                            for k in ('reading', 'aged', 'verify', 'terminal', 'affine_reading', 'affine_verify')), '']
    return '\n'.join(lines)


if __name__ == '__main__':
    run('run_p7am_signed_calibration', OUT, SOURCES, continuation.counterfactual.inputs, job, report, FILES.read_file, __doc__)
