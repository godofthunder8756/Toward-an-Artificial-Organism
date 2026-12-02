import unittest

import numpy as np

import run_p5zc_decision as choice


class DecisionTrainingTests(unittest.TestCase):
    def test_crossing_threshold_costs_more_than_large_same_side_error(self):
        intact = np.array([[.001, -1.38, -1.38], [.001, -1.38, -1.38]])
        candidate = np.array([[-.001, -1.39, -1.39], [10., 10., 10.]])
        crossing, same = choice.decision_quality(candidate, intact, np.full(3, .1))
        self.assertTrue(np.all(crossing >= 1))
        self.assertTrue(np.all(same <= .05))

    def test_report_fidelity_uses_intact_repair_choice(self):
        intact = {"head": np.array([[1., -2., -1.], [-1., -2., -1.]]), "clear": np.ones(2, dtype=bool)}
        damaged = {"head": np.array([[-1., -1., -1.], [-1., -2., -1.]])}
        self.assertEqual(choice.fidelity(intact, damaged), [.5, 1., .5])


if __name__ == "__main__":
    unittest.main()
