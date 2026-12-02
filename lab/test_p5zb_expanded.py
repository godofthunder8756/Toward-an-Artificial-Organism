import unittest

import numpy as np

import run_p5zb_expanded as expanded


class ExpandedTopologyTests(unittest.TestCase):
    def test_unique_six_contact_maps_include_the_four_originals(self):
        bank = expanded.BANK
        self.assertEqual(bank.shape, (32, 6))
        self.assertEqual(len(np.unique(bank, axis=0)), len(bank))
        self.assertTrue((np.diff(bank, axis=1) > 0).all())
        np.testing.assert_array_equal(bank[:4], np.arange(24).reshape(4, 6))

    def test_wear_equivalence_at_fixed_capacity(self):
        rng = np.random.default_rng(0)
        state = rng.uniform(-1, 1, size=(4, 24)).astype(np.float32)
        maps = np.arange(4)
        new = expanded.expanded_wear(state, maps, maps[::-1], "PULSE")
        old = expanded.prior.wear(state, maps, maps[::-1], "PULSE")
        for actual, expected in zip(new, old):
            np.testing.assert_array_equal(actual, expected)
        end, _, spent = expanded.expanded_wear(state, maps + 4, maps + 4, "FULL")
        np.testing.assert_array_equal(spent, 96)
        self.assertGreater(float((np.abs(end - state) < 1e-6).sum()), 6)


if __name__ == "__main__":
    unittest.main()
