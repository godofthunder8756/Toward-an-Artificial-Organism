import math
import unittest

import torch

import run_p5zq_contact_reserve as study


class ContactReserveTests(unittest.TestCase):
    def test_probability_of_an_ordered_draw_on_equal_scores(self):
        scores = torch.zeros(2, 24, requires_grad=True)
        allowed = torch.arange(24).expand_as(scores) < 12
        noise = torch.arange(24).expand_as(scores).float()
        early, logp = study.ordered_sample(scores, allowed, noise)
        torch.testing.assert_close(early.sum(dim=1), torch.full((2,), 6.))
        self.assertTrue(torch.all(early[:, 6:12] == 1))
        expected = -sum(math.log(k) for k in range(7, 13))
        torch.testing.assert_close(logp, torch.full((2,), expected))
        logp.sum().backward()
        self.assertTrue(torch.isfinite(scores.grad).all())
        self.assertTrue(torch.all(scores.grad[:, 12:] == 0))

    def test_swapping_charge_preserves_spend_and_changes_legal_addresses(self):
        allowed = torch.arange(24).expand(2, -1) < 18
        depleted = torch.zeros_like(allowed)
        depleted[0, :6] = True
        depleted[1, 6:12] = True
        future = study.late_available(allowed, depleted)
        exchanged = study.late_available(allowed, depleted.flip(0))
        self.assertFalse(torch.equal(future, exchanged))
        torch.testing.assert_close(future.sum(dim=1), torch.full((2,), 12))
        self.assertFalse((future & depleted).any())


if __name__ == "__main__":
    unittest.main()
