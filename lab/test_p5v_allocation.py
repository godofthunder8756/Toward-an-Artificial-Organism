import unittest

import numpy as np

import run_p5v_allocation as allocation


class MaintenanceAllocationTests(unittest.TestCase):
    def test_masks_allow_every_registered_count(self):
        keep = allocation.masks(np.random.default_rng(1), 500)
        self.assertEqual(set((~keep).sum(axis=1)), set(allocation.COUNTS))

    def test_fit_uses_tariff_and_recovers_contextual_action_values(self):
        rng = np.random.default_rng(2)
        keep = allocation.masks(rng, 4000)
        action = rng.integers(3, size=len(keep))
        before = rng.normal(size=keep.shape).astype(np.float32)
        signed = before[:, 0] * keep[:, 0]
        payoff = np.column_stack((np.select((action == 1, action == 2), (signed, -signed)),))
        rule = allocation.fit({"keep": keep, "action": action, "before": before, "payoff": payoff})
        visible = np.ones((2, 24), dtype=bool)
        damaged = np.zeros((2, 24), dtype=np.float32)
        damaged[:, 0] = (2., -2.)
        np.testing.assert_array_equal(allocation.decisions("FULL", damaged, visible, rule, None), [1, 2])
        severity = allocation.decisions("SEVERITY", damaged, visible, rule, None)
        self.assertEqual(severity[0], severity[1])

    def test_ties_and_fixed_policies_use_tariff_order(self):
        keep = np.ones((3, 24), dtype=bool)
        damaged = np.zeros((3, 24), dtype=np.float32)
        rules = {"mean": np.zeros((4, 3))}
        np.testing.assert_array_equal(allocation.decisions("SEVERITY", damaged, keep, rules, None), 0)
        np.testing.assert_array_equal(allocation.decisions("RIDGE", damaged, keep, rules, None), 1)

    def test_shuffle_uses_conditional_route_frequencies(self):
        keep = np.ones((2, 24), dtype=bool)
        keep[1, :18] = False
        rules = {"freq": np.array([[0, 1, 0], [1, 0, 0], [1, 0, 0], [0, 0, 1]])}
        got = allocation.decisions("SHUFFLED", keep * 0., keep, rules, np.random.default_rng(3))
        np.testing.assert_array_equal(got, [1, 2])

    def test_routes_only_replace_paid_rows(self):
        damaged = np.arange(72).reshape(3, 24)
        keep = np.ones_like(damaged, dtype=bool)

        def restore(route, x, _keep, _neural, _ridge):
            return x + (1 if route == "RIDGE" else 2)

        np.testing.assert_array_equal(
            allocation.apply_routes(damaged, keep, np.array([0, 1, 2]), None, None, restore),
            damaged + np.arange(3)[:, None])


if __name__ == "__main__":
    unittest.main()
