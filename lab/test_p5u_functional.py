"""Verify distilled readouts and outcome-dependent training."""

import unittest

import numpy as np
import torch

from run_p5u_functional import fit_function, output_values, treatment
from trackc_swap.learned_control import ActionValue


class FunctionalTests(unittest.TestCase):
    def test_readout_outputs_and_restore_cost_arm(self):
        x = torch.ones(3, 24)
        suffix = torch.zeros(3, 3, 7)
        local = torch.zeros(3, 10)
        weights = torch.zeros(35)
        weights[-1] = 2.
        params = (torch.zeros(35), torch.ones(35), weights, torch.tensor(0.))
        out = output_values(x, suffix, local, ActionValue("FULL"), params)
        torch.testing.assert_close(out[:, 2] - out[:, 1], torch.full((3,), 2.))
        self.assertEqual(treatment("FUNCTIONAL"), treatment("RECONSTRUCTION"))

    def test_fit_on_synthetic_teacher(self):
        torch.set_num_threads(1)
        seed = 8
        x = np.random.default_rng(seed).normal(size=(16, 8, 5)).astype(np.float32)
        h = np.random.default_rng(seed).normal(size=(16, 24)).astype(np.float32)
        params = (np.zeros(35), np.ones(35), np.ones(35), 0.)
        m = fit_function(seed, h, x, torch.zeros(16, 3, 7), x[:, 6:].reshape(16, 10),
                         ActionValue("FULL"), params)
        self.assertTrue(torch.isfinite(m(torch.zeros(3, 48))).all())


if __name__ == "__main__":
    unittest.main()
