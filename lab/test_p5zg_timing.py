import unittest

import numpy as np

import run_p5zg_timing as study


class TimingTests(unittest.TestCase):
    def test_equal_work(self):
        self.assertEqual(set(map(sum, study.SCHEDULES.values())), {16})

    def test_capacity_does_not_replace_propagation(self):
        timing = {"BURST": {"second_map_flip": .20},
                  "FRONT": {"second_map_flip": .22, "capacity_repair": .4, "capacity_report": .3,
                            "first_map_flip": .1, "intermediate_mse": .002, "repair_flip": .01, "report_flip": .04}}
        a = study.eligible([{"timing": timing}] * 8, "FRONT")
        self.assertEqual(a, {"propagation": 0, "capacity": 8, "joint": 0, "eligible": False})

    def test_held_report_flag_varies_by_row(self):
        heads = np.array([[[1, -2, -1], [-1, -1, -2]], [[1, -1, -2], [-1, -2, -1]]])
        rp, rr = study.readouts(heads, np.arange(2), np.array([1, 2]), np.array([True, True]))
        np.testing.assert_array_equal(rp, [[True, False], [True, False]])
        np.testing.assert_array_equal(rr, [[True, False], [True, False]])


if __name__ == "__main__":
    unittest.main()
