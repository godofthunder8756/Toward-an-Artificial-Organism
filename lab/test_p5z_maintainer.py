import unittest

import numpy as np

import run_p5z_maintainer as m


class MaintainerTests(unittest.TestCase):
    def test_budget_maintains_only_connected_coordinates(self):
        h = np.ones((2, m.WIDTH), dtype=np.float32)
        maps = np.array([0, 2])
        end, _, work = m.wear(h, maps, maps, "FULL")
        np.testing.assert_array_equal(work, m.CONNECTIONS * m.TICKS)
        for i, start in enumerate((0, 12)):
            active = np.arange(m.WIDTH) // m.CONNECTIONS == maps[i]
            np.testing.assert_array_equal(end[i, active], 1)
            np.testing.assert_allclose(end[i, ~active], m.DECAY ** m.TICKS)
            self.assertEqual(np.flatnonzero(active)[0], start)
        halted, _, work = m.wear(h, maps, maps, "HALT")
        np.testing.assert_array_equal(work, 0)
        np.testing.assert_allclose(halted, m.DECAY ** m.TICKS)

    def test_pulse_keeps_first_tick_and_changes_late_state(self):
        h = np.ones((1, m.WIDTH), dtype=np.float32)
        end, first, work = m.wear(h, np.array([0]), np.array([0]), "FULL")
        pulse, pulse_first, pulse_work = m.wear(h, np.array([0]), np.array([1]), "PULSE")
        np.testing.assert_array_equal(first, pulse_first)
        np.testing.assert_array_equal(work, pulse_work)
        self.assertGreater(np.square(pulse - end).mean(), .1)

    def test_donor_and_rescue_separate_proposal_from_connections(self):
        rng = np.random.default_rng(8)
        h = rng.uniform(-1, 1, size=(512, m.WIDTH)).astype(np.float32)
        y = np.column_stack((h[:, 0], -h[:, 0], np.ones(len(h)), np.ones(len(h))))
        rules = m.fit(h, y)
        own = np.zeros((2, m.WIDTH), dtype=np.float32)
        own[:, 0] = [-1., 1.]
        donor = own[::-1]
        plan, install, last = m.connectivity("RESCUE", own, rules, donor, m.route(own, rules))
        np.testing.assert_array_equal(plan, [1, 0])
        np.testing.assert_array_equal(install, [0, 1])
        np.testing.assert_array_equal(last, install)

    def test_yoke_permutation_preserves_every_route_count(self):
        idx = m.donors(6300, 1200, 128)
        np.testing.assert_array_equal(np.sort(idx), np.arange(128))
        self.assertTrue(np.all(idx != np.arange(128)))


if __name__ == "__main__":
    unittest.main()
