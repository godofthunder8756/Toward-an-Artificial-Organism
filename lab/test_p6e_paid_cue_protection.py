import unittest

import torch
from torch.nn import functional as F

from run_p6e_paid_cue_protection import directional_wear, gates
from run_p5z_maintainer import DECAY


class PaidDirectionTests(unittest.TestCase):
    def test_existing_contact_preserves_axis_and_halt_restores_decay(self):
        state = torch.tensor([[3., -2., 1., 3.], [4., 2., -3., 0.]])
        mask = torch.tensor([[1., 0., 1., 0.], [0., 1., 1., 0.]])
        axis = F.normalize(torch.tensor([2., 1., 0., -1.]), dim=0)
        active = directional_wear(state, mask, axis, 4)
        halted = directional_wear(state, mask, axis, 4, halted=True)
        torch.testing.assert_close(active @ axis, state @ axis)
        torch.testing.assert_close(halted @ axis, (state @ axis) * float(DECAY) ** 4)
        torch.testing.assert_close((active - halted) @ (torch.eye(4) - axis[:, None] * axis), torch.zeros_like(state))

    def test_aligned_axis_is_identity(self):
        state = torch.tensor([[1., 2., 3.]])
        active = directional_wear(state, torch.tensor([[0., 1., 0.]]), torch.tensor([0., 1., 0.]), 4)
        torch.testing.assert_close(active, state * torch.tensor([float(DECAY) ** 4, 1., float(DECAY) ** 4]))

    def test_mechanism_and_ordinary_equivalence_can_pass_together(self):
        arms = {a: {"world_auc": [.96, .54]} for a in ("WRITE", "RANDOM", "HALT")}
        arms |= {"SHARED": {"world_auc": [.955, .91], "original_head_switch": [.02, .01]},
                 "REGISTER": {"world_auc": [.955, .92]}}
        result = gates(arms)
        self.assertTrue(all(result[k] for k in ("active", "protection", "coexists", "equivalent")))
