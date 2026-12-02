import unittest

import numpy as np

import run_p5z_maintainer as prior
import run_p5za_recurring as recurring


class RecurringMaintenanceTests(unittest.TestCase):
    def test_override_changes_connections_without_changing_second_proposal(self):
        h = np.zeros((2, prior.WIDTH), dtype=np.float32)
        h[:, 0] = (-1, 1)
        shape = 2 * prior.WIDTH
        weights = np.zeros((shape, prior.MAPS))
        weights[0, :2] = [1., -1.]
        router = {"center": np.zeros(shape), "scale": np.ones(shape),
                  "weights": weights, "mean": np.array([0., 0., 3., 3.])}
        rules = (router, router, np.array([2, 3]), None)
        baseline = recurring.maps("FULL", 1, h, rules)
        changed = recurring.maps("SWAP_FIRST", 1, h[::-1], rules)
        rescued = recurring.maps("RESCUE_SECOND", 1, h[::-1], rules, replacement=baseline[1])
        np.testing.assert_array_equal(changed[0], [1, 0])
        np.testing.assert_array_equal(rescued[0], changed[0])
        np.testing.assert_array_equal(rescued[1], [0, 1])
        held = recurring.maps("HOLD", 1, h, rules, first=np.array([3, 3]))
        np.testing.assert_array_equal(held[0], baseline[0])
        np.testing.assert_array_equal(held[1], [3, 3])

    def test_gate_rejects_single_consumer_mediation(self):
        result = {"first_map_flip": .1, "intermediate_mse": .002, "second_map_flip": .1,
                  "repair_flip": .05, "report_flip": .025}
        self.assertTrue(recurring.criteria(result))
        self.assertFalse(recurring.criteria(result | {"report_flip": .0249}))


if __name__ == "__main__":
    unittest.main()
