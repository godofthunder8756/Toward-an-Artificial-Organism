import itertools
import unittest

import numpy as np

import run_p6zl_observable_upkeep_headroom as audit


class TestObservableUpkeepHeadroom(unittest.TestCase):
    def test_bound_matches_brute_force_and_shares_the_first_decision(self):
        rng = np.random.default_rng(37)
        scores = rng.normal(size=(8, 2, 2))
        key = np.repeat([[0], [1]], 4, axis=0)
        fresh = np.tile([False, True, False, True], 2)
        chosen = audit.exact(scores, key, fresh)
        available = []
        for raw in itertools.product([0, 1], repeat=6):
            rules = np.asarray(raw).reshape(2, 3)[key[:, 0]]
            route = np.column_stack((rules[:, 0], rules[np.arange(len(scores)), 1 + fresh.astype(int)]))
            available.append(audit.selected(scores, route).sum())
        self.assertAlmostEqual(audit.selected(scores, chosen).sum(), max(available))
        np.testing.assert_array_equal(chosen[:4, 0], np.full(4, chosen[0, 0]))
        np.testing.assert_array_equal(chosen[4:, 0], np.full(4, chosen[4, 0]))

    def test_selected_first_action_cannot_use_actual_later_reference(self):
        key = np.repeat([[1, 1, 1, 0, 0], [1, 0, 0, 1, 1]], 8, axis=0)
        known = np.tile([False, True], 8)
        scores = np.random.default_rng(44).normal(size=(len(key), 2, 2))
        table = audit.Table(key, known, scores)
        before = table.choose(key, known)[:, 0]
        after = table.choose(key, ~known)[:, 0]
        np.testing.assert_array_equal(before, after)


if __name__ == '__main__':
    unittest.main()
