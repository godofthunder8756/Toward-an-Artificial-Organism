import unittest
from unittest.mock import patch

import numpy as np

import run_p7ah_disentangled_readout_reliability as study


class CalibrationInputs(unittest.TestCase):
    def test_calibration_changes_the_reading_risk_without_changing_primary_features(self):
        with patch.object(study.parent, 'features', return_value=np.array([[.8], [1.2]])):
            uncalibrated = study.input_vector({}, None)
            actual = study.input_vector({}, np.array([[0., .1], [.2, .3]]))
            swapped = study.input_vector({}, np.array([[.2, .3], [0., .1]]))
        np.testing.assert_allclose(actual[:, :1], uncalibrated)
        np.testing.assert_allclose(swapped[:, :1], uncalibrated)
        self.assertFalse(np.array_equal(actual[:, 1:], swapped[:, 1:]))


if __name__ == '__main__':
    unittest.main()
