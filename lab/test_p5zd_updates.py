from types import SimpleNamespace
import unittest

import numpy as np
import torch

from run_p5za_recurring import advance
from run_p5zb_expanded import BANK, expanded_wear
import run_p5zd_updates as study


class WiringDuringUpdatesTests(unittest.TestCase):
    def test_burst_replays_existing_wear_then_recurrence(self):
        torch.manual_seed(4)
        controller = SimpleNamespace(cell=torch.nn.GRUCell(7, 24))
        slots = torch.rand(4, 3, 7)
        h = torch.rand(4, 24).numpy()
        selected = np.arange(len(h))
        end, work = study.middle(h, slots, selected, "BURST", controller)
        held, _, spent = expanded_wear(h, selected, selected, "FULL")
        np.testing.assert_array_equal(end, advance(held, slots, controller))
        np.testing.assert_array_equal(spent, work)
        for mode in ("DISTRIBUTED", "GATED"):
            _, alternate_work = study.middle(h, slots, selected, mode, controller)
            self.assertEqual(alternate_work, work)

    def test_gate_changes_only_the_connected_update(self):
        h = np.full((2, 24), -1., dtype=np.float32)
        candidate = np.ones_like(h)
        chosen = BANK[[0, 8]]
        indexing = np.arange(2)[:, None], chosen
        b = study.recurrent_write(h, candidate.copy(), indexing, "GATED")
        np.testing.assert_array_equal(b[indexing], -.5)
        b[indexing] = 1.
        np.testing.assert_array_equal(b, candidate)
        np.testing.assert_array_equal(study.recurrent_write(h, candidate, indexing, "DISTRIBUTED"), candidate)


if __name__ == "__main__":
    unittest.main()
