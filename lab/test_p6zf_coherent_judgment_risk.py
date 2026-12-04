import unittest

import numpy as np
import torch

import run_p6zf_coherent_judgment_risk as coherent


class TestCoherentJudgmentRisk(unittest.TestCase):
    def test_two_counterfactual_answers_share_the_same_target_posterior(self):
        answer = np.array([[True, True], [False, True], [False, False], [True, False]])
        post = np.array([.8, .2, .1, .3])
        result = coherent.risks(post, answer)
        np.testing.assert_allclose(result, [[.2, .2], [.2, .8], [.1, .1], [.7, .3]])
        np.testing.assert_array_equal(result[[1, 3]].sum(1), 1.)

    def test_fit_learns_residual_to_query_confidence(self):
        torch.set_num_threads(1)
        x = np.repeat([[0.], [1.]], 30, axis=0)
        query = np.full(len(x), .6)
        target = x[:, 0] == 1.
        weights = np.where(target, 5., 1.)
        fit = coherent.fit(x, query, target, weights)
        posterior = coherent.predict(x, query, fit)
        self.assertLess(posterior[0], .2)
        self.assertGreater(posterior[-1], .8)


if __name__ == '__main__':
    unittest.main()
