import unittest

import numpy as np

import run_p5zo_live_moving as study


class LiveMovingTests(unittest.TestCase):
    def test_terminal_power_is_stable_across_event_group_sizes(self):
        rng = np.random.default_rng(2)
        basis, _ = np.linalg.qr(rng.normal(size=(24, 24)))
        basis = basis.astype(np.float32)
        h = rng.uniform(-1, 1, size=(11, 24)).astype(np.float32)
        mask = np.zeros_like(h)
        mask[:, :6] = 1.
        together = study.terminal_wear(h, mask, basis)
        solo = np.concatenate([study.terminal_wear(h[i:i + 1], mask[i:i + 1], basis) for i in range(len(h))])
        np.testing.assert_array_equal(together, solo)

    def test_halt_applies_wear_to_every_unpowered_contact(self):
        h = np.ones((4, 24), dtype=np.float32)
        got = study.terminal_wear(h, np.zeros_like(h), np.eye(24, dtype=np.float32))
        np.testing.assert_allclose(got, .75 ** 16)


if __name__ == "__main__":
    unittest.main()
