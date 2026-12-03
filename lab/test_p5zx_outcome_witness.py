import unittest

import numpy as np

import run_p5zx_outcome_witness as study


class OutcomeWitnessTests(unittest.TestCase):
    def test_selects_whole_paid_or_unpaid_lifetime(self):
        a = np.array([[1., 3.], [2., 5.], [9., 10.]])
        b = a + 20.
        choose = np.array([False, True, False])
        np.testing.assert_array_equal(study.payoff_selector(a, b, choose), [a[0], b[1], a[2]])

    def test_exact_quota_rejects_a_token_imbalance(self):
        stay = {"payoff": np.array([[0.], [0.]])}
        paid = {"payoff": np.array([[1.], [0.]])}
        masks = {a: np.array([True, False]) for a in study.ARMS}
        masks["STAY"] = np.array([False, False])
        self.assertTrue(study.score(stay, paid, masks, np.array([0, 0]))["valid"])
        masks["STATE_ONLY"] = np.array([True, True])
        self.assertFalse(study.score(stay, paid, masks, np.array([0, 0]))["valid"])


if __name__ == "__main__":
    unittest.main()
