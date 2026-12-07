import unittest
from unittest.mock import patch

import numpy as np

import run_p7aw_recursive_reliability_routing as study


class RecursiveReliabilityTests(unittest.TestCase):
    def test_each_risk_input_uses_the_correct_reading_and_head(self):
        first = np.full((2, 2, 2), .2)
        witness = np.full((2, 2, 2), .7)
        with patch.object(study.evaluator, 'risk', side_effect=(first.copy(), witness)):
            risk = study.compare_risks({}, {})
        np.testing.assert_allclose(risk[:, :, 0], .7)
        np.testing.assert_allclose(risk[:, :, 1], .2)
        self.assertFalse(np.shares_memory(risk, witness))

    def test_a_return_requires_its_own_endogenously_reached_probe(self):
        n = 40
        fields = ('booked', 'funded', 'risk', 'switch', 'probe', 'endogenous_probe', 'return', 'endogenous_return',
                  'motor', 'joint', 'error')
        data = {name: np.ones(n, dtype=bool) for name in fields}
        data['endogenous_return'][:] = False
        data.update({f'loss_{arm}': np.zeros(n) for arm in study.ARMS})
        data.update({f'error_{arm}': np.zeros((n, 2), dtype=bool) for arm in study.ARMS})
        data.update({k: np.zeros((n, 2, 2)) for k in ('risk_error', 'baseline_risk', 'original_risk')})
        self.assertFalse(study.assess(data)['closes'])
        data['endogenous_return'][0] = True
        self.assertTrue(study.assess(data)['closes'])
