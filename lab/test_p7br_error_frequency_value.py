import unittest

import numpy as np

import run_p7br_error_frequency_value as trial


class ErrorFrequencyValueTests(unittest.TestCase):
    def test_binary_error_and_withheld_forecast_recover_from_signed_residual(self):
        residual = np.array([-.1, .3, -.8, .01])
        events, forecasts = trial.separate_targets({'components': np.column_stack((np.zeros(4), residual))})
        np.testing.assert_array_equal(events, [False, True, False, True])
        np.testing.assert_allclose(forecasts, [.1, .7, .8, .99])

    def test_unbounded_forecast_is_rejected(self):
        with self.assertRaisesRegex(ValueError, 'cannot be recovered uniquely'):
            trial.separate_targets({'components': np.array([[0., 0.]])})


if __name__ == '__main__':
    unittest.main()
