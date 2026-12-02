import unittest

import numpy as np

import run_p5ze_live as live


class LiveWiringTests(unittest.TestCase):
    def test_counterfactual_address_does_not_overwrite_proposal(self):
        h = np.zeros((2, 24), dtype=np.float32)
        h[:, 0] = [-1., 1.]
        weights = np.zeros((48, 2))
        weights[0] = [1., -1.]
        rules = {"center": np.zeros(48), "scale": np.ones(48), "mean": np.zeros(2),
                 "weights": weights, "fixed": 0}
        np.testing.assert_array_equal(live.first_map("FIXED", h, rules), [0, 0])
        np.testing.assert_array_equal(live.first_map("YOKE", h, rules, h[::-1]), [1, 0])
        proposal, installed = live.second_map("RESCUE", h, rules, 1, np.array([1, 0]))
        np.testing.assert_array_equal(proposal, [0, 1])
        np.testing.assert_array_equal(installed, [1, 0])

    def test_six_live_addresses_for_each_life(self):
        rows, contacts = live.connection_masks(np.array([1, 8, 13]))
        np.testing.assert_array_equal(rows[:, 0], [0, 1, 2])
        self.assertEqual(contacts.shape, (3, 6))
        self.assertEqual(len(np.unique(contacts[-1])), 6)


if __name__ == "__main__":
    unittest.main()
