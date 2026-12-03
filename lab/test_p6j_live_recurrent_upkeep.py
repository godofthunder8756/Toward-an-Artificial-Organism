import unittest

import numpy as np
import torch

from run_p6j_live_recurrent_upkeep import fault, gate, payload, same


class RecurrentUpkeepTests(unittest.TestCase):
    def test_witness_takes_two_existing_slots(self):
        first = torch.tensor([[0., 1., 1., 1., 0., 1., 1., 1.]])
        torch.testing.assert_close(payload(first), torch.tensor([[0., 1., 1., 1., 0., 1., 0., 0.]]))

    def test_fault_is_external_and_partial(self):
        state = torch.arange(9, dtype=torch.float32).reshape(3, 3)
        noise = np.zeros((3, 3), dtype=np.float32)
        setup = {"jitter": noise, "type": np.array([1, 2, 0]), "coord": np.array([[0], [0], [1]]),
                 "partner": np.array([2, 0, 1])}
        data = fault(state, setup, np.array([0, 1, 2]), state.numpy())
        torch.testing.assert_close(data, torch.tensor([[6., 1., 2.], [0., 4., 5.], [6., 7., 8.]]))

    def test_mediation_and_benefit_are_separate(self):
        self.assertEqual(gate(.1, .03, [.02, .01], [.02, .02], .02, .03),
                         {"mediation": True, "beneficial": False})
        self.assertEqual(gate(.1, .03, [.03, .025], [.02, .02], .02, .03),
                         {"mediation": True, "beneficial": True})
        a = {"a": np.array([0, 1, 2])}
        b = {"a": np.array([0, 3, 2])}
        self.assertFalse(same(a, b, ("a",)))
        self.assertTrue(same(a, b, ("a",), np.array([True, False, True])))
