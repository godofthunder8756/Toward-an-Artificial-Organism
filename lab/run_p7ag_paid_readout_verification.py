"""Use earned repair power to verify a doubtful reading of the carrier's own register."""

from copy import copy
import json
from pathlib import Path
from statistics import median

import numpy as np
import torch

import run_p7af_expected_repair_effect as parent
from run_p6w_contextual_witness_correction import predict
from tools.engineering_run import run


base, timing, world = parent.base, parent.timing, parent.world
relay, chain, FILES = parent.relay, parent.chain, parent.FILES
observations = parent.parent
booking = observations.parent
OUT = Path('p7ag_paid_readout_verification/discovery')
SOURCES = ('../docs/P7AG_PAID_READOUT_VERIFICATION_PROTOCOL.md', 'run_p7ag_paid_readout_verification.py',
           'test_p7ag_paid_readout_verification.py', str(parent.OUT / 'raw.json'), *parent.SOURCES)
ARMS = ('PROBE', 'VERIFY', 'RAW', 'CURRENT', 'LEARNED', 'CUT', 'RESCUE')
CONTEXTS = ('SCHEDULED', 'ACQUIRED')
SEVERE = .30


def inputs():
    saved = json.loads((parent.OUT / 'raw.json').read_text(encoding='utf-8'))
    models = {row['seed']: row for row in saved['runs']}
    return [(*entry, models[entry[1]['seed']]) for entry in booking.inputs()]


def geometry(args):
    normal = world.geometry(args)
    (route, history), pending = normal
    seed, config, *_ = args
    hardware = world.live.relay.relay.power
    witness = hardware.physical.parent.witness_axes(seed, config[1])
    external, check, dummy = world.live.geometry(args)
    occupied = torch.column_stack((witness, *hardware.split_axes(witness, seed), external, check,
                                  dummy, route.T, history.T, pending.T)).double()
    basis, _ = torch.linalg.qr(occupied)
    rng = torch.Generator().manual_seed(seed + 86811)
    draw = torch.randn((len(external), 4), generator=rng, dtype=torch.float64)
    contacts, _ = torch.linalg.qr(draw - basis @ (basis.T @ draw))
    return normal, contacts.T


class VerificationLife(parent.MotorLife):
    verify = None
    live_sensor = None
    supplied = None

    def __init__(self, initial, axes, seed, offset, shifted, monitor, behavior):
        original, read_contacts = axes
        super().__init__(initial, original, seed, offset, shifted, monitor, behavior)
        self.read_contacts = read_contacts.expand(initial.size, -1, -1)
        rng = np.random.default_rng(np.random.SeedSequence([seed, offset, 86813]))
        self.verification_noise = rng.normal(0., .065 if shifted else .040, (initial.size, 2))

    def diagnose(self, carrier, enabled, cut):
        reading = enabled & self.verify if self.verify is not None else np.zeros_like(enabled)
        state, receipt = super().diagnose(carrier, enabled & ~reading, np.zeros_like(cut))
        trial = world.base.cycle.Round(self.initial, state, self.schedules[world.WINDOW[0]])
        damaged, _, _, _ = trial.monitor()
        observed = world.live.projection(damaged, self.initial.contacts[:, :2]).numpy() / state['scale']
        measured = np.where(reading[:, None], observed + self.verification_noise, 0.)
        landed = np.column_stack((np.where((reading & ~cut)[:, None], measured, 0.), np.where((reading & cut)[:, None], measured, 0.)))
        physical = world.live.write(state['state'], self.read_contacts, landed)
        if not (np.allclose(world.live.projection(physical, self.read_contacts).numpy(), landed, rtol=0., atol=1e-9)
                and np.allclose(world.live.projection(physical, self.initial.contacts).numpy(),
                                world.live.projection(state['state'], self.initial.contacts).numpy(), rtol=0., atol=1e-9)):
            raise ValueError('The alternate sensor did not record its own observation at fixed data')
        if not np.array_equal(reading.astype(int) + receipt['probe_pulse'].astype(int), enabled):
            raise ValueError('The two-unit booking paid for the wrong number of diagnostic operations')
        if self.verify is not None:
            # Apply the same physical readout electronics to the saved actuator observation for verification purchases.
            pending = world.live.projection(physical, self.pending).numpy()
            memory = self.quote(state, world.WINDOW[0])[1]['history']
            pending = np.where(reading[:, None], memory, pending)
            physical = world.live.write(physical, self.pending, pending)
        return state | {'state': physical}, receipt | {'verify_work': reading, 'measured': measured, 'live_read': reading & ~cut}

    def pending_read(self, carrier, phase):
        if phase != world.WINDOW[0] or self.writer is None or self.verify is None:
            return super().pending_read(carrier, phase)
        original = self.writer
        values = world.live.projection(carrier['state'], self.read_contacts).numpy()[:, :2]
        if self.supplied is not None:
            values = self.supplied

        def writer(offer):
            raw = offer['content']
            accessible = self.verify & self.live_sensor
            return original(offer | {'content': np.where(accessible[:, None], values, raw), 'raw_content': raw})

        staged = copy(self)
        staged.writer = writer
        return super(VerificationLife, staged).pending_read(carrier, phase)


def samples(args, shifted, offsets, variance, threshold, prior, monitor, behavior):
    axes = geometry(args)
    for trial in chain.study.sample(args, shifted, offsets, variance, threshold, prior):
        offset = int(trial.tape['offset'][0])
        yield VerificationLife(trial, axes, args[0], offset, shifted, monitor, behavior)


def archive_motor(row):
    tape = FILES.read_file(row['archive'])
    return {arm: {key: tape[f'fit_{arm}_{key}'] for key in ('center', 'scale', 'weights', 'mean')}
            for arm in ('MOTOR', 'OFFSET')}


def initial_offer(life, state):
    observed = {}

    def store(offer):
        observed.update(offer)
        return offer['history']

    staged = copy(life)
    staged.writer = store
    staged.pending_read(state, world.WINDOW[0])
    return observed


def features(offer, exposure):
    first = observations.features(offer, False)
    if not exposure:
        return first
    raw = np.log1p(np.abs(offer['content']))
    change = np.log1p(np.abs(offer['content'] - offer['earlier']))
    return np.column_stack((first, raw, change, raw.max(1), change.max(1)))


def paid_lane(life, state, plan, ordinary, repair, fitted, verify, *, cut=False, rescue=None):
    active = plan == timing.QUICK
    staged = copy(life)
    staged.verify = verify & active
    staged.live_sensor = staged.verify & (not cut or rescue is not None)
    staged.supplied = rescue
    trace, record, offer = parent.physical_lane(staged, state, plan, ordinary, repair, 'MOTOR', fitted, cut=cut)
    if not np.array_equal(record['verify_work'], staged.verify):
        raise ValueError('The independently acquired reading did not match the actual booking')
    diagnostic = active | (plan == timing.DELAY)
    if not np.array_equal(record['verify_work'].astype(int) + record['probe_pulse'].astype(int), diagnostic):
        raise ValueError('A read, probe or both escaped the booked diagnostic operation')
    return trace, record, offer


def train(episodes, original, inherited, repair, ordinary, fitted):
    records = []
    for life in episodes:
        initial, choose = timing.first_states(life, original, repair, ordinary)
        start, plan = booking.select(life, initial, choose, repair, inherited, 'QUICK')
        offer = initial_offer(life, start)
        buy = plan == timing.QUICK
        first, _, _ = paid_lane(life, start, plan, choose, repair, fitted, np.zeros_like(buy))
        second, diagnostics, secondary = paid_lane(life, start, plan, choose, repair, fitted, buy)
        target = (first['verification'] - second['verification']) @ (base.DISCOUNT ** np.arange(3))
        error = np.max(np.abs(secondary['raw_content'] - diagnostics['measured']), axis=1)
        records.append(offer | {'target': target, 'severe': error >= SEVERE, 'booked': buy})
    dev = relay.live.early.concatenate(records)
    use = dev['booked']
    raw = features(dev, True)[use]
    reliability = chain.study.ridge(raw, dev['severe'][use, None].astype(float))
    risk = predict(raw, reliability).clip(0., 1.)
    learned = chain.study.ridge(np.column_stack((raw, risk)), dev['target'][use, None])
    current = chain.study.ridge(features(dev, False)[use], dev['target'][use, None])
    return {'RISK': reliability, 'LEARNED': learned, 'CURRENT': current, 'BASE_RATE': float(dev['severe'][use].mean())}, dev


def execute(life, original, inherited, repair, ordinary, motor, models, mode):
    initial, choose = timing.first_states(life, original, repair, ordinary)
    start, plan = booking.select(life, initial, choose, repair, inherited, 'QUICK' if mode == 'SCHEDULED' else 'CHECK')
    offer = initial_offer(life, start)
    booked = plan == timing.QUICK
    x = features(offer, True)
    risk = predict(x, models['RISK']).clip(0., 1.)
    decision = predict(np.column_stack((x, risk)), models['LEARNED']).ravel() > 0.
    current = predict(features(offer, False), models['CURRENT']).ravel() > 0.
    extreme = np.abs(offer['content']).max(1) > 1.25
    choices = (np.zeros_like(booked), booked, extreme, current, decision)
    arms = {name: paid_lane(life, start, plan, choose, repair, motor, selected) for name, selected in zip(ARMS[:-2], choices, strict=True)}
    intact, invoice, motor_offer = arms['LEARNED']
    arms['CUT'] = paid_lane(life, start, plan, choose, repair, motor, decision, cut=True)
    arms['RESCUE'] = paid_lane(life, start, plan, choose, repair, motor, decision, cut=True, rescue=invoice['measured'])
    rescued = arms['RESCUE']
    stable = ('routed', 'command', 'actual', 'registered', 'actions', 'earned_token', 'next_balance')
    if not base.same(intact, rescued[0], stable):
        raise ValueError('Restoring just the alternative observation failed to recover the repair')
    for arm, (trace, bill, observed) in arms.items():
        if not base.same(invoice, bill, ('bank_at_booking', 'units', 'plan')):
            raise ValueError(f'{arm} changed the booked physical power')
        if arm in ('CUT', 'RESCUE') and (not base.same(invoice, bill, ('measured', 'probe_adc', 'verify_work'))
                                         or not base.same(motor_offer, observed, ('raw_content', 'earlier', 'gap', 'history'))):
            raise ValueError(f'{arm} changed the underlying diagnostic or first-order observation')
    severe = np.abs(arms['VERIFY'][2]['raw_content'] - arms['VERIFY'][1]['measured']).max(1) >= SEVERE
    fields = ('routed', 'command', 'registered', 'earned_token', 'actions', 'verification')
    return {name: {k: trace[k] for k in fields} | {'verify': bill['verify_work']}
            for name, (trace, bill, _) in arms.items()} | {'input': offer | {'risk': risk.ravel(), 'severe': severe, 'booked': booked}}


def assess(traces, base_rate):
    audit = traces['input']
    use = audit['booked']
    n = int(use.sum())
    metrics = {}
    for name in ARMS:
        v = traces[name]
        fields = {'verify': v['verify'], 'error': v['registered'][:, -1], 'audit': v['verification'], 'bank': v['earned_token']}
        metrics[name] = {key: float(value[use].mean()) if n else 0. for key, value in fields.items()}
    severe, forecast = audit['severe'][use], audit['risk'][use]
    brier = float(np.mean((base_rate - severe)**2 - (forecast - severe)**2)) if n else 0.
    own, cut = (traces[name] for name in ('LEARNED', 'CUT'))
    selected = own['verify']
    change = (own['routed'][:, 0] != cut['routed'][:, 0]) | (own['command'][:, 0] != cut['command'][:, 0])
    errors = (own['registered'][:, -1] != cut['registered'][:, -1]).any(1)
    if np.any((change | errors) & ~selected):
        raise ValueError('The alternate sample changed a repair without any actual verification purchase')
    chosen, transitions, terminal = int(selected.sum()), int(change.sum()), int(errors.sum())
    others = ('PROBE', 'VERIFY', 'RAW', 'CURRENT')
    verification_gain = min(metrics[k]['audit'] for k in others) - metrics['LEARNED']['audit']
    error_gain = min(metrics[k]['error'] for k in others) - metrics['LEARNED']['error']
    return {'arms': metrics, 'bookings': n, 'purchased': chosen, 'severe': int(severe.sum()), 'changes': transitions, 'errors': terminal,
            'brier': brier, 'verification_gain': verification_gain, 'error_gain': error_gain,
            'reliability': n >= 35 and brier >= .015,
            'causal': chosen >= 25 and transitions >= .15 * chosen and terminal >= .02 * chosen,
            'continuity': n >= 35 and verification_gain >= .003 and error_gain >= .01}


def job(bundle, upstream, inherited, witness, behavior_spec, repair_spec, earlier, recent, previous, directory=None):
    args, lineage, variance, threshold, prior = relay.prepared(bundle, upstream, inherited)
    seed = args[0]
    if any(item['lineage'] != lineage or item['seed'] != seed for item in (witness, behavior_spec, repair_spec, earlier, recent, previous)):
        raise ValueError('The read circuit and inherited controllers came from different carriers')
    monitor, _ = chain.closure.weights_of(witness)
    behavior = chain.weights_of(behavior_spec)
    repair, initial = base.history.parent.models(repair_spec)
    incumbent = timing.parent.inherited_fit(earlier)
    reserve = booking.fit_as_inherited(recent)
    motor = archive_motor(previous)

    def ordinary(life, state, phase):
        return base.decide(life.quote(state, phase)[1], phase, 'CHECK', incumbent)

    params = (variance, threshold, prior, monitor, behavior)
    fitted, development = train(samples(args, False, range(5630, 5636), *params), initial['LEARNED'], reserve, repair, ordinary, motor)
    arrays = {f'dev_{key}': value for key, value in development.items()}
    arrays.update({f'fit_{rule}_{key}': value for rule in ('RISK', 'CURRENT', 'LEARNED') for key, value in fitted[rule].items()})
    row = {'seed': seed, 'lineage': lineage, 'result': {}}
    for law, shifted in relay.LAWS:
        row['result'][law] = {}
        for mode in CONTEXTS:
            lives = samples(args, shifted, range(5640, 5646), *params)
            records = [execute(life, initial['LEARNED'], reserve, repair, ordinary, motor, fitted, mode) for life in lives]
            merged = {key: relay.live.early.concatenate([record[key] for record in records]) for key in records[0]}
            row['result'][law][mode] = assess(merged, fitted['BASE_RATE'])
            arrays.update({f'{law}_{mode}_{name}_{key}': value for name, arm in merged.items() for key, value in arm.items()})
    if directory is not None:
        row['archive'] = FILES.save_file(directory, seed, 'paid_verification', arrays)
        print(f'{seed}: independently measured own-reading reliability and paid diagnostic selection complete', flush=True)
    return row, arrays


def report(rows):
    lines = ['# P7ag paid readout verification', '', f'Audited {len(rows)} substrates.', '']
    for law, _ in relay.LAWS:
        for mode in CONTEXTS:
            data = [row['result'][law][mode] for row in rows]
            lines += [f'## {law} {mode}', '', *(f'{gate} {sum(row[gate] for row in data)}/{len(data)}.'
                                             for gate in ('reliability', 'causal', 'continuity')), '',
                      '| Policy | Buy second reading | Verification loss | Final register error | Earned power |',
                      '| --- | ---: | ---: | ---: | ---: |']
            for name in ARMS:
                values = [f'{median(row["arms"][name][key] for row in data):.6f}' for key in ('verify', 'audit', 'error', 'bank')]
                lines.append(f'| {name} | ' + ' | '.join(values) + ' |')
            lines += ['', *(f'{key} {sum(row[key] for row in data)}.' for key in ('bookings', 'purchased', 'severe', 'changes', 'errors')), '',
                      *(f'{key} {median(row[key] for row in data):+.6f}.' for key in ('brier', 'verification_gain', 'error_gain')), '']
    return '\n'.join(lines)


if __name__ == '__main__':
    run('run_p7ag_paid_readout_verification', OUT, SOURCES, inputs, job, report, FILES.read_file, __doc__)
