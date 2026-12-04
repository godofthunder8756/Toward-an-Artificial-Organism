import unittest
from unittest.mock import patch

import numpy as np

import run_p6zc_consumer_effect_routing as routing


class TestConsumerEffectRouting(unittest.TestCase):
    def test_conditional_forecast_has_exact_zero_and_sensible_signs(self):
        x = np.zeros((4, 2))
        flips = np.array([1, -1, 0, 1])
        dense = np.array([[.2, .1], [.1, .2], [-.2, -.1], [.3, .4]])
        sign = np.array([[.5], [.8], [-.3], [1.6]])
        with patch.object(routing.writing, 'predict', side_effect=(dense, sign)):
            bounded, free = routing.estimate(x, flips, {'DENSE': None, 'SIGN': None})
        np.testing.assert_array_equal(bounded[:, 0], [.5, -.8, 0., 1.])
        np.testing.assert_array_equal(bounded[:, 1], dense[:, 1])
        np.testing.assert_array_equal(free, dense)

    def test_new_ranking_preserves_per_batch_quota(self):
        batch = np.array([0, 0, 0, 1, 1, 1])
        native = np.array([True, False, False, False, True, True])
        partner = np.array([2, 0, 1, 4, 5, 3])
        ranks = {'PREVIEW': np.array([0., 2., 1., 2., 3., 1.])}
        rows = routing.conditioned.matched_actions(batch, native, ranks, partner)
        np.testing.assert_array_equal(rows['PREVIEW'], [False, True, False, True, True, False])
        np.testing.assert_array_equal(np.bincount(batch, weights=rows['PREVIEW']), np.bincount(batch, weights=native))


if __name__ == '__main__':
    unittest.main()
