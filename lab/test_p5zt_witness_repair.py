import unittest

import numpy as np

import run_p5zt_witness_repair as study


class WitnessRepairTests(unittest.TestCase):
    def test_rank_two_repair_leaves_the_complement_unchanged(self):
        x = np.arange(72, dtype=float).reshape(3, 24)
        directions = np.eye(24)[:, [3, 11]]
        y = np.ones((3, 2))
        corrected = study.correct(x, y, directions)
        np.testing.assert_array_equal(corrected @ directions, y)
        free = (directions == 0).all(axis=1)
        np.testing.assert_array_equal(corrected[:, free], x[:, free])

    def test_allocators_use_the_same_budget_within_each_batch(self):
        batch = np.array([4, 4, 4, 6, 6, 6])
        local = np.array([False, True, False, True, False, True])
        rank = np.array([1., 2., 3., 4., 5., 6.])
        matched = study.matched_spending(batch, local, rank)
        np.testing.assert_array_equal(matched, [False, False, True, False, True, True])


if __name__ == "__main__":
    unittest.main()
