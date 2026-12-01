import unittest
import copy

import numpy as np
import torch

from trackc_swap.accumulate import advantages, bayes, episode, evaluate, observations
from trackc_swap.env import A_REP0, A_REP1
from trackc_swap.selfeval import PlainAgent
from run_p5h_accumulate import SEEDS, score, report


class AccumulationTests(unittest.TestCase):
    def setUp(self):
        torch.set_num_threads(1)

    def test_boundary_return(self):
        rewards = torch.tensor([[1.], [2.]])
        values = torch.zeros_like(rewards)
        _, returns = advantages(rewards, values, torch.zeros(1), .5, 1.)
        torch.testing.assert_close(returns, torch.tensor([[2.], [2.]]))
        _, mid = advantages(rewards, values, torch.tensor([4.]), .5, 1.)
        torch.testing.assert_close(mid, torch.tensor([[3.], [4.]]))

    def test_bayes_ties_and_window(self):
        x = np.array([[1], [0], [0], [1]])
        np.testing.assert_allclose(bayes(x, np.array([1]))["by_step"], [1, .5, 0, .5])
        np.testing.assert_allclose(bayes(x, np.array([1]), 1)["by_step"], [1, 0, 0, 1])
        self.assertEqual(bayes(x, np.array([1])), bayes(1-x, np.array([0])))

    def test_balanced_independent_reproducible_episodes(self):
        x, z = episode(np.random.default_rng(4), 1000, 100, True)
        xx, zz = episode(np.random.default_rng(4), 1000, 100, True)
        np.testing.assert_array_equal(x, xx); np.testing.assert_array_equal(z, zz)
        self.assertEqual(int(z.sum()), 500)
        self.assertAlmostEqual(float(x[:, z == 0].mean()), .4, delta=.01)
        self.assertAlmostEqual(float(x[:, z == 1].mean()), .6, delta=.01)

    def test_reset_equals_independent_single_steps(self):
        torch.manual_seed(4)
        agent = PlainAgent()
        x, z = episode(np.random.default_rng(5), 20, 8, True)
        out = evaluate(agent, x, z, True)
        with torch.no_grad():
            expected = []
            for row in x:
                logits, _, _ = agent.step(observations(row), agent.init_state(len(z)))
                expected.append((logits[:, [A_REP0, A_REP1]].argmax(1).numpy() == z).mean())
        np.testing.assert_allclose(out["by_step"], expected)
        self.assertEqual(out, evaluate(agent, x, z, True))

    def test_only_sample_observed(self):
        obs = observations(np.array([0, 1]))
        self.assertEqual(obs[:, 1:].count_nonzero().item(), 0)
        torch.testing.assert_close(obs[:, 0], torch.tensor([-1., 1.]))

    def test_scorer_validity_and_gate(self):
        metrics = {arm: {"late": value, "early": value, "all": value, "by_step": [value]}
                   for arm, value in {"CARRY": .8, "RESET": .6, "CARRY_RESET_EVAL": .6,
                                      "BAYES": .95, "WINDOW10": .75}.items()}
        raw = {"runs": [{"seed": seed, "metrics": copy.deepcopy(metrics)} for seed in SEEDS]}
        self.assertEqual(score(raw)["status"], "DISCOVERY_QUALIFIES")
        self.assertEqual(report(score(raw)), report(score(copy.deepcopy(raw))))
        bad = copy.deepcopy(raw)
        for run in bad["runs"]:
            run["metrics"]["CARRY"]["late"] = .62
        self.assertEqual(score(bad)["status"], "NOT_DEMONSTRATED_AT_THIS_BUDGET")
        bad = copy.deepcopy(raw)
        bad["runs"][0]["metrics"]["BAYES"]["late"] = .85
        self.assertEqual(score(bad)["status"], "UNDETERMINED")
        bad = copy.deepcopy(raw)
        for run in bad["runs"][:3]:
            run["metrics"]["RESET"]["late"] = .5
        self.assertEqual(score(bad)["status"], "UNDETERMINED")
        bad = copy.deepcopy(raw)
        bad["runs"][0]["metrics"]["CARRY"]["by_step"][0] = float("nan")
        self.assertEqual(score(bad)["status"], "UNDETERMINED")
        self.assertEqual(score({"runs": raw["runs"][:2]})["status"], "INCOMPLETE")


if __name__ == "__main__":
    unittest.main()
