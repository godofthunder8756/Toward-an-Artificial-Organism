from itertools import combinations, product
import unittest

import numpy as np

from run_p6h_joint_repair_allocation import batch_frontier, exact_frontier, paired_gains


class JointFrontierTests(unittest.TestCase):
    def test_frontier_matches_exhaustive_multibatch_allocations(self):
        effects = np.array([[0, 3], [0, -3], [1, 2], [-1, 5], [-1, 3], [1, -3], [1, 2], [0, 1]])
        groups = np.repeat([4, 6], 4)
        matching_spend = np.array([True, False, True, False, True, False, False, False])
        actual = exact_frontier(effects, groups, matching_spend)
        expected = {}
        for a, b in product(combinations(range(4), 2), combinations(range(4, 8), 1)):
            q, p = effects[list(a + b)].sum(axis=0)
            expected[q] = max(expected.get(q, -np.inf), p)
        self.assertEqual(actual, expected)
        self.assertEqual(batch_frontier(effects[:, 0], effects[:, 1], 0), {0: 0})

    def test_gain_counts_both_helpful_and_harmful_corrections(self):
        a = {"target": np.array([True, False, True]), "answer": np.array([.2, .1, .6]),
             "payoff": np.array([[1., 0], [2., 0], [0., 3.]])}
        b = a | {"answer": np.array([.8, .8, .9]), "payoff": np.array([[1., 2], [1., 0], [0., 3.]])}
        np.testing.assert_array_equal(paired_gains(a, b), [[1, 2], [-1, -1], [0, 0]])
