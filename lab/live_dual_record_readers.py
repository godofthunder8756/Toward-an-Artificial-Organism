"""Let an older paid record reach the world reader without changing the upkeep input."""

from dataclasses import replace

import numpy as np

from live_dual_record_witness import DualRecordWitness
from live_shared_world_reliance import SharedWorldReliance, learned, study


CURRENT_AGE = 'current_record_age'
OLDER_AGE = 'displaced_record_age'
OLDER_WITNESS = 'displaced_witness'


class AgedDualRecordWitness(DualRecordWitness):
    def __init__(self, initial, axes, seed, offset, shifted, monitor, behavior, last_phase):
        super().__init__(initial, axes, seed, offset, shifted, monitor, behavior, last_phase)
        rng = np.random.default_rng(np.random.SeedSequence([seed, offset, 389137]))
        self.older_read_noise = rng.normal(0., .025 if shifted else .015, (last_phase + 1, initial.size))

    def launch(self, *args):
        state, booked = super().launch(*args)
        return state | {CURRENT_AGE: np.zeros(len(booked), dtype=int), OLDER_AGE: np.zeros(len(booked), dtype=int)}, booked

    def age(self, carrier, phase):
        aged = super().age(carrier, phase)
        return aged | {key: aged[key] + 1 for key in (CURRENT_AGE, OLDER_AGE)}

    def update_witness(self, carrier, payment, path):
        result = super().update_witness(carrier, payment, path)
        if CURRENT_AGE not in carrier:
            return result
        wrote = payment['bought'] & path.any(1)
        displaced = wrote & (path.sum(1) == 1) & (np.abs(self.read_witness(carrier)) > 1e-6)
        prior = carrier[CURRENT_AGE]
        return result | {CURRENT_AGE: np.where(wrote, 0, prior),
                         OLDER_AGE: np.where(displaced, prior if self.retain_displaced else 0, carrier[OLDER_AGE])}

    def act_prepared(self, funded, phase, purchase, offer, reliance, estimate, repair, motor):
        end, trace = super().act_prepared(funded, phase, purchase, offer, reliance, estimate, repair, motor)
        return end | {key: funded[key] for key in (CURRENT_AGE, OLDER_AGE) if key in funded and key not in end}, trace

    def sense(self, carrier, phase):
        offer, reference = super().sense(carrier, phase)
        if OLDER_AGE not in carrier:
            return offer, reference
        charge = self.read_displaced(carrier)
        signed = np.copysign(np.maximum(0., np.abs(charge) + self.older_read_noise[phase]), charge)
        return offer | {OLDER_WITNESS: signed, OLDER_AGE: carrier[OLDER_AGE]}, reference


def world_view(offer, eligible, arm):
    if arm == 'LATEST':
        return offer, np.zeros_like(eligible)
    value = offer[OLDER_WITNESS]
    age = offer[OLDER_AGE]
    present, _ = study.evaluator.support({'witness': np.abs(value), 'elapsed': age})
    use = eligible & (age >= 1) & (age <= 6) & (present > .95)
    oriented = -value if arm == 'MIRROR' else value
    return offer | {'witness': np.where(use, oriented, offer['witness']),
                    'elapsed': np.where(use, age, offer['elapsed'])}, use


class DualRecordReaders(SharedWorldReliance):
    def __init__(self, foundation, model, rule):
        super().__init__(foundation, model, 'ASSESS')
        self.rule = rule

    def step(self, life, state, offer, phase, booked, eligible, *, world=None, world_cue=None, override_weights=None, **internal):
        view, older = world_view(offer, eligible, self.rule)
        if world is None and world_cue is None and override_weights is None:
            world, world_cue = self.assess(view), view
        result = super().step(life, state, offer, phase, booked, eligible, world=world, world_cue=world_cue,
                              override_weights=override_weights, **internal)
        return replace(result, payment=result.payment | {'older_world': older})
