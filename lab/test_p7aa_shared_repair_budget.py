import unittest
from unittest.mock import patch

import numpy as np

import run_p7aa_shared_repair_budget as study


class SharedBudgetControls(unittest.TestCase):
    def test_empty_bank_disallows_all_learned_and_fixed_purchases(self):
        offer = {'balance': np.array([0, 1, 0, 2]), 'voltage': np.zeros(4),
                 'gap': np.zeros((4, 2)), 'history': np.zeros((4, 2))}
        self.assertEqual(study.decide(offer, 3, 'CYCLE', {}).tolist(), [0, 1, 0, 1])
        self.assertEqual(study.decide(offer, 3, 'FIXED_DATA', {}).tolist(), [0, 3, 0, 3])
        self.assertEqual(study.decide(offer, 3, 'RULE', {}).tolist(), [0, 2, 0, 2])
        with (patch.object(study, 'features', return_value=np.zeros((4, 1))),
              patch.object(study, 'predict', return_value=np.tile([0., 1., 2., 3.], (4, 1)))):
            selected = study.decide(offer, 3, 'CHECK', {'CHECK': {3: None}})
            self.assertEqual(selected.tolist(), [0, 3, 0, 3])

    def test_current_allocator_has_no_addressed_receipt_features(self):
        bank = np.array([1, 2])
        offer = {'balance': bank, 'voltage': np.array([.3, -.15]),
                 'gap': np.zeros((2, 2)), 'history': np.array([[.1, .7], [.6, .1]]),
                 'content': np.zeros((2, 2)), 'thresholds': np.zeros((2, 2)),
                 'risk': np.zeros((2, 2)), 'priority': bank - 1, 'threat': 2 - bank}
        swapped = offer | {'history': offer['history'][:, ::-1]}
        np.testing.assert_array_equal(study.features(offer, 'CURRENT'), study.features(swapped, 'CURRENT'))
        self.assertFalse(np.array_equal(study.features(offer, 'CHECK'), study.features(swapped, 'CHECK')))


if __name__ == '__main__':
    unittest.main()
