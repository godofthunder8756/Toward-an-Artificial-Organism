import unittest

import numpy as np
import torch

import run_p6zr_signed_observer_self_correction as study


class TestSignedObserverSelfCorrection(unittest.TestCase):
    def test_actual_amendment_adds_to_the_confirmed_physical_state(self):
        result = study.physical.realization(torch.tensor([.3, -.8]), torch.tensor([-.15, -.2]), torch.tensor([.01, .02]))
        torch.testing.assert_close(result, torch.tensor([.16, -.85]))

    def test_reflection_reverses_the_signed_correction_at_fixed_command(self):
        tape = {'command': np.array([.2]), 'confirmation': np.array([.3]), 'prior': np.array([.2]),
                'pulse': np.array([.2]), 'offered': np.array([True]), 'precision': np.array([0]),
                'first_cache': np.array([False]), 'reserve': np.array([False])}
        variance = np.ones(8) * .05
        primary, baseline = study.proposed(tape, variance, 'SELF_MODEL')
        control, expected = study.proposed(tape, variance, 'REFLECTED')
        self.assertLess(primary[0], 0.)
        np.testing.assert_allclose(primary, -control, rtol=0, atol=1e-10)
        np.testing.assert_allclose(baseline, expected, rtol=0, atol=1e-10)


if __name__ == '__main__':
    unittest.main()
