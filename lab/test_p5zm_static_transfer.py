import unittest

import torch

import run_p5zm_static_transfer as study


class StaticTransferTests(unittest.TestCase):
    def test_energy_is_relative_and_finite(self):
        x = torch.tensor([[2., 2.], [2., 0.], [0., 0.]])
        mask = torch.tensor([[1., 0.]]).expand_as(x)
        self.assertEqual(study.energy(x, mask), .5)

    def test_crossed_cells_measure_single_stage_changes(self):
        row = {"scores": {a: {"agreement": [0., 0., v]} for a, v in
                          [("FROZEN_FROZEN", .6), ("STATIC_FROZEN", .65), ("STATIC_STATIC", .9)]}}
        state, reader = study.effects(row)
        self.assertAlmostEqual(state, .05)
        self.assertAlmostEqual(reader, .25)


if __name__ == "__main__":
    unittest.main()
