"""Buy a new repair map with the token earned by an earlier actual response."""

from copy import copy

import numpy as np

import live_repair_history as evidence


live, mapping = evidence.live, evidence.mapping


class TraceableLife(evidence.EvidenceLife):
    switch_override = None

    def expose(self, carry, phase, fresh_address=None, override=None):
        selected = self.switch_override if override is None else override
        trial, first, contact, scale, data = super().expose(carry, phase, fresh_address, selected)
        self.before_pulse = live.projection(first, self.initial.contacts[:, :2]).numpy() / trial.scale + trial.current_noise
        return trial, first, contact, scale, data


class EarnedRebuild:
    def __init__(self, initial, axes, seed, offset, shifted, monitor, behavior, repair):
        self.life = TraceableLife(initial, axes, seed, offset, shifted, monitor, behavior)
        self.initial, self.probe = initial, self.life.probe
        self.repair = repair
        rng = np.random.default_rng(np.random.SeedSequence([seed, offset, 86507]))
        self.final_failure = rng.random(initial.size) < .32
        self.adc = rng.normal(0., .07 if shifted else .05, (2, initial.size))

    def install(self, route):
        start, _, _ = self.life.departure_records(route, self.repair)
        return start

    def incoming(self, previous, phase):
        original = previous['state']
        if phase == 2:
            held = live.projection(original, self.life.receipts).numpy()
            state = live.write(original, self.life.receipts, held * .8)
            address = live.projection(state, self.life.contacts).numpy()[:, 0]
            state = mapping.pulse(state, self.life.contacts, 0, np.where(self.final_failure, 0., address))
            unchanged = live.projection(state, self.life.initial.contacts).numpy()
            if not np.allclose(unchanged, live.projection(original, self.life.initial.contacts), rtol=0., atol=1e-9):
                raise ValueError('The later map failure also affected the primary carrier')
            return previous | {'state': state}
        return previous

    def perceive(self, start, phase):
        ordinary = self.life.preflight(start, phase + 2)
        state = start['state']
        history = live.projection(state, self.life.receipts).numpy()
        trace = (history + self.life.trace_adc) / (self.life.age_gain * .8**(phase - 1))
        voltage = live.projection(state, self.life.contacts).numpy()[:, 0]
        return ordinary | {'history': trace, 'strength': np.abs(voltage + self.adc[phase - 1]),
                            'paid': start['paid'], 'last': np.full(len(voltage), phase == 2)}

    def quote(self, previous, phase):
        return self.perceive(self.incoming(previous, phase), phase)

    def step(self, previous, phase, choose_map, repair, diverted=False, rescue=None):
        start = self.incoming(previous, phase)
        observed = self.perceive(start, phase)
        physical = start['state']
        charge = start['paid'] > 0
        map_work = charge & choose_map
        data_work = charge & ~choose_map
        diverted_work = map_work if diverted else np.zeros_like(map_work)
        active = map_work & ~diverted_work

        intended = observed['history'].argmax(1)
        signed = .8 * (2. * intended - 1.)
        before = live.projection(physical, self.life.contacts).numpy()
        actual = np.where(active, signed, before[:, 0])
        configured = mapping.pulse(physical, self.life.contacts, 0, actual)
        configured = mapping.pulse(configured, self.life.contacts, 2, np.where(diverted_work, signed, before[:, 2]))
        projected = live.projection(configured, self.life.contacts).numpy()
        if not np.allclose(projected[:, 0], actual, rtol=0., atol=1e-9):
            raise ValueError('The mutually exclusive funded work did not reach the live route store')
        if not np.allclose(projected[diverted_work, 2], signed[diverted_work], rtol=0., atol=1e-9):
            raise ValueError('The diverted map work was not actually dispatched')

        retained = actual * .8
        readback = retained + self.life.map_noise[phase + 2]
        override = None if rescue is None else (np.where(diverted_work, rescue, readback) > 0.).astype(np.int8)
        active_life = copy(self.life)
        active_life.departure = self.life.departure | {'paid': data_work.astype(np.int8)}
        active_life.switch_override = override
        successor, outcome = active_life.act(start | {'state': configured}, phase + 2, repair)
        post = live.projection(successor['state'], self.life.contacts).numpy()[:, 0]
        spends = active.astype(int) + diverted_work.astype(int) + outcome['protected'].sum(1)
        if not np.allclose(retained, post, rtol=0., atol=1e-9) or not np.array_equal(spends, charge):
            raise ValueError('The physical effect or one-token accounting of actual work failed')
        return successor, outcome | {'charge': charge, 'map_work': map_work, 'data_work': data_work, 'dummy': diverted_work,
                                     'active': active, 'first_adc': active_life.before_pulse, 'voltage': retained,
                                     'address': outcome['routed'], 'readback': readback,
                                     'used_address_adc': readback if rescue is None else np.where(diverted_work, rescue, readback),
                                     'outgoing': successor['paid'], 'pre_voltage': before[:, 0], 'renewed': outcome['recovered'],
                                     'error': outcome['registered'], 'choice': map_work.astype(np.int8),
                                     'reads': np.stack((~outcome['checked'], outcome['checked']), axis=2),
                                     'earned': outcome['actions'] == (outcome['target'] > self.life.schedules[phase+2].thresholds),
                                     'initial_register': live.projection(physical, self.life.initial.contacts).numpy()}
