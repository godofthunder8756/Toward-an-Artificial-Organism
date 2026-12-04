import unittest

import numpy as np

from live_recurrent_observer_upkeep import command, posterior


class RecurrentUpkeepTest(unittest.TestCase):
    def test_signed_update_is_bounded_and_changes_with_the_estimate(self):
        np.testing.assert_allclose(command(np.array([-.8, -.1, .2, .8]), np.zeros(4)),
                                   [.18, .055, -.11, -.18])

    def test_readback_weights_the_more_attenuated_adc_less(self):
        forecast = np.array([.12, .12])
        measured = np.array([.55, .55])
        scale = np.array([1., .2])
        precision = np.ones(2, bool)
        result = posterior(forecast, measured, scale, precision, 'FULL')
        self.assertGreater(result[0], result[1])
        self.assertTrue(np.all(result > forecast) and np.all(result < measured))
        np.testing.assert_array_equal(posterior(forecast, measured, scale, precision, 'PREDICTION_ONLY'), forecast)
        np.testing.assert_array_equal(posterior(forecast, measured, scale, precision, 'CONFIRMATION_ONLY'), measured)
