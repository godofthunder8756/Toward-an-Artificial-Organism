import unittest

import numpy as np

from run_p5zf_capacity import ceiling


class LateCapacityTests(unittest.TestCase):
    def test_separate_and_same_life_ceiling(self):
        repair = np.array([[False, True, True], [True, True, True], [False, False, False]])
        report = np.array([[False, False, True], [False, True, False]])
        out = ceiling(repair, report, np.array([True, True, False]))
        self.assertAlmostEqual(out["capacity_repair"], 1 / 3)
        self.assertEqual(out["capacity_report"], 1.)
        self.assertEqual(out["capacity_joint"], .5)
        self.assertAlmostEqual(out["uniform_repair"], 4 / 27)
        self.assertAlmostEqual(out["uniform_report"], 4 / 9)


if __name__ == "__main__":
    unittest.main()
