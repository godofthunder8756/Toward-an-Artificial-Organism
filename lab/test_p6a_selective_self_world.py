import unittest

import numpy as np
import torch

import run_p6a_selective_self_world as r


class SelectiveReadoutTests(unittest.TestCase):
    def test_readout_input_swaps_preserve_the_other_input(self):
        z = torch.arange(6).reshape(3, 2)
        e = z + 20
        partner = np.array([1, 2, 0])
        cross = r.swerve(z, e, partner)
        torch.testing.assert_close(cross["CARRIER_SWAP"][0], z[partner])
        self.assertIs(cross["CARRIER_SWAP"][1], e)
        self.assertIs(cross["WITNESS_SWAP"][0], z)
        torch.testing.assert_close(cross["WITNESS_SWAP"][1], e[partner])

    def test_selective_gate_distinguishes_preserving_and_erasing_features(self):
        y = np.tile([0., 1.], (12, 1))
        y[::2] = y[::2, ::-1]
        faults = np.tile([0, 1, 2], 4)
        self_target = (faults != 0).astype(float)
        rivals = (np.full_like(y, .5), np.full_like(self_target, .5))
        control = (y, self_target)
        good = {"OWN": control, "CARRIER_SWAP": (1. - y, self_target), "WITNESS_SWAP": (y, 1. - self_target)}
        self.assertTrue(r.analyze(y, faults, rivals, good)["joint"])
        good["CARRIER_SWAP"] = (1. - y, 1. - self_target)
        self.assertFalse(r.analyze(y, faults, rivals, good)["joint"])
