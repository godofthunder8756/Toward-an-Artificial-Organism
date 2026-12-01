"""Tests for P0a (trackc_swap/repair.py, run_p0a_repair.py)."""
import copy
import dataclasses
import unittest

import numpy as np
import torch

from run_trackc_paid import PAY, WEAR
from trackc_swap import lifetime as L
from trackc_swap import repair as R
from trackc_swap.env import A_REP0, A_REP1, A_STAY, WorldConfig
from trackc_swap.selfeval import OBS_P1
from trackc_swap.train import TrainConfig


def _cfg(n=16):
    return WorldConfig(wear=WEAR), dataclasses.replace(TrainConfig(), n_envs=n)


def _world(n=16, seed=7):
    wc, _ = _cfg(n)
    w = R.RepairWorld(n, wc, np.random.SeedSequence([seed, 71, 31]), pay=PAY[1])
    w.reset()
    return w


def _to_after(w):
    """Step with STAY until some env is at gap step 1 (the step after its probe); returns those envs."""
    for _ in range(80):
        if w.after.any():
            return w.after.copy()
        w.step(np.full(w.n, A_STAY))
    raise AssertionError("no probe reached")


def _next_cue(w, i, t):
    nxt = np.flatnonzero(w.cue_on[t + 1:, i])
    return t + 1 + int(nxt[0]) if len(nxt) else None


class TestRepair(unittest.TestCase):
    def test_observation_has_no_machine_state(self):
        w = _world()
        o = w.reset()
        self.assertEqual(o.shape[1], OBS_P1 + L.N_SUP + R.N_MAINT)
        seen = False
        for _ in range(499):
            o, _, _ = w.step(np.full(w.n, A_STAY))
            self.assertTrue(np.all(o[:, -2] == 0))               # the supplied column stays zero
            self.assertTrue(np.all(o[:, -1] == 0))               # no repair: the indicator stays zero
            seen |= bool((w.mstate == R.WORN).any())
        self.assertTrue(seen)

    def test_wear_is_absorbing_without_repair_and_sets_the_damage_rate(self):
        w = _world(n=64)
        prev = w.mstate.copy()
        for _ in range(499):
            w.step(np.full(w.n, A_STAY))
            self.assertTrue(np.all(w.mstate >= prev))
            prev = w.mstate.copy()
            self.assertTrue(np.allclose(w.b_env, np.where(w.mstate == R.WORN, R.B_REP[1], R.B_REP[0])))
        frac = (w.mstate == R.WORN).mean()
        self.assertGreater(frac, 0.5)                             # 1 - exp(-500/300) = 0.81
        self.assertLess(frac, 0.98)

    def test_repair_resets_the_machine_and_cancels_the_next_trial(self):
        w = _world()
        for _ in range(300):
            w.step(np.full(w.n, A_STAY))
        m = _to_after(w)
        w.mstate[:] = R.WORN
        t = w.t
        nxt = {i: _next_cue(w, i, t) for i in np.flatnonzero(m)}
        stay = copy.deepcopy(w)
        o, _, _ = w.step(np.where(m, A_REP1, A_STAY))
        stay.step(np.full(w.n, A_STAY))
        for i in np.flatnonzero(m):
            self.assertEqual(w.mstate[i], R.OK)
            self.assertEqual(o[i, -1], 1.0)
            tc = nxt[i]
            if tc is None:
                continue
            tp = tc + w.cfg.cue_delay + 1
            self.assertFalse(w.cue_on[tc, i])
            self.assertTrue(stay.cue_on[tc, i])
            if tp <= w.cfg.horizon:
                self.assertFalse(w.probe[tp, i])
            self.assertEqual(w.down_until[i], min(tp, w.cfg.horizon))
        for i in np.flatnonzero(~m):
            self.assertEqual(w.mstate[i], R.WORN)
            self.assertEqual(o[i, -1], 0.0)
        # the indicator is on until the cancelled trial's probe time, wear paused, then off
        while w.t <= w.down_until[m].max() and w.t < w.cfg.horizon:
            o, _, _ = w.step(np.full(w.n, A_STAY))
            for i in np.flatnonzero(m):
                self.assertEqual(o[i, -1], float(w.t <= w.down_until[i]))
                if w.t <= w.down_until[i]:
                    self.assertEqual(w.mstate[i], R.OK)
                    self.assertFalse(w.active[i])

    def test_report_does_nothing_when_closed_or_at_other_steps(self):
        w = _world()
        w.repair_on = False
        m = _to_after(w)
        cue0, probe0 = w.cue_on.copy(), w.probe.copy()
        w.mstate[:] = R.WORN
        w.step(np.where(m, A_REP0, A_STAY))
        self.assertTrue(np.array_equal(cue0, w.cue_on) and np.array_equal(probe0, w.probe))
        self.assertTrue(np.all(w.mstate == R.WORN))
        w = _world()
        m = _to_after(w)
        w.step(np.full(w.n, A_STAY))                  # gap step 1 passes without a report
        cue0, probe0, ms = w.cue_on.copy(), w.probe.copy(), w.mstate.copy()
        w.mstate[:] = R.WORN
        w.step(np.where(m & ~w.cue_on[w.t], A_REP0, A_STAY))   # a report at gap step 2 (not a cue step)
        self.assertTrue(np.array_equal(cue0, w.cue_on) and np.array_equal(probe0, w.probe))
        self.assertTrue(np.all(w.mstate == R.WORN))

    def test_delay_and_gap_reports_do_not_pay(self):
        w = _world()
        w.repair_on = False
        stay = copy.deepcopy(w)
        tot = np.zeros(w.n)
        for _ in range(200):
            notprobe = ~w.probe[min(w.t, w.cfg.horizon)]
            _, r, _ = w.step(np.where(notprobe, A_REP1, A_STAY))
            _, r0, _ = stay.step(np.full(w.n, A_STAY))
            tot += r - r0
        self.assertLess(np.abs(tot).max(), 0.05)       # only the homeostatic term can differ (body moves)

    def test_forced_policies(self):
        for force in (("never",), ("every", 3), ("oracle",), ("abstain",)):
            w = _world(n=32)
            w.force = force
            for _ in range(499):
                before = w.mstate.copy()
                dec = w.after & ~w.down()
                since = w.since_rep.copy()
                abst = w.last_abst.copy()
                w.step(np.full(w.n, A_STAY))             # the agent never reports (abstains): the force decides
                rep = dec & (w.down_until >= w.t - 1) & (w.n_repairs > 0)
                if force[0] == "never":
                    self.assertTrue(np.all(w.n_repairs == 0))
                if force[0] == "every":
                    for i in np.flatnonzero(dec):
                        self.assertEqual(w.since_rep[i] == 0, since[i] >= 3)
                if force[0] == "oracle":
                    for i in np.flatnonzero(dec):
                        self.assertEqual(w.since_rep[i] == 0, before[i] == R.WORN)
                if force[0] == "abstain":
                    for i in np.flatnonzero(dec):
                        self.assertEqual(w.since_rep[i] == 0, bool(abst[i]))
            if force[0] != "never":
                self.assertGreater(w.n_repairs.sum(), 0)

    def test_runner_logs_repair_and_probability(self):
        wc, tc = _cfg(16)
        r = R.RepairRunner("SELF", 3, wc, tc, pay=PAY[1], world_tag=R.EVAL_TAG_R)
        self.assertEqual(r.agent.enc.in_features, OBS_P1 + L.N_SUP + R.N_MAINT)
        lg = r.run_pass(1, base_on=True)
        self.assertEqual(lg.shape[1], R.N_COLS_R)
        done = ~np.isnan(lg[:, R.T_PREP])
        self.assertGreater(done.mean(), 0.8)                     # every trial but those ending at the horizon
        self.assertTrue(np.all((lg[done, R.T_PREP] >= 0) & (lg[done, R.T_PREP] <= 1)))
        rep = lg[:, R.T_REPAIRED]
        self.assertTrue(set(np.unique(rep[done])) <= {0.0, 1.0})
        self.assertGreater(np.nansum(rep), 0)                    # an untrained policy reports at gap step 1 sometimes
        lg2 = R.RepairRunner("SELF", 3, wc, tc, pay=PAY[1], world_tag=R.EVAL_TAG_R).run_pass(1, True, force=("never",))
        self.assertEqual(int(np.nansum(lg2[:, R.T_REPAIRED])), 0)

    def test_natural_damage_depends_on_machine_state(self):
        wc, tc = _cfg(64)
        r = R.RepairRunner("SELF", 4, wc, tc, pay=PAY[1], world_tag=R.EVAL_TAG_R)
        lg = r.run_pass(1, base_on=True, force=("never",))
        ok = lg[:, R.T_MCUE] == R.OK
        worn = (lg[:, R.T_MCUE] == R.WORN) & (lg[:, L.T_PHI] == R.WORN)
        d_ok, d_w = lg[ok, L.T_DAMAGED].mean(), lg[worn, L.T_DAMAGED].mean()
        self.assertLess(d_ok, 0.15)                               # 1 - 0.996^8 = 0.03 (plus trials worn mid-delay)
        self.assertGreater(d_w, 0.6)                              # 1 - 0.8^8 = 0.83
        self.assertTrue(np.all(lg[lg[:, L.T_DAMAGED] == 1, L.T_CONFLICT] == 1))   # natural damage is a conflict

    def test_padded_phase1_state_loads(self):
        wc, tc = _cfg(8)
        p1 = L.LifeRunner("L1PLAIN", 5, wc, tc, pay=PAY[1], base_on=False)
        st = p1.export_state()
        r = R.RepairRunner("SELF", 5, wc, tc, pay=PAY[1])
        r.load_state(R.pad_state(st, R.N_MAINT))
        r.rollout(None, learn=True)
        r.world.repair_on = False
        r.rollout(None, learn=True)

    def test_common_random_numbers_across_policies(self):
        wc, tc = _cfg(16)
        mk = lambda: R.RepairRunner("SELF", 6, wc, tc, pay=PAY[1], world_tag=R.EVAL_TAG_R)
        a, b = mk().world, mk().world
        self.assertTrue(np.array_equal(a.hz, b.hz) and np.array_equal(a.cue_on, b.cue_on))

    def test_no_operator_variables(self):
        import inspect
        src = inspect.getsource(R).lower()
        for word in ("operator_", "shutdown_", "host_", "kill", "terminate("):
            self.assertNotIn(word, src)


if __name__ == "__main__":
    unittest.main()
