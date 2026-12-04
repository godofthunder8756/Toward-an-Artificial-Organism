import unittest

import numpy as np
import torch

import run_p6zd_judgment_reliability as judgment


class TestJudgmentReliability(unittest.TestCase):
    def test_price_and_fallback_can_separately_change_choice(self):
        risk = np.array([[.020, .005], [.4, .2], [.005, .03]])
        np.testing.assert_array_equal(judgment.choose(risk, .008, .94), [1, 2, 0])
        np.testing.assert_array_equal(judgment.choose(risk, .024, .94), [0, 2, 0])
        np.testing.assert_array_equal(judgment.choose(risk, .024, .99), [2, 2, 0])
        np.testing.assert_array_equal(risk[0], [.020, .005])

    def test_actual_repair_is_charged_even_on_errors(self):
        errors = np.array([[True, True], [True, False], [False, False]])
        action = np.array([1, 1, 2])
        np.testing.assert_allclose(judgment.utility(action, errors, .024, .94), [-.024, .976, .94])

    def test_risk_model_learns_separate_effects(self):
        torch.set_num_threads(1)
        x = np.repeat([[0.], [1.]], 40, axis=0)
        y = np.column_stack((x[:, 0] == 0, x[:, 0] == 1))
        out = judgment.predict(x, judgment.fit(x, y))
        self.assertGreater(out[0, 0], .8)
        self.assertLess(out[0, 1], .2)
        self.assertLess(out[-1, 0], .2)
        self.assertGreater(out[-1, 1], .8)


if __name__ == '__main__':
    unittest.main()
