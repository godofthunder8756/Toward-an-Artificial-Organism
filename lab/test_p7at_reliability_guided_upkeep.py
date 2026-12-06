import unittest

import numpy as np

import run_p7at_reliability_guided_upkeep as study


class ReliabilityGuidedUpkeepTests(unittest.TestCase):
    def test_exchange_preserves_price_port_and_age_and_unbooked_cases(self):
        p = np.arange(12).reshape(6, 2)
        offer = {'balance': np.array([1, 1, 1, 2, 1, 1]), 'port': np.array([0, 0, 1, 0, 0, 0]),
                 'elapsed': np.array([2, 2, 2, 2, 1, 2])}
        eligible = np.array([True, True, True, True, True, False])
        np.testing.assert_array_equal(study.exchange_risk(p, offer, eligible), p[[1, 0, 2, 3, 4, 5]])

    def test_only_the_assessor_appends_the_probability_to_identical_direct_evidence(self):
        raw = np.array([[.21, .35], [.19, -.14]])
        offer = {'content': raw, 'earlier': raw * .9, 'gap': abs(raw), 'history': raw.copy(),
                 'condition': np.zeros((2, 4)), 'corrected': raw, 'witness': np.array([.5, .8]),
                 'elapsed': np.array([1, 2]), 'port': np.array([0, 1]), 'balance': np.array([1, 1]),
                 'ports': np.ones((2, 2)), 'fee': np.zeros(2)}
        direct = study.features(offer, 'DIRECT', None)
        probabilities = np.array([[.3, .7], [.2, .8]])
        augmented = study.features(offer, 'ASSESS', None, exchanged=probabilities)
        np.testing.assert_array_equal(augmented[:, :direct.shape[1]], direct)
        np.testing.assert_allclose(augmented[:, -4:], [[.3, .7, .09, .49], [.8, .2, .64, .04]])
