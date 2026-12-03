import unittest

import numpy as np

from run_p6w_contextual_witness_correction import bound, features, gates


class ContextualWriteTests(unittest.TestCase):
    def test_same_two_axes_and_norm_cap(self):
        residual = np.array([[1., 0.], [1., 2.], [0., 0.]])
        desired = np.array([[2., 3.], [.4, .3], [1., -1.]])
        update = bound(desired, residual)
        np.testing.assert_allclose(np.linalg.norm(update, axis=1), [1., .5, 0.])
        np.testing.assert_array_equal(update[1], desired[1])

    def test_group_context_retains_the_same_raw_signed_inputs(self):
        residual = np.array([[2., -1.], [2., -1.]])
        observed = features(residual, np.array([0, 2]))
        np.testing.assert_array_equal(observed[:, :4], features(residual))
        self.assertFalse(np.array_equal(observed[0, 4:], observed[1, 4:]))

    def test_information_and_behavior_can_differ(self):
        x = {"FULL": {"joint": .05, "projection_mse": .02},
             "GLOBAL": {"joint": .04, "projection_mse": .011},
             "GROUPED": {"joint": .04, "projection_mse": .005},
             "GROUP_SWAP": {"projection_mse": .008}}
        result = gates(x)
        self.assertTrue(result["observed"])
        self.assertFalse(result["useful"])
