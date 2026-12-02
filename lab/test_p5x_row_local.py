import unittest

import numpy as np

from run_p5x_row_local import Interoception, RowLocalWorld
from trackc_swap.env import WorldConfig


class RowLocalRandomnessTests(unittest.TestCase):
    def world(self):
        world = RowLocalWorld(4, WorldConfig(horizon=80), np.random.SeedSequence([27, 28, 29]))
        world.reset()
        return world

    def test_repeated_observation_reuses_noise(self):
        world = self.world()
        sampler = Interoception(world)
        initial = sampler.normal(0., 1., world.n)
        np.testing.assert_array_equal(initial, sampler.normal(0., 1., world.n))
        world.t += 1
        self.assertFalse(np.array_equal(initial, sampler.normal(0., 1., world.n)))

    def test_food_respawn_is_independent_of_other_lives(self):
        first, second = self.world(), self.world()
        first.running = second.running = True
        first._place(0, np.array([True, False, False, False]))
        second._place(0, np.ones(second.n, dtype=bool))
        self.assertEqual((first.fx[0, 0], first.fy[0, 0]), (second.fx[0, 0], second.fy[0, 0]))


if __name__ == "__main__":
    unittest.main()
