import unittest

import numpy as np
import torch

import run_p5w_independent as paired


class IndependentOutcomeTests(unittest.TestCase):
    def test_action_rows_use_stable_uniform_noise(self):
        first = torch.tensor([[.4, .6], [1., 0.], [.8, .2]])
        second = first.clone()
        second[1] = torch.tensor([0., 1.])
        got = [paired.categorical(x, 1, generator=torch.Generator().manual_seed(12)) for x in (first, second)]
        self.assertEqual((got[0] != got[1]).flatten().tolist(), [False, True, False])

    def test_payoff_replay_checks_each_slot(self):
        a = np.arange(12) % 3
        state = np.ones((len(a), 24), dtype=np.float32)
        keep = np.arange(24)[None, :] >= np.repeat([0, 6, 12, 18], 3)[:, None]
        common = {"before": state, "after": state, "keep": keep, "batch": a,
                  "restore_group": a, "choice": np.zeros(len(a), dtype=bool)}
        traces = {r: common | {"payoff": np.tile([j, 0], (len(a), 1))}
                  for j, r in enumerate(paired.allocation.ROUTES)}
        traces["RANDOM"] = common | {"action": a, "payoff": np.column_stack((a, a * 0))}
        self.assertTrue(paired.outcomes(traces)["replay"])
        traces["RANDOM"]["payoff"][0] = [-1, 1]
        result = paired.outcomes(traces)
        self.assertFalse(result["replay"])
        self.assertNotIn("weighted_ceiling", result)


if __name__ == "__main__":
    unittest.main()
