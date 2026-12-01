"""P5i immediate-credit target and fresh-seed scorer invariants."""
import unittest

import torch

from run_p5i_immediate import SEEDS, score
from trackc_swap.accumulate import advantages


class ImmediateTests(unittest.TestCase):
    def test_gamma_zero_is_immediate_advantage_and_reward_target(self):
        rewards = torch.tensor([[1., 0.], [0., 1.], [1., 1.]])
        values = torch.tensor([[2., 3.], [4., 5.], [6., 7.]], requires_grad=True)
        adv, returns = advantages(rewards, values, torch.tensor([900., -900.]), 0., .95)
        torch.testing.assert_close(adv, rewards - values.detach())
        torch.testing.assert_close(returns, rewards)
        self.assertFalse(adv.requires_grad)
        self.assertFalse(returns.requires_grad)
        changed = values.detach().clone()
        changed[1:] += 200.
        adv_changed, _ = advantages(rewards, changed, torch.zeros(2), 0., .95)
        torch.testing.assert_close(adv_changed[0], adv[0])

    @staticmethod
    def synthetic(seeds):
        values = {"CARRY": .8, "RESET": .6, "CARRY_RESET_EVAL": .6,
                  "BAYES": .95, "WINDOW10": .75}
        return {"runs": [{"seed": seed, "metrics": {
            arm: {"late": value, "early": value, "all": value, "by_step": [value]}
            for arm, value in values.items()}} for seed in seeds]}

    def test_scorer_requires_new_complete_seed_set(self):
        self.assertEqual(SEEDS, tuple(range(6900, 6908)))
        self.assertEqual(score(self.synthetic(SEEDS))["status"], "DISCOVERY_QUALIFIES")
        self.assertEqual(score(self.synthetic(range(6800, 6808)))["status"], "INCOMPLETE")
        self.assertEqual(score(self.synthetic(SEEDS[:-1]))["status"], "INCOMPLETE")
        self.assertEqual(score(self.synthetic(SEEDS[::-1]))["status"], "INCOMPLETE")


if __name__ == "__main__":
    unittest.main()
