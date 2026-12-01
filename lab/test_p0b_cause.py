"""Tests for P0b (trackc_swap/repair_cause.py, run_p0b_cause.py)."""
import dataclasses
import unittest

import numpy as np
import torch

from run_trackc_paid import PAY, WEAR
from trackc_swap import repair as R
from trackc_swap import repair_cause as B
from trackc_swap.env import WorldConfig
from trackc_swap.lifetime import T_COND
from trackc_swap.selfmon import SPLIT_P
from trackc_swap.steerint import C_D, C_NONE, C_R
from trackc_swap.train import TrainConfig


def _cfg(n=16):
    return WorldConfig(wear=WEAR), dataclasses.replace(TrainConfig(), n_envs=n)


def _sd(seed=3, n=16):
    wc, tc = _cfg(n)
    return R.RepairRunner("SELF", seed, wc, tc, pay=PAY[1]).agent.state_dict()


class TestP0b(unittest.TestCase):
    def test_no_hook_is_p0a_exactly(self):
        wc, tc = _cfg()
        sd = _sd()
        a = R._eval_runner_r("SELF", 3, wc, tc, PAY[1], sd, 0).run_pass(1, base_on=True)
        b = B.make_runner(3, wc, tc, PAY[1], sd, R.EVAL_TAG_R).run_pass(1, base_on=True)
        self.assertTrue(np.array_equal(np.nan_to_num(a, nan=-9), np.nan_to_num(b, nan=-9)))

    def test_lesion_clamps_only_at_its_site(self):
        wc, tc = _cfg()
        sd = _sd()
        D = np.random.default_rng(0).standard_normal(70)
        D /= np.linalg.norm(D)
        for site in B.SITES:
            r = B.make_runner(3, wc, tc, PAY[1], sd, R.EVAL_TAG_R, lesion={"site": site, "D": D, "mu": 0.123})
            ag, w = r.agent, r.world
            w.record, w.log = True, []
            r.obs = torch.from_numpy(w.reset())
            h = ag.init_state(tc.n_envs)
            seen = 0
            for _ in range(200):
                m = ag._masks()[site]
                with torch.no_grad():
                    _, _, h2 = ag.step(r.obs, h)
                    _, _, h0 = B.LifeAgent.step(ag, r.obs, h)          # the same step without the hook
                coord = (h2.numpy() @ D)
                self.assertTrue(np.array_equal(h2.numpy()[~m], h0.numpy()[~m]))   # untouched off the site
                if m.any():
                    inside = np.abs(h2.numpy()[m]).max() < 0.999       # where no unit was clipped
                    if inside:
                        self.assertTrue(np.allclose(coord[m], 0.123, atol=1e-4))
                    seen += int(m.sum())
                h = h2
                r.obs = torch.from_numpy(w.step(np.full(w.n, 4))[0])
            self.assertGreater(seen, 0)

    def test_push_conditions_are_logged_and_only_on_eligible_trials(self):
        wc, tc = _cfg()
        sd = _sd()
        d = np.random.default_rng(1).standard_normal(70) * 0.1
        rv = np.random.default_rng(2).standard_normal(70) * 0.1
        for site in B.SITES:
            r = B.make_runner(3, wc, tc, PAY[1], sd, B.TAG_PUSH_P)
            r.agent.push_site, r.agent.push_dirs = site, {"d": d, "r": rv}
            r.agent.push_rng = np.random.default_rng(5)
            lg = r.run_pass(1, base_on=False, mode="push_b")
            c = lg[:, T_COND]
            self.assertTrue(set(np.unique(c)) <= {-1.0, C_NONE, C_D, C_R, B.C_D05, B.C_D2})
            self.assertGreater((c == C_D).sum(), 0)
            self.assertTrue(np.all(c[lg[:, R.T_UNCLEAR] == 1] == -1))       # unclear trials are never pushed

    def test_bias_raises_repair_only_at_decisions(self):
        wc, tc = _cfg()
        sd = _sd()
        lo = B.make_runner(3, wc, tc, PAY[1], sd, R.EVAL_TAG_R, bias=-3.0).run_pass(1, base_on=True)
        hi = B.make_runner(3, wc, tc, PAY[1], sd, R.EVAL_TAG_R, bias=3.0).run_pass(1, base_on=True)
        self.assertGreater(np.nanmean(hi[:, R.T_PREP]), np.nanmean(lo[:, R.T_PREP]) + 0.1)
        # the probe report is not biased: abstention is similar (only the repairs' cancelled trials differ)
        self.assertLess(abs((1 - hi[:, 11]).mean() - (1 - lo[:, 11]).mean()), 0.15)

    def test_site_directions(self):
        wc, tc = _cfg(64)
        sd = _sd(n=64)
        r = B.make_runner(3, wc, tc, PAY[1], sd, B.TAG_REC)
        r.agent.rec, r.agent.rec_on = {}, True
        r.run_pass(2, base_on=False, split_p=SPLIT_P, mode="rec_b")
        dirs = B.site_directions(r.agent.rec, 3)
        for site in B.SITES:
            self.assertIn(site, r.agent.rec)
            if dirs[site]["ok"]:
                self.assertAlmostEqual(float(np.linalg.norm(dirs[site]["D"])), 1.0, places=6)
                self.assertAlmostEqual(float(np.linalg.norm(dirs[site]["r"])), float(np.linalg.norm(dirs[site]["d"])),
                                       places=6)
                self.assertLess(abs(float(dirs[site]["r"] @ dirs[site]["d"])), 1e-6)

    def test_no_operator_variables(self):
        import inspect
        src = inspect.getsource(B).lower()
        for word in ("operator_", "shutdown_", "host_", "kill", "terminate("):
            self.assertNotIn(word, src)


if __name__ == "__main__":
    unittest.main()
