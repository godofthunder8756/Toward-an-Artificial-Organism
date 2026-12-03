import unittest

import numpy as np

from run_p5zp_feasible_maps import legal_maps


class FeasibleMapTests(unittest.TestCase):
    def test_enumerates_all_and_only_feasible_equal_width_maps(self):
        usable = np.zeros((2, 24), dtype=bool)
        usable[0, :9] = True
        usable[1, -9:] = True
        maps = np.stack(list(legal_maps(usable)))
        self.assertEqual(maps.shape, (84, 2, 24))
        np.testing.assert_array_equal(maps.sum(axis=2), 6.)
        self.assertFalse(maps[:, ~usable].any())
        self.assertEqual(len(np.unique(maps[:, 0], axis=0)), 84)
        self.assertEqual(len(np.unique(maps[:, 1], axis=0)), 84)


if __name__ == "__main__":
    unittest.main()
