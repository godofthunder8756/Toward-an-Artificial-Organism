import unittest

import numpy as np
import torch

from live_powered_forecast_conjunction import STEP, forecast_fusion, integrity_residual, split_axes


class PoweredForecastTest(unittest.TestCase):
    def test_separated_digital_and_dummy_axes_are_outside_the_original_frame(self):
        original = torch.eye(24)[:, :6]
        digital, dummy = split_axes(original, 6300)
        full = torch.column_stack((original, digital, dummy))
        torch.testing.assert_close(full.T @ full, torch.eye(8), rtol=0., atol=3e-6)

    def test_cut_increases_forecast_uncertainty_without_changing_measurement(self):
        carried, adc = np.array([.01, -.3]), np.array([.5, .6])
        scale = np.ones(2)
        precision = np.ones(2, bool)
        powered = forecast_fusion(carried, adc, scale, precision, 1.)
        cut = forecast_fusion(carried, adc, scale, precision, STEP)
        self.assertTrue(np.all(carried < powered))
        self.assertTrue(np.all(powered < cut))
        self.assertTrue(np.all(cut < adc))
        np.testing.assert_array_equal(integrity_residual(carried, carried, scale, precision), np.zeros(2))
