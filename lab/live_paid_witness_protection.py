"""Route one paid protection operation to the physical reliability record."""

import numpy as np

from live_continuing_addressed_reliability import ContinuingAddressedWitness
from live_paid_assessment_loop import study


GUARD = 'witness_guard'


class PaidWitnessProtection(ContinuingAddressedWitness):
    protection = 'DATA'
    eligible = False

    def age(self, carrier, phase):
        aged = super().age(carrier, phase)
        if GUARD not in carrier:
            return aged
        held = np.where(carrier[GUARD], self.read_witness(carrier), self.read_witness(aged))
        return self.write_witness({k: v for k, v in aged.items() if k != GUARD}, held)

    def act_prepared(self, funded, phase, purchase, offer, reliance, estimate, repair, motor):
        redirect = (self.eligible & (purchase['choice'] == study.shared.PROTECT)
                    if phase >= study.DECIDE and self.protection != 'DATA' and 'choice' in purchase
                    else np.zeros_like(purchase['spent'], dtype=bool))
        ordinary = super().act_prepared
        if not redirect.any():
            state, trace = ordinary(funded, phase, purchase, offer, reliance, estimate, repair, motor)
            return state, trace | {'witness_protected': redirect}

        if np.any(redirect & (~purchase['spent'].astype(bool) | (funded['balance'] < 1))):
            raise ValueError('Protecting the reliability record requires one earned unit')
        debited = funded | {'balance': funded['balance'] - redirect.astype(np.int8)}
        moved = purchase | {'purchase': np.where(redirect, study.shared.KEEP, purchase['purchase'])}
        state, trace = ordinary(debited, phase, moved, offer, reliance, estimate, repair, motor)
        guarded = redirect & (self.protection == 'WITNESS')
        if guarded.any():
            state = state | {GUARD: guarded}
        return state, trace | {'purchase': purchase['purchase'], 'witness_protected': guarded}


def samples(args, shifted, offsets, variance, threshold, prior, monitor, behavior, *, last_phase):
    axes = study.signed.parent.parent.parent.geometry(args)
    for trial in study.chain.study.sample(args, shifted, offsets, variance, threshold, prior):
        offset = int(trial.tape['offset'][0])
        yield PaidWitnessProtection(trial, axes, args[0], offset, shifted, monitor, behavior, last_phase)
