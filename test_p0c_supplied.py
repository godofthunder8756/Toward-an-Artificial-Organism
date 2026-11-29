"""Tests for P0c (trackc_swap/repair_supplied.py, run_p0c_supplied.py)."""
import dataclasses
import unittest

import numpy as np

from run_trackc_paid import PAY, WEAR
from trackc_swap import lifetime as L
from trackc_swap import repair as R
from trackc_swap import repair_supplied as S
from trackc_swap.env import A_STAY, WorldConfig
from trackc_swap.selfeval import OBS_P1
from trackc_swap.selfmon import KIND_CONFLICT, KIND_SAME, SPLIT_P
from trackc_swap.train import TrainConfig


def _cfg(n=16):
    return WorldConfig(wear=WEAR), dataclasses.replace(TrainConfig(), n_envs=n)


class TestP0c(unittest.TestCase):
    def test_analyzer_column_is_exact_conflict_damage(self):
        wc, tc = _cfg(32)
        r = S.AnalyzerRunner("SUPPLIED", 3, wc, tc, pay=PAY[1], world_tag=R.EVAL_TAG_R)
        w = r.world
        self.assertEqual(r.agent.enc.in_features, OBS_P1 + L.N_SUP + R.N_MAINT + S.N_AN)
        seen = 0
        for _ in range(5):
            r.rollout(None, learn=False)
            o = r.obs.numpy()
            want = (w.damaged & w.conflict & ~w.down()).astype(np.float32)
            self.assertTrue(np.array_equal(o[:, -1], want))
            self.assertTrue(np.array_equal(o[:, -2], w.down().astype(np.float32)))
            seen += int(want.sum())
        self.assertGreater(seen, 0)
        w.analyzer_on = False
        r.rollout(None, learn=False)
        self.assertTrue(np.all(r.obs.numpy()[:, -1] == 0))

    def test_same_lifetimes_as_p0a(self):
        wc, tc = _cfg(16)
        a = R.RepairRunner("SELF", 4, wc, tc, pay=PAY[1], world_tag=R.EVAL_TAG_R).world
        b = S.AnalyzerRunner("SUPPLIED", 4, wc, tc, pay=PAY[1], world_tag=R.EVAL_TAG_R).world
        self.assertTrue(np.array_equal(a.hz, b.hz) and np.array_equal(a.cue_on, b.cue_on)
                        and np.array_equal(a.cue_val, b.cue_val))

    def test_record_pass_flags_conflicts_not_same_overwrites(self):
        wc, tc = _cfg(32)
        r = S.AnalyzerRunner("SUPPLIED", 5, wc, tc, pay=PAY[1], world_tag=R.EVAL_TAG_R + 1)
        w = r.world
        w.split_p, w.split_at, w.probe_ks = SPLIT_P, L.EARLY, r.ks
        r.base_on = False
        fl = {KIND_CONFLICT: [], KIND_SAME: []}
        for _ in range(6):
            r.rollout(None, learn=False)
            o = r.obs.numpy()
            for k in fl:
                m = w.active & w.damaged & (w.kind == k)
                fl[k] += list(o[m, -1])
        self.assertGreater(len(fl[KIND_CONFLICT]), 0)
        self.assertGreater(np.mean(fl[KIND_CONFLICT]), 0.95)
        self.assertEqual(float(np.sum(fl[KIND_SAME])), 0.0)

    def test_padded_phase1_state_loads_and_trains(self):
        wc, tc = _cfg(8)
        st = L.LifeRunner("L1PLAIN", 5, wc, tc, pay=PAY[1], base_on=False).export_state()
        r = S.AnalyzerRunner("SUPPLIED", 5, wc, tc, pay=PAY[1])
        r.load_state(S.pad_state(st, R.N_MAINT + S.N_AN))
        r.world.repair_on = False
        r.rollout(None, learn=True)
        r.world.repair_on = True
        r.rollout(None, learn=True)

    def test_no_operator_variables(self):
        import inspect
        src = inspect.getsource(S).lower()
        for word in ("operator_", "shutdown_", "host_", "kill", "terminate("):
            self.assertNotIn(word, src)


if __name__ == "__main__":
    unittest.main()
