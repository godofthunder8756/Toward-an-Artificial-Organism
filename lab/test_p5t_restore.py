"""Test restoration's readout boundary and matched erasure."""

import unittest

import numpy as np

from run_p5t_restore import masks, metrics, net, restore


class RestoreTests(unittest.TestCase):
    def test_only_erased_coordinates_can_be_replaced(self):
        h = np.random.default_rng(1).normal(size=(10, 24)).astype(np.float32)
        keep = masks(np.random.default_rng(2), len(h))
        damaged = h * keep
        ridge = np.ones((49, 24))
        np.testing.assert_array_equal(keep.sum(axis=1), np.full(len(h), 12))
        for arm in ("ERASE", "RIDGE", "ACTIVE"):
            restored = restore(arm, damaged, keep, net(), ridge)
            np.testing.assert_array_equal(restored[keep], h[keep])
            self.assertTrue(np.all(np.abs(restored[~keep]) <= 1))

    def test_cost_counts_once_per_episode(self):
        z = {"payoff": np.ones((2, 8)), "keep": np.ones((2, 24), bool),
             "before": np.zeros((2, 24)), "after": np.zeros((2, 24)), "choice": np.ones(2, bool),
             "risk": np.zeros(2), "clear": np.ones(2, bool), "batch": np.array([0, 1])}
        z["keep"][:, :12] = False
        self.assertAlmostEqual(metrics("ACTIVE", z)["net"], 7.98)
        self.assertAlmostEqual(metrics("RIDGE", z)["net"], 7.98)
        self.assertEqual(metrics("ERASE", z)["net"], 8.)


if __name__ == "__main__":
    unittest.main()
