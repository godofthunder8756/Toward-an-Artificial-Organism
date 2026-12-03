import unittest

import numpy as np

from run_p6u_observer_uncertainty import context, scaled_input, swap


class ObserverUncertaintyTests(unittest.TestCase):
    def test_group_encodes_actual_remeasurement_and_not_port_open_alone(self):
        x, g = context(np.zeros((4, 8)), np.zeros(4), np.array([0, 1, 2, 2]),
                       np.array([True, True, False, True]), np.zeros((4, 2)))
        np.testing.assert_array_equal(g, [0, 2, 4, 5])
        self.assertEqual(x.shape, (4, 15))

    def test_risk_swap_keeps_raw_evidence_and_strata(self):
        ids = np.repeat([1, 2], 10)
        classes = np.tile(np.arange(10) % 3, 2)
        i = swap(6300, ids, classes)
        np.testing.assert_array_equal(ids[i], ids)
        np.testing.assert_array_equal(classes[i], classes)
        d = np.tile([.3, .7], (20, 1))
        u = np.arange(40).reshape(20, 2) / 100 + .001
        np.testing.assert_array_equal(scaled_input(d, u)[:, :2], scaled_input(d, u[i])[:, :2])
