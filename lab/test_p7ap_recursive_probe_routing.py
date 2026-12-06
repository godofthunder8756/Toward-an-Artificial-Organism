import unittest

import numpy as np

import run_p7ap_recursive_probe_routing as study


class RecursiveProbeTests(unittest.TestCase):
    def test_record_transfer_preserves_every_unreached_case(self):
        own = np.arange(12).reshape(3, 4)
        alternate = own + 100
        received = study.share_renewed_record(own, alternate, np.array([False, True, False]))
        np.testing.assert_array_equal(received[[0, 2]], own[[0, 2]])
        np.testing.assert_array_equal(received[1], alternate[1])
        np.testing.assert_array_equal(own, np.arange(12).reshape(3, 4))
