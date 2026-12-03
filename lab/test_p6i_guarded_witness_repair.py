import unittest

import torch

from run_p6i_guarded_witness_repair import guard_update


class GuardTests(unittest.TestCase):
    def test_guard_preserves_witness_and_caps_extra_displacement(self):
        p = torch.eye(4)[:, :2]
        g = torch.tensor([[1., 0.], [0., 1.], [1., 0.], [0., 1.]]) / 2 ** .5
        r = torch.tensor([[.3, -.5], [4., 2.], [0., 0.]])
        baseline = r @ p.T
        guarded = guard_update(r, p, g)
        torch.testing.assert_close(guarded @ p, r)
        self.assertTrue(torch.all((guarded - baseline).norm(dim=1) <= baseline.norm(dim=1) + 1e-7))
        self.assertLess((guarded @ g).norm(), (baseline @ g).norm())

    def test_no_free_guard_axis_leaves_normal_correction_in_place(self):
        p = torch.eye(4)[:, :2]
        residual = torch.tensor([[1., 2.]])
        torch.testing.assert_close(guard_update(residual, p, p), residual @ p.T)
