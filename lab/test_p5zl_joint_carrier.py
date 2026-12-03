import unittest

import torch
from torch import nn

import run_p5zl_joint_carrier as study


class JointCarrierTests(unittest.TestCase):
    def test_router_has_exact_forward_budget_with_gradients(self):
        logits = torch.arange(48, dtype=torch.float32).reshape(2, 24).requires_grad_()
        mask = study.contact_mask(logits)
        torch.testing.assert_close(mask.sum(dim=1), torch.full((2,), 6.))
        self.assertTrue(torch.all((mask == 0) | (mask == 1)))
        (mask * torch.arange(24)).sum().backward()
        self.assertGreater(float(logits.grad.abs().sum()), 0.)

    def test_frozen_and_static_that_is_trainable_are_distinct_controls(self):
        core = nn.Module()
        core.cell = nn.GRUCell(7, 24)
        core.head = nn.Linear(24, 2)
        frozen = study.RoutedCarrier(core, "FROZEN", 1)
        static = study.RoutedCarrier(core, "STATIC", 1)
        self.assertFalse(any(p.requires_grad for p in frozen.controller.cell.parameters()))
        self.assertTrue(all(p.requires_grad for p in static.controller.cell.parameters()))
        h = torch.rand((3, 24))
        received = static.choose(static.first, h)
        torch.testing.assert_close(received[0].expand_as(received), received)

    def test_active_tranches_equal_a_single_decay_at_fixed_contacts(self):
        h = torch.rand((2, 24))
        mask = torch.zeros_like(h)
        mask[:, :6] = 1
        x = h
        for _ in range(4):
            x = study.wear(x, mask, 4)
        torch.testing.assert_close(x, study.wear(h, mask, 16))
        torch.testing.assert_close(x[:, :6], h[:, :6], rtol=0, atol=0)


if __name__ == "__main__":
    unittest.main()
