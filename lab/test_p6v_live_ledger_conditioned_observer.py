import unittest

import numpy as np

from run_p6v_live_ledger_conditioned_observer import choose, matched_actions


class ContextualObserverTests(unittest.TestCase):
    def test_quota_is_fixed_within_each_live_batch(self):
        group = np.array([4, 4, 4, 7, 7, 7])
        native = np.array([True, False, False, True, True, False])
        order = np.array([1, 2, 0, 4, 5, 3])
        ranked = {"RAW": np.arange(6), "SWAPPED_GROUP": np.arange(6)[::-1]}
        choices = matched_actions(group, native, ranked, order)
        np.testing.assert_array_equal(choices["RAW"], [False, False, True, False, True, True])
        for a in ("RAW", "SWAPPED_GROUP", "YOKE"):
            np.testing.assert_array_equal(np.bincount(group, weights=choices[a]), np.bincount(group, weights=native))

    def test_paired_outcome_selects_entire_episode(self):
        a = np.ones((3, 4))
        b = np.zeros_like(a)
        result = choose(a, b, np.array([True, False, True]))
        np.testing.assert_array_equal(result.sum(axis=1), [0., 4., 0.])
