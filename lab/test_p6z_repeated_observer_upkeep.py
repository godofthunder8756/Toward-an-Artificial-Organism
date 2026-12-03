import unittest
from unittest.mock import patch

import numpy as np
import torch

import run_p6z_repeated_observer_upkeep as upkeep


class TestRepeatedObserverUpkeep(unittest.TestCase):
    def test_archived_raw_evidence_removes_original_offset(self):
        p = torch.eye(2)
        tape = {'batch': np.array([2]), 'current': np.array([[.2, .5]]), 'raw': np.array([[.4, .8]]),
                'residual': np.array([[.1, .1]]), 'calibration': np.array([[.1, .2]])}
        bias = torch.tensor([[.15, .2]])
        with patch.object(upkeep.memory.dual, 'mechanisms', return_value=(None, None, bias, *([None] * 4))):
            np.testing.assert_allclose(upkeep.archived_evidence(12, tape, p, False), [[.05, .1]], atol=1e-8)

    def test_replenishment_enables_repairs_but_does_not_open_port(self):
        world = upkeep.weather(1, np.zeros(2, dtype=int), 2)
        world['replenish'][:] = [True, False]
        world['port'][:, 1] = False
        balance = np.zeros(2, dtype=np.int8)
        _, legal, candidates, _, available = upkeep.window(world, world['saved'], balance, 1)
        np.testing.assert_array_equal(available, [1, 0])
        np.testing.assert_array_equal(legal, [[True, True, False, True], [False, False, False, True]])
        _, _, _, _, final = upkeep.window(world, candidates[:, upkeep.WAIT], balance, 2)
        np.testing.assert_array_equal(final, [0, 0])

    def test_learned_controls_conserve_tokens_and_hindsight_bounds_loss(self):
        groups = np.repeat([1, 2], 64)
        learned = upkeep.train(upkeep.weather(12, groups, 34100))
        test = upkeep.weather(12, groups, 34300, shifted=True)
        outcomes = {mode: upkeep.run(test, *learned, mode) for mode in upkeep.MODES}
        best = outcomes['HINDSIGHT']['cost'] @ upkeep.WEIGHT
        for mode, policy in outcomes.items():
            with self.subTest(mode=mode):
                np.testing.assert_array_equal((policy['action'] != upkeep.WAIT).sum(axis=1) + policy['unspent'],
                                              1 + test['replenish'])
                self.assertTrue(np.all((policy['action'] != 2) | test['port']))
                self.assertTrue(np.all(best <= policy['cost'] @ upkeep.WEIGHT + 1e-12))
                self.assertEqual(policy['states'].shape, (len(groups), 3, 2))


if __name__ == '__main__':
    unittest.main()
