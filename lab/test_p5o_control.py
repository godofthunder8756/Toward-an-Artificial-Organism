"""Control timing and cost checks with synthetic fixtures."""
import unittest

import numpy as np

from trackc_swap.env import WorldConfig
from trackc_swap.forecast_control import ControlWorld, summarize, use_rule


class ControlTests(unittest.TestCase):
    def test_initial_and_optional_repair_only(self):
        w = ControlWorld(4, WorldConfig(), np.random.SeedSequence(42))
        w.original_slots[0] = [6, 9, 9, 10]
        w.t = 1
        w.after[:] = True
        w.recommend[:] = [False, True, False, True]
        np.testing.assert_array_equal(w._decide_forced(np.zeros(4)), [True, True, False, False])
        np.testing.assert_array_equal(w.decision_count, [0, 1, 1, 0])

    def test_sham_crosses_same_interface(self):
        history = np.zeros((3, 8, 5), dtype=np.float32)
        phantom = np.array([.4, .5, .6])
        scores, choose = use_rule("SHAM", history, phantom, (None, None, None, {"FULL": .5}, None))
        np.testing.assert_array_equal(scores, phantom)
        np.testing.assert_array_equal(choose, [False, False, True])

    def test_cancelled_slot_cost_not_renormalized(self):
        trace = {"choice": np.array([True, False]), "shadow": np.array([False, False]),
                 "payoff": np.array([[0, 1, 1, 0, 0, 0, 0, 0], [1, 1, 1, 0, 0, 0, 0, 0]]),
                 "batch": np.array([0, 1])}
        s = summarize(trace)
        self.assertEqual(s["payoff"], 2.5)
        self.assertEqual(s["first_slot_payoff"], .5)
        self.assertEqual(s["later_slot_payoff"], 2.)
        self.assertEqual(s["shadow_disagreement"], .5)


if __name__ == "__main__":
    unittest.main()
