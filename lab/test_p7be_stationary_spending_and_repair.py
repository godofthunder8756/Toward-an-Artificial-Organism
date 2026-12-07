import unittest
from unittest.mock import patch

import numpy as np

from live_stationary_paid_assessment import allocator_features, study
from run_p7be_stationary_spending_and_repair import DECISIONS, chain_links


class StationaryAssessmentTests(unittest.TestCase):
    def test_stationary_features_do_not_change_with_phase(self):
        quote = {'port': np.array([0, 1]), 'corrected': np.ones((2, 2)), 'earlier': np.zeros((2, 2)),
                 'last_switch': np.array([False, False]), 'last_probe': np.array([False, True]), 'balance': np.array([1, 2])}
        assessment = np.full((2, 2, 2), .5)
        with patch.object(study, 'features', return_value=np.ones((2, 2))):
            np.testing.assert_array_equal(allocator_features(quote, assessment, 10, 'ASSESS'),
                                          allocator_features(quote, assessment, 12, 'ASSESS'))
            self.assertFalse(np.array_equal(allocator_features(quote, assessment, 10, 'CLOCK'),
                                            allocator_features(quote, assessment, 12, 'CLOCK')))

    def test_two_returns_need_order_and_the_same_paid_record_to_form_a_link(self):
        cases = []
        for _ in DECISIONS:
            cases.append({'returned': np.zeros(4, dtype=bool), 'joint': np.zeros(4, dtype=bool),
                          'source': np.full(4, -1), 'renewed_at': np.full(4, -1)})
        cases[0].update(returned=np.array([True, True, True, True]), joint=np.array([True, True, True, False]),
                        renewed_at=np.array([12, 12, 13, 12]))
        cases[2].update(returned=np.array([True, True, True, True]), joint=np.array([True, True, True, True]),
                        source=np.array([12, 11, 13, 12]))
        linked = chain_links(cases)
        np.testing.assert_array_equal(linked['independent'], [True, True, False, True])
        np.testing.assert_array_equal(linked['linked'], [True, False, False, True])
        np.testing.assert_array_equal(linked['repeated_joint'], [True, False, False, False])


if __name__ == '__main__':
    unittest.main()
