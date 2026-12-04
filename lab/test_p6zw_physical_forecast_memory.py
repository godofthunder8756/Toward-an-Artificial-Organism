import unittest

import numpy as np

from live_physical_forecast_memory import decode, fuse, GAIN, SYMBOL


class ForecastMemoryTest(unittest.TestCase):
    def test_ledger_keeps_its_action_and_recovers_the_analog_payload(self):
        action = np.repeat(np.arange(-1, 2), 3)
        state = np.tile([-.85, -.15, .85], 3)
        wire = SYMBOL * action + GAIN * state
        decoded = decode(wire, SYMBOL)
        np.testing.assert_array_equal(decoded, action)
        np.testing.assert_allclose((wire - SYMBOL * decoded) / GAIN, state)

    def test_fusion_uses_both_measurements(self):
        carried = np.full(2, .2)
        raw = np.full(2, .6)
        attenuation = np.array([1., .2])
        precision = np.ones(2, dtype=bool)
        fused = fuse(carried, raw, attenuation, precision, 'FULL')
        self.assertGreater(fused[0], fused[1])
        self.assertTrue(np.all((fused > carried) & (fused < raw)))
        np.testing.assert_array_equal(fuse(carried, raw, attenuation, precision, 'RAW'), raw)
        np.testing.assert_array_equal(fuse(carried, raw, attenuation, precision, 'FORECAST'), carried)
