import unittest
from unittest.mock import patch

import numpy as np

import run_p6zk_timed_witness_upkeep as experiment


class TestTimedWitnessUpkeep(unittest.TestCase):
    def test_calibration_and_cache_decay_count_their_own_lost_windows(self):
        drops = np.array([[2, 3, 5], [5, 3, 2]])
        d = experiment.timed.STEP_DECAY
        actual = experiment.timed.stages_decayed(drops, [2, 3, 5])
        np.testing.assert_allclose(actual, [[d, 1, d], [1, d**2, 1], [d, 1, d]])

    def test_realized_first_targets_use_the_selected_second_outcomes(self):
        scores = np.arange(16).reshape(4, 2, 2)
        lanes = {'00': {}, '10': {}}
        held = np.array([True, False, True, False])
        empty = np.empty((4, 1))
        with patch.object(experiment, 'late_inputs', return_value=empty), patch.object(
                experiment, 'predict', side_effect=[np.array([[1.], [-1.]]), np.array([[-1.], [1.]])]):
            targets = experiment.realized_continuation(lanes, scores, None, held)
        np.testing.assert_array_equal(targets, [[1, 2], [8, 11]])


if __name__ == '__main__':
    unittest.main()
