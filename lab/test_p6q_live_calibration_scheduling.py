import unittest

import numpy as np

from run_p6q_live_calibration_scheduling import route


class LiveTimingDecisionTests(unittest.TestCase):
    def test_simple_policy_obeys_its_two_fitted_thresholds(self):
        e = np.tile([.2, .04, .65, .45], (2, 1))
        hint = np.array([-1., 1.])
        inherited = np.array([True, True])
        result = route("THRESHOLD_PAIR", e, hint, inherited, {}, np.array([.10, .30]))
        np.testing.assert_array_equal(result, [True, False])
        np.testing.assert_array_equal(route("INHERITED", e, hint, inherited, {}, []), inherited)

    def test_healthy_donor_has_no_early_repair(self):
        self.assertFalse(route("HEALTHY", np.zeros((3, 4)), np.zeros(3), np.ones(3), {}, []).any())
