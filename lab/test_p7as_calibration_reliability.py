import unittest

import numpy as np

import run_p7as_calibration_reliability as study


class CalibrationReliabilityTests(unittest.TestCase):
    def test_disagreement_is_invariant_to_the_mean_at_each_known_level(self):
        sample = np.array([[[-.28, 0.], [-.22, 0.], [.31, 0.], [.19, 0.]]])
        shift = np.array([[[-.10, 0.], [-.10, 0.], [.15, 0.], [.15, 0.]]])
        path = np.array([[True, False]])
        np.testing.assert_allclose(study.split_scatter(sample, path), study.split_scatter(sample + shift, path))
        self.assertGreater(study.split_scatter(sample, path)[0], 0.)

    def test_physical_record_exchange_keeps_payment_and_age_groups_paired(self):
        offer = {'elapsed': np.array([1, 1, 1, 2, 1]), 'balance': np.array([1, 1, 2, 1, 1])}
        booked = np.array([True, True, True, True, False])
        np.testing.assert_array_equal(study.exchange(offer, booked, np.arange(5)), [1, 0, 2, 3, 4])
