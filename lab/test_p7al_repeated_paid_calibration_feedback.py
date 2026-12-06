import unittest

import numpy as np

import run_p7al_repeated_paid_calibration_feedback as study


class ContinuedCalibrationTests(unittest.TestCase):
    def test_tail_reuses_the_last_fit(self):
        self.assertEqual([study.controller_phase(phase) for phase in study.PHASES], [5, 6, 6, 6])

    def test_later_repairs_can_use_only_previously_earned_units(self):
        def trace(balance, spent, earned, spilled):
            return dict(zip(('in_bank', 'spent', 'earned_token', 'spilled'),
                            (np.array([part]) for part in (balance, spent, earned, spilled))))

        start = {'balance': np.array([0])}
        final = {'balance': np.array([0])}
        study.balance_check(start, final, [trace(0, False, 1, 0), trace(1, True, 0, 0)])
        with self.assertRaisesRegex(ValueError, 'before earning'):
            study.balance_check(start, final, [trace(0, True, 1, 0)])
        with self.assertRaisesRegex(ValueError, 'outside'):
            study.balance_check(start, final, [trace(1, True, 0, 0)])
