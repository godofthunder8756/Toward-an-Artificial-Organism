import unittest

import numpy as np

import run_p7av_learned_read_reliance as study


class LearnedReadRelianceTests(unittest.TestCase):
    def test_use_of_a_new_motor_input_is_restricted_to_eligible_lives(self):
        values = np.array([[-.1, .5, 0., .4], [.2, .4, .8, .3], [-.5, -.1, -.2, -.1]])
        np.testing.assert_array_equal(study.choose(values, np.array([True, False, True])), [2, 0, 0])

    def test_counterfactual_selection_preserves_paired_outcome_fields(self):
        path = np.arange(10).reshape(2, 5)
        mixed = study.read_menu({'next_job': path, 'error': np.stack((path, -path), axis=2)}, np.array([4, 1]))
        np.testing.assert_array_equal(mixed['next_job'], [4, 6])
        np.testing.assert_array_equal(mixed['error'], [[4, -4], [6, -6]])
