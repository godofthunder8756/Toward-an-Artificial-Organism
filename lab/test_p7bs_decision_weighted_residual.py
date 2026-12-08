import unittest
from unittest.mock import patch

import numpy as np

import run_p7bs_decision_weighted_residual as trial


class DecisionWeightedResidualTests(unittest.TestCase):
    def test_signed_weights_match_unconstrained_difference_in_work_value(self):
        baseline = np.zeros((1, 2, 2, 2, 5))
        baseline[..., 0] = .1
        baseline[..., 2] = .1
        baseline[..., 3] = .6
        changed = baseline.copy()
        changed[:, 0, ..., 1] = .3
        changed[:, 1, ..., 1] = .1
        gain = trial.factored.value(changed, covariance=False) - trial.factored.value(baseline, covariance=False)
        projected = (trial.influence(baseline) * changed[..., 1]).sum(axis=(1, 2, 3))
        np.testing.assert_allclose(projected, gain[:, 0] - gain[:, 1])

    def test_crossfit_excludes_all_rows_from_the_same_offset(self):
        data = {'offset': np.array([1, 1, 2]), 'components': np.zeros((3, 2, 2, 2, 2, 2))}

        def forecast(training, held):
            self.assertFalse(set(training['offset']) & set(held['offset']))
            return {}, np.broadcast_to(held['offset'][:, None, None, None, None], (len(held['offset']), 2, 2, 2, 5))

        with patch.object(trial.factored, 'predict', forecast):
            result = trial.crossfit(data)
        np.testing.assert_array_equal(result[:, 0, 0, 0, 0], data['offset'])


if __name__ == '__main__':
    unittest.main()
