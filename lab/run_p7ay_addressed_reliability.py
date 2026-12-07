"""Retain the physical source of each paid reliability message on the existing contact."""

from pathlib import Path
from statistics import median
from unittest.mock import patch

import numpy as np

from audit_p7aw_earnings_continuation import coefficients, read_runs
import run_p7aw_recursive_reliability_routing as study
from tools.engineering_run import run


OUT = Path('p7ay_addressed_reliability/discovery')
SOURCES = ('../docs/P7AY_ADDRESSED_RELIABILITY_PROTOCOL.md', 'run_p7ay_addressed_reliability.py',
           'test_p7ay_addressed_reliability.py', 'audit_p7aw_earnings_continuation.py', *study.SOURCES)
CALIBRATE, DEV, HELD = range(6040, 6046), range(6050, 6056), range(6060, 6072)
ARMS = ('TAGGED', 'SHARED', 'SIGNED', 'INHERITED')
shared_risk = study.compare_risks


def record_for(current, samples, path):
    address = np.where(path[:, 0] & ~path[:, 1], -1., 1.)
    measured = np.where(path[:, None, :], samples, 0.)
    magnitude = study.evaluator.MARKER + study.previous.split_scatter(measured, path)
    return np.where(path.any(1), address * magnitude, current)


class AddressedWitness(study.ContinuingWitness):
    def __init__(self, initial, axes, seed, offset, shifted, monitor, behavior):
        super().__init__(initial, axes, seed, offset, shifted, monitor, behavior)
        rng = np.random.default_rng(np.random.SeedSequence([seed, offset, 120893]))
        shape = self.adc_jitter.shape
        unstable = rng.random(shape) < .45
        renew = rng.random(shape) < (.26 if shifted else .16)
        for phase in range(1, len(unstable)):
            unstable[phase] = np.where(renew[phase], unstable[phase], unstable[phase - 1])
        variance = np.where(unstable, .205 if shifted else .17, .025 if shifted else .02)
        self.pilot_noise = rng.normal(size=self.pilot_noise.shape) * variance[:, :, None, :]
        self.adc_jitter = 1.45 * rng.normal(size=shape) * variance

    def update_witness(self, carrier, payment, path):
        mask = path & payment['bought'][:, None]
        if not mask.any():
            return carrier
        return self.write_witness(carrier, record_for(self.read_witness(carrier), payment['adc'], mask))

    def sense(self, carrier, phase):
        offer, independent = super().sense(carrier, phase)
        charge = self.read_witness(carrier)
        magnitude = np.abs(charge) + self.witness_read_noise[phase - 5]
        witness = np.copysign(magnitude, charge) if phase >= study.DECIDE else magnitude
        return offer | {'witness': witness}, independent


def samples(args, shifted, offsets, variance, threshold, prior, monitor, behavior):
    axes = study.signed.parent.parent.parent.geometry(args)
    for trial in study.chain.study.sample(args, shifted, offsets, variance, threshold, prior):
        offset = int(trial.tape['offset'][0])
        yield AddressedWitness(trial, axes, args[0], offset, shifted, monitor, behavior)


def magnitude(offer):
    return offer | {'witness': np.abs(offer['witness'])}


def address_features(offer):
    presence, noise = study.evaluator.support(magnitude(offer))
    source = np.sign(offer['witness'])
    return np.column_stack((source * presence, source * noise))


def estimate(offer, monitor, arm):
    common, aligned = monitor
    positive = magnitude(offer)
    if arm == 'SIGNED':
        return study.evaluator.risk(positive, 'SIGNED', common)
    result = shared_risk(positive, common)
    if arm == 'TAGGED':
        result[:, :, 0] = (result[:, :, 0] + study.predict(address_features(offer), aligned)).clip(.01, .99)
    return result


def intake(life, original, booking, ordinary, controller, context):
    earlier, age, booked, bought, _ = controller.before_decision(life, original, booking, ordinary, context)
    state = life.age(earlier, study.DECIDE)
    offer = study.inspect(life, state, study.DECIDE, age)
    retained = study.evaluator.support(magnitude(offer))[0] > .95
    eligible = booked & bought & retained & (offer['balance'] > 0)
    return state, offer, booked, eligible


def fit_monitor(lives, original, booking, ordinary, controller):
    rows = []
    for life in lives:
        _, offer, _, eligible = intake(life, original, booking, ordinary, controller, 'SCHEDULED')
        rows.append({key: val[eligible] for key, val in offer.items()})
    data = study.relay.live.early.concatenate(rows)
    common, _ = study.evaluator.fit(magnitude(data))
    earlier = estimate(data, (common, None), 'SHARED')
    errors = data['errors'][:, :, 0] - earlier[:, :, 0]
    aligned = study.chain.study.ridge(address_features(data), errors)
    return (common, aligned), {f'calibrate_{k}': v for k, v in data.items()}


def fit_decision(lives, original, booking, ordinary, controller, monitor):
    rows = []
    for life in lives:
        state, offer, booked, eligible = intake(life, original, booking, ordinary, controller, 'SCHEDULED')
        branches = [controller.follow(life, state, booked, study.joint.absolute(action, offer, booked))
                    for action in (study.joint.KEEP, study.joint.PROTECT, study.joint.RENEW, study.joint.SWITCH)]
        loss = np.column_stack([study.acquired.value((a, b)) for _, a, _, b in branches])
        rows.append({k: v[eligible] for k, v in (offer | {'loss': loss}).items()})
    data = study.relay.live.early.concatenate(rows)
    returns = data['loss'][:, :1] - data['loss'][:, 1:]
    fits = {arm: study.chain.study.ridge(study.features(data, 'ASSESS', estimate(data, monitor, arm)), returns)
            for arm in ARMS[:-1]}
    return fits, {f'dev_{k}': v for k, v in data.items()}


def select(offer, eligible, inherited, fit, risk):
    predicted = study.predict(study.features(offer, 'ASSESS', risk), fit)
    return np.where(eligible, study.joint.best(predicted, offer, eligible), inherited)


def execute(life, original, booking, ordinary, controller, monitor, fits, context):
    state, offer, booked, eligible = intake(life, original, booking, ordinary, controller, context)
    inherited = controller.inherited(offer, booked, study.DECIDE)
    scores = {arm: estimate(offer, monitor, arm) for arm in ARMS[:-1]}
    choices = {arm: select(offer, eligible, inherited, fits[arm], risk) for arm, risk in scores.items()}
    choices['INHERITED'] = inherited
    value = life.read_witness(state)
    changed = life.write_witness(state, np.where(eligible, -value, value))
    swapped = study.inspect(life, changed, study.DECIDE, offer['elapsed'])
    study.signed.check_same(offer, swapped, tuple(k for k in offer if k != 'witness'), 'Changing the witness source tag changed the primary offer')
    np.testing.assert_allclose(np.abs(swapped['witness']), np.abs(offer['witness']), rtol=0., atol=4e-6)
    restored = life.write_witness(changed, value)
    original_offer = study.inspect(life, restored, study.DECIDE, offer['elapsed'])
    restored_risk = estimate(original_offer, monitor, 'TAGGED')
    np.testing.assert_allclose(restored_risk, scores['TAGGED'], rtol=0., atol=4e-6)
    np.testing.assert_array_equal(select(offer, eligible, inherited, fits['TAGGED'], restored_risk), choices['TAGGED'])
    other_risk = estimate(swapped, monitor, 'TAGGED')
    alt_job = select(offer, eligible, inherited, fits['TAGGED'], other_risk)
    differences = (choices['TAGGED'] >= study.shared.LEFT) != (alt_job >= study.shared.LEFT)
    arms = {arm: controller.follow(life, state, booked, action) for arm, action in choices.items()}
    altered, _, _, later = controller.follow(life, state, booked, alt_job)
    factual, _, _, factual_later = arms['TAGGED']
    risk_move = eligible & study.changed_risk(scores['TAGGED'], other_risk)
    with patch.object(study, 'compare_risks', lambda evidence, head: estimate(evidence, head, 'TAGGED')):
        probes, returns = study.pair_later_probe(life, controller, factual, altered, differences & risk_move, monitor)
    actual = differences & risk_move & factual_later['bought'] & later['bought'] & (factual_later['address'] != later['address'])
    return {'booked': booked, 'eligible': eligible, 'risk': risk_move, 'switch': differences, 'probe': probes,
            'return': returns, 'endogenous': returns & actual, 'error': study.shared.differs(factual_later, later, 'registered'),
            'corrected_errors': offer['errors'][:, :, 0], 'tag': offer['witness'],
            'chosen': choices['TAGGED'], 'alternative': alt_job,
            **{f'risk_{arm}': value[:, :, 0] for arm, value in scores.items()},
            **{f'loss_{arm}': study.acquired.value((a, b)) for arm, (_, a, _, b) in arms.items()},
            **{f'error_{arm}': b['registered'] for arm, (_, _, _, b) in arms.items()}}


def assess(data):
    use = data['eligible']
    n = int(use.sum())
    count = {k: int((data[k] & use).sum()) for k in ('risk', 'switch', 'probe', 'return', 'endogenous', 'error')}
    loss = {arm: float(data[f'loss_{arm}'][use].mean()) if n else 0. for arm in ARMS}
    held = {arm: float(data[f'error_{arm}'][use].mean()) if n else 0. for arm in ARMS}
    outcome = data['corrected_errors'][use]
    brier = {arm: float(np.square(data[f'risk_{arm}'][use] - outcome).mean()) if n else 0. for arm in ARMS[:-1]}
    gain = min(brier['SHARED'], brier['SIGNED']) - brier['TAGGED']
    repair = min(v for arm, v in loss.items() if arm != 'TAGGED') - loss['TAGGED']
    return {'booked': int(data['booked'].sum()), 'eligible': n, **count, 'loss': loss, 'final': held, 'brier': brier,
            'gain': gain, 'repair_gain': repair,
            'evaluates': n >= 25 and count['risk'] >= .10 * n,
            'predicts': n >= 25 and gain >= .001,
            'routes': n >= 25 and count['switch'] >= .05 * n and count['probe'] >= 2,
            'closes': n >= 25 and count['return'] >= 2 and count['endogenous'] >= 1,
            'useful': n >= 35 and repair >= .001 and held['TAGGED'] <= min(held.values())}


def job(bundle, upstream, inherited, witness, behavior, repair_spec, earlier, booking_spec, prior_study,
        calibration_spec, policy, aged, learned, timed, evaluation, reliance_record, directory=None):
    args, lineage, options, parts = study.signed.prepare(bundle, upstream, inherited, witness, behavior, repair_spec,
                                                         earlier, booking_spec, prior_study, calibration_spec, policy, aged)
    seed = args[0]
    if any(r['seed'] != seed or r['lineage'] != lineage for r in (learned, timed, evaluation, reliance_record)):
        raise ValueError('The physical carrier and the inherited fits use different lineages')
    original, booking, repair, ordinary, motor = parts
    memory = study.FILES.read_file(reliance_record['archive'])
    old_fit = coefficients(memory, 'fit', ('ASSESS',))['ASSESS']
    controller = study.Controller(study.previous.prior_heads(timed), study.previous.recurring.fitted(learned),
                                   study.reliance.inherited_heads(evaluation), old_fit, repair, motor)
    monitor, tape = fit_monitor(samples(args, False, CALIBRATE, *options), original, booking, ordinary, controller)
    fits, trials = fit_decision(samples(args, False, DEV, *options), original, booking, ordinary, controller, monitor)
    tape.update(trials)
    for block, heads in (('risk', monitor[0] | {'TAGGED': monitor[1]}), ('action', fits)):
        tape.update({f'{block}_{arm}_{key}': val for arm, params in heads.items() for key, val in params.items()})
    row = {'seed': seed, 'lineage': lineage, 'result': {}}
    for law, shifted in study.relay.LAWS:
        row['result'][law] = {}
        for mode in study.signed.parent.MODES:
            traces = [execute(life, original, booking, ordinary, controller, monitor, fits, mode)
                      for life in samples(args, shifted, HELD, *options)]
            sampled = study.relay.live.early.concatenate(traces)
            row['result'][law][mode] = assess(sampled)
            tape.update({f'{law}_{mode}_{k}': v for k, v in sampled.items()})
    if directory is not None:
        row['archive'] = study.FILES.save_file(directory, seed, 'addressed_reliability', tape)
        print(f'{seed}: paid measurement provenance and learned routing evaluated', flush=True)
    return row, tape


def report(rows):
    lines = ['# P7ay acquired use of the physical source of reliability evidence', '', f'Audited {len(rows)} substrates.', '']
    for law, _ in study.relay.LAWS:
        for mode in study.signed.parent.MODES:
            cells = [r['result'][law][mode] for r in rows]
            lines += [f'## {law} {mode}', '', *(f'{key} {sum(c[key] for c in cells)}/{len(cells)}.'
                        for key in ('evaluates', 'predicts', 'routes', 'closes', 'useful')), '']
            fields = ('booked', 'eligible', 'risk', 'switch', 'probe', 'return', 'endogenous', 'error')
            lines += [*(f'{key} {sum(c[key] for c in cells)}.' for key in fields), '',
                      f'Median signed-risk Brier gain {median(c["gain"] for c in cells):+.6f}.',
                      f'Median verification gain {median(c["repair_gain"] for c in cells):+.6f}.', '']
            for metric, arms in (('brier', ARMS[:-1]), ('loss', ARMS), ('final', ARMS)):
                lines += [*(f'{metric} {arm} {median(c[metric][arm] for c in cells):.6f}.' for arm in arms), '']
    return '\n'.join(lines)


if __name__ == '__main__':
    run('run_p7ay_addressed_reliability', OUT, SOURCES, study.inputs, job, report, study.FILES.read_file, __doc__)
