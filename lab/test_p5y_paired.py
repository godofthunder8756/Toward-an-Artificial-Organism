import unittest

import numpy as np

import run_p5v_allocation as allocation
from run_p5y_paired import fit


class PairedMaintenanceTests(unittest.TestCase):
    def test_fit_cancels_common_return_and_charges_route_cost(self):
        rng = np.random.default_rng(0)
        n = 400
        before = rng.normal(size=(n, 24)).astype(np.float32)
        count = np.repeat(allocation.COUNTS, n // 4)
        keep = np.arange(24)[None, :] < (24 - count[:, None])
        source = {"before": before, "keep": keep}
        effect = 2 * before[:, 0]
        common = rng.normal(size=n) * 1000
        traces = {arm: source | {"payoff": (common + delta).reshape(n, 1)}
                  for arm, delta in zip(allocation.ROUTES, (0., effect, -effect))}
        rule = fit(traces)
        for i, c in enumerate(allocation.COUNTS):
            mean = effect[count == c].mean(dtype=np.float64)
            np.testing.assert_allclose(rule["mean"][i], (0, mean - .01, -mean - .03), atol=1e-8)
        inputs = np.zeros((2, 24), dtype=np.float32)
        inputs[:, 0] = (2., -2.)
        actions = allocation.decisions("FULL", inputs, np.ones_like(inputs, dtype=bool), rule, None)
        np.testing.assert_array_equal(actions, [1, 2])


if __name__ == "__main__":
    unittest.main()
