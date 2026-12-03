import unittest

import numpy as np

import run_p5zi_live_specialists as live


class LiveSpecialistTests(unittest.TestCase):
    def test_swap_replaces_only_one_set_of_contacts(self):
        ref = {"contacts": np.array([[0, 1, 2, 12, 13, 14], [4, 5, 6, 20, 21, 22]], dtype=np.int8)}
        h = np.zeros((2, 24))
        rules = {"center": np.zeros(48), "scale": np.ones(48), "mean": np.arange(48),
                 "weights": np.zeros((48, 48)), "partition": np.arange(24).reshape(2, 12)}
        rows, yoke = np.arange(2), np.array([1, 0])
        saved = live.assigned("REPORT_SWAP", h, rules, None, ref, rows, yoke)
        np.testing.assert_array_equal(saved[:, :3], [[0, 1, 2], [0, 1, 2]])
        np.testing.assert_array_equal(saved[:, 3:], ref["contacts"][yoke, 3:])

    def test_halt_spends_no_late_power(self):
        z = np.ones((1, 24), dtype=np.float32)
        contacts = np.arange(6)[None, :]
        halted, spent = live.late_step(z, contacts, "HALT_LATE")
        full, paid = live.late_step(z, contacts, "SPLIT")
        self.assertEqual(spent, 0)
        self.assertEqual(paid, 96)
        np.testing.assert_array_equal(halted[:, 6:], full[:, 6:])
        np.testing.assert_array_equal(full[:, :6], 1)


if __name__ == "__main__":
    unittest.main()
