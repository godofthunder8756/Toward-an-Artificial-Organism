import unittest

import numpy as np
import torch

from run_p6n_repairable_monitor_calibration import calibration_fit, replay_calibration, route_wear


class CalibrationMechanismTests(unittest.TestCase):
    def test_three_existing_addresses_hold_three_independent_directions(self):
        gen = torch.Generator().manual_seed(35)
        axes, _ = torch.linalg.qr(torch.randn((8, 3), generator=gen))
        h = torch.randn((4, 8), generator=gen)
        contact = torch.zeros_like(h).scatter_(1, torch.tensor([[0, 1, 2], [4, 5, 6], [0, 6, 7], [1, 3, 5]]), 1.)
        aged = route_wear(h, contact, axes, 16)
        torch.testing.assert_close(aged @ axes, h @ axes, atol=3e-6, rtol=3e-6)
        self.assertLess(aged.norm(), h.norm())

    def test_calibration_subtracts_offset_without_changing_payload(self):
        z = torch.tensor([[.3, .1], [.5, -.2]])
        b = torch.tensor([-.5, .3])
        raw = z + b[:, None] * torch.tensor([1., -1.])
        torch.testing.assert_close(replay_calibration(raw, b), z)
        torch.testing.assert_close(replay_calibration(raw, torch.zeros_like(b)), raw)

    def test_pulse_fit_estimates_unknown_offsets(self):
        beta = torch.linspace(-.65, .65, 150)
        pulses = beta[:, None] + torch.tensor([-1., .5, 1.])
        c, w, b = calibration_fit(beta, pulses)
        self.assertLess(float(torch.mean(((pulses - c) @ w + b - beta).square())), .0001)
