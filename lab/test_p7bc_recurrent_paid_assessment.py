import unittest

import numpy as np

import run_p7bc_recurrent_paid_assessment as study


class RecurrentPaidAssessmentTests(unittest.TestCase):
    def test_recurrence_and_two_operations_are_counted_per_life(self):
        n = 40
        data = {'eligible': np.ones(n, dtype=bool), 'booked': np.ones(n, dtype=bool)}
        for arm in study.ARMS:
            for phase in (study.FIRST_REPEAT, study.SECOND_REPEAT):
                data.update({f'{arm}_{phase}_{key}': np.zeros(n, dtype=bool) for key in study.COUNTS})
                data[f'{arm}_{phase}_real_return'][phase - 13] = True
                data[f'{arm}_{phase}_joint_return'][phase - 13] = True
            for key in ('two_cycles', 'two_joint', 'verification', 'terminal'):
                data[f'{arm}_{key}'] = np.zeros(n, dtype=bool)
        tagged = study.assess(data)['TAGGED']
        self.assertTrue(tagged['returns'] and tagged['joint'])
        self.assertFalse(tagged['same_life_two_returns'] or tagged['same_life_two_joint'])


if __name__ == '__main__':
    unittest.main()
