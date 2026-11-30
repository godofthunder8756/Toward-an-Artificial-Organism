"""Tests for P0d (trackc_swap/acquire.py, run_p0d_acquire.py)."""
import dataclasses
import inspect
import unittest
from dataclasses import asdict

import run_p0a_repair as P0A
import run_p0d_acquire as D
from run_trackc_paid import PAY, WEAR
from trackc_swap import acquire as A
from trackc_swap import boundary as B
from trackc_swap import lifetime as L
from trackc_swap import repair as R
from trackc_swap.env import WorldConfig
from trackc_swap.train import TrainConfig


def _cfg(**kw):
    wc, tc = WorldConfig(wear=WEAR), dataclasses.replace(TrainConfig(), n_envs=8, iters=5)
    return asdict(wc), asdict(tc), asdict(dataclasses.replace(tc, **kw))


def _acq(iters, tag_offset=0, snap=0, **kw):
    wcd, tcd, tcd2 = _cfg(**kw)
    return A.run_seed_repair_acq((5, wcd, tcd, tcd2, iters, PAY[1], 3, 0.0, 2, tag_offset, snap))


class TestAcquire(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.old = (L.CLOSED_L, R.CLOSED_R)
        L.CLOSED_L, R.CLOSED_R = 10, 10

    @classmethod
    def tearDownClass(cls):
        L.CLOSED_L, R.CLOSED_R = cls.old

    def test_offset_zero_reproduces_s1(self):
        wcd, tcd, tcd2 = _cfg()
        s1 = B.run_seed_repair_z((5, wcd, tcd, tcd2, 10, PAY[1], 3, 0.0, 2, True))
        a = _acq(10)
        self.assertEqual(a["weights"]["SELF@10"], s1["weights"]["SELF@10"])
        self.assertEqual(a["phase1"], s1["phase1"])
        self.assertEqual(a["n_zeroed"], s1["n_zeroed"])

    def test_long_passes_through_the_short_run(self):
        short, long_ = _acq(10), _acq(20, snap=10)
        self.assertEqual(set(long_["weights"]), {"SELF@10", "SELF@20"})
        self.assertEqual(long_["weights"]["SELF@10"], short["weights"]["SELF@10"])
        self.assertNotEqual(long_["weights"]["SELF@20"], short["weights"]["SELF@10"])
        self.assertEqual(long_["curves"]["SELF"][:len(short["curves"]["SELF"])], short["curves"]["SELF"])
        self.assertEqual(long_["n_zeroed"]["SELF"], 3)          # (10 closed + 20 open) / 10 per lifetime

    def test_control_changes_the_trajectory_only(self):
        base, ctrl = _acq(10), _acq(10, tag_offset=D.CTRL_OFFSET)
        self.assertEqual(base["phase1"], ctrl["phase1"])        # same starting network
        self.assertNotEqual(base["weights"]["SELF@10"], ctrl["weights"]["SELF@10"])
        self.assertEqual(ctrl["tag_offset"], D.CTRL_OFFSET)

    def test_levers_reach_phase_two(self):
        g, e = _acq(10, gamma=0.998), _acq(10, ent_coef=0.03)
        self.assertEqual((g["gamma"], g["ent_coef"]), (0.998, 0.01))
        self.assertEqual((e["gamma"], e["ent_coef"]), (0.99, 0.03))
        base = _acq(10)
        self.assertEqual(g["phase1"], base["phase1"])
        self.assertNotEqual(g["weights"]["SELF@10"], base["weights"]["SELF@10"])
        self.assertNotEqual(e["weights"]["SELF@10"], base["weights"]["SELF@10"])


class TestDesign(unittest.TestCase):
    def test_each_variant_changes_one_factor(self):
        base = {"iters": P0A.ITERS, "gamma": 0.99, "ent_coef": 0.01, "tag_offset": 0}
        for v, c in D.VARIANTS.items():
            self.assertEqual(sum(c[k] != base[k] for k in base), 1, v)
        self.assertEqual(D.VARIANTS["long"]["iters"], 2 * P0A.ITERS)

    def test_job_matches_variant(self):
        for v, c in D.VARIANTS.items():
            j = D.job(f"disc_{v}", 6104)
            self.assertEqual(j[4], c["iters"])
            self.assertEqual((j[3]["gamma"], j[3]["ent_coef"]), (c["gamma"], c["ent_coef"]))
            self.assertEqual(j[2], asdict(TrainConfig()))       # phase 1 unchanged
            self.assertEqual(j[9], c["tag_offset"])
            self.assertEqual(j[10], P0A.ITERS if v == "long" else 0)

    def test_seed_sets(self):
        flipped = {6104, 6106, 6109, 6110, 6114, 6116, 6120, 6123, 6124}
        self.assertTrue(set(D.DISC_SEEDS) <= flipped)
        self.assertEqual(len(D.DISC_SEEDS), 8)
        self.assertEqual(len(D.CONF_SEEDS), 28)
        used = set(P0A.SETS["discovery"]) | set(P0A.SETS["confirm"])
        self.assertFalse(used & set(D.CONF_SEEDS))

    def test_selection_rule(self):
        m = {v: 0.7 for v in D.VARIANTS}
        self.assertEqual(D.select({"ctrl": 2, "long": 6, "gamma": 6, "ent": 7}, m), ("ent", ["long", "gamma", "ent"]))
        self.assertEqual(D.select({"ctrl": 2, "long": 6, "gamma": 6, "ent": 5}, m)[0], "long")
        self.assertEqual(D.select({"ctrl": 4, "long": 6, "gamma": 7, "ent": 8}, m), ("ent", ["gamma", "ent"]))
        self.assertEqual(D.select({"ctrl": 5, "long": 7, "gamma": 7, "ent": 7}, m), (None, []))
        self.assertEqual(D.select({"ctrl": 0, "long": 5, "gamma": 5, "ent": 5}, m), (None, []))
        low = dict(m, long=0.4)
        self.assertEqual(D.select({"ctrl": 1, "long": 8, "gamma": 6, "ent": 0}, low)[0], "gamma")

    def test_learned(self):
        self.assertTrue(D.learned({"target": 0.10, "value": 0.01}))
        self.assertFalse(D.learned({"target": 0.09, "value": 2.0}))
        self.assertFalse(D.learned({"target": 0.6, "value": 0.0}))
        self.assertFalse(D.learned({"target": None, "value": 1.0}))

    def test_not_frozen_yet_means_no_confirmation(self):
        if D.SELECTED is None:
            self.assertNotIn("confirm", D.conds())
        else:
            self.assertIn(D.SELECTED, D.LEVERS)
            self.assertEqual(D.conds()["confirm"]["seeds"], D.CONF_SEEDS)

    def test_no_operator_variables(self):
        for mod in (A, D):
            src = inspect.getsource(mod).lower()
            for word in ("operator_", "shutdown_", "host_", "kill", "terminate("):
                self.assertNotIn(word, src)


if __name__ == "__main__":
    unittest.main()
