import unittest

import numpy as np

import run_p6zs_correction_evidence_limits as audit


class TestCorrectionEvidenceLimits(unittest.TestCase):
    def test_only_active_amendments_incur_actuator_noise(self):
        written, read = audit.apply(np.array([.4, -.4]), np.array([0., -1.]), np.array([.1, .1]), np.array([.1, -.3]))
        np.testing.assert_allclose(written, [.4, -.55])
        np.testing.assert_allclose(read, [.5, -.85])

    def test_a_perfect_read_recovers_the_updated_mean(self):
        actual, read = audit.apply(np.array([.2]), np.array([.1]), np.array([-.1]), np.zeros(1))
        np.testing.assert_allclose(actual, [.2], atol=1e-8)
        np.testing.assert_array_equal(actual, read)


if __name__ == '__main__':
    unittest.main()
