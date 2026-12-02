"""Focused tests for repeated repair, masking, and finite utility."""

import unittest

import numpy as np
import torch

from trackc_swap.env import WorldConfig
from trackc_swap.learned_control import ActionValue, RepeatedWorld, SLOTS, targets


class RepeatedControlTests(unittest.TestCase):
    def test_repair_opportunities_and_repair_markers(self):
        world = RepeatedWorld(4, WorldConfig(), np.random.SeedSequence(3))
        world.t = 1
        world.after[:] = True
        world.slots[0] = [6, 9, 15, 21]
        world.chosen[:] = [[0, 0, 0], [1, 0, 0], [0, 0, 0], [0, 0, 1]]
        np.testing.assert_array_equal(world._decide_forced(np.zeros(4)), [True, True, False, True])
        self.assertEqual(world.evidence[0, 6, 6], 1.)
        self.assertEqual(world.evidence[1, 9, 6], 1.)
        self.assertEqual(world.evidence[2, 15, 6], 0.)
        np.testing.assert_array_equal(world.decided.sum(1), [0, 1, 1, 1])

    def test_no_future_or_prerepair_leakage(self):
        x = torch.randn((4, SLOTS[-1], 7))
        x[:, :, 6] = 0.
        x[:, 6, 6] = 1.
        end = torch.full((4,), 9)
        future = x.clone()
        future[:, 9:] = 100.
        for arm in ("FULL", "SUFFIX", "LINEAR"):
            model = ActionValue(arm)
            torch.testing.assert_close(model(x, end), model(future, end), rtol=0, atol=0)
        earlier = x.clone()
        earlier[:, :6, :6] = 100.
        suffix = ActionValue("SUFFIX")
        torch.testing.assert_close(suffix(x, end), suffix(earlier, end), rtol=0, atol=0)

    def test_local_values_include_canceled_opportunity(self):
        pay = np.arange(18, dtype=float)[None, :]
        pay[0, 6] = 0.
        np.testing.assert_array_equal(targets({"payoffs": pay}), [[15, 45, 87]])


if __name__ == "__main__":
    unittest.main()
