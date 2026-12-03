import unittest

import torch
from torch import nn

from run_p6b_temporal_cue import moved_loss, summarize


class TemporalCueTests(unittest.TestCase):
    def test_auxiliary_supervision_reaches_the_two_registered_updates(self):
        model = nn.Module()
        model.world = nn.Linear(26, 2)
        identity = torch.eye(24)
        snapshots = [torch.randn(7, 24, requires_grad=True) for _ in range(6)]
        end = torch.randn(3, 2, requires_grad=True)
        label = torch.tensor([1., 0., 1.])
        moved_loss("TEMPORAL", model, snapshots, identity, end, label).backward()
        self.assertIsNone(end.grad)
        for i, value in enumerate(snapshots):
            if i in (3, 5):
                self.assertGreater(value.grad[:3].norm(), 0)
                self.assertEqual(value.grad[3:].norm(), 0)
            else:
                self.assertIsNone(value.grad)
        moved_loss("REWEIGHT", model, snapshots, identity, end, label).backward()
        self.assertGreater(end.grad[:, 1].norm(), 0)
        self.assertEqual(end.grad[:, 0].norm(), 0)

    def test_gates_independently_measure_new_and_original_competence(self):
        data = {"arms": {"CONTINUE": {"world_auc": [.81, .54]}, "REWEIGHT": {"world_auc": [.82, .61]},
                         "TEMPORAL": {"world_auc": [.81, .72]}},
                "task_switch": {"TEMPORAL": [.12, .12], "INHERITED": [.3, .3], "REWEIGHT": [.10, .11]}}
        stats = summarize(data)
        self.assertTrue(stats["training_gate"])
        self.assertTrue(stats["original_preserved"])
        data["task_switch"]["TEMPORAL"] = [.15, .15]
        stats = summarize(data)
        self.assertTrue(stats["training_gate"])
        self.assertFalse(stats["original_preserved"])
