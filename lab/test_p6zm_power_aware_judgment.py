import unittest

import numpy as np

import run_p6zm_power_aware_judgment as study


class TestPowerAwareJudgment(unittest.TestCase):
    def test_only_unrefreshed_calibration_exposes_prior_power_error(self):
        tape = {'first_drop': np.array([2, 2, 5]), 'drop': np.array([5, 5, 5]),
                'component': np.zeros(3, dtype=int), 'precision': np.array([1, 1, 0]),
                'fresh': np.array([False, True, False])}
        d = study.physical.STEP_DECAY
        np.testing.assert_allclose(study.power(tape), [[d, d, .14/d], [d, d, .035], [d**2, 1., .025]])

    def test_shrinkage_changes_only_cue_inputs_when_cache_loses_power(self):
        tape = {'answers': np.full((2, 2), .6), 'cache_read': np.full(2, .5), 'fault_probability': np.full(2, .2),
                'query': np.zeros(2), 'fresh': np.zeros(2, bool), 'precision': np.zeros(2), 'setting': np.zeros(2, int)}
        exposure = np.array([[1., 1., .025], [.25, 1., .025]])
        stable = study.features(tape, 'INPUT', .1, exposure=exposure)
        shrunken = study.features(tape, 'SHRINK', .1, exposure=exposure)
        np.testing.assert_array_equal(shrunken[0], stable[0])
        self.assertLess(shrunken[1, 4], stable[1, 4])
        np.testing.assert_array_equal(shrunken[1, 6:], stable[1, 6:])


if __name__ == '__main__':
    unittest.main()
