import unittest

import numpy as np

import run_p6zt_shared_sensing_budget as study


class SharedSensingTest(unittest.TestCase):
    def setUp(self):
        self.tape = {
            'prior': np.array([.12, -.3, .05]), 'pulse': np.array([.5, -.12, .3]),
            'command': np.array([.3, -.2, .165]), 'confirmation': np.array([.28, -.35, .17]),
            'precision': np.array([True, False, True]), 'first_cache': np.array([True, False, True]),
            'reserve': np.array([False, False, True]), 'offered': np.ones(3, dtype=bool),
            'query': np.array([1, 1, 0]), 'setting': np.array([0, 1, 2]), 'component': np.array([0, 1, 1]),
        }
        self.variance = np.full(8, .06)

    def test_extra_reference_only_revises_the_funded_rows(self):
        expected, _ = study.prior.proposed(self.tape, self.variance, 'SELF_MODEL')
        unspent = study.sensors.signed_response(self.tape, self.variance, [], np.zeros(3, dtype=bool))
        np.testing.assert_allclose(unspent, expected)
        actual = study.sensors.signed_response(self.tape, self.variance, [-.25], np.array([True, False, False]))
        np.testing.assert_array_equal(actual[1:], unspent[1:])
        self.assertLess(actual[0], unspent[0])

    def test_confirmation_changes_only_the_registered_features(self):
        replaced = self.tape | {'confirmation': self.tape['command']}
        blind = study.features(self.tape, self.variance, False)
        np.testing.assert_array_equal(blind, study.features(replaced, self.variance, False))
        full = study.features(self.tape, self.variance, True)
        substitute = study.features(replaced, self.variance, True)
        np.testing.assert_array_equal(full[:, :blind.shape[1]], substitute[:, :blind.shape[1]])
        np.testing.assert_array_equal(substitute[:, -4:-2], np.zeros((3, 2)))
        self.assertTrue(np.any(full[:, -4:] != substitute[:, -4:]))
