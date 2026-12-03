import unittest

import numpy as np

from run_p5zk_stable import stable_scores


class StableRoutingTests(unittest.TestCase):
    def test_scores_are_invariant_to_row_groups(self):
        rng = np.random.default_rng(12)
        h = rng.uniform(-1, 1, size=(79, 24)).astype(np.float32)
        w = rng.normal(size=(48, 48))
        w[:, 13] = w[:, 12] + 1e-16
        rules = {"center": rng.normal(size=48), "scale": rng.uniform(.1, 2, size=48),
                 "weights": w, "mean": np.zeros(48)}
        grouped = np.concatenate([stable_scores(g, rules) for g in np.array_split(h, 13)])
        np.testing.assert_array_equal(grouped, stable_scores(h, rules))


if __name__ == "__main__":
    unittest.main()
