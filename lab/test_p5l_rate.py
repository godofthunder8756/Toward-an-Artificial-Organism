"""Small fixtures only; no full P5l training/evaluation before design commit."""
from dataclasses import asdict
import unittest

import numpy as np
import torch

from run_p5l_rate import SEEDS, score
from trackc_swap.rate_learn import (PC, Config, baselines, evaluate, evaluation_table,
                                  expected_brier, observations,
                                  permuted_prefix_brier, predict, sample_batch)
from trackc_swap.rate_room import certificate
from trackc_swap.selfeval import PlainAgent


class ConstantDraws:
    """Force class1, clear, conflict, detection and ageing for timing checks."""
    def integers(self, low, high, n):
        return np.ones(n, dtype=np.int64)

    def random(self, n):
        return np.zeros(n)


class RateLearningTests(unittest.TestCase):
    def setUp(self):
        torch.set_num_threads(1)

    def test_world_timing_and_repair(self):
        history, target, trace = sample_batch(ConstantDraws(), 2, True)
        np.testing.assert_array_equal(history, np.ones((2, 8)))
        np.testing.assert_array_equal(trace["wear_before"][:, 0], [0, 1, 2, 3, 4, 4, 0, 1])
        np.testing.assert_array_equal(trace["target_wear"], [2, 2])
        np.testing.assert_array_equal(target, [1, 1])
        self.assertTrue(0 < PC[0] < PC[-1] < 1)

    def test_only_permitted_observations_and_clocks(self):
        x = np.array([[0, 1, 2, 0, 1, 2, 1, 0]])
        obs = observations(x)
        self.assertEqual(tuple(obs.shape[:2]), (9, 1))
        self.assertEqual(obs[:, :, 6:].count_nonzero().item(), 0)
        self.assertEqual(obs[6, 0, 3].item(), 1)
        self.assertEqual(obs[6, 0, :3].count_nonzero().item(), 0)
        torch.testing.assert_close(obs[:, 0, 4], torch.arange(1, 10) / 9)
        torch.testing.assert_close(obs[:, 0, 5], torch.tensor([1, 2, 3, 4, 5, 6, 0, 1, 2]) / 6)

    def test_reset_removes_prefix_exactly(self):
        torch.manual_seed(71)
        agent = PlainAgent()
        history = np.array([[0, 0, 0, 0, 0, 0, 1, 2], [1, 1, 1, 1, 1, 1, 1, 2]])
        with torch.no_grad():
            p = predict(agent, observations(history), True)
        self.assertEqual(p[0].item(), p[1].item())

    def test_small_eval_matches_exact_certificate(self):
        table = evaluation_table(pre=2, post=1)
        ref = baselines(table)
        exact = certificate(pre=2, post=1)
        self.assertEqual(ref["histories"], 27)
        self.assertTrue(all(ref["table_checks"].values()))
        self.assertAlmostEqual(ref["total_mass"], 1, places=14)
        self.assertAlmostEqual(ref["room"], exact["intervals"]["room"]["midpoint_float"], places=14)
        self.assertAlmostEqual(ref["full"], exact["intervals"]["full_brier"]["midpoint_float"], places=14)

    def test_sampler_reproducibility(self):
        first = sample_batch(np.random.default_rng(7100), 128)
        second = sample_batch(np.random.default_rng(7100), 128)
        for a, b in zip(first, second):
            np.testing.assert_array_equal(a, b)

    def test_in_support_prefix_permutation(self):
        table = evaluation_table(pre=2, post=1)
        ref = baselines(table)
        full_permuted = permuted_prefix_brier(table["q_full"], table)
        self.assertGreater(full_permuted, ref["full"])
        self.assertAlmostEqual(full_permuted - ref["full"], 2 * ref["room"], places=14)
        self.assertAlmostEqual(permuted_prefix_brier(table["q_suffix"], table), ref["suffix"], places=14)

    def test_generic_prediction_risk_decomposition(self):
        table = evaluation_table(pre=2, post=1)
        p = np.linspace(.03, .8, len(table["mass"]))
        risk = expected_brier(p, table)
        bayes = baselines(table)["full"]
        squared = float(np.dot(table["mass"], (p - table["q_full"]) ** 2))
        self.assertAlmostEqual(risk, bayes + squared, places=14)
        torch.manual_seed(712)
        metrics = evaluate(PlainAgent(), table, batch=13)
        self.assertLessEqual(abs(metrics["risk_decomposition_residual"]), 1e-12)

    @staticmethod
    def raw(carry=.1115, reset=.1124, erased=.1124):
        return {"config": asdict(Config()), "baselines": {"full": .11128855557334144, "suffix": .11228892718021961,
                               "room": .00100037160687817, "histories": 6561, "total_mass": 1.,
                               "table_checks": {"synthetic_valid": True}},
                "runs": [{"seed": seed, "config": asdict(Config()), "metrics": {arm: {
                    "brier": val, "permuted_prefix_brier": val + .0003, "risk_decomposition_residual": 0.} for arm, val in
                          (("CARRY", carry), ("RESET_REPAIR", reset), ("CARRY_ERASED", erased))}}
                         for seed in SEEDS]}

    def test_scorer_labels(self):
        self.assertEqual(score(self.raw())["status"], "DISCOVERY_QUALIFIES")
        self.assertEqual(score(self.raw(carry=.1123))["status"], "NOT_DEMONSTRATED_AT_THIS_BUDGET")
        self.assertEqual(score(self.raw(reset=.115))["status"], "UNDETERMINED")
        raw = self.raw(); raw["runs"].pop()
        self.assertEqual(score(raw)["status"], "INCOMPLETE")
        raw = self.raw(); raw["runs"][0]["config"]["iters"] = 1000
        self.assertEqual(score(raw)["status"], "UNDETERMINED")
        self.assertEqual(score(self.raw(carry=.10))["status"], "UNDETERMINED")


if __name__ == "__main__":
    unittest.main()
