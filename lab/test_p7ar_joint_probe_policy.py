import unittest

import numpy as np

import run_p7ar_joint_probe_policy as study


class JointProbePolicyTests(unittest.TestCase):
    def test_relative_switch_keeps_renewal_and_protection_separate_and_checks_power(self):
        view = {'balance': np.array([1, 1, 0, 2, 1]), 'port': np.array([0, 1, 1, 1, 0])}
        active = np.array([True, True, True, True, True])
        picked = np.array([study.SWITCH, study.SWITCH, study.SWITCH, study.RENEW, study.PROTECT])
        np.testing.assert_array_equal(study.absolute(picked, view, active),
                                      [study.shared.RIGHT, study.shared.LEFT, study.KEEP, study.RENEW, study.PROTECT])

    def test_exchange_keeps_the_protection_estimate_at_each_physically_paired_state(self):
        scores = np.arange(15).reshape(5, 3)
        offer = {'balance': np.array([1, 1, 2, 1, 1]), 'port': np.array([0, 0, 0, 1, 1])}
        np.testing.assert_array_equal(study.exchange(scores, offer, np.ones(5, dtype=bool)),
                                      [[0, 4, 5], [3, 1, 2], [6, 7, 8], [9, 13, 14], [12, 10, 11]])
