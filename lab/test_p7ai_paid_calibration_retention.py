import unittest
from unittest.mock import patch

import numpy as np

import run_p7ai_paid_calibration_retention as study


class EarnedCalibrationControls(unittest.TestCase):
    def test_no_affordable_refresh_can_be_inferred_from_an_empty_bank(self):
        offer = {'balance': np.array([0, 1, 0, 2])}
        model = np.tile([0., 1., 2.], (4, 1))
        with (patch.object(study, 'details', return_value=model),
              patch.object(study, 'predict', return_value=model.copy())):
            selected = study.money_values(offer, None, 'LIVE', None).argmax(1)
        np.testing.assert_array_equal(selected, [study.SAVE, study.REFRESH, study.SAVE, study.REFRESH])

    def test_a_reduced_displacement_can_select_a_smaller_command_at_the_same_route(self):
        endpoints = np.array([[[-.18, .18], [-.18, .18]], [[-.18, .18], [-.18, .18]]])
        need = np.array([[.16, -.16], [.09, -.01]])
        corrected = study.cell.correction_options(need, endpoints)
        np.testing.assert_allclose(corrected, [[.18, -.18], [.09, 0.]])


if __name__ == '__main__':
    unittest.main()
