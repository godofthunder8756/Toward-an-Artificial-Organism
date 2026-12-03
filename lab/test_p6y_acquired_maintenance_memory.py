import unittest

import torch

from run_p6y_acquired_maintenance_memory import CodeReader


class AcquiredRecordTests(unittest.TestCase):
    def test_supplied_record_encodes_actual_action(self):
        inputs = torch.zeros((3, 12))
        inputs[:, :3] = torch.eye(3)
        fixed = CodeReader("FIXED").store(inputs)
        torch.testing.assert_close(fixed, torch.tensor([[-.55], [0.], [.55]]))

    def test_action_only_reader_cannot_observe_more_history(self):
        model = CodeReader("ACTION_ONLY")
        early = torch.rand((16, 12))
        varied = early.clone()
        varied[:, 3:] *= 50
        self.assertTrue(torch.equal(model.store(early), model.store(varied)))
        self.assertTrue((model.store(varied).abs() <= .55).all())
