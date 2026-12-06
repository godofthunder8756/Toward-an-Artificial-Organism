"""Use a measured read-circuit calibration for two distinct maintenance decisions."""

from copy import copy
from pathlib import Path
from statistics import median

import numpy as np
import torch

import run_p7ag_paid_readout_verification as parent
from run_p6w_contextual_witness_correction import predict
from tools.engineering_run import run


base, timing, world = parent.base, parent.timing, parent.world
relay, chain, FILES = parent.relay, parent.chain, parent.FILES
OUT = Path('p7ah_disentangled_readout_reliability/discovery')
SOURCES = ('../docs/P7AH_DISENTANGLED_READOUT_RELIABILITY_PROTOCOL.md', 'run_p7ah_disentangled_readout_reliability.py',
           'test_p7ah_disentangled_readout_reliability.py', *parent.SOURCES)
ARMS = ('PROBE', 'VERIFY', 'CURRENT', 'LIVE', 'BUDGET_CUT', 'TRUST_CUT', 'BOTH_CUT', 'RESCUE')


class CalibratingLife(parent.VerificationLife):
    distrust = None

    def __init__(self, initial, axes, seed, offset, shifted, monitor, behavior):
        super().__init__(initial, axes, seed, offset, shifted, monitor, behavior)
        self.pilot = self.read_contacts[:, :2]
        self.condition = self.read_contacts[:, 2:]
        rng = np.random.default_rng(np.random.SeedSequence([seed, offset, 86827]))
        self.calibration_noise = rng.normal(0., .035 if shifted else .020, (initial.size, 4, 2))

    def record_condition(self, state, booked):
        level = .25
        pilot = world.live.write(state['state'], self.pilot, level * state['scale'])
        output = world.live.projection(pilot, self.pilot).numpy() / state['scale']
        noise = self.calibration_noise * (self.initial.scale / state['scale'])[:, None, :]
        read = output[:, None, :] + noise
        scatter = np.sqrt(np.square(read - level).mean(1))
        calibrated = world.live.write(pilot, self.condition, np.log1p(scatter))
        carrier = torch.where(torch.from_numpy(booked[:, None]), calibrated, state['state'])
        return state | {'state': carrier}, read

    def condition_read(self, state):
        return world.live.projection(state['state'], self.condition).numpy()

    def pending_read(self, carrier, phase):
        if phase != world.WINDOW[0] or self.writer is None or self.distrust is None:
            return super().pending_read(carrier, phase)
        original = self.writer

        def weighted(offer):
            trust = np.where(self.live_sensor[:, None], 1., 1. - .90 * self.distrust)
            content = trust * offer['content'] + (1. - trust) * offer['earlier']
            return original(offer | {'content': content})

        staged = copy(self)
        staged.writer = weighted
        return super(CalibratingLife, staged).pending_read(carrier, phase)


def samples(args, shifted, offsets, variance, threshold, prior, monitor, behavior):
    axes = parent.geometry(args)
    for trial in chain.study.sample(args, shifted, offsets, variance, threshold, prior):
        offset = int(trial.tape['offset'][0])
        yield CalibratingLife(trial, axes, args[0], offset, shifted, monitor, behavior)


def capture(life, original, inherited, repair, ordinary, mode):
    initial, choose = timing.first_states(life, original, repair, ordinary)
    start, plan = parent.booking.select(life, initial, choose, repair, inherited, 'QUICK' if mode == 'SCHEDULED' else 'CHECK')
    state, physical_pilot = life.record_condition(start, plan == timing.QUICK)
    offer = parent.initial_offer(life, state)
    pre = parent.initial_offer(life, start)
    changed = {key: float(np.max(np.abs(offer[key].astype(float) - pre[key]))) for key in offer
               if not base.same(offer, pre, (key,))}
    if changed:
        raise ValueError(f'The calibration changed the actual primary evidence {changed}')
    return state, plan, choose, offer, life.condition_read(state), physical_pilot


def input_vector(offer, condition):
    snapshot = parent.features(offer, True)
    if condition is None:
        return snapshot
    return np.column_stack((snapshot, condition, condition.max(1)))


def risk(offer, condition, fits):
    name = 'CURRENT' if condition is None else 'PILOT'
    return predict(input_vector(offer, condition), fits[name]).clip(0., 1.)


def priced(offer, condition, estimates, fitted):
    model = 'CURRENT' if condition is None else 'PILOT'
    return predict(np.column_stack((input_vector(offer, condition), estimates)), fitted[model]).ravel() > 0.


def repair_lane(life, state, plan, choose, repair, motor, purchase, distrust):
    staged = copy(life)
    staged.distrust = distrust
    return parent.paid_lane(staged, state, plan, choose, repair, motor, purchase)


def learn_risk(lives, original, inherited, repair, ordinary, motor):
    records = []
    for life in lives:
        state, plan, choose, offer, condition, _ = capture(life, original, inherited, repair, ordinary, 'SCHEDULED')
        active = plan == timing.QUICK
        _, diagnostic, verify = parent.paid_lane(life, state, plan, choose, repair, motor, active)
        labels = np.abs(verify['raw_content'] - diagnostic['measured']) >= parent.SEVERE
        records.append(offer | {'condition': condition, 'target': labels, 'booked': active})
    data = relay.live.early.concatenate(records)
    selected = data['booked']
    arms = {'CURRENT': None, 'PILOT': data['condition']}
    fits = {name: chain.study.ridge(input_vector(data, condition)[selected], data['target'][selected].astype(float))
            for name, condition in arms.items()}
    return fits, data


def learn_payment(lives, original, inherited, repair, ordinary, motor, risk_fit):
    records = []
    for life in lives:
        state, plan, choose, offer, condition, _ = capture(life, original, inherited, repair, ordinary, 'SCHEDULED')
        active = plan == timing.QUICK
        distrust = risk(offer, condition, risk_fit)
        probe, _, _ = repair_lane(life, state, plan, choose, repair, motor, np.zeros_like(active), distrust)
        verify, _, _ = repair_lane(life, state, plan, choose, repair, motor, active, distrust)
        target = (probe['verification'] - verify['verification']) @ (base.DISCOUNT ** np.arange(3))
        records.append(offer | {'condition': condition, 'target': target, 'booked': active})
    data = relay.live.early.concatenate(records)
    selected = data['booked']
    arms = {'CURRENT': None, 'PILOT': data['condition']}
    fits = {name: chain.study.ridge(np.column_stack((input_vector(data, condition), risk(data, condition, risk_fit)))[selected],
                                   data['target'][selected, None]) for name, condition in arms.items()}
    return fits, data


def execute(life, original, inherited, repair, ordinary, motor, risk_fit, pay_fit, mode):
    state, plan, choose, offer, condition, measured = capture(life, original, inherited, repair, ordinary, mode)
    booked = plan == timing.QUICK
    exchanged = condition.copy()
    exchanged[booked] = np.roll(condition[booked], 1, axis=0)
    cut_state = state | {'state': world.live.write(state['state'], life.condition, exchanged)}
    after = parent.initial_offer(life, cut_state)
    if not base.same(offer, after, tuple(offer)) or not np.array_equal(state['balance'], cut_state['balance']):
        raise ValueError('Exchanging only the calibration affected primary inputs or energy')
    actual_risk = risk(offer, condition, risk_fit)
    replaced_risk = risk(after, life.condition_read(cut_state), risk_fit)
    current_risk = risk(offer, None, risk_fit)
    own = priced(offer, condition, actual_risk, pay_fit)
    alternate = priced(after, exchanged, replaced_risk, pay_fit)
    current = priced(offer, None, current_risk, pay_fit)
    restored_risk = risk(after, condition, risk_fit)
    restored_purchase = priced(after, condition, restored_risk, pay_fit)
    scenarios = ((state, np.zeros_like(booked), actual_risk), (state, booked, actual_risk),
                 (state, current, current_risk), (state, own, actual_risk),
                 (cut_state, alternate, actual_risk), (cut_state, own, replaced_risk),
                 (cut_state, alternate, replaced_risk), (cut_state, restored_purchase, restored_risk))
    results = {arm: repair_lane(life, state_in, plan, choose, repair, motor, buy, estimate)
               for arm, (state_in, buy, estimate) in zip(ARMS, scenarios, strict=True)}
    baseline, price, _ = results['LIVE']
    for key, (_, account, _) in results.items():
        if not base.same(price, account, ('bank_at_booking', 'units', 'plan')):
            raise ValueError(f'{key} lacked the real matched purchase')
    endpoint = ('command', 'routed', 'actual', 'registered', 'actions', 'earned_token', 'next_balance')
    if (not base.same(baseline, results['RESCUE'][0], endpoint)
            or not base.same(price, results['RESCUE'][1], ('verify_work',))):
        raise ValueError('Restoring both consumers failed to reproduce the physical continuation')
    trust, cut_invoice, _ = results['TRUST_CUT']
    same_work = ('verify_work', 'measured', 'probe_adc', 'probe_pulse')
    if not base.same(price, cut_invoice, same_work):
        raise ValueError('A change to reliance altered which diagnostic was acquired')
    used_read = price['verify_work']
    if not base.same({k: baseline[k][used_read] for k in endpoint}, {k: trust[k][used_read] for k in endpoint}, endpoint):
        raise ValueError('The primary-read trust intervention changed use of the bought independent read')

    archives = ('command', 'routed', 'registered', 'actions', 'verification', 'earned_token')
    _, receipt, second = results['VERIFY']
    target = np.abs(second['raw_content'] - receipt['measured']) >= parent.SEVERE
    return {name: {key: trace[key] for key in archives} | {'bought': bill['verify_work']}
            for name, (trace, bill, _) in results.items()} | {'input': offer | {
                'booked': booked, 'target': target, 'condition': condition, 'exchanged': exchanged,
                'pilot': measured, 'risk': actual_risk, 'current_risk': current_risk, 'cut_risk': replaced_risk,
            }}


def assess(results):
    audit, own = results['input'], results['LIVE']
    active = audit['booked']
    unverified = active & ~own['bought']
    n, n_raw = int(active.sum()), int(unverified.sum())
    label, current, full = (audit[key][active] for key in ('target', 'current_risk', 'risk'))
    brier = float(np.mean(np.square(current - label) - np.square(full - label))) if n else 0.
    ranks = {}
    for key in ARMS:
        v = results[key]
        fields = {'read': v['bought'], 'check': v['verification'], 'error': v['registered'][:, -1], 'income': v['earned_token']}
        ranks[key] = {k: float(items[active].mean()) if n else 0. for k, items in fields.items()}
    buy = own['bought'] != results['BUDGET_CUT']['bought']
    trust = results['TRUST_CUT']
    signed = (own['command'][:, 0] != trust['command'][:, 0]) | (own['routed'][:, 0] != trust['routed'][:, 0])
    error = (own['registered'][:, -1] != trust['registered'][:, -1]).any(1)
    if np.any(buy & ~active) or np.any((signed | error) & ~unverified):
        raise ValueError('The circumscribed intervention changed an ineligible repair')
    purchased, changed, later = int(buy.sum()), int(signed.sum()), int(error.sum())
    controls = ('CURRENT', 'PROBE', 'VERIFY')
    check_gain = min(ranks[k]['check'] for k in controls) - ranks['LIVE']['check']
    final_gain = min(ranks[k]['error'] for k in controls) - ranks['LIVE']['error']
    return {'arms': ranks, 'n': n, 'raw': n_raw, 'buy': purchased, 'signed': changed, 'errors': later,
            'brier': brier, 'check_gain': check_gain, 'error_gain': final_gain, 'forecast': n >= 35 and brier >= .005,
            'allocation': n >= 35 and purchased >= .10 * n,
            'reliance': n_raw >= 25 and changed >= .10 * n_raw and later >= .02 * n_raw,
            'continuity': n >= 35 and check_gain >= .003 and final_gain >= .01}


def job(bundle, upstream, inherited, witness, behavior_spec, repair_spec, earlier, recent, previous, directory=None):
    args, lineage, variance, threshold, prior = relay.prepared(bundle, upstream, inherited)
    seed = args[0]
    if any(x['seed'] != seed or x['lineage'] != lineage for x in (witness, behavior_spec, repair_spec, earlier, recent, previous)):
        raise ValueError('The read reliability fit used observations from a different carrier')
    monitor, _ = chain.closure.weights_of(witness)
    behavior = chain.weights_of(behavior_spec)
    repair, initial = base.history.parent.models(repair_spec)
    incumbent = timing.parent.inherited_fit(earlier)
    reserve = parent.booking.fit_as_inherited(recent)
    motor = parent.archive_motor(previous)

    def ordinary(life, state, phase):
        return base.decide(life.quote(state, phase)[1], phase, 'CHECK', incumbent)

    params = (variance, threshold, prior, monitor, behavior)
    original = initial['LEARNED']
    risk_fit, risk_train = learn_risk(samples(args, False, range(5650, 5655), *params), original, reserve, repair, ordinary, motor)
    pay_fit, pay_train = learn_payment(samples(args, False, range(5660, 5665), *params), original, reserve, repair, ordinary, motor, risk_fit)
    arrays = {f'{name}_dev_{k}': value for name, data in (('risk', risk_train), ('pay', pay_train)) for k, value in data.items()}
    arrays.update({f'{name}_{arm}_fit_{k}': v for name, fits in (('risk', risk_fit), ('pay', pay_fit))
                   for arm, fit in fits.items() for k, v in fit.items()})
    row = {'seed': seed, 'lineage': lineage, 'result': {}}
    for law, shifted in relay.LAWS:
        row['result'][law] = {}
        for mode in parent.CONTEXTS:
            trials = samples(args, shifted, range(5670, 5676), *params)
            records = [execute(life, original, reserve, repair, ordinary, motor, risk_fit, pay_fit, mode) for life in trials]
            data = {name: relay.live.early.concatenate([r[name] for r in records]) for name in records[0]}
            row['result'][law][mode] = assess(data)
            arrays.update({f'{law}_{mode}_{arm}_{k}': v for arm, section in data.items() for k, v in section.items()})
    if directory is not None:
        row['archive'] = FILES.save_file(directory, seed, 'separate_readout_roles', arrays)
        print(f'{seed}: physical calibration, separate purchase and trust interventions complete', flush=True)
    return row, arrays


def report(rows):
    lines = ['# P7ah read-circuit calibration and its two uses', '', f'Audited {len(rows)} substrates.', '']
    for law, _ in relay.LAWS:
        for mode in parent.CONTEXTS:
            values = [row['result'][law][mode] for row in rows]
            lines += [f'## {law} {mode}', '', *(f'{key} {sum(v[key] for v in values)}/{len(values)}.'
                                              for key in ('forecast', 'allocation', 'reliance', 'continuity')), '',
                      '| Policy | Second read | Verification loss | Final register error | Earned units |',
                      '| --- | ---: | ---: | ---: | ---: |']
            for arm in ARMS:
                cells = [f'{median(v["arms"][arm][key] for v in values):.6f}' for key in ('read', 'check', 'error', 'income')]
                lines.append(f'| {arm} | ' + ' | '.join(cells) + ' |')
            lines += ['', *(f'{key} {sum(row[key] for row in values)}.' for key in ('n', 'raw', 'buy', 'signed', 'errors')), '',
                      *(f'{key} {median(row[key] for row in values):+.6f}.' for key in ('brier', 'check_gain', 'error_gain')), '']
    return '\n'.join(lines)


if __name__ == '__main__':
    run('run_p7ah_disentangled_readout_reliability', OUT, SOURCES, parent.inputs, job, report, FILES.read_file, __doc__)
