import unittest

import numpy as np

import run_p5zk_live_subspaces as study


class LiveBasisTests(unittest.TestCase):
    def test_paid_basis_circuit_is_equal_across_live_group_sizes(self):
        rng = np.random.default_rng(3)
        x = rng.normal(size=(9, 24)).astype(np.float32)
        basis, _ = np.linalg.qr(rng.normal(size=(24, 24)))
        basis = basis.astype(np.float32)
        contacts = np.tile(np.arange(6), (len(x), 1))
        h, work = study.work_in("FUNCTIONAL", basis, x, contacts, "SPLIT")
        single = np.concatenate([study.work_in("FUNCTIONAL", basis, x[i:i+1], contacts[i:i+1], "SPLIT")[0]
                                 for i in range(len(x))])
        self.assertEqual(work, 96)
        np.testing.assert_array_equal(h, single)

    def test_halt_is_independent_of_basis_and_costs_no_late_writes(self):
        x = np.ones((4, 24), dtype=np.float32)
        contacts = np.tile(np.arange(6), (len(x), 1))
        left, spent = study.work_in("FUNCTIONAL", np.eye(24), x, contacts, "HALT_LATE")
        right, _ = study.work_in("AXIS", np.eye(24), x, contacts, "HALT_LATE")
        self.assertEqual(spent, 0)
        np.testing.assert_array_equal(left, right)


if __name__ == "__main__":
    unittest.main()
