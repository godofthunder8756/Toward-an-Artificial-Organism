import unittest

import numpy as np

import run_p7aq_shared_world_calibration as study


class SharedCalibrationTests(unittest.TestCase):
    def test_preserve_a_fresh_measurement_when_intervening_on_carried_evidence(self):
        original = np.arange(12).reshape(3, 4)
        alternate = original + 30
        path = np.array([[True, False], [False, True], [False, False]])
        np.testing.assert_array_equal(study.retain_fresh(alternate, original, path),
                                      [[0, 31, 2, 33], [34, 5, 36, 7], [38, 39, 40, 41]])

    def test_a_scheduled_routed_probe_still_checks_booking_and_power(self):
        offer = {'balance': np.array([0, 1, 2])}
        available = np.array([True, False, True])
        np.testing.assert_array_equal(study.choose(offer, 7, available, 'SIGNED', None), [0, 0, study.RENEW])
