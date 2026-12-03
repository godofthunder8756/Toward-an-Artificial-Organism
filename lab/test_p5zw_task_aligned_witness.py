import unittest

import torch

import run_p5zw_task_aligned_witness as study


class TaskAlignedWitnessTests(unittest.TestCase):
    def test_trainable_basis_has_two_orthonormal_directions(self):
        w = torch.randn((24, 2), generator=torch.Generator().manual_seed(18)).requires_grad_()
        p = study.orthogonal(w)
        torch.testing.assert_close(p.T @ p, torch.eye(2), atol=1e-6, rtol=0)
        p.sum().backward()
        self.assertTrue(torch.isfinite(w.grad).all())

    def test_repaired_values_use_only_two_predicted_coordinates(self):
        x = torch.arange(48).reshape(2, 24).float()
        n = x + 3
        p = torch.eye(24)[:, :2]
        after, delta = study.replace(x, n, torch.zeros(2, 2), p)
        torch.testing.assert_close(after[:, :2], n[:, :2])
        torch.testing.assert_close(after[:, 2:], x[:, 2:])
        torch.testing.assert_close(delta, torch.full((2, 2), 3.))


if __name__ == "__main__":
    unittest.main()
