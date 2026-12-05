import unittest
from unittest.mock import patch

import numpy as np

import run_p7ac_prompt_repair_rebuild as study


class CompoundRepairControls(unittest.TestCase):
    def test_two_unit_options_are_infeasible_with_one_earned_unit(self):
        bank = np.array([0, 1, 2, 1], dtype=np.int8)
        np.testing.assert_array_equal(study.affordable_plan(bank, study.QUICK), [0, 0, 1, 0])
        with (patch.object(study.base, 'features', return_value=np.zeros((4, 1))),
              patch.object(study, 'predict', return_value=np.tile([.9, .2, .1], (4, 1)))):
            values = study.centered_scores({'balance': bank}, 'CHECK', None)
            np.testing.assert_array_equal(values.argmax(1), [0, 0, 1, 0])

    def test_reference_target_accumulates_the_same_rounds_as_the_noisy_check(self):
        error = np.array([[[True, False], [False, False], [True, True]]])
        outcomes = {'registered': error, 'check': error.mean(2)}
        np.testing.assert_allclose(study.discounted('REFERENCE', outcomes), study.discounted('CHECK', outcomes))


if __name__ == '__main__':
    unittest.main()
