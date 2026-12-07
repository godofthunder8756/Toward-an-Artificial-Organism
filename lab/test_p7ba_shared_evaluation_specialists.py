import unittest

import numpy as np

import run_p7ba_shared_evaluation_specialists as study


class SharedEvaluationTests(unittest.TestCase):
    def test_the_motor_selects_only_a_command_in_the_original_range(self):
        scores = np.array([[-.1, -.05, -.2, -.01], [.04, .03, .02, .015], [.01, .10, .04, .03],
                           [.001, 0., .1, 0.], [0., 0., 0., .07]])
        np.testing.assert_allclose(study.pulse_choice(scores), [0., -.09, .09, -.18, .18])

    def test_both_specialists_and_return_must_occur_in_the_same_life(self):
        n = 30
        keys = ('risk', 'motor', 'switch', 'joint', 'probe', 'natural', 'return', 'endogenous', 'combined_return',
                'changed_motor_error')
        data = {k: np.ones(n, dtype=bool) for k in ('eligible', 'booked', *keys)}
        data.update({f'loss_{arm}': np.zeros(n) for arm in study.ARMS})
        data.update({f'error_{arm}': np.zeros((n, 2), dtype=bool) for arm in study.ARMS})
        data['combined_return'][:] = False
        result = study.assess(data)
        self.assertTrue(result['specialists'] and result['returns'])
        self.assertFalse(result['both_and_return'])
