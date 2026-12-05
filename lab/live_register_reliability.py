"""Maintain continuity checks and act on two recurrent registers at bounded work."""

from itertools import product

import numpy as np
import torch

import run_p7k_earned_power_allocation as allocation


relay, loop = allocation.relay, allocation.loop
STEP = relay.relay.STEP
ACTIONS = tuple(product(range(2), (-1, 0, 1)))
BANK = np.arange(2)
FIRST_ORDER = ('damaged', 'final_projection', 'memory', 'fresh_adc', 'adc')
OUTCOMES = ('protected', 'checked', 'reads', 'actions', 'earned', 'utility')


def geometry(args):
    seed, cfg, *_ = args
    power = relay.relay.power
    axes = power.physical.parent.witness_axes(seed, cfg[1])
    world = loop.contact(args)
    occupied = torch.column_stack((axes, *power.split_axes(axes, seed), world)).double()
    occupied, _ = torch.linalg.qr(occupied)
    rng = torch.Generator().manual_seed(seed + 86209)
    candidates = torch.randn((len(world), 4), generator=rng, dtype=torch.float64)
    orthogonal = candidates - occupied @ (occupied.T @ candidates)
    reserved, _ = torch.linalg.qr(orthogonal)
    return world, reserved[:, :2], reserved[:, 2:]


def projection(state, contacts):
    return torch.einsum('nd,nkd->nk', state, contacts)


def write(state, contacts, values):
    delta = torch.as_tensor(values, dtype=state.dtype) - projection(state, contacts)
    return state + torch.einsum('nk,nkd->nd', delta, contacts)


def checksum(x):
    return np.cos(np.float32(2. * np.pi / .91) * x)


class Trial:
    def __init__(self, episode, args, offset, shifted, directions):
        world, witness, dummy = directions
        tape, data, self.scale = allocation.cartridge(episode, args, offset, shifted, world)
        body, environment = data.double().unbind(1)
        body = torch.nn.functional.normalize(body, dim=1)
        space = environment - (environment * body).sum(1, keepdim=True) * body
        data = torch.stack((body, torch.nn.functional.normalize(space, dim=1)), dim=1)
        self.contacts = torch.cat((data, witness.T.expand(len(data), -1, -1), dummy.T.expand(len(data), -1, -1)), dim=1)
        self.tape = tape
        self.size = len(tape['row'])
        seed = args[0]
        rng = np.random.default_rng(np.random.SeedSequence([seed, offset, 86237]))
        # Draw for all rows so the physical disturbances do not depend on eligibility.
        size = len(episode['batch'])
        select = tape['row']
        hit = rng.random((size, 2)) < (.46 if shifted else .37)
        sign = 2 * rng.integers(0, 2, (size, 2)) - 1
        lower, upper = (.10, .53) if shifted else (.14, .38)
        impulse = rng.uniform(lower, upper, (size, 2))
        drift = hit * sign * impulse + rng.normal(0., .035 if shifted else .02, (size, 2))
        self.drift = drift[select].astype(np.float32)
        self.port = rng.random((size, 2))[select] < .8
        self.fee = np.asarray([.08, .22], dtype=np.float32)[rng.integers(0, 2, size)[select]]
        self.current_noise = rng.normal(0., .035 if shifted else .020, (size, 2))[select].astype(np.float32)
        self.checksum_noise = rng.normal(0., .065 if shifted else .04, (size, 2))[select].astype(np.float32)
        self.reference_adc = tape['targets'] + rng.normal(0., .21 if shifted else .13, (size, 2))[select].astype(np.float32)
        self.memory_noise = tape['noise']
        self.start = torch.from_numpy(tape['initial_state']).double()
        self.written = checksum(tape['initial_projection'] / self.scale)
        values = np.column_stack((tape['initial_projection'], self.written, np.zeros_like(self.written)))
        self.encoded = write(self.start, self.contacts, values)
        self._damage()

    def _damage(self):
        before = projection(self.encoded, self.contacts).numpy()
        expected = before[:, :2] + self.drift * self.scale
        self.damaged = write(self.encoded, self.contacts[:, :2], expected)
        after = projection(self.damaged, self.contacts).numpy()
        if (not np.allclose(before[:, 2:4], self.written, rtol=0., atol=4e-6)
                or not np.allclose(after[:, :2], expected, rtol=0., atol=4e-6)
                or not np.allclose(after[:, 2:], before[:, 2:], rtol=0., atol=4e-6)):
            raise ValueError('Checksum write or independent register drift missed its physical contact')

    def monitor(self, cut=False):
        factor = np.float32(STEP**3)
        powered = np.array([not cut, not cut, cut, cut], dtype=bool)
        attenuation = np.where(powered, np.float32(1.), factor)
        contacts = self.contacts[:, 2:]
        values = projection(self.damaged, contacts).numpy()
        state = write(self.damaged, contacts, values * attenuation)
        observed = projection(state, self.contacts).numpy()
        if not np.allclose(observed[:, 2:], values * attenuation, rtol=0., atol=4e-6) or powered.sum() != 2:
            raise ValueError('The retention comparison did not preserve the two allotted contacts')
        current = observed[:, :2] / self.scale + self.current_noise
        reference = (observed[:, 2:4] + self.checksum_noise) / attenuation[:2]
        gap = np.abs(reference - checksum(current))
        return state, gap, observed[:, 2:4], powered

    def branch(self, state, power, check):
        battery = loop.Battery(self.tape['charge'])
        protected = (power[:, None] == BANK) & battery.energize()[:, None]
        wear = 1 + (self.tape['threat'][:, None] == BANK)
        retention = np.where(protected, 1., STEP**wear).astype(np.float32)
        contacts = self.contacts[:, :2]
        damaged = projection(state, contacts).numpy()
        held = write(state, contacts, damaged * retention)
        final_projection = projection(held, contacts).numpy()
        if not np.allclose(final_projection, damaged * retention, rtol=0., atol=4e-6) or battery.balance.any():
            raise ValueError('Received power failed to protect the chosen physical register')
        if not np.array_equal(protected.sum(1), self.tape['charge']):
            raise ValueError('A paid charge did not reach exactly one contact')
        checked = (check[:, None] == BANK)
        if np.any(checked & ~self.port) or np.any(checked.sum(1) > 1):
            raise ValueError('A closed or second fresh port was requested')
        memory = (final_projection[~checked] / np.broadcast_to(self.scale, damaged.shape)[~checked]
                  + self.memory_noise[~checked]) / retention[~checked]
        adc = np.empty_like(damaged)
        adc[~checked], adc[checked] = memory, self.reference_adc[checked]
        active = adc > self.tape['thresholds']
        earned = active == (self.tape['targets'] > self.tape['thresholds'])
        reward = (earned * (1 + (self.tape['priority'][:, None] == BANK))).sum(1)
        utility = reward - self.fee * checked.any(1)
        # Unused paths are blank, so the tape records just the acquired samples.
        mem_tape = np.zeros_like(adc)
        fresh_tape = np.zeros_like(adc)
        mem_tape[~checked], fresh_tape[checked] = memory, self.reference_adc[checked]
        return {'damaged': damaged, 'held': held.numpy(), 'final_projection': final_projection,
                'memory': mem_tape, 'fresh_adc': fresh_tape, 'adc': adc, 'protected': protected, 'checked': checked,
                'reads': np.stack((~checked, checked), axis=2), 'actions': active, 'earned': earned, 'utility': utility}

    def forced(self, state):
        lanes = []
        feasible = []
        for power, fresh in ACTIONS:
            available = np.ones(self.size, dtype=bool) if fresh == -1 else self.port[:, fresh]
            check = np.where(available, fresh, -1)
            lanes.append(self.branch(state, np.full(self.size, power), check))
            feasible.append(available)
        return {k: np.stack([lane[k] for lane in lanes], axis=1) for k in lanes[0]}, np.column_stack(feasible)

    def inputs(self, gap, forced, feasible):
        return {'charge': self.tape['charge'], 'threat': self.tape['threat'], 'priority': self.tape['priority'],
                'thresholds': self.tape['thresholds'], 'port': self.port, 'fee': self.fee, 'accept': self.tape['accept'],
                'gap': gap, 'outcome': forced['utility'], 'feasible': feasible, 'row': self.tape['row'],
                'offset': self.tape['offset'], 'internal': self.tape['internal'], 'drift': self.drift,
                'target': self.tape['targets'], 'errors': np.abs(forced['damaged'][:, 0] / self.scale - self.tape['targets']) > .18}
