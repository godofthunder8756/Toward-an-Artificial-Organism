import unittest

import numpy as np

from run_p6s_two_channel_observer import apply_policy, mechanisms


class TwoChannelTests(unittest.TestCase):
    def test_late_access_switches_allocation_without_revealing_bias(self):
        authored = {"center": np.array([0.]), "scale": np.array([1.]),
                    "weights": np.array([8.]), "bias": np.array(0.)}

        def constant(*y):
            return {"center": np.zeros(4), "scale": np.ones(4), "weights": np.zeros((4, 3)),
                    "mean": np.array(y)}

        controllers = (authored, constant(.10, .25, .35), constant(.3, .25, .01))
        state = {"evidence": np.zeros((2, 2)), "hint": np.array([-1., 1.])}
        np.testing.assert_array_equal(apply_policy(state, controllers), [0, 2])

    def test_channels_have_distinct_drift_and_lesions(self):
        group = np.repeat(np.arange(5), 64)
        _, initial, bias, _, lesion, _, _ = mechanisms(6300, group, 30100, False)
        self.assertFalse(np.array_equal(bias[:, 0], bias[:, 1]))
        self.assertFalse(np.array_equal(lesion[:, 0], lesion[:, 1]))
        self.assertTrue((initial.abs() < .85).all())
