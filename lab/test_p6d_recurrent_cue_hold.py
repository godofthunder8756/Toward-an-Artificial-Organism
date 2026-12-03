import unittest

import torch

from run_p6d_recurrent_cue_hold import retain, summarize


class RecurrentHoldTests(unittest.TestCase):
    def test_only_the_unit_direction_survives_the_write(self):
        axis = torch.tensor([1., 2., 0.])
        axis /= axis.norm()
        previous = torch.tensor([[1., 3., 5.], [2., 5., 4.]])
        updated = torch.tensor([[3., 4., 2.], [1., 2., 3.]])
        held = retain(previous, updated, axis)
        torch.testing.assert_close(held @ axis, previous @ axis)
        orthogonal = torch.eye(3) - axis[:, None] * axis
        torch.testing.assert_close(held @ orthogonal, updated @ orthogonal)
        self.assertTrue(torch.equal(retain(previous, updated, torch.zeros(3)), updated))

    def test_coexistence_is_independent_of_the_new_query_gate(self):
        z = {"TARGET": {"world_auc": [.95, .9], "original_head_switch": [.07, .01]},
             "REFIT": {"world_auc": [.96, .55]}, "RANDOM": {"world_auc": [.96, .54]}}
        r = summarize(z)
        self.assertTrue(r["hold_gate"])
        self.assertFalse(r["coexists"])
