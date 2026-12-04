import unittest

import numpy as np
import torch

import run_p6zj_competing_witness_upkeep as experiment


class TestCompetingWitnessUpkeep(unittest.TestCase):
    def test_each_route_moves_decay_to_only_one_of_the_six_axes(self):
        g = torch.Generator().manual_seed(18)
        state = torch.randn((6, 24), generator=g)
        axes, _ = torch.linalg.qr(torch.randn((24, 6), generator=g))
        contacts = torch.zeros_like(state)
        contacts[:, :6] = 1.
        drop = np.array([2, 3, 5, 5, 2, 3])
        calc = experiment.competition.retained
        result = calc(state, contacts, axes, drop, experiment.live.memory.retained_wear)
        target = state @ axes
        target[torch.arange(len(state)), drop] *= experiment.live.prior.DECAY**4
        torch.testing.assert_close(result @ axes, target, atol=2e-6, rtol=0.)

    def test_simple_risk_cutoff_compares_only_feasible_choices_at_ties(self):
        index = np.array([.02, .02, .11, .13])
        benefit = np.array([3., -2., -5., 3.])
        limit = experiment.choose_threshold(index, benefit)
        self.assertEqual(limit, .02)
        np.testing.assert_array_equal(index <= limit, [True, True, False, False])


if __name__ == '__main__':
    unittest.main()
