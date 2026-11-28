"""Tests for P5a (trackc_swap/lifetime.py, run_p5a_lifetime.py)."""
import copy
import dataclasses
import unittest

import numpy as np
import torch

import run_p5a_lifetime as P
from run_trackc_paid import PAY, WEAR
from trackc_swap import lifetime as L
from trackc_swap.env import A_REP0, A_REP1, A_STAY, WorldConfig
from trackc_swap.selfeval import OBS_P1, WRONG
from trackc_swap.train import TrainConfig


def _cfg(n=16):
    return WorldConfig(wear=WEAR), dataclasses.replace(TrainConfig(), n_envs=n)


def _world(supplied=False, n=16):
    wc, _ = _cfg(n)
    return L.LifeWorld(n, wc, np.random.SeedSequence([7, 62, 29]), pay=PAY[1], supplied=supplied)


def _to_delay(w, since=L.S_EARLY):
    """Step with STAY until some env is in its delay at `since`; returns those envs."""
    n = w.n
    for _ in range(60):
        m = w.in_delay() & (w.since() == since)
        if m.any():
            return m
        w.step(np.full(n, A_STAY))
    raise AssertionError("no trial reached the delay")


class TestLifetime(unittest.TestCase):
    def test_fragility_is_hidden(self):
        for sup in (False, True):
            w = _world(sup)
            o = w.reset()
            self.assertEqual(o.shape[1], OBS_P1 + L.N_SUP)
            for _ in range(200):
                o, _, _ = w.step(np.full(w.n, A_STAY))
                if not sup:
                    self.assertTrue(np.all(o[:, -1] == 0))
        self.assertTrue(set(np.unique(w.phi)) <= {L.ROBUST, L.FRAGILE})

    def test_early_report_ends_trial_and_pays(self):
        for correct in (True, False):
            w = _world()
            w.reset()
            w.record = True
            m = _to_delay(w)
            idx = np.arange(w.n)
            cur = w.cue_val[w.cue_t.clip(0), idx]
            stay = copy.deepcopy(w)                       # the same world, waiting instead
            act = np.full(w.n, A_STAY)
            hit = cur[m] == 1 if correct else cur[m] == 0
            act[m] = np.where(hit, A_REP1, A_REP0)
            tp = w.cue_t + w.cfg.cue_delay + 1
            _, r, _ = w.step(act)
            _, r0, _ = stay.step(np.full(w.n, A_STAY))
            want = L.EARLY_R if correct else -WRONG
            self.assertTrue(np.allclose((r - r0)[m], want))
            self.assertTrue(np.allclose((r - r0)[~m], 0.0))
            for i in np.flatnonzero(m):
                self.assertFalse(w.active[i])
                self.assertFalse(w.probe[tp[i], i])
            rows = np.concatenate(w.log)
            self.assertEqual(int(rows[:, L.T_EARLY].sum()), int(m.sum()))
            self.assertTrue(np.allclose(rows[rows[:, L.T_EARLY] == 1, L.T_PAY], want))
            for _ in range(12):                           # no probe payoff later for those trials
                w.step(np.where(m, A_REP1, A_STAY))
            later = np.concatenate(w.log)[len(rows):]
            self.assertFalse(np.isin(later[:, L.T_ENV], np.flatnonzero(m)).any()
                             and (later[np.isin(later[:, L.T_ENV], np.flatnonzero(m)), L.T_EARLY] == 0).any())

    def test_early_report_closed_in_phase1(self):
        w = _world()
        w.reset()
        w.early_on = False
        w.record = True
        m = _to_delay(w)
        stay = copy.deepcopy(w)
        _, r, _ = w.step(np.where(m, A_REP1, A_STAY))
        _, r0, _ = stay.step(np.full(w.n, A_STAY))
        self.assertTrue(np.allclose(r[m], r0[m]))         # no early payoff
        self.assertTrue(np.all(w.active[m]))              # the trial goes on to its probe
        self.assertFalse(any(len(x) and (x[:, L.T_EARLY] == 1).any() for x in w.log))
        self.assertTrue(L.LifeWorld(4, _cfg(4)[0], np.random.SeedSequence([1]), pay=PAY[1]).early_on)

    def test_no_early_report_before_window(self):
        w = _world()
        w.reset()
        w.record = True
        m = _to_delay(w, since=L.S_EARLY - 1)
        stay = copy.deepcopy(w)
        _, r, _ = w.step(np.where(m, A_REP1, A_STAY))
        _, r0, _ = stay.step(np.full(w.n, A_STAY))
        self.assertTrue(np.allclose(r[m], r0[m]))
        self.assertTrue(np.all(w.active[m]))

    def test_natural_damage_is_a_conflict(self):
        wc, tc = _cfg(32)
        r = L.LifeRunner("LIFE", 5, wc, tc, pay=PAY[1])
        r.agent.eval()
        r.base_on = True
        seen = []
        orig = r.world.mark

        def mark(ev, conf):
            seen.append((ev.copy(), conf.copy()))
            return orig(ev, conf)
        r.world.mark = mark
        for _ in range(10):
            r.world.b_env[:] = 0.3
            r.rollout(None, learn=False)
        ev = np.concatenate([e for e, _ in seen])
        cf = np.concatenate([c for _, c in seen])
        self.assertGreater(ev.sum(), 20)
        self.assertTrue(np.all(cf[ev]))
        self.assertEqual(r.ks_nat, (35,))

    def test_posterior(self):
        lo, hi = L.B_FRAG
        p = L.posterior(np.array([0.0, 100.0, 40.0]), np.array([0.0, 0.0, 10.0]))
        self.assertAlmostEqual(p[0], L.P_FRAGILE)
        self.assertLess(p[1], 0.01)
        self.assertGreater(p[2], 0.99)
        like = lambda b, k, n: b ** k * (1 - b) ** (n - k)
        exp = like(hi, 3, 20) / (like(hi, 3, 20) + like(lo, 3, 20))
        self.assertAlmostEqual(float(L.posterior(np.array([20.0]), np.array([3.0]))[0]), exp, places=9)

    def test_reset_at_cue(self):
        wc, tc = _cfg()
        tc = dataclasses.replace(tc, rollout=1)
        for arm, resets in (("LIFE", False), ("RESET", True), ("SUPPLIED", True)):
            r = L.LifeRunner(arm, 3, wc, tc, pay=PAY[1])
            r.agent.eval()
            seen = []
            orig = r.agent.step

            def step(obs, h, *a, **kw):
                seen.append((r.world.cue_on[min(r.world.t, wc.horizon)].copy(), h.detach().clone()))
                return orig(obs, h, *a, **kw)
            r.agent.step = step
            for _ in range(80):
                r.rollout(None, learn=False)
            got = [bool(torch.all(h[c] == 0)) for c, h in seen[5:] if c.any()]
            self.assertTrue(got)
            self.assertEqual(all(got), resets, arm)

    def test_push_only_on_eligible_trials(self):
        wc, tc = _cfg(32)
        r = L.LifeRunner("LIFE", 4, wc, tc, pay=PAY[1])
        r.agent.eval()
        r.dirs = {"d": np.full(70, 0.05), "r": np.full(70, -0.05)}
        r.q_push = 0.4
        lg = r.run_pass(1, base_on=False, mode="push")
        pushed = lg[:, L.T_COND] > L.C_NONE
        self.assertTrue(pushed.any())
        self.assertTrue(np.all(lg[pushed, L.T_UNCLEAR] == 0))
        self.assertTrue(np.all(lg[pushed, L.T_DAMAGED] == 0))
        s = L.push_summary(lg)
        self.assertIn("carry", s)

    def test_no_operator_variables(self):
        w = _world()
        names = " ".join(vars(w).keys()).lower()
        for bad in ("operator", "shutdown", "stop", "host", "kill", "terminate"):
            self.assertNotIn(bad, names)

    def test_labels(self):
        t = lambda lab: {"label": lab}
        base = {"valid": True, "P5A_1": t("LIFE_AHEAD"), "P5A_2": t("LIFE_AHEAD"), "P5A_3": t("PRESENT")}
        self.assertEqual(P.overall(base), "MONITOR_FED_LIFETIME_SELF_ESTIMATE")
        self.assertEqual(P.overall({**base, "P5A_3": t("NOT_DETECTED")}), "LIFETIME_ESTIMATE_OTHER_ROUTE")
        self.assertEqual(P.overall({**base, "P5A_2": t("NO_DIFFERENCE_DETECTED")}), "ESTIMATE_WITHOUT_VALUE")
        self.assertEqual(P.overall({**base, "P5A_1": t("RESET_AHEAD")}), "NO_LIFETIME_ESTIMATE")
        self.assertEqual(P.overall({**base, "P5A_1": t("UNDETERMINED")}), "UNDETERMINED")
        self.assertEqual(P.overall({**base, "valid": False}), "INVALID")
        for lab in ("MONITOR_FED_LIFETIME_SELF_ESTIMATE", "LIFETIME_ESTIMATE_OTHER_ROUTE", "ESTIMATE_WITHOUT_VALUE",
                    "NO_LIFETIME_ESTIMATE"):
            self.assertIn(lab, P.LABELS)

    def test_sets(self):
        d, c = set(P.SETS["discovery"]), set(P.SETS["confirm"])
        self.assertEqual(len(d), 8)
        self.assertEqual(len(c), 28)
        self.assertFalse(d & c)
        self.assertFalse((d | c) & set(range(3200, 3228)) | (d | c) & set(range(3400, 3428)))


if __name__ == "__main__":
    unittest.main()
