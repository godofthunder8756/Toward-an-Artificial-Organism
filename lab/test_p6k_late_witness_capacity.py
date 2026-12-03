from itertools import product
import unittest

import numpy as np

from run_p6k_late_witness_capacity import ARMS, capacity, frontier


class WitnessBankTests(unittest.TestCase):
    def test_frontier_covers_all_query_counts_at_minimum_legacy_error(self):
        e = np.array([[[1, 0, 0], [0, 1, 1]], [[0, 1, 0], [0, 0, 1]],
                      [[1, 0, 0], [1, 1, 0]], [[0, 0, 0], [1, 1, 1]]], dtype=np.int8)
        brute = {}
        for choices in product(range(2), repeat=4):
            q, a, b = e[np.arange(4), choices].sum(axis=0)
            brute[int(q)] = min(brute.get(int(q), np.inf), int(a + b))
        self.assertEqual(dict(frontier(e)), brute)

    def test_separate_floor_does_not_imply_joint_room(self):
        all_errors = {a: np.tile([1, 0, 0], (100, 1)) for a in ARMS}
        all_errors["CUE"][:] = [0, 0, 1]
        self.assertFalse(capacity(all_errors)["room"])
        self.assertEqual(capacity(all_errors)["floor"], [0., 0., 0.])
