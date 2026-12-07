import unittest

import numpy as np

import run_p7bi_earned_reserve_preflight as experiment


class EarnedReserveTests(unittest.TestCase):
    def test_earnings_respect_spending_and_the_physical_cap(self):
        payment = {'in_bank': np.array([0, 1, 2, 2]), 'spent': np.array([False, True, True, False]),
                   'earned_token': np.array([1, 0, 1, 1]), 'next_balance': np.array([1, 0, 2, 2])}
        low, high = experiment.next_balances(payment)
        np.testing.assert_array_equal(low, [0, 0, 1, 2])
        np.testing.assert_array_equal(high, [1, 1, 2, 2])
        with self.assertRaises(AssertionError):
            experiment.next_balances(payment | {'next_balance': np.array([1, 0, 2, 3])})

    def test_factorized_score_recovers_observed_score_for_exact_binary_earnings(self):
        utility = np.array([[2., 3., 4.]])
        earned = np.array([[0., 1., 1.]])
        low = np.array([[.5, .3, .4]])
        high = np.array([[.1, .5, .2]])
        actual = utility - experiment.DISCOUNT * np.where(earned, high, low)
        np.testing.assert_allclose(experiment.factored_value(utility, earned, low, low - high), actual)


if __name__ == '__main__':
    unittest.main()
