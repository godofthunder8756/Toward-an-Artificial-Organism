import unittest

import numpy as np

from run_p6p_learned_calibration_timing import factored, opportunity, shuffled


class TimingTests(unittest.TestCase):
    def test_same_world_draws_remain_paired_under_shift(self):
        batch = np.repeat([0, 1], 16)
        base = opportunity(6300, batch, 28100, False)
        shift = opportunity(6300, batch, 28100, True)
        np.testing.assert_array_equal(base["hint"], shift["hint"])
        np.testing.assert_array_equal(base["pulse_noise"], shift["pulse_noise"])
        self.assertTrue(np.all(shift["open"] <= base["open"]))
        self.assertTrue(np.all(shift["lesion"] >= base["lesion"]))
        np.testing.assert_array_equal(batch, batch[shuffled(6300, batch)])

    def test_access_can_reverse_the_same_calibration_decision(self):
        e = np.tile([.8, .64, .6, .2], (2, 1))
        dimension = 2 * e.shape[1]
        logistic = {"center": np.array([0.]), "scale": np.array([1.]),
                    "weights": np.array([8.]), "bias": np.array(0.)}

        def constant(value):
            return {"center": np.zeros(dimension), "scale": np.ones(dimension),
                    "weights": np.zeros((dimension, 1)), "mean": np.array([value])}

        models = {"OPEN": logistic, "OPEN_DELTA": constant(.3), "CLOSED_DELTA": constant(-.3)}
        np.testing.assert_array_equal(factored(e, np.array([-1., 1.]), models), [True, False])
