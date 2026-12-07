import unittest
from unittest.mock import patch

import numpy as np

from live_shared_world_reliance import study, world_read
from run_p7bf_shared_estimate_world_earnings import ARMS, COUNTS, DECISIONS, assess, bank_mediates


class SharedWorldRelianceTests(unittest.TestCase):
    def test_world_uses_the_transformed_observation_at_unchanged_feasibility(self):
        mapping = study.signed.world.base.evidence.mapping
        content = np.array([[.4, -.2], [0., .5]])
        feasible = np.array([[True, False], [True, True]])
        earlier = np.array([[0., .6], [1., 1.]])
        weights = np.array([[.5, 1.], [1., 1.]])
        result = {'content': content, 'feasible': feasible}

        def ordinary(_trial, _state, data, _risk, _model):
            self.assertIs(data['feasible'], feasible)
            return data

        with patch.object(mapping, 'execute', ordinary):
            with world_read(earlier, weights, np.array([True, False])) as captured:
                transmitted = mapping.execute(None, None, result, None, None)
            self.assertIs(mapping.execute, ordinary)
        np.testing.assert_allclose(transmitted['content'], [[.2, .6], [0., .5]])
        np.testing.assert_array_equal(captured['world_weight'], [[.5, 1.], [0., 0.]])
        np.testing.assert_array_equal(result['content'], content)

    def test_payoff_without_reciprocal_bank_rescue_is_not_mediation(self):
        earned = np.array([True, True, True, False])
        bank = np.array([1, 1, 1, 1])
        alternate_bank = np.array([0, 0, 1, 0])
        a, b = np.array([2, 2, 2, 2]), np.array([0, 0, 0, 0])
        rescue, exchange = np.array([2, 1, 2, 2]), np.zeros(4)
        np.testing.assert_array_equal(bank_mediates(earned, bank, alternate_bank, a, b, rescue, exchange),
                                      [True, False, False, False])

    def test_total_income_is_distinct_from_an_earnings_change_under_intervention(self):
        rows = {'eligible': np.ones(2, dtype=bool), 'booked': np.ones(2, dtype=bool)}
        for arm in ARMS:
            rows.update({f'{arm}_{phase}_{key}': np.zeros(2, dtype=bool) for phase in DECISIONS for key in COUNTS})
            rows.update({f'{arm}_{key}': np.zeros(2, dtype=bool) for key in ('linked', 'payoff', 'cost', 'error')})
            rows[f'{arm}_income'] = np.array([5., 6.])
        rows['ASSESS_11_earned'][0] = True
        result = assess(rows)['ASSESS']
        self.assertEqual(result['earned'], 1)
        self.assertEqual(result['income'], 5.5)


if __name__ == '__main__':
    unittest.main()
