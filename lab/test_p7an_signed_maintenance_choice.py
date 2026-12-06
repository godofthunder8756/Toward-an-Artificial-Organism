import unittest

import numpy as np

import run_p7an_signed_maintenance_choice as study


class PaidChoiceTests(unittest.TestCase):
    def test_rotate_only_the_refresh_advantage_within_the_same_funds(self):
        bank = np.array([1, 2, 1, 2, 1, 0])
        active = np.array([True, True, True, True, False, False])
        scores = np.column_stack((np.zeros(6), np.arange(6.)))
        changed = study.exchange(scores, active, bank)
        np.testing.assert_array_equal(changed[:, 0], scores[:, 0])
        np.testing.assert_array_equal(changed[:, 1], [2., 3., 0., 1., 4., 5.])

    def test_a_refresh_preference_needs_real_power_and_a_booking(self):
        scores = np.array([[0., 1.], [0., 1.], [0., 1.], [0., 1e-7]])
        bank = np.array([1, 0, 2, 1])
        active = np.array([True, True, False, True])
        np.testing.assert_array_equal(study.pick(scores, bank, active), [study.REFRESH, study.SAVE, study.SAVE, study.SAVE])
