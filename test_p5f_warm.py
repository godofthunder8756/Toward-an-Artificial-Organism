"""Tests for P5f (trackc_swap/life_warm.py, run_p5f_warm.py)."""
import dataclasses
import io
import json
import os
import tempfile
import unittest
from dataclasses import asdict

import torch

import run_p5a_lifetime as P5
import run_p5c_lifetime as P5C
import run_p5f_warm as F
from run_trackc_paid import PAY, WEAR
from trackc_swap import life_warm as W
from trackc_swap import lifetime as L
from trackc_swap.boundary import ZLifeRunner
from trackc_swap.env import WorldConfig
from trackc_swap.factorial import state_to_bytes
from trackc_swap.train import TrainConfig


def _tc(**kw):
    return dataclasses.replace(TrainConfig(), n_envs=8, gamma=0.998, **kw)


def _start(arm, seed=3):
    r = ZLifeRunner(arm, seed, WorldConfig(wear=WEAR), _tc(), pay=PAY[1])
    return state_to_bytes(r.agent.state_dict())


def _cont(run, start, **kw):
    return W.continue_arm((5, run, asdict(WorldConfig(wear=WEAR)), asdict(_tc(**kw)), 10, PAY[1], True, start))


class TestContinuation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.a, cls.b = _start("RESET", 3), _start("LIFE", 4)

    def test_warm_and_long_differ_only_in_their_start(self):
        warm, long_ = _cont("LIFE_warm", self.a), _cont("LIFE_long", self.a)
        self.assertEqual(warm["weights"], long_["weights"])          # same arm, tag and streams
        self.assertEqual(warm["curve"], long_["curve"])
        self.assertNotEqual(_cont("LIFE_long", self.b)["weights"], warm["weights"])

    def test_runner_arm_follows_the_run(self):
        self.assertEqual(_cont("LIFE_warm", self.a)["arm"], "LIFE")
        self.assertEqual(_cont("RESET", self.a)["arm"], "RESET")
        self.assertNotEqual(_cont("RESET", self.a)["weights"], _cont("LIFE_warm", self.a)["weights"])

    def test_stage_b_settings(self):
        r = _cont("RESET", self.a)
        self.assertEqual((r["tag_offset"], r["zero_boundary"], r["gamma"], r["iters"]), (W.CONT_OFFSET, True, 0.998, 10))
        self.assertEqual(r["n_zeroed"], 1)                            # 10 rollouts of 50 steps: one lifetime
        sd = torch.load(io.BytesIO(r["weights"]), weights_only=False)
        self.assertEqual(set(sd), set(torch.load(io.BytesIO(self.a), weights_only=False)))


class TestDesign(unittest.TestCase):
    def test_runs_and_starts(self):
        self.assertEqual(W.RUNS["LIFE_warm"], ("LIFE", "RESET"))
        self.assertEqual(W.RUNS["LIFE_long"], ("LIFE", "LIFE"))
        self.assertEqual(W.RUNS["LIFE_warm_ent"], ("LIFE", "RESET"))
        self.assertEqual(W.RUNS["RESET"], ("RESET", "RESET"))
        self.assertEqual(W.RUNS["SUPPLIED"], ("SUPPLIED", "SUPPLIED"))

    def test_lever_and_config(self):
        self.assertEqual(F.tc2_of("LIFE_warm_ent").ent_coef, 0.03)
        for run in ("RESET", "SUPPLIED", "LIFE_warm", "LIFE_long"):
            tc = F.tc2_of(run)
            self.assertEqual((tc.ent_coef, tc.gamma), (0.01, 0.998))
            self.assertEqual(dataclasses.replace(tc, gamma=TrainConfig().gamma), TrainConfig())

    def test_job_loads_the_stage_a_start(self):
        for run in ("RESET", "SUPPLIED", "LIFE_warm", "LIFE_long"):
            j = F.job_b("discovery", 5003, run)
            with open(os.path.join(F.S1_WDIR, f"seed5003_{W.RUNS[run][1]}_{P5.ITERS}.pt"), "rb") as fh:
                self.assertEqual(j[7], fh.read())
            self.assertEqual((j[0], j[1], j[4], j[6]), (5003, run, P5.ITERS, True))

    def test_stage_a_is_s1_as_recorded(self):
        self.assertEqual(F.check_s1(), 24)

    def test_seed_sets_and_freeze_guard(self):
        self.assertEqual(F.DISC_SEEDS, list(range(5000, 5008)))
        self.assertEqual(F.CONF_SEEDS, list(range(5100, 5128)))
        self.assertIsNone(F.SELECTED)
        with self.assertRaises(SystemExit):
            F.stage_b_runs("confirm")
        self.assertFalse(os.path.exists(os.path.join(F.OUT, "stageA_confirm")))
        self.assertEqual(F.STAGE_B["discovery"], ("RESET", "SUPPLIED", "LIFE_warm", "LIFE_long"))

    def test_rule_is_p5cs_with_long_as_control(self):
        rooms = {v: (0.02, 7) for v in ("ctrl", "warm", "long", "warm_ent")}
        self.assertEqual(P5C.select({"ctrl": 1, "warm": 6}, rooms, ("warm",))[0], "warm")
        self.assertIsNone(P5C.select({"ctrl": 4, "warm": 6}, rooms, ("warm",))[0])     # needs control + 3
        self.assertIsNone(P5C.select({"ctrl": 1, "warm": 6}, {"warm": (0.005, 7)}, ("warm",))[0])

    def test_score_is_p5cs(self):
        with open("p5c_lifetime/discovery_ent/raw.json") as fh:
            d = json.load(fh)
        self.assertEqual(F.score(d["raw"], d["meta"]), P5C.score(d["raw"], d["meta"]))

    def test_assemble_layout(self):
        with tempfile.TemporaryDirectory() as td:
            old = F.OUT
            F.OUT = td
            try:
                b = os.path.join(td, "b")
                os.makedirs(os.path.join(b, "weights"))
                os.makedirs(os.path.join(b, "partial"))
                for run in ("RESET", "SUPPLIED", "LIFE_warm"):
                    with open(os.path.join(b, "weights", f"seed1_{run}.pt"), "w") as fh:
                        fh.write(run)
                    open(os.path.join(b, "partial", f"seed1_{run}.json"), "w").close()
                wdir = F.assemble("x", "LIFE_warm", [1], b)
                for a, run in (("LIFE", "LIFE_warm"), ("RESET", "RESET"), ("SUPPLIED", "SUPPLIED")):
                    with open(os.path.join(wdir, f"seed1_{a}_{P5.ITERS}.pt")) as fh:
                        self.assertEqual(fh.read(), run)
            finally:
                F.OUT = old

    def test_train_records_are_per_seed_with_stage_a(self):
        """The scorer reads phase 1 from one record per seed (fix after the design commit)."""
        seeds = F.DISC_SEEDS
        recs = F.load_train("warm", "warm", seeds, os.path.join(F.OUT, "stageB_discovery"))
        self.assertEqual([r["seed"] for r in recs], seeds)
        for r in recs:
            self.assertIn("clear_correct", r["phase1"])
            self.assertEqual(set(r["stageB"]), {"RESET", "SUPPLIED", "LIFE_warm"})
            self.assertTrue(all(b["seed"] == r["seed"] and b["run"] == k for k, b in r["stageB"].items()))
        with open("s1_boundary/p5a_zg/raw.json") as fh:
            s1 = json.load(fh)["raw"]
        self.assertEqual([r["phase1"] for r in recs], [r["phase1"] for r in s1["train"]])
        # P5c's scorer runs on these records (S1's evaluation stands in for the stage-B one here)
        F.score({"train": recs, "eval": s1["eval"]}, {"cond": "disc_warm", "variant": "warm"})

    def test_sources_pin_the_protocol_and_earlier_modules(self):
        for p in ("P5F_WARM_PROTOCOL.md", "trackc_swap/life_warm.py", "run_p5c_lifetime.py",
                  "trackc_swap/lifetime.py", "P5A_LIFETIME_PROTOCOL.md"):
            self.assertIn(p, F.SOURCES)


if __name__ == "__main__":
    unittest.main()
