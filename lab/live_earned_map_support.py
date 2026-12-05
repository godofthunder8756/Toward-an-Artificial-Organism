"""Spend real earned energy on either a physical route store or data protection."""

import numpy as np

import live_maintenance_map as mapped


live, cycle, study = mapped.live, mapped.cycle, mapped.study
ARMS = ('MAP', 'DATA', 'RULE', 'LEARNED', 'CUT', 'RESCUE', 'FORCED_CUT', 'FORCED_RESCUE')


class BudgetLife(mapped.Life):
    def __init__(self, initial, axes, seed, offset, shifted, monitor, behavior):
        super().__init__(initial, axes, seed, offset, shifted, monitor, behavior)
        rng = np.random.default_rng(np.random.SeedSequence([seed, offset, 86351]))
        shape = (3, initial.size)
        self.drift_voltage = rng.normal(0., .035 if shifted else .02, shape)
        self.final_adc = rng.normal(0., .100 if shifted else .075, shape)
        self.probe_adc = rng.normal(0., .100 if shifted else .075, shape)

    def quote(self, prior, phase):
        data = self.preflight(prior, phase)
        voltage = live.projection(prior['state'], self.contacts).numpy()[:, 0]
        strength = np.abs(voltage + self.probe_adc[phase])
        return data | {'strength': strength, 'paid': prior['paid'], 'last': np.full(len(voltage), phase == 2)}

    def step(self, prior, phase, choose_map, correction, diverted=False, rescue=None):
        schedule = self.schedules[phase]
        charge = prior['paid'] != 0
        map_work = charge & choose_map
        data_work = charge & ~choose_map
        active = map_work & ~np.full(map_work.shape, diverted, dtype=bool)
        dummy = map_work & ~active
        ports = live.projection(prior['state'], self.contacts).numpy()
        voltage = ports[:, 0] * np.where(active, .8, live.STEP) + self.drift_voltage[phase]
        alternate = ports[:, 2] * np.where(dummy, .8, live.STEP)
        powered = mapped.pulse(prior['state'], self.contacts, 0, voltage)
        powered = mapped.pulse(powered, self.contacts, 2, alternate)
        readback = live.projection(powered, self.contacts).numpy()[:, 0] + self.final_adc[phase]
        if not np.allclose(readback - self.final_adc[phase], voltage, rtol=0., atol=1e-9):
            raise ValueError('Power failed to affect the physical route-store projection')
        signed_address = readback if rescue is None else np.where(dummy, rescue, readback)
        route = (signed_address > 0.).astype(np.int8)

        indices = np.arange(len(route))
        contact = self.initial.contacts[indices, route][:, None]
        before = live.projection(powered, contact).numpy()[:, 0] / prior['scale'][indices, route]
        check = mapped.auxiliary(before + self.write_noise[phase])
        encoded = mapped.pulse(powered, self.contacts, 1, check)
        state = prior | {'state': encoded, 'paid': data_work.astype(np.int8)}
        trial = cycle.Round(self.initial, state, schedule)
        held, gap, _, _ = trial.monitor()
        risk = study.reliability(gap, self.monitor)
        offer = mapped.offer(trial, held, gap, risk)
        auxiliary_read = live.projection(held, self.contacts).numpy()[:, 1]
        extra = np.abs(auxiliary_read + self.aux_noise[phase] - mapped.auxiliary(offer['content'][indices, route]))
        augmented = mapped.augmented_features(gap[indices, route], extra)
        risk[indices, route] = mapped.policy.logistic.predict(augmented, risk[indices, route], correction)
        decision = mapped.execute(trial, held, offer, risk, self.behavior)
        later = cycle.renew(trial, decision, 'LOOP', schedule.receipt, self.initial.scale)
        if not np.array_equal(active.astype(int) + dummy.astype(int) + decision['protected'].sum(1), charge):
            raise ValueError('One actual earned charge was spent twice or left unaccounted')
        return later, decision | {'charge': charge, 'map_work': map_work, 'dummy': dummy, 'active': active, 'data_work': data_work,
                                  'address': route, 'voltage': voltage, 'readback': readback, 'used_address_adc': signed_address,
                                  'pre_voltage': ports[:, 0], 'outgoing': later['paid'], 'first_adc': offer['content'],
                                  'renewed': later['renewed_projection'][:, :2] / later['scale'],
                                  'initial_register': live.projection(prior['state'], self.initial.contacts).numpy(),
                                  'error': np.abs(later['renewed_projection'][:, :2] / later['scale'] - trial.tape['targets']) > .18}
