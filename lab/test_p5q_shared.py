"""Checks on canceled-slot encoding and equal-norm interventions."""

import unittest

import numpy as np

from run_p5q_shared import fit, intervene, original_slots, predict


class SharedTests(unittest.TestCase):
    def test_probe_slot_alignment(self):
        x = np.arange(40).reshape((1, 8, 5))
        tokens = original_slots(x)
        np.testing.assert_array_equal(tokens[:, :6, :5], x[:, :6])
        np.testing.assert_array_equal(tokens[:, 7:9, :5], x[:, 6:])
        np.testing.assert_array_equal(tokens[0, 6], [0, 0, 0, 0, 0, 0, 1])
        self.assertFalse(tokens[:, 9:].any())

    def test_projection_and_random_magnitude(self):
        h = np.random.default_rng(1).normal(size=(15, 24))
        u = np.arange(24, dtype=float)
        u /= np.linalg.norm(u)
        target, sham = intervene(h[6:], h[:6], u, 4)
        np.testing.assert_allclose(target @ u, (h[:6] @ u).mean())
        delta = np.linalg.norm(target - h[6:], axis=1)
        np.testing.assert_allclose(np.linalg.norm(sham - h[None, 6:], axis=2),
                                   np.broadcast_to(delta, (16, len(delta))))

    def test_fitted_classifier(self):
        x = np.arange(20, dtype=float)[:, None]
        y = (x[:, 0] >= 10).astype(float)
        p = predict(x, fit(x, y))
        np.testing.assert_array_equal(p > .5, y == 1)


if __name__ == "__main__":
    unittest.main()
