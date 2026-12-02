"""Verify live recurrence, erasure, and the absence of prefix readback."""

import unittest

import numpy as np
import torch

from run_p5q_shared import latent
from run_p5s_streaming import Carrier, repair_advance
from trackc_swap.learned_control import ActionValue


class StreamingTests(unittest.TestCase):
    def test_replay_and_late_context(self):
        rng = np.random.default_rng(2)
        raw = rng.normal(size=(5, 8, 5)).astype(np.float32)
        model = ActionValue("FULL").eval()
        stats = (np.zeros(5), np.ones(5))
        x = (np.zeros(35), np.ones(35), np.ones(35), 0.)
        carrier = Carrier(5, model, stats, "CARRY", x)
        for index, slot in enumerate((1, 2, 3, 4, 5, 6, 8, 9)):
            carrier.observe(np.arange(5), np.full(5, slot), raw[:, index])
        np.testing.assert_allclose(carrier.h.numpy(), latent(model, raw, stats), atol=2e-6, rtol=0)
        np.testing.assert_array_equal(carrier.local, raw[:, 6:])
        self.assertFalse(hasattr(carrier, "history_audit"))

    def test_repair_lesions_have_distinct_meaning(self):
        model = ActionValue("FULL")
        h = torch.randn(4, 24)
        torch.testing.assert_close(repair_advance(model.cell, h, "SKIP"), h)
        torch.testing.assert_close(repair_advance(model.cell, h, "RESET"),
                                   repair_advance(model.cell, torch.zeros_like(h), "CARRY"))


if __name__ == "__main__":
    unittest.main()
