import unittest

import numpy as np
import torch

from run_p6t_live_two_channel_upkeep import choose, reinstate


class LiveDualUpkeepTests(unittest.TestCase):
    def test_one_token_restores_at_most_one_component(self):
        current = torch.zeros((3, 2))
        expected = torch.arange(6, dtype=torch.float32).reshape(3, 2) + 1
        measured = reinstate(current, expected, np.array([0, 1, 2]))
        torch.testing.assert_close(measured, torch.tensor([[1., 0.], [0., 4.], [0., 0.]]))
        self.assertTrue(torch.equal(current, torch.zeros_like(current)))

    def test_max_error_and_defer_baselines_use_the_same_action_vocabulary(self):
        evidence = np.zeros((3, 8))
        evidence[:, [0, 4]] = [[.3, .4], [.5, .2], [0., 0.]]
        np.testing.assert_array_equal(choose("MAX_ERROR", evidence, np.zeros(3), None), [1, 0, 0])
        np.testing.assert_array_equal(choose("ALWAYS_WAIT", evidence, np.zeros(3), None), [2, 2, 2])
