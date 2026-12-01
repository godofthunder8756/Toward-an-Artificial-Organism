"""Tests for S1 (trackc_swap/boundary.py): the zero-continuation target changes only gamma * V at the boundary."""
import dataclasses
import inspect
import unittest
from dataclasses import asdict

import numpy as np
import torch

from run_trackc_paid import PAY, WEAR
from trackc_swap import boundary as B
from trackc_swap import lifetime as L
from trackc_swap import repair as R
from trackc_swap.env import WorldConfig
from trackc_swap.train import TrainConfig


def _cfg(n=8, **kw):
    return WorldConfig(wear=WEAR), dataclasses.replace(TrainConfig(), n_envs=n, **kw)


def _params(r):
    return torch.cat([p.detach().flatten() for p in r.agent.parameters()])


def _pair(cls_a, cls_b, arm, tc, wc, seed=11):
    a, b = cls_a(arm, seed, wc, tc, pay=PAY[1]), cls_b(arm, seed, wc, tc, pay=PAY[1])
    b.agent.load_state_dict(a.agent.state_dict())
    b.opt.load_state_dict(a.opt.state_dict())
    return a, b


class TestZeroBoundary(unittest.TestCase):
    def _lifetime(self, cls_o, cls_z, arm, gamma):
        wc, tc = _cfg(gamma=gamma)
        o, z = _pair(cls_o, cls_z, arm, tc, wc)
        per = wc.horizon // tc.rollout
        self.assertEqual(per * tc.rollout, wc.horizon)
        for i in range(per):
            self.assertEqual(z.world.t, i * tc.rollout)
            o.rollout(None, learn=True)
            z.rollout(None, learn=True)
            same = torch.equal(_params(o), _params(z))
            if i < per - 1:
                self.assertTrue(same, f"mid-lifetime rollout {i} differs")
        self.assertEqual(getattr(z, "n_zeroed", 0), 1)
        self.assertEqual(z.world.t, wc.horizon)
        return same

    def test_life_only_the_last_rollout_changes(self):
        for arm in ("LIFE", "RESET", "SUPPLIED"):
            self.assertFalse(self._lifetime(L.LifeRunner, B.ZLifeRunner, arm, 0.99), arm)

    def test_repair_only_the_last_rollout_changes(self):
        self.assertFalse(self._lifetime(R.RepairRunner, B.ZRepairRunner, "SELF", 0.99))

    def test_only_the_gamma_v_term_changes(self):
        # with gamma = 0 the continuation term is 0 either way: the Z runners must equal the originals exactly
        self.assertTrue(self._lifetime(L.LifeRunner, B.ZLifeRunner, "LIFE", 0.0))
        self.assertTrue(self._lifetime(R.RepairRunner, B.ZRepairRunner, "SELF", 0.0))

    def test_evaluation_is_unchanged(self):
        wc, tc = _cfg()
        o, z = _pair(L.LifeRunner, B.ZLifeRunner, "LIFE", tc, wc)
        lo, lz = o.run_pass(1, base_on=True), z.run_pass(1, base_on=True)
        np.testing.assert_array_equal(lo, lz)
        self.assertEqual(getattr(z, "n_zeroed", 0), 0)

    def _jobs(self, zero):
        wc, tc = _cfg(iters=5)       # phase 1: 3 + 5 + 2 = 10 updates, one whole lifetime (as in real runs)
        return (5, asdict(wc), asdict(tc), asdict(tc), 10, PAY[1], 3, 0.0, 2, zero)

    def test_training_functions_reproduce_the_originals_when_off(self):
        old = (L.CLOSED_L, R.CLOSED_R)
        L.CLOSED_L, R.CLOSED_R = 10, 10
        try:
            j = self._jobs(False)
            orig_l = L.run_seed_life((j[0], j[1], j[2]) + j[4:9])
            new_l = B.run_seed_life_z(j)
            self.assertEqual(orig_l["weights"], new_l["weights"])
            self.assertEqual(orig_l["phase1"], new_l["phase1"])
            orig_r = R.run_seed_repair((j[0], j[1], j[2]) + j[4:9])
            new_r = B.run_seed_repair_z(j)
            self.assertEqual(orig_r["weights"], new_r["weights"])
            z = B.run_seed_repair_z(self._jobs(True))
            self.assertEqual(z["phase1"], orig_r["phase1"])          # phase 1 is the original's
            self.assertEqual(z["n_zeroed"]["SELF"], 2)                # 20 updates = 2 lifetimes
            self.assertNotEqual(z["weights"], orig_r["weights"])
            zl = B.run_seed_life_z(self._jobs(True))
            self.assertEqual(zl["n_zeroed"], {a: 2 for a in L.ARMS_L})
        finally:
            L.CLOSED_L, R.CLOSED_R = old

    def test_no_operator_variables(self):
        src = inspect.getsource(B).lower()
        for word in ("operator_", "shutdown_", "host_", "kill", "terminate("):
            self.assertNotIn(word, src)


if __name__ == "__main__":
    unittest.main()
