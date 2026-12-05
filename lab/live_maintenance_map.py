"""Route a continuity processor using a persistent address in the live tensor."""

import numpy as np
import torch

import run_p7o_monitor_to_earned_power as chain


live, cycle, policy, study = chain.live, chain.cycle, chain.policy, chain.study
BANK = live.BANK
ARMS = ('BODY', 'WORLD', 'LEARNED', 'RAW', 'MARGIN', 'SWAP', 'CLAMP', 'RESCUE', 'REACTIVE')


def map_axes(args):
    seed, cfg, *_ = args
    hardware = live.relay.relay.power
    axes = hardware.physical.parent.witness_axes(seed, cfg[1])
    world, checksum, dummy = live.geometry(args)
    occupied = torch.column_stack((axes, *hardware.split_axes(axes, seed), world, checksum, dummy)).double()
    basis, _ = torch.linalg.qr(occupied)
    generator = torch.Generator().manual_seed(seed + 86297)
    candidates = torch.randn((len(world), 3), generator=generator, dtype=torch.float64)
    reserve, _ = torch.linalg.qr(candidates - basis @ (basis.T @ candidates))
    return reserve.T


def auxiliary(value):
    return np.sin(2. * np.pi * value / .67 + .35)


def pulse(state, contacts, column, values):
    return live.write(state, contacts[:, column:column + 1], values[:, None])


def offer(trial, state, gap, risk):
    observed = cycle.inputs(trial, gap)
    observed['content'] = live.projection(state, trial.contacts[:, :2]).numpy() / trial.scale + trial.current_noise
    observed['risk'] = risk
    return observed


def execute(trial, state, data, risk, fitted):
    x = policy.features(data, risk)
    x = x.reshape(-1, x.shape[-1])
    anchor = np.full(len(x), .5)
    probabilities = np.stack([policy.logistic.predict(x, anchor, head).reshape(-1, 2) for head in fitted], axis=2)
    scored = policy.compose(data, probabilities)
    choice = np.where(data['feasible'], scored, -np.inf).argmax(1)
    power, fresh = np.array(live.ACTIONS)[choice].T
    return trial.branch(state, power, fresh) | {'choice': choice}


def augmented_features(gap, extra):
    return np.column_stack((gap, extra, np.square(gap), np.square(extra), gap * extra))


class Life:
    def __init__(self, initial, axes, seed, offset, shifted, monitor, behavior):
        self.initial = initial
        self.contacts = axes.expand(initial.size, -1, -1)
        self.monitor, self.behavior = monitor, behavior
        self.schedules = [cycle.Schedule(initial, seed, offset, shifted, phase) for phase in range(cycle.ROUNDS)]
        rng = np.random.default_rng(np.random.SeedSequence([seed, offset, 86311]))
        size = initial.size
        prone = rng.integers(0, 2, size)
        high, low = (.70, .29) if shifted else (.78, .10)
        lower, upper = (.10, .53) if shifted else (.14, .38)
        probability = np.where(prone[:, None] == BANK, high, low)
        for schedule in self.schedules:
            impulse = rng.random(probability.shape) < probability
            sign = 2 * rng.integers(0, 2, probability.shape) - 1
            amplitude = rng.uniform(lower, upper, probability.shape)
            continuous = rng.normal(0., .035 if shifted else .02, probability.shape)
            schedule.drift = impulse * sign * amplitude + continuous
        self.pre_current = rng.normal(0., .035 if shifted else .02, (3, size, 2))
        self.pre_check = rng.normal(0., .065 if shifted else .04, (3, size, 2))
        self.map_noise = rng.normal(0., .04, (3, size))
        self.write_noise = rng.normal(0., .030 if shifted else .018, (3, size))
        self.aux_noise = rng.normal(0., .065 if shifted else .04, (3, size))
        self.prone = prone

        start = {'state': initial.encoded, 'scale': initial.scale, 'paid': initial.tape['charge']}
        trial = cycle.Round(initial, start, self.schedules[0])
        state, gap, _, _ = trial.monitor()
        self.probe = offer(trial, state, gap, study.reliability(gap, monitor))
        branch = execute(trial, state, self.probe, self.probe['risk'], behavior)
        self.departure = cycle.renew(trial, branch, 'LOOP', self.schedules[0].receipt, initial.scale)

    def install(self, address):
        state = self.departure['state']
        code = .8 * (2 * address.astype(float) - 1.)
        written = pulse(state, self.contacts, 0, code)
        if not np.allclose(live.projection(written, self.contacts).numpy()[:, 0], code, rtol=0., atol=1e-9):
            raise ValueError('The selected initial map missed its storage direction')
        return self.departure | {'state': written}

    def preflight(self, carry, phase):
        schedule = self.schedules[phase]
        projection = live.projection(carry['state'], self.initial.contacts).numpy()
        scale = carry['scale']
        current = projection[:, :2] / scale + self.pre_current[phase] * (self.initial.scale / scale)
        gap = np.abs(projection[:, 2:4] + self.pre_check[phase] - live.checksum(current))
        return {'content': current, 'thresholds': schedule.thresholds, 'threat': schedule.threat,
                'priority': schedule.priority, 'gap': gap, 'risk': study.reliability(gap, self.monitor)}

    def round(self, carry, phase, correction, fresh_address=None, override=None):
        schedule = self.schedules[phase]
        probes = self.preflight(carry, phase)
        if fresh_address is not None:
            address = fresh_address(probes)
            supplied = pulse(carry['state'], self.contacts, 0, .8 * (2 * address.astype(float) - 1.))
        else:
            # Consume the same write opportunity without changing the address circuit.
            held = live.projection(carry['state'], self.contacts).numpy()[:, 0] * .8
            supplied = pulse(carry['state'], self.contacts, 0, held)
            supplied = pulse(supplied, self.contacts, 2, np.zeros(self.initial.size))
        physical_code = live.projection(supplied, self.contacts).numpy()[:, 0] + self.map_noise[phase]
        actual = (physical_code > 0.).astype(np.int8)
        routed = actual if override is None else override
        rows = np.arange(len(routed))
        addressed_contact = self.initial.contacts[rows, routed][:, None]
        before = live.projection(supplied, addressed_contact).numpy()[:, 0] / carry['scale'][rows, routed]
        stored = auxiliary(before + self.write_noise[phase])
        encoded = pulse(supplied, self.contacts, 1, stored)
        trial = cycle.Round(self.initial, carry | {'state': encoded, 'paid': self.departure['paid']}, schedule)
        state, gap, _, _ = trial.monitor()
        after = live.projection(state, self.contacts).numpy()[:, 1]
        if not np.allclose(after, stored, rtol=0., atol=1e-9):
            raise ValueError('The auxiliary processor lost its actual routed checksum')
        risk = study.reliability(gap, self.monitor)
        data = offer(trial, state, gap, risk)
        extra = np.abs(after + self.aux_noise[phase] - auxiliary(data['content'][rows, routed]))
        posterior = risk.copy()
        if correction is not None:
            selected_gap = gap[rows, routed]
            posterior[rows, routed] = policy.logistic.predict(augmented_features(selected_gap, extra), risk[rows, routed], correction)
        branch = execute(trial, state, data, posterior, self.behavior)
        continued = cycle.renew(trial, branch, 'LOOP', schedule.receipt, self.initial.scale)
        renewed = continued['renewed_projection'][:, :2] / continued['scale']
        damaged = branch['damaged'] / trial.scale
        target = trial.tape['targets']
        return continued, branch | {'routed': routed, 'physical': actual, 'signal': physical_code, 'before': before, 'extra': extra,
                                    'underlying': gap, 'risk': risk, 'posterior': posterior, 'renewed': renewed,
                                    'damage_error': np.abs(damaged - target) > .18,
                                    'terminal_error': np.abs(renewed - target) > .18, 'target': target,
                                    'first_adc': data['content'], 'thresholds': data['thresholds'], 'port': data['port'],
                                    'paid': trial.tape['charge'], 'touched': addressed_contact[:, 0].numpy(),
                                    'input_projection': live.projection(carry['state'], self.initial.contacts).numpy(),
                                    'process_pulses': np.full(trial.size, 3, dtype=np.int8)}

    def run(self, intended, correction, arm, reactive=None):
        destination = 1 - intended if arm in ('CLAMP', 'RESCUE') else intended
        carry = self.install(destination)
        results = []
        for phase in (1, 2):
            override = intended if arm == 'RESCUE' else None
            carry, record = self.round(carry, phase, correction, reactive, override)
            if arm != 'REACTIVE' and not np.array_equal(record['physical'], destination):
                raise ValueError('A persistent address changed without a routing write')
            results.append(record)
        return {k: np.stack([r[k] for r in results], axis=1) for k in results[0]}
