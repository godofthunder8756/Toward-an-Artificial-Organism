import unittest

import numpy as np

import run_p5zj_subspaces as study


class MaintenanceSubspaceTests(unittest.TestCase):
    def test_repair_and_report_axes_at_opposite_ends(self):
        gradient = np.zeros((7, 3, 24))
        gradient[:, 0, 5] = 9.
        gradient[:, 1:, 16] = 2.
        basis, values = study.basis_from_derivatives(gradient)
        self.assertAlmostEqual(values[0], 1.)
        self.assertAlmostEqual(values[-1], -1.)
        self.assertEqual(np.argmax(np.abs(basis[:, 0])), 5)
        self.assertEqual(np.argmax(np.abs(basis[:, -1])), 16)
        np.testing.assert_allclose(basis.T @ basis, np.eye(24), atol=1e-6)

    def test_rotated_circuit_uses_no_extra_writes(self):
        basis = np.eye(24, dtype=np.float32)
        s = np.float32(1 / np.sqrt(2))
        basis[:2, :2] = [[s, s], [-s, s]]
        h = np.array([[1., -1.] + [0.] * 22], dtype=np.float32)
        contacts = np.array([[0, 4, 5, 6, 7, 8]])
        persistent, work = study.rotated(h, contacts, basis)
        self.assertEqual(work, 96)
        np.testing.assert_allclose(persistent, h, atol=1e-6)
        without_direction, _ = study.rotated(h, np.array([[1, 4, 5, 6, 7, 8]]), basis)
        self.assertLess(np.abs(without_direction).max(), .02)


if __name__ == "__main__":
    unittest.main()
