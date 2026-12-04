import unittest

import numpy as np

import run_p6zq_physical_postwrite_model as experiment


class TestPhysicalPostwriteModel(unittest.TestCase):
    def test_known_no_write_state_does_not_move_on_confirmation_noise(self):
        proposed = np.array([.3, -.4])
        observed = np.array([.5, .4])
        mean, variance = experiment.estimated_state(proposed, observed, np.array([True, False]))
        self.assertGreater(mean[0], proposed[0])
        self.assertLess(mean[0], observed[0])
        self.assertEqual(mean[1], proposed[1])
        self.assertEqual(variance[1], 0.)

    def test_clamped_sensor_forecast_reduces_to_unclamped_risk_for_small_noise(self):
        result = experiment.bounded_mse(np.array([.1]), np.array([.001]), np.array([.2]))
        np.testing.assert_allclose(result, [.011], atol=1e-9, rtol=0.)


if __name__ == '__main__':
    unittest.main()
