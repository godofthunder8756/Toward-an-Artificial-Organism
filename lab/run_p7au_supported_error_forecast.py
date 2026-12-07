"""Test a paid noise witness that distinguishes a weak measurement from a lost record."""

from pathlib import Path
from statistics import median

import numpy as np

import run_p7as_calibration_reliability as previous
from run_p6w_contextual_witness_correction import predict
from tools.engineering_run import run


joint, signed, shared = previous.joint, previous.signed, previous.shared
relay, chain, FILES = previous.relay, previous.chain, previous.FILES
OUT = Path('p7au_supported_error_forecast/discovery')
SOURCES = ('../docs/P7AU_SUPPORTED_ERROR_FORECAST_PROTOCOL.md', 'run_p7au_supported_error_forecast.py',
           'test_p7au_supported_error_forecast.py', *previous.SOURCES)
DEV, HELD = range(5920, 5927), range(5930, 5937)
MARKER, DECAY = .45, .87
PHASE = previous.PHASE
HEADS = ('RAW', 'SIGNED', 'DIRECT', 'SUPPORTED')
MOTORS = ('SIGNED', 'DIRECT', 'SUPPORTED', 'FIXED', 'AFFINE')


class TaggedWitness(previous.WitnessCarrier):
    def calibrate(self, aged, phase, action, model, *, cut=None):
        state, payment = super().calibrate(aged, phase, action, model, cut=cut)
        if phase == 5:
            self.first_paid = payment['bought']
        return state, payment

    def update_witness(self, carrier, payment, path):
        bought = payment['bought']
        if not bought.any():
            return carrier
        record = MARKER + previous.split_scatter(payment['adc'], path)
        return self.write_witness(carrier, np.where(bought, record, self.read_witness(carrier)))


def samples(args, shifted, offsets, variance, threshold, prior, monitor, behavior):
    axes = signed.parent.parent.parent.geometry(args)
    for trial in chain.study.sample(args, shifted, offsets, variance, threshold, prior):
        yield TaggedWitness(trial, axes, args[0], int(trial.tape['offset'][0]), shifted, monitor, behavior)


def inspect(life, state, elapsed):
    offer, reference = previous.acquired.observations(life, state, PHASE)
    corrected = signed.affine(offer['content'], offer['condition'])
    candidates = np.stack((corrected, offer['earlier']), axis=2)
    errors = np.abs(candidates - reference[:, :, None]) > previous.ERROR_LIMIT
    return offer | {'elapsed': elapsed, 'corrected': corrected, 'errors': errors, 'reference': reference}


def support(offer):
    age = (offer['elapsed'] - 1).clip(0, 5)
    recovered = offer['witness'] / (DECAY ** (age + 1))
    present = ((recovered - .20) / .16).clip(0., 1.)
    strength = present * .80 ** age
    scatter = (recovered - MARKER).clip(0., 2.5)
    return present, strength * (scatter - .75)


def additions(offer, model):
    disagreement = np.abs(offer['corrected'] - offer['earlier'])
    if model == 'DIRECT':
        witness = offer['witness']
        return np.column_stack((witness, witness * offer['elapsed'], witness[:, None] * disagreement))
    present, evidence = support(offer)
    return np.column_stack((present, evidence, evidence[:, None] * disagreement))


def risk(offer, model, fits):
    first = 'RAW' if model == 'RAW' else 'SIGNED'
    result = predict(previous.features(offer, first), fits[first])
    if model in ('DIRECT', 'SUPPORTED'):
        result = result + predict(additions(offer, model), fits[model])
    return result.reshape(-1, 2, 2).clip(.01, .99)


def reliance(probability):
    return probability[:, :, 0] / probability.sum(axis=2)


def fit(data):
    actual = data['errors'].reshape(-1, 4).astype(float)
    fits = {arm: chain.study.ridge(previous.features(data, arm), actual) for arm in ('RAW', 'SIGNED')}
    residual = actual - predict(previous.features(data, 'SIGNED'), fits['SIGNED'])
    for model in ('DIRECT', 'SUPPORTED'):
        fits[model] = chain.study.ridge(additions(data, model), residual)
    gap = data['earlier'] - data['corrected']
    error = data['reference'] - data['corrected']
    denom = np.square(gap).sum()
    fixed = float(np.clip((gap * error).sum() / max(denom, 1e-12), 0., 1.))
    return fits, fixed


def prior_state(life, original, booking, repair, ordinary, motor, prior, clock, context):
    state, booked = previous.acquired.start_life(life, original, booking, repair, ordinary, motor, context)
    elapsed = np.where(life.first_paid, 1, 4)
    for phase in (6, 7):
        offer, _ = previous.acquired.observations(life, state, phase)
        action = joint.choose(offer, phase, booked, 'SIGNED', prior, clock)
        next_state, trace = shared.step(life, state, phase, action, repair, motor)
        state = life.age(next_state, phase + 1)
        elapsed = np.where(trace['bought'], 1, elapsed + 1)
    return state, booked, elapsed


def train(lives, original, booking, repair, ordinary, motor, prior, clock):
    records = []
    for life in lives:
        state, booked, elapsed = prior_state(life, original, booking, repair, ordinary, motor, prior, clock, 'SCHEDULED')
        records.append(inspect(life, state, elapsed) | {'booked': booked})
    tape = relay.live.early.concatenate(records)
    fit_data = {key: values[tape['booked']] for key, values in tape.items()}
    fits, fixed = fit(fit_data)
    arrays = {f'dev_{key}': values for key, values in tape.items()}
    arrays.update({f'fit_{arm}_{key}': val for arm, params in fits.items() for key, val in params.items()})
    return fits, fixed, arrays


def exchange(offer, eligible, record):
    changed = record.copy()
    age = offer['elapsed']
    balance = offer['balance']
    port = offer['port']
    groups = np.unique(np.column_stack((age[eligible], balance[eligible], port[eligible])), axis=0)
    for delay, power, lane in groups:
        peers = eligible & (age == delay) & (balance == power) & (port == lane)
        changed[peers] = np.roll(record[peers], 1)
    return changed


def compare_signal(life, state, elapsed, offer, eligible, scores, fits):
    record = life.read_witness(state)
    supported = support(offer)[0] > .95
    target = eligible & supported
    swapped = life.write_witness(state, exchange(offer, target, record))
    erased = life.write_witness(state, np.where(target, 0., record))
    restored = life.write_witness(erased, record)
    results = []
    for condition, expected in ((swapped, True), (erased, False), (restored, True)):
        altered = inspect(life, condition, elapsed)
        fixed = tuple(key for key in offer if key != 'witness')
        signed.check_same(altered, offer, fixed, 'Changing the witness affected primary evidence or resources')
        if np.any((support(altered)[0][target] > .50) != expected):
            raise ValueError('The witness intervention changed the wrong support condition')
        results.append(risk(altered, 'SUPPORTED', fits))
    np.testing.assert_allclose(results[-1], scores['SUPPORTED'], rtol=0., atol=4e-6)
    return supported, *results


def execute(life, original, booking, repair, ordinary, motor, carrier, clock, fits, fixed, context):
    state, booked, elapsed = prior_state(life, original, booking, repair, ordinary, motor, carrier, clock, context)
    offer = inspect(life, state, elapsed)
    eligible = booked & (elapsed < 4)
    scores = {model: risk(offer, model, fits) for model in HEADS}
    supported, swapped, erased, restored = compare_signal(life, state, elapsed, offer, eligible, scores, fits)
    weights = {arm: reliance(scores[arm]) for arm in ('SIGNED', 'DIRECT', 'SUPPORTED')}
    weights.update(FIXED=np.full_like(offer['corrected'], fixed), AFFINE=np.zeros_like(offer['corrected']),
                   SWAP=reliance(swapped), RESTORE=reliance(restored))
    action = joint.choose(offer, PHASE, booked, 'SIGNED', carrier, clock)
    trace = {name: previous.motor_use(life, state, PHASE, action, weight, repair, motor) for name, weight in weights.items()}
    retained = ('choice', 'purchase', 'routed', 'in_bank', 'raw', 'reference', 'full_write')
    factual = trace['SUPPORTED']
    signed.check_same(trace['SWAP'], factual, retained, 'A probability intervention changed primary evidence or purchase')
    signed.check_same(trace['RESTORE'], factual, (*retained, 'command', 'registered', 'world_choice', 'earned_token'),
                      'Restoring the measured evidence failed to rescue the repair')
    moved = shared.differs(trace['SWAP'], factual, 'command')
    changed = shared.differs(trace['SWAP'], factual, 'registered')
    if np.any((moved | changed) & ~(eligible & supported)):
        raise ValueError('A measurement exchange changed untargeted repair behavior')

    ranks = scores['SUPPORTED'][:, :, 0] > scores['SUPPORTED'][:, :, 1]
    alternate = swapped[:, :, 0] > swapped[:, :, 1]
    spread = np.abs(scores['SUPPORTED'] - erased).max(axis=(1, 2))
    return {'booked': booked, 'eligible': eligible, 'supported': supported, 'errors': offer['errors'], 'elapsed': elapsed,
            'witness': offer['witness'], 'swapped': swapped, 'erased': erased, 'rank_change': (ranks != alternate).any(1),
            'command': moved, 'changed': changed, 'erasure_change': spread > .025, **scores,
            **{f'verify_{name}': trace[name]['verification'] for name in MOTORS},
            **{f'final_{name}': trace[name]['registered'] for name in MOTORS}}


def assess(data):
    active = data['eligible']
    n = int(active.sum())
    target = active & data['supported']
    n_supported = int(target.sum())
    loss = {arm: float(np.square(data[arm][active, :, 0] - data['errors'][active, :, 0]).mean()) if n else 0. for arm in HEADS}
    verify = {arm: float(data[f'verify_{arm}'][active].mean()) if n else 0. for arm in MOTORS}
    final = {arm: float(data[f'final_{arm}'][active].mean()) if n else 0. for arm in MOTORS}
    gain = min(loss['RAW'], loss['SIGNED']) - loss['SUPPORTED']
    architecture = loss['DIRECT'] - loss['SUPPORTED']
    verification = min(v for arm, v in verify.items() if arm != 'SUPPORTED') - verify['SUPPORTED']
    counts = {key: int((target & data[key]).sum()) for key in ('rank_change', 'command', 'changed', 'erasure_change')}
    return {'eligible': n, 'supported': n_supported, 'loss': loss, 'verify': verify, 'final': final,
            'gain': gain, 'architecture': architecture, 'verification': verification, **counts,
            'predicts': n >= 25 and gain >= .002,
            'distinguishes': n >= 25 and architecture >= .001,
            'causal': n_supported >= 25 and counts['rank_change'] >= .05 * n_supported
                      and counts['command'] >= .03 * n_supported and counts['changed'] >= 1,
            'useful': n >= 25 and verification >= .001 and final['SUPPORTED'] <= min(final.values())}


def job(bundle, upstream, inherited, witness, behavior, repair_spec, earlier, booking_spec, prior_study,
        calibration, policy, aged, learned, timed, directory=None):
    args, lineage, options, parts = signed.prepare(bundle, upstream, inherited, witness, behavior, repair_spec, earlier,
                                                   booking_spec, prior_study, calibration, policy, aged)
    seed = args[0]
    if any(item['seed'] != seed or item['lineage'] != lineage for item in (learned, timed)):
        raise ValueError('The estimator inherited a different carrier')
    prior, clock = previous.prior_heads(timed), previous.recurring.fitted(learned)
    fits, fixed, arrays = train(samples(args, False, DEV, *options), *parts, prior, clock)
    row = {'seed': seed, 'lineage': lineage, 'fixed': fixed, 'result': {}}
    for law, shifted in relay.LAWS:
        row['result'][law] = {}
        for context in signed.parent.MODES:
            trials = [execute(life, *parts, prior, clock, fits, fixed, context) for life in samples(args, shifted, HELD, *options)]
            data = relay.live.early.concatenate(trials)
            row['result'][law][context] = assess(data)
            arrays.update({f'{law}_{context}_{k}': v for k, v in data.items()})
    if directory is not None:
        row['archive'] = FILES.save_file(directory, seed, 'supported_error_forecast', arrays)
        print(f'{seed}: supported record, conditional forecast and paid repair evaluated', flush=True)
    return row, arrays


def report(rows):
    lines = ['# P7au supported measurement and error forecast', '', f'Audited {len(rows)} substrates.', '']
    for law, _ in relay.LAWS:
        for context in signed.parent.MODES:
            cells = [row['result'][law][context] for row in rows]
            lines += [f'## {law} {context}', '', *(f'{key} {sum(c[key] for c in cells)}/{len(cells)}.'
                       for key in ('predicts', 'distinguishes', 'causal', 'useful')), '']
            freqs = ('eligible', 'supported', 'rank_change', 'command', 'changed', 'erasure_change')
            lines += [*(f'{key} {sum(c[key] for c in cells)}.' for key in freqs), '']
            lines += [*(f'{key} {median(c[key] for c in cells):+.6f}.' for key in ('gain', 'architecture', 'verification')), '']
            for metric, models in (('loss', HEADS), ('verify', MOTORS), ('final', MOTORS)):
                lines += [*(f'{metric} {arm} {median(c[metric][arm] for c in cells):.6f}.' for arm in models), '']
    return '\n'.join(lines)


if __name__ == '__main__':
    run('run_p7au_supported_error_forecast', OUT, SOURCES, previous.inputs, job, report, FILES.read_file, __doc__)
