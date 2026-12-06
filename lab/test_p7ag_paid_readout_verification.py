import unittest

import numpy as np

import run_p7ag_paid_readout_verification as study


class ReadoutEvidence(unittest.TestCase):
    def test_unclipped_exposure_features_separate_two_saturated_readings(self):
        common = {'earlier': np.zeros((1, 2)), 'gap': np.ones((1, 2)), 'thresholds': np.zeros((1, 2)),
                  'ports': np.ones((1, 2)), 'fee': np.zeros(1), 'priority': np.zeros(1), 'threat': np.zeros(1)}
        a = common | {'content': np.array([[3., 0.]])}
        b = common | {'content': np.array([[8., 0.]])}
        np.testing.assert_allclose(study.features(a, False), study.features(b, False))
        self.assertFalse(np.array_equal(study.features(a, True), study.features(b, True)))


if __name__ == '__main__':
    unittest.main()
