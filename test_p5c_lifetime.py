"""Tests for P5c (trackc_swap/life_acquire.py, run_p5c_lifetime.py)."""
import dataclasses
import inspect
import json
import os
import unittest
from dataclasses import asdict

import run_p5a_lifetime as P5
import run_p5c_lifetime as C
from run_trackc_paid import PAY, WEAR
from trackc_swap import boundary as B
from trackc_swap import life_acquire as A
from trackc_swap import lifetime as L
from trackc_swap.env import WorldConfig
from trackc_swap.train import TrainConfig


def _cfg(**kw):
    wc, tc = WorldConfig(wear=WEAR), dataclasses.replace(TrainConfig(), n_envs=8, iters=5)
    return asdict(wc), asdict(tc), asdict(dataclasses.replace(tc, **kw))


def _acq(zero=True, tag_offset=0, **kw):
    wcd, tcd, tcd2 = _cfg(**kw)
    return A.run_seed_life_acq((5, wcd, tcd, tcd2, 10, PAY[1], 3, 0.0, 2, zero, tag_offset))


class TestTraining(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.old = L.CLOSED_L
        L.CLOSED_L = 10

    @classmethod
    def tearDownClass(cls):
        L.CLOSED_L = cls.old

    def test_offset_zero_reproduces_s1(self):
        wcd, tcd, tcd2 = _cfg(gamma=0.998)
        s1 = B.run_seed_life_z((5, wcd, tcd, tcd2, 10, PAY[1], 3, 0.0, 2, True))
        a = _acq(gamma=0.998)
        for arm in L.ARMS_L:
            self.assertEqual(a["weights"][f"{arm}@10"], s1["weights"][f"{arm}@10"])
        self.assertEqual(a["phase1"], s1["phase1"])
        self.assertEqual(a["n_zeroed"], s1["n_zeroed"])

    def test_control_changes_the_trajectory_only(self):
        base, ctrl = _acq(), _acq(tag_offset=C.CTRL_OFFSET)
        self.assertEqual(base["phase1"], ctrl["phase1"])
        self.assertNotEqual(base["weights"]["LIFE@10"], ctrl["weights"]["LIFE@10"])
        self.assertEqual(ctrl["tag_offset"], C.CTRL_OFFSET)

    def test_lever_and_target_reach_phase_two(self):
        e, o = _acq(ent_coef=0.03), _acq(zero=False)
        self.assertEqual(e["ent_coef"], 0.03)
        self.assertEqual(o["n_zeroed"], {a: 0 for a in L.ARMS_L})
        self.assertEqual(set(_acq()["n_zeroed"].values()), {2})          # (10 closed + 10 open) / 10 per lifetime
        self.assertNotEqual(e["weights"]["LIFE@10"], _acq()["weights"]["LIFE@10"])


class TestDesign(unittest.TestCase):
    def test_each_variant_differs_from_s1_zg_in_one_factor(self):
        zg = {"zero": True, "gamma": 0.998, "ent_coef": 0.01, "tag_offset": 0}
        for v, c in C.VARIANTS.items():
            self.assertEqual(sum(c[k] != zg[k] for k in zg), 1, v)

    def test_job_matches_variant(self):
        for v, c in C.VARIANTS.items():
            j = C.job(f"disc_{v}", 5000)
            self.assertEqual((j[3]["gamma"], j[3]["ent_coef"], j[9], j[10]),
                             (c["gamma"], c["ent_coef"], c["zero"], c["tag_offset"]))
            self.assertEqual(j[2], asdict(TrainConfig()))
            self.assertEqual(j[4], P5.ITERS)

    def test_seed_sets(self):
        self.assertEqual(C.DISC_SEEDS, list(range(5000, 5008)))
        self.assertEqual(C.CONF_SEEDS, list(range(5100, 5128)))
        self.assertFalse(os.path.exists(os.path.join(P5.OUT, "train_confirm")))

    def test_selection_rule(self):
        r = lambda m, k: (m, k)
        good, bad = r(0.02, 7), r(0.005, 7)
        lev = ("ent",)
        self.assertEqual(C.select({"ctrl": 1, "ent": 6}, {"ent": good}, lev), ("ent", ["ent"]))
        self.assertEqual(C.select({"ctrl": 4, "ent": 6}, {"ent": good}, lev), (None, []))
        self.assertEqual(C.select({"ctrl": 0, "ent": 8}, {"ent": bad}, lev), (None, []))
        self.assertEqual(C.select({"ctrl": 0, "ent": 8}, {"ent": r(0.02, 5)}, lev), (None, []))
        two = ("ent", "ent05")
        self.assertEqual(C.select({"ctrl": 0, "ent": 5, "ent05": 7}, {"ent": good, "ent05": good}, two)[0], "ent05")
        self.assertEqual(C.select({"ctrl": 0, "ent": 7, "ent05": 7}, {"ent": good, "ent05": good}, two)[0], "ent")

    def test_reference_rooms_match_s1(self):
        for k in ("p5a_z", "p5a_zg"):
            with open(f"s1_boundary/{k}/scores.json") as fh:
                s = json.load(fh)["scores"]
            got = C._room_of(C.S1_REF[k])
            self.assertAlmostEqual(got["median"], s["room"]["median"], places=12)
            self.assertEqual(got["positive"], s["room"]["positive"])

    def test_not_frozen_means_no_confirmation(self):
        if C.SELECTED is None:
            self.assertNotIn("confirm", C.conds())
        else:
            self.assertIn(C.SELECTED, C.V1_LEVERS + (C.V2_LEVER,))
            self.assertEqual(C.conds()["confirm"]["seeds"], C.CONF_SEEDS)

    def test_no_operator_variables(self):
        for mod in (A, C):
            src = inspect.getsource(mod).lower()
            for word in ("operator_", "shutdown_", "host_", "kill", "terminate("):
                self.assertNotIn(word, src)


if __name__ == "__main__":
    unittest.main()
