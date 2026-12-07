import unittest
from unittest.mock import patch

import numpy as np

import run_p7bl_probe_protection_preflight as trial


class ProbeProtectionScreenTests(unittest.TestCase):
    def test_scores_both_actions_on_the_same_offers(self):
        values = np.array([[.04, -.02], [-.01, .01], [.0, .0]])
        data = {'features': np.zeros((3, 1)), 'values': values,
                'switched': np.array([True, True, False])}
        with patch.object(trial.trial.study, 'predict', return_value=values):
            result = trial.score(data, None, values.mean(0))
        self.assertEqual(result['ALL']['offers'], 3)
        self.assertEqual(result['AFTER_SWITCH']['offers'], 2)
        self.assertEqual(result['ALL']['preferred_probe'], 1)
        self.assertEqual(result['ALL']['preferred_protection'], 1)
        self.assertEqual(result['ALL']['LEARNED']['sign_hits'], 2)
        self.assertAlmostEqual(result['ALL']['LEARNED']['sum_gain'], .05)
        self.assertAlmostEqual(result['ALL']['MEAN']['sum_regret'], .02)


if __name__ == '__main__':
    unittest.main()
