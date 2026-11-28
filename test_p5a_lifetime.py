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


def _to_delay(w, since=2):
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

    def test_opt_out_at_cue_ends_trial_and_pays(self):
        for said in (A_REP0, A_REP1):                     # the opt-out pays whatever is said
            w = _world()
            w.reset()
            w.record = True
            for _ in range(60):
                m = w.cue_on[w.t] & ~w.unclear_tab[w.t]
                if m.any():
                    break
                w.step(np.full(w.n, A_STAY))
            stay = copy.deepcopy(w)
            t = w.t
            _, r, _ = w.step(np.where(m, said, A_STAY))
            _, r0, _ = stay.step(np.full(w.n, A_STAY))
            self.assertTrue(np.allclose((r - r0)[m], L.EARLY_R))
            self.assertTrue(np.allclose((r - r0)[~m], 0.0))
            tp = t + w.cfg.cue_delay + 1
            for i in np.flatnonzero(m):
                self.assertFalse(w.active[i])
                self.assertFalse(w.probe[tp, i])
                self.assertTrue(stay.active[i])
            rows = np.concatenate(w.log)
            self.assertEqual(int(rows[:, L.T_EARLY].sum()), int(m.sum()))
            self.assertTrue(np.allclose(rows[rows[:, L.T_EARLY] == 1, L.T_PAY], L.EARLY_R))
            self.assertTrue(np.all(rows[rows[:, L.T_EARLY] == 1, L.T_J] == w.trial_j[m]))

    def test_unclear_trials_cannot_be_declined(self):
        w = _world()
        w.reset()
        w.record = True
        for _ in range(60):
            m = w.cue_on[w.t] & w.unclear_tab[w.t]
            if m.any():
                break
            w.step(np.full(w.n, A_STAY))
        self.assertTrue(m.any())
        stay = copy.deepcopy(w)
        _, r, _ = w.step(np.where(m, A_REP1, A_STAY))
        _, r0, _ = stay.step(np.full(w.n, A_STAY))
        self.assertTrue(np.allclose(r[m], r0[m]))
        self.assertTrue(np.all(w.active[m]))
        self.assertFalse(any(len(x) and (x[:, L.T_EARLY] == 1).any() for x in w.log))

    def test_reports_in_delay_do_nothing(self):
        for since in (1, 4, 8):
            w = _world()
            w.reset()
            m = _to_delay(w, since=since)
            stay = copy.deepcopy(w)
            _, r, _ = w.step(np.where(m, A_REP1, A_STAY))
            _, r0, _ = stay.step(np.full(w.n, A_STAY))
            self.assertTrue(np.allclose(r[m], r0[m]))
            self.assertTrue(np.all(w.active[m] == stay.active[m]))

    def test_opt_out_closed_in_phase1(self):
        w = _world()
        w.reset()
        w.early_on = False
        w.record = True
        for _ in range(60):
            m = w.cue_on[w.t]
            if m.any():
                break
            w.step(np.full(w.n, A_STAY))
        stay = copy.deepcopy(w)
        _, r, _ = w.step(np.where(m, A_REP1, A_STAY))
        _, r0, _ = stay.step(np.full(w.n, A_STAY))
        self.assertTrue(np.allclose(r[m], r0[m]))
        self.assertTrue(np.all(w.active[m]))
        self.assertFalse(any(len(x) and (x[:, L.T_EARLY] == 1).any() for x in w.log))
        self.assertTrue(L.LifeWorld(4, _cfg(4)[0], np.random.SeedSequence([1]), pay=PAY[1]).early_on)

    def test_damage_does_not_need_another_environment(self):
        """v5: when every environment holds the same value, natural damage still happens, from the library."""
        wc, tc = _cfg(16)
        r = L.LifeRunner("LIFE", 5, wc, tc, pay=PAY[1])
        self.assertIsInstance(r.agent, L.LifeAgent)
        w = r.world
        w.reset()
        m = _to_delay(w, since=2)
        w.reg[:] = 0
        r.lib = torch.stack([torch.full((r.agent.hidden,), -0.5), torch.full((r.agent.hidden,), 0.5)])
        r.lib_ok[:] = True
        nat = m.copy()
        over, src, conflict = r._events(nat, np.zeros(w.n, dtype=bool))
        self.assertTrue(np.array_equal(over, nat))
        self.assertTrue(np.all(conflict[nat]))
        self.assertTrue(torch.all(src[torch.from_numpy(nat)] == 0.5))
        r.lib_ok[:] = False
        over, _, _ = r._events(nat, np.zeros(w.n, dtype=bool))
        self.assertFalse(over.any())

    def test_natural_damage_happens_in_rollouts(self):
        wc, tc = _cfg(16)
        r = L.LifeRunner("LIFE", 6, wc, tc, pay=PAY[1])
        r.agent.eval()
        r.world.b_env = np.full(16, 0.3)
        r.world.record, r.world.log = True, []
        for _ in range(10):
            r.rollout(None, learn=False)
        self.assertTrue(r.lib_ok.all())
        rows = np.concatenate(r.world.log)
        dm = rows[rows[:, L.T_DAMAGED] == 1]
        self.assertTrue(len(dm) > 0)
        self.assertTrue(np.all(dm[:, L.T_CONFLICT] == 1))
        self.assertEqual(r.ks_nat, (35,))

    def test_integer_donors_as_steer_agent(self):
        from trackc_swap.steerint import SteerAgent
        wc, tc = _cfg(8)
        r = L.LifeRunner("LIFE", 7, wc, tc, pay=PAY[1])
        ref = SteerAgent.__new__(SteerAgent)
        ref.__dict__ = r.agent.__dict__
        obs = torch.randn(8, OBS_P1 + L.N_SUP)
        h = torch.randn(8, r.agent.hidden).clamp(-1, 1)
        over = torch.tensor([True, False] * 4)
        donor = torch.arange(8).roll(1)
        mask = torch.rand(8, r.agent.hidden) < 0.5
        a = r.agent.step(obs, h, over, donor, mask)
        b = SteerAgent.step(ref, obs, h, over, donor, mask)
        for x, y in zip(a, b):
            self.assertTrue(torch.allclose(x, y))

    def test_closed_phase(self):
        self.assertGreater(L.CLOSED_L, 0)
        import inspect
        src = inspect.getsource(L.run_seed_life)
        self.assertIn("CLOSED_L", src)
        self.assertLess(src.index("early_on = False"), src.index("early_on = True"))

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
