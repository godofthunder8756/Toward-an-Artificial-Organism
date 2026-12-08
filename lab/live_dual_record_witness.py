"""Retain displaced reliability evidence without bypassing the carrier's power account."""

import numpy as np

from live_paid_witness_protection import GUARD, PaidWitnessProtection


DISPLACED_CHARGE = 'displaced_witness_charge'
HISTORY_GUARD = 'displaced_witness_guard'
DECAY = .87


class DualRecordWitness(PaidWitnessProtection):
    def __init__(self, initial, axes, seed, offset, shifted, monitor, behavior, last_phase, *, retain=True):
        super().__init__(initial, axes, seed, offset, shifted, monitor, behavior, last_phase)
        self.retain_displaced = retain
        self.protect_displaced = False
        rng = np.random.default_rng(np.random.SeedSequence([seed, offset, 888211]))
        self.displaced_loss = rng.random((last_phase + 1, initial.size)) < (.12 if shifted else .08)

    def launch(self, *args):
        state, booked = super().launch(*args)
        return self.write_displaced(state, np.zeros_like(booked, dtype=float)), booked

    def read_displaced(self, carrier):
        return carrier[DISPLACED_CHARGE]

    def write_displaced(self, carrier, charge):
        value = np.array(charge, dtype=float, copy=True)
        if value.shape != (self.initial.size,) or not np.isfinite(value).all():
            raise ValueError('The displaced register requires one finite charge per carrier')
        return carrier | {DISPLACED_CHARGE: value}

    def age(self, carrier, phase):
        current = self.read_displaced(carrier)
        ordinary = super().age(carrier, phase)
        guarded = ordinary.get(HISTORY_GUARD, False)
        value = np.where(guarded, current, DECAY * current * ~self.displaced_loss[phase])
        return self.write_displaced({k: v for k, v in ordinary.items() if k != HISTORY_GUARD}, value)

    def update_witness(self, carrier, payment, path):
        current = self.read_witness(carrier)
        incoming_lane = path[:, 1]
        replaced = payment['bought'] & (path.sum(1) == 1) & ((current > 0.) != incoming_lane) & (np.abs(current) > 1e-6)
        normal = super().update_witness(carrier, payment, path)
        if not replaced.any():
            return normal
        retained = np.where(replaced, current if self.retain_displaced else 0., self.read_displaced(carrier))
        return self.write_displaced(normal, retained)

    def act_prepared(self, funded, phase, purchase, offer, reliance, estimate, repair, motor):
        state, trace = super().act_prepared(funded, phase, purchase, offer, reliance, estimate, repair, motor)
        if DISPLACED_CHARGE not in state:
            state = state | {DISPLACED_CHARGE: self.read_displaced(funded)}
        routed = state.get(GUARD, False) & self.protect_displaced
        if np.any(routed):
            state = state | {GUARD: state[GUARD] & ~routed, HISTORY_GUARD: routed}
            trace = trace | {'witness_protected': trace['witness_protected'] & ~routed}
        return state, trace | {'displaced_protected': np.broadcast_to(routed, len(trace['bought']))}
