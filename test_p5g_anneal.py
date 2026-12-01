"""Tests for P5g (trackc_swap/life_anneal.py, run_p5g_anneal.py)."""
import dataclasses
import io
import json
import os
import shutil
import tempfile
import unittest
from dataclasses import asdict

import torch

import run_p5a_lifetime as P5
import run_p5c_lifetime as P5C
import run_p5f_warm as F
import run_p5g_anneal as G
from run_trackc_paid import PAY, WEAR
from trackc_swap import life_anneal as A
from trackc_swap import life_warm as W
from trackc_swap.boundary import ZLifeRunner
from trackc_swap.env import WorldConfig
from trackc_swap.factorial import state_to_bytes
from trackc_swap.train import TrainConfig


def _tc(**kw):
    return dataclasses.replace(TrainConfig(), n_envs=8, gamma=0.998, **kw)


def _base():
    return ZLifeRunner("LIFE", 3, WorldConfig(wear=WEAR), _tc(), pay=PAY[1]).agent.state_dict()


def _run(r, p, n=20):
    curve = []
    for _ in range(n):
        if p is not None:
            r.p_reset = p
        r.rollout(None, learn=True)
        st = r.end_episode_if_due()
        if st is not None:
            curve.append(st)
    return curve, r.agent.state_dict()


def _pair(arm, p, base, tag=777):
    a = A.make_runner(3, WorldConfig(wear=WEAR), _tc(), PAY[1], world_tag=tag)
    b = ZLifeRunner(arm, 3, WorldConfig(wear=WEAR), _tc(), pay=PAY[1], world_tag=tag)
    for r in (a, b):
        r.agent.load_state_dict(base)
        r.world.early_on = True
    return a, _run(a, p), _run(b, None)


class TestAnneal(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = _base()

    def _same(self, x, y):
        self.assertEqual(x[0], y[0])
        self.assertTrue(all(torch.equal(x[1][k], y[1][k]) for k in x[1]))

    def test_p1_is_reset(self):
        """At p = 1 the annealed LIFE runner is RESET's runner, bit for bit (same world streams)."""
        a, x, y = _pair("RESET", 1.0, self.base)
        self._same(x, y)
        self.assertEqual(a.n_resets, a.n_cues)
        self.assertGreater(a.n_cues, 0)

    def test_p0_is_life(self):
        """At p = 0 it is LIFE's runner, bit for bit, and makes no draw."""
        a, x, y = _pair("LIFE", 0.0, self.base)
        self._same(x, y)
        self.assertEqual((a.n_cues, a.n_resets), (0, 0))
        self.assertEqual(a.n_zeroed, 2)                 # zero continuation still applies

    def test_intermediate_p_resets_that_share(self):
        a = A.make_runner(3, WorldConfig(wear=WEAR), _tc(), PAY[1], world_tag=777)
        a.agent.load_state_dict(self.base)
        _run(a, 0.5, 40)
        self.assertGreater(a.n_cues, 1000)
        self.assertAlmostEqual(a.n_resets / a.n_cues, 0.5, delta=0.05)

    def test_reset_draws_do_not_move_the_world_streams(self):
        """The draws come from their own generator: the world's draws match LIFE's at any p."""
        a = A.make_runner(3, WorldConfig(wear=WEAR), _tc(), PAY[1], world_tag=777)
        b = ZLifeRunner("LIFE", 3, WorldConfig(wear=WEAR), _tc(), pay=PAY[1], world_tag=777)
        self.assertEqual(a.gen.initial_seed(), b.gen.initial_seed())
        self.assertEqual(a.gen_dmg.initial_seed(), b.gen_dmg.initial_seed())
        self.assertNotIn(a.gen_reset.initial_seed(), (a.gen.initial_seed(), a.gen_dmg.initial_seed()))

    def test_schedule(self):
        self.assertEqual(A.schedule(0, 2400), 1.0)
        self.assertEqual(A.schedule(1200, 2400), 0.5)
        self.assertEqual(A.schedule(2400, 2400), 0.0)
        self.assertEqual(A.schedule(3599, 2400), 0.0)
        self.assertEqual(A.schedule(5, 0), 0.0)

    def test_continue_anneal(self):
        start = state_to_bytes(self.base)
        job = (5, "LIFE_anneal", asdict(WorldConfig(wear=WEAR)), asdict(_tc()), 20, PAY[1], True, start, 10)
        r = A.continue_anneal(job)
        self.assertEqual((r["arm"], r["anneal"], r["tag_offset"], r["zero_boundary"]), ("LIFE", 10, W.CONT_OFFSET, True))
        self.assertEqual([c["p_reset"] for c in r["curve"]], [0.55, 0.0])     # mean p over each lifetime's updates
        self.assertGreater(r["n_resets"], 0)
        self.assertLess(r["n_resets"], r["n_cues"])
        # at anneal 0 it is P5f's LIFE_warm continuation, bit for bit
        r0 = A.continue_anneal(job[:8] + (0,))
        w = W.continue_arm(job[:8][:1] + ("LIFE_warm",) + job[2:8])
        self.assertEqual(r0["weights"], w["weights"])
        self.assertEqual([{k: v for k, v in c.items() if k != "p_reset"} for c in r0["curve"]], w["curve"])


class TestDesign(unittest.TestCase):
    def test_levers(self):
        self.assertEqual(G.LEVERS, {"anneal": ("LIFE_anneal", 2400), "anneal_slow": ("LIFE_anneal_slow", 3300)})
        self.assertEqual((G.V1_LEVERS, G.V2_LEVER, G.CONTROL), (("anneal",), "anneal_slow", "long"))
        self.assertEqual((G.tc2().gamma, G.tc2().ent_coef), (0.998, 0.01))

    def test_jobs(self):
        j = G.job_b("discovery", 5003, "LIFE_anneal")
        with open(os.path.join(F.S1_WDIR, f"seed5003_RESET_{P5.ITERS}.pt"), "rb") as fh:
            self.assertEqual(j[1][7], fh.read())          # LIFE starts from RESET's stage A
        self.assertEqual((j[0], j[1][0], j[1][1], j[1][4], j[1][6], j[1][8]), ("anneal", 5003, "LIFE_anneal",
                                                                             P5.ITERS, True, 2400))
        self.assertEqual(G.job_b("discovery_v2", 5003, "LIFE_anneal_slow")[1][8], 3300)
        self.assertEqual(G.stage_b_runs("discovery"), ("LIFE_anneal",))
        self.assertEqual(G.stage_b_runs("discovery_v2"), ("LIFE_anneal_slow",))

    def test_inputs_are_as_recorded(self):
        self.assertEqual(G.check_inputs(), (24, 50))

    def test_seed_sets_and_freeze_guard(self):
        self.assertEqual(G.DISC_SEEDS, list(range(5000, 5008)))
        self.assertEqual(G.CONF_SEEDS, list(range(5100, 5128)))
        self.assertIsNone(G.SELECTED)
        for f in (lambda: G.stage_b_runs("confirm"), lambda: G.dirs_of("confirm"), lambda: G.train_a(1)):
            with self.assertRaises(SystemExit):
                f()
        self.assertFalse(os.path.exists(os.path.join(G.OUT, "stageA_confirm")))

    def test_control_is_p5fs_long(self):
        self.assertEqual(G._res(os.path.join(G.P5F_CONTROL, "scores.json"))["life_ok"], 0)

    def test_rule_is_p5cs(self):
        rooms = {v: (0.02, 7) for v in ("ctrl", "anneal")}
        self.assertEqual(P5C.select({"ctrl": 0, "anneal": 6}, rooms, ("anneal",))[0], "anneal")
        self.assertIsNone(P5C.select({"ctrl": 0, "anneal": 5}, rooms, ("anneal",))[0])

    def test_score_is_p5cs(self):
        with open("p5f_warm/discovery_warm/raw.json") as fh:
            d = json.load(fh)
        self.assertEqual(G.score(d["raw"], d["meta"]), P5C.score(d["raw"], d["meta"]))

    def test_assemble_and_train_records(self):
        """Discovery: LIFE from P5g's stage B, RESET and SUPPLIED from P5f's; one record per seed with stage A."""
        with tempfile.TemporaryDirectory() as td:
            old = G.OUT
            G.OUT = td
            try:
                b = os.path.join(td, "stageB_discovery")
                os.makedirs(os.path.join(b, "weights"))
                os.makedirs(os.path.join(b, "partial"))
                for s in G.DISC_SEEDS:      # stand-ins: P5f's LIFE_warm files under P5g's LIFE run name
                    shutil.copyfile(os.path.join(G.P5F_B, "weights", f"seed{s}_LIFE_warm.pt"),
                                    os.path.join(b, "weights", f"seed{s}_LIFE_anneal.pt"))
                    with open(os.path.join(G.P5F_B, "partial", f"seed{s}_LIFE_warm.json")) as fh:
                        rec = json.load(fh)
                    rec["run"] = "LIFE_anneal"
                    with open(os.path.join(b, "partial", f"seed{s}_LIFE_anneal.json"), "w") as fh:
                        json.dump(rec, fh)
                wdir = G.assemble("anneal")
                for a, src in (("LIFE", os.path.join(G.P5F_B, "weights", "seed5002_LIFE_warm.pt")),
                               ("RESET", os.path.join(G.P5F_B, "weights", "seed5002_RESET.pt")),
                               ("SUPPLIED", os.path.join(G.P5F_B, "weights", "seed5002_SUPPLIED.pt"))):
                    self.assertEqual(G._sha_file(os.path.join(wdir, f"seed5002_{a}_{P5.ITERS}.pt")), G._sha_file(src))
                recs = G.load_train("anneal")
                self.assertEqual([r["seed"] for r in recs], G.DISC_SEEDS)
                for r in recs:
                    self.assertIn("clear_correct", r["phase1"])
                    self.assertEqual(set(r["stageB"]), {"RESET", "SUPPLIED", "LIFE_anneal"})
            finally:
                G.OUT = old

    def test_sources_pin_the_protocol_and_earlier_modules(self):
        for p in ("P5G_ANNEAL_PROTOCOL.md", "trackc_swap/life_anneal.py", "run_p5f_warm.py", "P5F_WARM_PROTOCOL.md",
                  "trackc_swap/life_warm.py", "run_p5c_lifetime.py", "trackc_swap/lifetime.py"):
            self.assertIn(p, G.SOURCES)


if __name__ == "__main__":
    unittest.main()
