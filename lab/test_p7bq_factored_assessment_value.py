import unittest

import numpy as np

import run_p7bq_factored_assessment_value as trial


class FactoredAssessmentValueTests(unittest.TestCase):
    def test_conditional_covariance_recovers_exact_empirical_gain(self):
        intact = np.array([[[[.9]], [[.1]]]])
        suppressed = np.array([[[[.5]], [[.5]]]])
        target = np.array([[[[1]], [[0]]]])
        d, r = intact - suppressed, target - suppressed
        draws = np.stack((d[:, :, None], r[:, :, None]), axis=-1)
        moments = trial.statistics(draws)
        expected = (np.square(target - suppressed) - np.square(target - intact)).mean(1).reshape(1, 1)
        np.testing.assert_allclose(trial.value(moments, covariance=True), expected)
        self.assertLess(trial.value(moments, covariance=False)[0, 0], 0.)

    def test_exact_components_use_signed_forecast_movement(self):
        original = np.array([[[.8, .3], [.4, .4]]])
        unchanged = np.array([[[.5, .5], [.5, .5]]])
        truth = np.array([[[1, 0], [0, 1]]])
        d, r, gain = trial.components(original, unchanged, truth)
        np.testing.assert_allclose((2. * d * r - d**2).mean((1, 2)), gain)

    def test_predictions_respect_the_range_of_proper_score_gain(self):
        grossly_inconsistent = np.array([[[[[-2., 2., -3., -2., 8.]]]]])
        np.testing.assert_array_equal(trial.value(grossly_inconsistent, covariance=True), [[-1.]])


if __name__ == '__main__':
    unittest.main()
