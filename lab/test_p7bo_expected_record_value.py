import unittest

import numpy as np

import run_p7bo_expected_record_value as trial


class ExpectedRecordValueTests(unittest.TestCase):
    def test_decisions_score_on_held_draws_against_strongest_control(self):
        data = {'draws': np.repeat([[[.02, .01]], [[-.01, .06]]], 24, axis=1),
                'choice_EXPECTED': np.array([0, 1]), 'choice_NATIVE': np.array([1, 0]),
                'choice_EXPECTED_RAW': np.array([0, 0]), 'choice_NATIVE_RAW': np.array([1, 1]),
                'choice_FIXED': np.array([0, 0])}
        scores = trial.assess(data)
        self.assertEqual(scores['arms']['EXPECTED']['sign_hits'], 2)
        self.assertAlmostEqual(scores['arms']['EXPECTED']['mean_gain'], .04)
        self.assertAlmostEqual(scores['arms']['EXPECTED']['regret'], 0.)
        self.assertAlmostEqual(scores['margin'], .005)
        self.assertFalse(scores['passes'])


if __name__ == '__main__':
    unittest.main()
