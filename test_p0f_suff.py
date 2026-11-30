"""Tests for P0f (trackc_swap/repair_suff.py, run_p0f_suff.py)."""
import dataclasses
import inspect
import unittest

import numpy as np

import run_p0a_repair as P0A
import run_p0d_acquire as D
import run_p0f_suff as F
from run_trackc_paid import PAY, WEAR
from trackc_swap import repair as R
from trackc_swap import repair_suff as S
from trackc_swap.lifetime import E_PUSH, T_COND
from trackc_swap.repair_cause import TAG_PUSH_P, make_runner
from trackc_swap.selfmon import KIND_CONFLICT, KIND_NONE
from trackc_swap.env import WorldConfig
from trackc_swap.train import TrainConfig


def _cfg(n=16):
    return WorldConfig(wear=WEAR), dataclasses.replace(TrainConfig(), n_envs=n)


def _sd(seed=3, n=16):
    wc, tc = _cfg(n)
    return R.RepairRunner("SELF", seed, wc, tc, pay=PAY[1]).agent.state_dict()


def _rec(n=400, dim=70, seed=0):
    g = np.random.default_rng(seed)
    kind = np.where(g.random(n) < 0.5, KIND_CONFLICT, KIND_NONE)
    damaged = kind == KIND_CONFLICT
    return {"probe": [{"h": g.standard_normal((n, dim)) * 0.1 + damaged[:, None] * 0.05, "val": g.integers(0, 2, n),
                       "kind": kind, "damaged": damaged, "unclear": np.zeros(n, bool), "drained": np.zeros(n, bool)}]}


class TestTransplant(unittest.TestCase):
    def test_donors_decompose(self):
        Dv = np.random.default_rng(1).standard_normal(70)
        Dv /= np.linalg.norm(Dv)
        dn = S.donors(_rec(), Dv)
        self.assertTrue(dn["ok"])
        for v in (0, 1):
            dev = dn["donors"][v]
            par = (dev @ Dv)[:, None] * Dv[None, :]
            res = dev - par
            self.assertTrue(np.allclose(res @ Dv, 0, atol=1e-10))
            self.assertTrue(np.allclose(par + res, dev))
            self.assertTrue(np.allclose(dn["pmean"][v], par.mean(0)))

    def test_too_few_donors(self):
        rec = _rec(n=40)
        self.assertFalse(S.donors(rec, np.eye(70)[0])["ok"])

    def test_no_hook_is_p0b_exactly(self):
        wc, tc = _cfg()
        sd = _sd()
        a = make_runner(3, wc, tc, PAY[1], sd, TAG_PUSH_P).run_pass(1, base_on=False, mode="push_b")
        r = make_runner(3, wc, tc, PAY[1], sd, TAG_PUSH_P)
        r.agent.__class__ = S.P0fAgent
        r.agent.tp = None
        b = r.run_pass(1, base_on=False, mode="push_b")
        self.assertTrue(np.array_equal(np.nan_to_num(a, nan=-9), np.nan_to_num(b, nan=-9)))

    def test_conditions_only_on_eligible_trials(self):
        wc, tc = _cfg()
        sd = _sd()
        Dv = np.random.default_rng(1).standard_normal(70)
        Dv /= np.linalg.norm(Dv)
        dn = S.donors(_rec(), Dv)
        r = make_runner(3, wc, tc, PAY[1], sd, TAG_PUSH_P)
        r.agent.__class__ = S.P0fAgent
        r.agent.tp = {"d": 0.3 * Dv, "r": 0.3 * np.roll(Dv, 1), "D": Dv, "donors": dn["donors"], "pmean": dn["pmean"]}
        r.agent.tp_rng = np.random.default_rng(5)
        lg = r.run_pass(E_PUSH, base_on=False, mode="push_b")
        codes = set(np.unique(lg[:, T_COND]).astype(int))
        self.assertTrue(set(S.NAMES) <= codes)
        self.assertTrue(codes <= set(S.NAMES) | {-1})
        elig = (lg[:, R.T_UNCLEAR] == 0) & (lg[:, R.T_DAMAGED] == 0)
        self.assertTrue(np.all(lg[~elig, T_COND] == -1))


class TestRunner(unittest.TestCase):
    def test_sets_and_weights(self):
        self.assertEqual(F.SETS["discovery"], D.DISC_SEEDS)
        self.assertEqual(F.SETS["confirm"], D.CONF_SEEDS)
        self.assertEqual(F.SETS["p0a"], P0A.SETS["confirm"])
        self.assertTrue(F.WDIR["discovery"].endswith("train_discovery_ent/weights"))
        for s in ("discovery", "confirm", "p0a"):
            self.assertEqual(F.check_weights(s), [], s)

    def test_not_frozen_refuses_confirmation(self):
        if not F.FROZEN:
            with self.assertRaises(SystemExit):
                F.analyse("confirm")

    def _raw(self, spread, beyond, full=0.1, n=28):
        ev = []
        for i in range(n):
            p = {"fitted": True, "eff_full": full, "spread": spread, "beyond": beyond}
            p.update({k: 0.01 for k in ("eff_d1", "eff_pmean", "eff_proj", "eff_resid")})
            ev.append({"seed": i, "SELF": {"record": {"target": 0.5, "M_probe": 0.7}, "push": p}})
        return {"eval": ev}

    def test_labels(self):
        self.assertEqual(F.score(self._raw(0.1, -0.01), "confirm")["overall"], "D_SUFFICIENT_AT_ITS_NATURAL_SPREAD")
        self.assertEqual(F.score(self._raw(-0.1, 0.1), "confirm")["overall"], "STATE_BEYOND_D_CONTRIBUTES")
        self.assertEqual(F.score(self._raw(0.1, 0.1), "confirm")["overall"], "SPREAD_AND_STATE_BEYOND_D")
        self.assertEqual(F.score(self._raw(-0.1, -0.1), "confirm")["overall"], "NOT_EXPLAINED_AT_THE_PROBE")
        self.assertEqual(F.score(self._raw(0.1, 0.1, full=-0.1), "confirm")["overall"], "INVALID")
        self.assertEqual(F.score(self._raw(0.1, 0.1, n=19), "confirm")["overall"], "UNDETERMINED")
        for sc in (F.score(self._raw(0.1, 0.1), "confirm"),):
            self.assertIn(sc["overall"], F.LABELS)

    def test_no_operator_variables(self):
        for mod in (S, F):
            src = inspect.getsource(mod).lower()
            for word in ("operator_", "shutdown_", "host_", "kill", "terminate("):
                self.assertNotIn(word, src)


if __name__ == "__main__":
    unittest.main()
