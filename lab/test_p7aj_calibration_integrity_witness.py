import unittest
from unittest.mock import patch

import numpy as np

import run_p7aj_calibration_integrity_witness as study


class CalibrationWitnessInputs(unittest.TestCase):
    def test_same_calibration_can_have_distinct_physical_receipts(self):
        calibration = np.array([[.1, .2], [.3, .4]])
        intact = {'condition': calibration, 'witness': study.checksum(calibration)}
        altered = intact | {'witness': intact['witness'][::-1]}
        with patch.object(study.parent.parent, 'input_vector', return_value=np.ones((2, 1))):
            np.testing.assert_array_equal(study.features(intact, 'HISTORY'), study.features(altered, 'HISTORY'))
            self.assertFalse(np.array_equal(study.features(intact, 'WITNESS'), study.features(altered, 'WITNESS')))


if __name__ == '__main__':
    unittest.main()
