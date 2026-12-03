from itertools import combinations
import unittest

import numpy as np

from run_p5zz_repair_map_room import neighbors, stats


class NeighborhoodTests(unittest.TestCase):
    def test_every_legal_single_exchange_is_visited_once(self):
        installed = np.zeros((2, 24), dtype=np.float32)
        installed[0, :6] = 1
        installed[1, 6:12] = 1
        feasible = installed.astype(bool)
        feasible[0, 12:15] = True
        feasible[1, 13:15] = True
        found = [[], []]
        for candidate, use in neighbors(installed, feasible):
            self.assertFalse(candidate[~feasible].any())
            for j in np.flatnonzero(use):
                found[j].append(tuple(np.flatnonzero(candidate[j])))
        for j, seen in enumerate(found):
            base = set(np.flatnonzero(installed[j]))
            expected = {x for x in combinations(np.flatnonzero(feasible[j]), 6) if len(base.difference(x)) <= 1}
            self.assertEqual(len(seen), len(expected))
            self.assertEqual(set(seen), expected)

    def test_joint_ceiling_and_report_availability_are_separate(self):
        base = np.array([[0, 1], [1, 0]])
        zero = np.zeros_like(base)
        result = stats(base, zero, zero, base, base, np.array([0., .5]), np.array([True, False]),
                       np.array([7, 13]))
        self.assertEqual(result["gain"], [.5, 1.])
        self.assertEqual(result["joint_gain"], .25)
        self.assertTrue(result["room"])
