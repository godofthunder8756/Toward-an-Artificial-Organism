import unittest
from unittest.mock import patch

import numpy as np

import run_p7af_expected_repair_effect as study


class ExpectedRepairEffect(unittest.TestCase):
    def test_selects_contact_and_sign_from_the_predicted_reduction_of_discrepancy(self):
        offer = {'earlier': np.array([[0., .6], [.5, 0.]]), 'content': np.array([[.1, .3], [.4, .3]])}
        movement = np.array([[-.2, .2, -.2, .2], [-.05, .05, -.2, .2]])
        selected = study.select_expected(offer, movement)
        np.testing.assert_array_equal(selected, [3, 2])
        np.testing.assert_array_equal(study.CONTACTS[selected], [1, 1])
        np.testing.assert_allclose(study.COMMANDS[selected], [.18, -.18])

    def test_motor_prediction_uses_the_shared_offset_and_bounded_signed_gain(self):
        offer = {'earlier': np.zeros((1, 2)), 'content': np.zeros((1, 2)),
                 'gap': np.zeros((1, 2)), 'history': np.zeros((1, 2))}
        estimates = [np.array([[2., -.2]]), np.array([[.3, -.2]])]
        with patch.object(study, 'predict', side_effect=estimates):
            movement = study.forecast(offer, 'MOTOR', {'MOTOR': None, 'OFFSET': None})
        np.testing.assert_allclose(movement, [[.15 - .18 * 1.4, .15 + .18 * 1.4, -.15, -.15]])


if __name__ == '__main__':
    unittest.main()
