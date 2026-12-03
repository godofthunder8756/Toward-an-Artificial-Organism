import unittest

import numpy as np

import run_p5zu_live_witness as study


class LiveWitnessTests(unittest.TestCase):
    def test_six_slots_or_four_plus_witness_at_same_data_input(self):
        n = 12
        x = np.full((n, 24), .5, dtype=np.float32)
        selected = np.zeros((n, 24), dtype=np.float32)
        selected[:, :6] = 1.
        basis = np.eye(24, dtype=np.float32)
        p = basis[:, :2]
        tape = study.faults(12, 4, n)
        tape["jitter"] *= 0
        tape["witness_noise"] *= 0
        tape["type"] *= 0
        old, z, w, err = study.circuit(x, selected, basis, p, tape, np.arange(n), "HEALTHY", None)
        np.testing.assert_array_equal(old.sum(axis=1), 4.)
        np.testing.assert_array_equal(err, 0)
        np.testing.assert_array_equal(w, .5)
        new, data, no_witness, _ = study.circuit(x, selected, basis, p, tape, np.arange(n), "SIX_DATA", {"current": z})
        np.testing.assert_array_equal(new.sum(axis=1), 6.)
        np.testing.assert_array_equal(data[:, :6], .5)
        np.testing.assert_array_equal(no_witness, 0)


if __name__ == "__main__":
    unittest.main()
