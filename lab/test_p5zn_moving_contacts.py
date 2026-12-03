import unittest

import torch
from torch import nn

import run_p5zn_moving_contacts as study


class MovingContactsTests(unittest.TestCase):
    def test_legal_forward_mask_and_stable_ties(self):
        usable = torch.ones((3, 24), dtype=torch.bool)
        usable[:, :9] = False
        scores = torch.zeros((3, 24), requires_grad=True)
        choice = study.contacts(scores, usable)
        self.assertTrue(torch.all(choice[:, :9] == 0))
        self.assertTrue(torch.all(choice[:, 9:15] == 1))
        self.assertTrue(torch.all(choice[:, 15:] == 0))
        choice.sum().backward()
        self.assertTrue(torch.all(scores.grad[~usable] == 0))
        self.assertGreater(float(scores.grad[usable].sum()), 0.)

    def test_available_control_ignores_state_and_priority_ignores_mask_scores(self):
        core = nn.Module()
        core.cell = nn.GRUCell(7, 24)
        core.head = nn.Linear(24, 2)
        h = torch.arange(24).expand(5, -1).float()
        masks = study.availability(len(h), 12, torch.Generator().manual_seed(2))
        for mode in ("AVAILABLE", "PRIORITY"):
            model = study.ConstrainedCarrier(core, mode, 1)
            got = model.choose(model.second, h, masks[:, 1], masks[:, 0])
            swap = model.choose(model.second, -h, masks[:, 1], masks[:, 0])
            torch.testing.assert_close(got, swap)
        self.assertTrue(torch.all(masks.sum(dim=2) == 12))

    def test_rowwise_score_and_mask_is_invariant_to_grouping(self):
        core = nn.Module()
        core.cell = nn.GRUCell(7, 24)
        core.head = nn.Linear(24, 2)
        model = study.ConstrainedCarrier(core, "STATE", 5)
        rng = torch.Generator().manual_seed(101)
        h = torch.rand(19, 24, generator=rng)
        masks = study.availability(len(h), 9, rng)
        with torch.no_grad():
            all_rows = model.choose(model.second, h, masks[:, 1], masks[:, 0])
            rows = [model.choose(model.second, h[i:i + 1], masks[i:i + 1, 1], masks[i:i + 1, 0])
                    for i in range(len(h))]
        self.assertTrue(torch.equal(all_rows, torch.cat(rows)))


if __name__ == "__main__":
    unittest.main()
