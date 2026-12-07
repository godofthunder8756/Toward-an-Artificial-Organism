import unittest
from unittest.mock import patch

import numpy as np

import run_p7bg_earned_consequences_and_linked_renewal as study


class EarnedConsequencesTests(unittest.TestCase):
    def test_only_the_actual_earned_probe_can_link_the_next_return(self):
        funded = np.array([True, True, False, True])
        later = {'source': np.array([13, 12, 13, 13]), 'returned': np.ones(4, dtype=bool),
                 'joint': np.array([True, True, True, False])}
        with patch.object(study.upkeep, 'intervene', return_value=later):
            linked, strict = study.follow_link(None, None, None, 12, funded, None, None)
        np.testing.assert_array_equal(linked, [True, False, False, True])
        np.testing.assert_array_equal(strict, [True, False, False, False])

    def test_a_return_in_the_alternate_branch_is_counted_separately(self):
        n = 40
        rows = {'eligible': np.ones(n, dtype=bool), 'booked': np.ones(n, dtype=bool)}
        for arm in study.ARMS:
            rows.update({f'{arm}_{p}_{k}': np.zeros(n, dtype=bool) for p in study.DECISIONS for k in study.COUNTS})
            rows.update({f'{arm}_{k}': np.zeros(n) for k in ('payoff', 'income', 'spent', 'verification', 'error')})
        rows['LONG_11_feedback'][0] = True
        rows['LONG_11_combined'][0] = True
        found = study.assess(rows)['LONG']
        self.assertTrue(found['three_and_return'])
        self.assertFalse(found['earned_return'] or found['factual_joint'] or found['linked_return'])


if __name__ == '__main__':
    unittest.main()
