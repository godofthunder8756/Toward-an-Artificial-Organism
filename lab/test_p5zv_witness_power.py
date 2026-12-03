import unittest

import numpy as np

import run_p5zv_witness_power as study


class WitnessPowerTests(unittest.TestCase):
    def test_exact_scale_compensation_without_noise(self):
        v = np.array([[1., -2.], [.5, 1.]])
        np.testing.assert_allclose(study.fade(v, v, 16, True), v)

    def test_compensation_amplifies_fixed_sensor_noise(self):
        v = np.array([[1., -2.]])
        error = np.array([[.01, -.03]])
        state = study.fade(v, v + error, 16, True)
        np.testing.assert_allclose(state - v, error / (.75 ** 16))

    def test_rescue_restores_the_original_two_values(self):
        v = np.array([[1., -2.], [.5, 1.]])
        noisy = v + .02
        states = study.variants(v, noisy, np.eye(3)[:, :2])
        np.testing.assert_array_equal(states["RESCUE"], states["POWER"])


if __name__ == "__main__":
    unittest.main()
