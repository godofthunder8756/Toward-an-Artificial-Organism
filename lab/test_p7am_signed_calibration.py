import unittest

import numpy as np

import run_p7am_signed_calibration as study


class SignedCalibrationTests(unittest.TestCase):
    def test_two_levels_recover_the_gain_and_offset_of_each_address(self):
        gain = np.array([[.80, 1.25], [1.32, .91]])
        offset = np.array([[-.08, .08], [.17, -.12]])
        data = np.array([[.3, -.6], [-.1, .4]])
        pilot = study.LEVELS[None, :, None] * gain[:, None, :] + offset[:, None, :]
        receipt = study.gain_and_offset(pilot)
        np.testing.assert_allclose(receipt, np.column_stack((offset, gain - 1.)))
        np.testing.assert_allclose(study.affine(gain * data + offset, receipt), data)

    def test_only_enabled_bookings_can_spend_an_already_earned_unit(self):
        state = {'balance': np.array([1, 0, 1])}
        available = np.array([True, True, False])
        bought = study.scheduled_purchase(state, 5, available, 'SIGNED')
        np.testing.assert_array_equal(bought, [study.cell.REFRESH, study.cell.SAVE, study.cell.SAVE])
        np.testing.assert_array_equal(study.scheduled_purchase(state, 6, available, 'SIGNED'), np.zeros(3))
        np.testing.assert_array_equal(study.scheduled_purchase(state, 7, available, 'SAVE'), np.zeros(3))
