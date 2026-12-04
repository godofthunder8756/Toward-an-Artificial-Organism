import unittest
from unittest.mock import patch

import numpy as np

import run_p6zp_closed_midpoint_feedback as experiment


class TestClosedMidpointFeedback(unittest.TestCase):
    def test_replacing_confirmation_changes_only_late_observations(self):
        tape = {'pulse': np.array([.1, np.nan]), 'prior': np.array([.3, .5]), 'first_cache': np.array([0, 1]),
                'precision': np.array([0, 1]), 'component': np.array([0, 1]), 'hint': np.zeros(2),
                'reserve': np.zeros(2), 'query': np.zeros(2), 'setting': np.zeros(2, int),
                'cue_read': np.ones(2), 'command': np.array([.2, .5]), 'confirmation': np.array([.4, .6]),
                'mid_write': np.array([True, False]), 'fresh': np.array([False, True])}
        initial = experiment.early_inputs(tape)
        first = experiment.later_inputs(tape, True)
        second = experiment.later_inputs(tape, False)
        np.testing.assert_array_equal(first[:, :initial.shape[1] + 3], second[:, :initial.shape[1] + 3])
        np.testing.assert_array_equal(second[:, -3], tape['command'])
        np.testing.assert_allclose(second[:, -2:], 0)
        other = experiment.early_inputs(tape | {'confirmation': np.zeros(2), 'fresh': ~tape['fresh']})
        np.testing.assert_array_equal(initial, other)

    def test_early_target_follows_the_actual_selected_continuation(self):
        scores = np.arange(16).reshape(4, 2, 2)
        rows = np.array([True, False, True, False])
        with patch.object(experiment, 'later_inputs', return_value=np.empty((4, 0))), patch.object(
                experiment, 'predict', side_effect=(np.ones((2, 1)), -np.ones((2, 1)))):
            result = experiment.realized({'00': {}, '10': {}}, scores, {}, rows)
        np.testing.assert_array_equal(result, [[1, 2], [9, 10]])


if __name__ == '__main__':
    unittest.main()
