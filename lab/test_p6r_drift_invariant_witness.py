import unittest

import torch

from run_p6r_drift_invariant_witness import gates, invariant


class DriftReductionTests(unittest.TestCase):
    def test_same_raw_sensor_pair_cancels_opposite_offsets(self):
        p = torch.eye(5)[:, :2]
        z = torch.tensor([[.1, -.3, .5, .6, .2], [-.8, .5, .1, 2., -1.]])
        unexplained = torch.tensor([.8, -.4])[:, None] * torch.tensor([1., -1.])
        value, direction = invariant(z @ p + unexplained, p)
        torch.testing.assert_close(value, z @ direction)
        torch.testing.assert_close(direction.T @ direction, torch.ones((1, 1)))

    def test_detection_and_decision_requirements_are_both_needed(self):
        arms = {"CALIBRATED": {"auc": [.9, .9], "combined": .01},
                "CANCEL": {"auc": [.86, .88], "combined": .03}}
        self.assertFalse(gates(arms)["superior"])
        arms["CANCEL"]["auc"] = [.86, .86]
        self.assertTrue(gates(arms)["superior"])
        arms["CANCEL"] = {"auc": [.95, .90], "combined": .0105}
        self.assertTrue(gates(arms)["equivalent"])
