import unittest

import numpy as np

import run_p7ae_need_conditioned_repair_route as study


class RouteEvidenceControls(unittest.TestCase):
    def test_need_and_stronger_actuator_can_point_to_different_actual_contacts(self):
        offer = {'earlier': np.array([[.1, .0]]), 'content': np.array([[.4, .04]]), 'gap': np.zeros((1, 2)),
                 'history': np.array([[.2, .9]]), 'thresholds': np.zeros((1, 2)), 'ports': np.ones((1, 2)),
                 'fee': np.zeros(1), 'priority': np.zeros(1), 'threat': np.zeros(1)}
        self.assertEqual(study.choose('NEED', offer, None).tolist(), [0])
        self.assertEqual(study.choose('STRONG', offer, None).tolist(), [1])
        swapped = offer | {'history': offer['history'][:, ::-1]}
        np.testing.assert_array_equal(study.features(offer, False), study.features(swapped, False))
        self.assertFalse(np.array_equal(study.features(offer, True), study.features(swapped, True)))


if __name__ == '__main__':
    unittest.main()
