import unittest

import numpy as np

import run_p7ak_refresh_action_value as study


class RefreshValueChoice(unittest.TestCase):
    def test_selects_relative_gain_at_the_actual_available_budget(self):
        scores = np.array([[.4, .7], [.4, .7], [-.2, -.1], [.4, .1]])
        result = study.choice(scores, np.array([0, 1, 2, 1]))
        np.testing.assert_array_equal(result, [study.SAVE, study.REFRESH, study.SAVE, study.DATA])

    def test_equal_physical_advantages_do_not_spend_a_unit(self):
        result = study.choice(np.array([[0., 1e-12], [0., 2e-5]]), np.ones(2))
        np.testing.assert_array_equal(result, [study.SAVE, study.REFRESH])


if __name__ == '__main__':
    unittest.main()
