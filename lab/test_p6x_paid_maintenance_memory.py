import unittest

import numpy as np
import torch

from run_p6x_paid_maintenance_memory import DECAY, decode, retained_wear
from run_p5z_maintainer import DECAY as PER_TICK


class PhysicalLedgerTests(unittest.TestCase):
    def test_the_fifth_contact_can_halt_independently(self):
        rng = torch.Generator().manual_seed(581)
        basis, _ = torch.linalg.qr(torch.randn((12, 5), generator=rng))
        observed = torch.randn((4, 12), generator=rng)
        mask = torch.zeros_like(observed)
        mask[:, :6] = 1.
        held = retained_wear(observed, mask, basis, False)
        halted = retained_wear(observed, mask, basis, True)
        torch.testing.assert_close(held @ basis, observed @ basis, atol=4e-6, rtol=2e-6)
        torch.testing.assert_close(halted @ basis[:, :4], observed @ basis[:, :4], atol=4e-6, rtol=2e-6)
        torch.testing.assert_close(halted @ basis[:, 4], observed @ basis[:, 4] * float(PER_TICK) ** 4,
                                   atol=4e-6, rtol=2e-6)

    def test_known_decay_is_recoverable_without_read_noise(self):
        x = np.array([-.55, 0., .55])
        np.testing.assert_array_equal(decode(x, np.zeros_like(x), False), [0, 1, 2])
        np.testing.assert_array_equal(decode(DECAY * x, np.zeros_like(x), True), [0, 1, 2])
