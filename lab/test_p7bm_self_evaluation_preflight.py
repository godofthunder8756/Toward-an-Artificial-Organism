import unittest

import numpy as np

import run_p7bm_self_evaluation_preflight as trial


class SelfEvaluationScreenTests(unittest.TestCase):
    def test_counterfactual_cues_use_the_actual_probe_port(self):
        offer = {'port': np.array([0, 1]), 'witness': np.array([.1, -.2])}
        absent = np.array([[[.1, .2], [.3, .4]], [[.5, .6], [.7, .8]]])
        signed = np.array([[[.1, -.1], [.2, -.2]], [[.2, -.2], [.4, -.4]]])

        def assessor(cues):
            np.testing.assert_array_equal(cues['port'], offer['port'])
            np.testing.assert_array_equal(cues['witness'], 0.)
            return absent

        intact, contrast = trial.assessment_features(offer, absent + signed, assessor)
        np.testing.assert_allclose(intact, [[.2, .1, .5, .2], [1.1, .4, .7, .4]])
        np.testing.assert_allclose(contrast, [[.1, -.1, .2, -.2], [.4, -.4, .2, -.2]])
        np.testing.assert_array_equal(offer['witness'], [.1, -.2])


if __name__ == '__main__':
    unittest.main()
