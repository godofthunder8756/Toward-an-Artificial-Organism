import unittest

import numpy as np

import run_p7bn_future_noise_forks as trial


class FutureNoiseForkTests(unittest.TestCase):
    def test_choice_uses_first_draws_and_scores_second_draws(self):
        training = np.repeat([[[.06, .00]], [[.01, .10]]], 12, axis=1)
        testing = np.repeat([[[.04, .00]], [[.08, .02]]], 12, axis=1)
        result = trial.assess({'native': np.array([[.0, .3], [.0, .7]]),
                               'draws': np.concatenate((training, testing), axis=1)})
        self.assertEqual(result['fixed_action'], 1)
        self.assertEqual(result['agreed'], 1)
        self.assertEqual(result['nonzero'], 2)
        self.assertAlmostEqual(result['expected_choice_gain'], .03)
        self.assertAlmostEqual(result['fixed_gain'], .01)
        self.assertAlmostEqual(result['margin'], .02)
        self.assertFalse(result['passes'])


if __name__ == '__main__':
    unittest.main()
