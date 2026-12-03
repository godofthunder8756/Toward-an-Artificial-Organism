import unittest

import numpy as np

import run_p5zr_live_reserve as study


class LiveReserveTests(unittest.TestCase):
    def test_two_late_mediators_vary_independently(self):
        h = np.zeros((3, 24), dtype=np.float32)
        early = np.zeros_like(h)
        early[:, :6] = 1.
        restored = np.zeros_like(h)
        restored[:, 6:12] = 1.
        permission = np.ones_like(h, dtype=bool)
        owner = {"middle": h + 1., "depleted": restored}
        rows = np.arange(len(h))
        repair_h, charge, available = study.late_inputs("RESTORE_RESERVE", h, early, permission, owner, rows)
        np.testing.assert_array_equal(repair_h, h)
        np.testing.assert_array_equal(charge, restored)
        np.testing.assert_array_equal(available, ~restored.astype(bool))
        repair_h, charge, available = study.late_inputs("RESTORE_SIGNAL", h, early, permission, owner, rows)
        np.testing.assert_array_equal(repair_h, owner["middle"])
        np.testing.assert_array_equal(charge, early)
        np.testing.assert_array_equal(available, ~early.astype(bool))


if __name__ == "__main__":
    unittest.main()
