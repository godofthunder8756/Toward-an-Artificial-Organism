"""Check donor integrity and live report routing."""

import unittest

import numpy as np

from run_p5r_consumers import ConsumerWorld, matched_donors, use_gate
from trackc_swap.env import A_REP0, A_REP1, A_STAY, WorldConfig


class LiveConsumerTests(unittest.TestCase):
    def test_donor_selection_uses_complete_suffix(self):
        pool = np.arange(12, dtype=float)[:, None]
        idx, distance = matched_donors(np.array([[0.], [11.]]), pool, np.array([0., .9]))
        np.testing.assert_array_equal(idx, [0, 4])
        np.testing.assert_array_equal(distance, [0, 7])

    def test_only_report_swap_changes_gate_input(self):
        own = np.zeros((2, 24))
        donated = np.ones((2, 24))
        raw = np.zeros((2, 8, 5))
        action = np.array([1, 0])
        params = {"shared": (np.zeros(35), np.ones(35), np.ones(35), 0.)}
        normal = use_gate("SHARED", own, own, raw, donated, action, params)
        repair_only = use_gate("SWAP_REPAIR", own, own, raw, donated, action, params)
        report_only = use_gate("SWAP_REPORT", own, own, raw, donated, action, params)
        np.testing.assert_array_equal(normal, repair_only)
        self.assertTrue(np.all(report_only > normal))

    def test_acceptance_applies_to_clear_target_slot_only(self):
        world = ConsumerWorld(3, WorldConfig(), np.random.SeedSequence(4))
        world.t = 1
        world.probe[1] = True
        world.active[:] = True
        world.unclear[:] = [0, 0, 1]
        world.original_slots[1] = 11
        world.gate_on = True
        world.candidate[:] = A_REP1
        world.accept[:] = [True, False, False]
        world.target[1] = 1
        world.step(np.array([A_REP0, A_REP0, A_REP0]))
        np.testing.assert_array_equal(world.gate_seen, [1, 1, 0])
        np.testing.assert_array_equal(world.return_window[:, 1], [1, 0, -4])


if __name__ == "__main__":
    unittest.main()
