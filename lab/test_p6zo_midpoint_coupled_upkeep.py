import unittest

import numpy as np
import torch

import run_p6zo_midpoint_coupled_upkeep as experiment


class TestMidpointCoupledUpkeep(unittest.TestCase):
    def test_refresh_discards_only_the_addressed_coordinate_exposure(self):
        d = experiment.midpoint.timed.STEP_DECAY
        drops = np.array([[2, 3, 5, 2], [5, 5, 3, 5]])
        component = np.array([0, 1, 1, 0])
        written = np.array([True, True, True, False])
        out = experiment.midpoint.read_scale(drops, component, written)
        np.testing.assert_allclose(out, [[1., 1., d], [1., 1., d], [1., d, d], [d, 1., d]])

    def test_the_update_restores_physical_scale_before_blending(self):
        old = torch.tensor([.10, -.20])
        read = torch.tensor([.50, -2.])
        attenuation = torch.tensor([.50, .50])
        actual = experiment.midpoint.refresh(old, read, attenuation)
        torch.testing.assert_close(actual, torch.tensor([.38, -.85]))


if __name__ == '__main__':
    unittest.main()
