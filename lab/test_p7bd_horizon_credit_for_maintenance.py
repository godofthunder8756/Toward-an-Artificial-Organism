import unittest

import numpy as np

import run_p7bd_horizon_credit_for_maintenance as study


class HorizonCreditTests(unittest.TestCase):
    def test_comparative_causal_effect_does_not_stand_in_for_lower_verified_loss(self):
        n = 52
        data = {'eligible': np.ones(n, dtype=bool), 'booked': np.ones(n, dtype=bool)}
        for arm in study.ARMS:
            for phase in study.DECISIONS:
                data.update({f'{arm}_{phase}_{key}': np.zeros(n, dtype=bool) for key in study.COUNTS})
            for key in ('value', 'error', 'spent'):
                data[f'{arm}_{key}'] = np.zeros(n)
            data[f'{arm}_repeat'] = np.zeros(n, dtype=bool)
        data['LONG_12_changed_work'][:2] = True
        data['LONG_value'][:] = .01
        output = study.assess(data)
        self.assertTrue(output['causal_advantage'])
        self.assertFalse(output['LONG']['used_twice'] or output['useful'])


if __name__ == '__main__':
    unittest.main()
