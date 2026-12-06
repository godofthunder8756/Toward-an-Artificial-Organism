import unittest

import numpy as np

import run_p7ao_acquired_probe_routing as study


class ProbeRoutingTests(unittest.TestCase):
    def test_only_booked_funded_cases_change_port(self):
        offer = {'balance': np.array([1, 0, 2, 1])}
        booked = np.array([True, True, False, True])
        scores = np.array([[0., 0., 1.], [0., 1., 0.], [0., 1., 0.], [0., 1e-7, 0.]])
        np.testing.assert_array_equal(study.select(scores, offer, booked), [study.RIGHT, study.KEEP, study.KEEP, study.KEEP])

    def test_exchange_preserves_price_and_port_groups(self):
        record = np.arange(6)[:, None]
        offer = {'balance': np.array([1, 1, 2, 1, 2, 1]), 'port': np.array([0, 0, 1, 1, 1, 0])}
        active = np.array([True, True, True, True, True, False])
        np.testing.assert_array_equal(study.substitute(record, offer, active).ravel(), [1, 0, 4, 3, 2, 5])
