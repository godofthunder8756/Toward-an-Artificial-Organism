"""Carry repair evidence, route, registers and one earned budget across rounds."""

from copy import copy
from unittest.mock import patch

import numpy as np

import live_repair_history as evidence


live, mapping, cycle = evidence.live, evidence.mapping, evidence.cycle
PHASES = (3, 4, 5, 6)
SAVE, PROBE, MAP, DATA = range(4)
ACTIONS = ('save', 'probe', 'map', 'data')
CAPACITY = 2


class BudgetLife(evidence.EvidenceLife):
    def __init__(self, initial, axes, seed, offset, shifted, monitor, behavior):
        super().__init__(initial, axes, seed, offset, shifted, monitor, behavior)
        rng = np.random.default_rng(np.random.SeedSequence([seed, offset, 86701]))
        count = len(PHASES)
        for phase in PHASES[2:]:
            self.schedules.append(cycle.Schedule(initial, seed, offset, shifted, phase))
        for name, shape, noise in (
                ('pre_current', (2,), .035 if shifted else .020),
                ('post_adc', (2,), .035 if shifted else .020),
                ('pre_check', (2,), .065 if shifted else .040),
                ('map_noise', (), .04), ('write_noise', (), .030 if shifted else .018),
                ('aux_noise', (), .065 if shifted else .040),
                ('actuation', (), .030 if shifted else .018)):
            original = getattr(self, name)
            setattr(self, name, np.concatenate((original, rng.normal(0., noise, (2, initial.size, *shape)))))
        shape = count, initial.size
        switches = rng.random(shape) < (.31 if shifted else .23)
        self.address_lost = rng.random(shape) < (.34 if shifted else .26)
        self.reversed = np.logical_xor.accumulate(switches, axis=0)
        self.receipt_noise = rng.normal(0., .09 if shifted else .06, (*shape, 2))
        self.voltage_noise = rng.normal(0., .055 if shifted else .04, shape)

    def start(self, route, repair):
        carrier, _, _ = self.departure_records(route, repair)
        trace = live.projection(carrier['state'], self.receipts).numpy() / self.age_gain
        state = live.write(carrier['state'], self.receipts, .9 * trace)
        return carrier | {'state': state, 'balance': carrier['paid'].copy()}

    def quote(self, carrier, phase):
        index = phase - PHASES[0]
        code = live.projection(carrier['state'], self.contacts).numpy()[:, 0]
        code = np.where(self.address_lost[index], 0., code)
        state = mapping.pulse(carrier['state'], self.contacts, 0, code)
        inputs = self.preflight(carrier | {'state': state}, phase)
        return state, inputs | {
            'history': live.projection(state, self.receipts).numpy() + self.receipt_noise[index],
            'voltage': code + self.voltage_noise[index], 'balance': carrier['balance'],
        }

    def step(self, carrier, phase, action, repair, *, divert_receipt=None, restored_history=None, divert_map=None):
        index = phase - PHASES[0]
        state, inputs = self.quote(carrier, phase)
        balance = inputs['balance']
        spend = action != SAVE
        if np.any(spend & (balance == 0)) or not np.isin(action, range(len(ACTIONS))).all():
            raise ValueError('A maintenance action lacked earned power or a real contact')
        probe, rebuild, protect = (action == key for key in (PROBE, MAP, DATA))
        diverted = rebuild & divert_map if divert_map is not None else np.zeros_like(rebuild)
        old_code = live.projection(state, self.contacts).numpy()[:, 0]
        history = inputs['history'] if restored_history is None else restored_history
        target = .8 * (2. * history.argmax(1) - 1.)
        rebuilt = mapping.pulse(state, self.contacts, 0, np.where(rebuild & ~diverted, target, old_code))
        start = mapping.pulse(rebuilt, self.contacts, 2, np.where(diverted, target, 0.))
        actual = live.projection(start, self.contacts).numpy()
        if not np.allclose(actual[diverted, 2], target[diverted], rtol=0., atol=1e-9):
            raise ValueError('The work-matched map diversion missed its dummy contact')

        stage = copy(self)
        stage.actuator = np.where(self.reversed[index, :, None], self.actuator[:, ::-1], self.actuator)
        stage.departure = self.departure | {'paid': protect.astype(np.int8)}
        normal = evidence.parent.commands

        def strengthen(data, mode, fitted):
            command = normal(data, mode, fitted)
            sign = np.where(command != 0., np.sign(command), self.diagnostic_sign[:, index % 2])
            return np.where(probe, sign * np.maximum(np.abs(command), .20), command)

        with patch.object(evidence.parent, 'commands', strengthen):
            successor, result = stage.act(carrier | {'state': start}, phase, repair)
        if not np.array_equal(result['protected'].sum(1), protect.astype(int)):
            raise ValueError('The funded protection choice changed its actual work')
        if not np.array_equal(result['routed'], (actual[:, 0] * .8 + self.map_noise[phase] > 0.).astype(np.int8)):
            raise ValueError('The physical repair did not follow the actual switch output')

        old = live.projection(successor['state'], self.receipts).numpy()
        rows = np.arange(len(action))
        address = result['routed']
        command = result['command']
        weight = command**2 / (command**2 + .01)
        measurement = result['response'] * command / (command**2 + .01)
        updated = ((1. - weight) * old[rows, address] + measurement).clip(-.6, 1.6)
        receipt_cut = probe & divert_receipt if divert_receipt is not None else np.zeros_like(probe)
        next_trace = .9 * old
        next_trace[rows, address] = np.where(receipt_cut, next_trace[rows, address], .9 * updated)
        base = live.write(successor['state'], self.receipts, next_trace)
        dummy = mapping.pulse(base, self.contacts, 2, np.where(receipt_cut, .9 * updated, 0.))
        if (not np.allclose(live.projection(dummy, self.receipts).numpy(), next_trace, rtol=0., atol=1e-9)
                or not np.allclose(live.projection(dummy, self.initial.contacts).numpy(),
                                   live.projection(successor['state'], self.initial.contacts).numpy(), rtol=0., atol=1e-9)):
            raise ValueError('The receipt write failed or altered the data registers')

        earned = successor['paid']
        pending = balance - spend.astype(np.int8) + earned
        next_balance = np.minimum(pending, CAPACITY)
        levels = live.projection(dummy, self.initial.contacts).numpy()
        measured = levels[:, :2] / successor['scale'] + self.post_adc[phase] * (self.initial.scale / successor['scale'])
        checksum_gap = np.abs(live.checksum(measured) - levels[:, 2:4])
        # Both branches use the same independently scheduled post-repair read noise.
        check = np.minimum(checksum_gap, 2.).mean(1)
        return successor | {'state': dummy, 'balance': next_balance}, result | {
            'chosen': action, 'balance': balance, 'earned_token': earned, 'next_balance': next_balance,
            'spilled': pending - next_balance, 'map_voltage': actual[:, 0], 'lost': self.address_lost[index],
            'history': inputs['history'], 'receipt_delivered': next_trace[rows, address], 'check': check,
            'fast': stage.actuator.argmax(1), 'pre_data': inputs['content'],
        }
