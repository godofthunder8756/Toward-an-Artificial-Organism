"""Extend the addressed carrier without changing any phase of the frozen assays."""

import numpy as np

import run_p7ay_addressed_reliability as addressed


class ContinuingAddressedWitness(addressed.AddressedWitness):
    def __init__(self, initial, axes, seed, offset, shifted, monitor, behavior, last_phase):
        super().__init__(initial, axes, seed, offset, shifted, monitor, behavior)
        first_new = len(self.schedules)
        if last_phase < first_new - 1:
            raise ValueError('The continuation must contain the complete addressed carrier')
        if last_phase == first_new - 1:
            return

        # Recover the last independent lane regimes without re-drawing the existing readings.
        original = np.random.default_rng(np.random.SeedSequence([seed, offset, 120893]))
        bouts = original.random(self.adc_jitter.shape) < .45
        turnover = .26 if shifted else .16
        changes = original.random(bouts.shape) < turnover
        unstable = bouts[0]
        for fresh, replace in zip(bouts[1:], changes[1:], strict=True):
            unstable = np.where(replace, fresh, unstable)

        # The shared parent draw affects only the two noise arrays replaced below.
        inherited_regime = np.zeros(initial.size, dtype=bool)
        high, low = (.205, .025) if shifted else (.17, .02)
        for phase in range(first_new, last_phase + 1):
            inherited_regime = self.extend(initial, seed, offset, shifted, phase, inherited_regime)
            noise = np.random.default_rng(np.random.SeedSequence([seed, offset, 120893, phase]))
            replace = noise.random(unstable.shape) < turnover
            unstable = np.where(replace, noise.random(unstable.shape) < .45, unstable)
            sigma = np.where(unstable, high, low)
            self.pilot_noise[-1] = noise.normal(size=self.pilot_noise.shape[1:]) * sigma[:, None, :]
            self.adc_jitter[-1] = 1.45 * noise.normal(size=sigma.shape) * sigma


def samples(args, shifted, offsets, variance, threshold, prior, monitor, behavior, *, last_phase):
    study = addressed.study
    axes = study.signed.parent.parent.parent.geometry(args)
    for trial in study.chain.study.sample(args, shifted, offsets, variance, threshold, prior):
        offset = int(trial.tape['offset'][0])
        yield ContinuingAddressedWitness(trial, axes, args[0], offset, shifted, monitor, behavior, last_phase)
