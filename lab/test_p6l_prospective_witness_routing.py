import unittest

import numpy as np

from run_p6l_prospective_witness_routing import gates, shuffled, take


class ProspectiveRouteTests(unittest.TestCase):
    def test_shuffling_matches_each_basis_count_within_each_batch(self):
        groups = np.repeat([0, 1], 12)
        route = np.r_[np.arange(12) % 3, 2 + np.arange(12) % 3]
        choices = shuffled(6300, groups, route)
        for b in (0, 1):
            ids = groups == b
            np.testing.assert_array_equal(np.bincount(choices[ids], minlength=5), np.bincount(route[ids], minlength=5))

    def test_take_uses_only_the_requested_query_after_basis_selection(self):
        errors = np.arange(3 * 2 * 4).reshape(3, 2, 4)
        result = take(np.array([0, 1, 0]), errors, np.array([1, 0, 1]))
        np.testing.assert_array_equal(result, [[4, 6, 7], [9, 10, 11], [20, 22, 23]])

    def test_comparison_uses_the_stronger_control_and_separate_intervention(self):
        values = {"STATIC": {"joint": .032, "query": .04, "legacy": .024},
                  "SHUFFLE": {"joint": .025, "query": .027, "legacy": .023},
                  "LEARNED": {"joint": .023, "query": .024, "legacy": .022}}
        result = gates(values, .1, .004)
        self.assertTrue(result["chain"])
        self.assertFalse(result["verdict"])
