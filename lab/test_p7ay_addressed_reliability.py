import unittest

import numpy as np

import run_p7ay_addressed_reliability as study


class AddressedReliabilityTests(unittest.TestCase):
    def test_same_noise_magnitude_tags_the_actual_funded_lane(self):
        read = np.broadcast_to(np.array([-.33, -.22, .36, .30])[None, :, None], (3, 4, 2))
        path = np.array([[True, False], [False, True], [False, False]])
        values = study.record_for(np.full(3, .8), read, path)
        self.assertEqual(values[0], -values[1])
        self.assertLess(values[0], -study.study.evaluator.MARKER)
        self.assertEqual(values[2], .8)

    def test_flipping_only_provenance_inverts_only_the_address_features(self):
        offer = {'witness': np.array([.92, -.5, 0.]), 'elapsed': np.ones(3, dtype=int)}
        alternate = offer | {'witness': -offer['witness']}
        np.testing.assert_array_equal(study.magnitude(offer)['witness'], study.magnitude(alternate)['witness'])
        np.testing.assert_allclose(study.address_features(offer), -study.address_features(alternate))
