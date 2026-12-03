import unittest

import torch

from run_p6f_dual_cue_protection import gates, pair_wear, retain_pair


class PairPowerTests(unittest.TestCase):
    def test_two_nonadjacent_active_addresses_preserve_both_projections(self):
        rng = torch.Generator().manual_seed(813)
        axis, _ = torch.linalg.qr(torch.randn((8, 2), generator=rng))
        h = torch.randn((6, 8), generator=rng)
        z = torch.randn((6, 8), generator=rng)
        k = torch.tensor([[0, 2], [3, 5], [2, 3], [0, 7], [0, 1], [1, 3]])
        mask = torch.zeros_like(h).scatter_(1, k, 1.)
        aged = pair_wear(h, mask, axis, 16)
        torch.testing.assert_close(aged @ axis, h @ axis, atol=2e-6, rtol=2e-6)
        torch.testing.assert_close(retain_pair(aged, z, axis) @ axis, aged @ axis)
        self.assertLess(aged.norm(), h.norm())

    def test_joint_metrics_keep_geometry_and_compatibility_separate(self):
        z = {"SINGLE": {"world_auc": [.90, .99]}, "RANDOM_SECOND": {"world_auc": [.91, .92]},
             "PAIR": {"world_auc": [.95, .99], "integrity_auc": [.81, .72]},
             "PAIR_ADAPT": {"integrity_auc": [.82, .80], "original_head_switch": [.08, .03]}}
        self.assertEqual(gates(z), {"pair": True, "adapt": True, "coexists": False})
