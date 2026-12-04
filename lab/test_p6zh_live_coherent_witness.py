import unittest

import numpy as np
import torch

import live_judgment_witness as live


class TestLiveCoherentWitness(unittest.TestCase):
    def test_sixth_contact_power_cut_is_specific_to_its_axis(self):
        rng = torch.Generator().manual_seed(23)
        axes, _ = torch.linalg.qr(torch.randn((24, 4), generator=rng))
        frame = live.witness_axes(6300, axes)
        state = torch.randn((4, 24), generator=rng)
        mask = torch.zeros_like(state)
        mask[:, :6] = 1.
        kept = live.memory.retained_wear(state, mask, frame, False)
        halted = live.memory.retained_wear(state, mask, frame, True)
        torch.testing.assert_close(kept @ frame, state @ frame, atol=2e-6, rtol=0.)
        torch.testing.assert_close(halted @ frame[:, :-1], kept @ frame[:, :-1], atol=2e-6, rtol=0.)
        torch.testing.assert_close(halted @ frame[:, -1], (state @ frame[:, -1]) * live.prior.DECAY**4,
                                   atol=2e-6, rtol=0.)

    def test_live_choice_uses_both_assigned_fees_and_fallback(self):
        risk = np.array([[.11, .10], [.11, .10], [.26, .16], [.26, .16]])
        np.testing.assert_array_equal(live.decision(risk, np.array([0, 2, 0, 1])), [1, 0, 1, 2])


if __name__ == '__main__':
    unittest.main()
