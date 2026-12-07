import unittest
from unittest.mock import patch

import numpy as np

import run_p7bb_maintenance_information_value as study


class MaintenanceInformationTests(unittest.TestCase):
    def test_information_value_uses_the_same_primary_evidence_and_target(self):
        errors = np.zeros((2, 2, 2), dtype=bool)
        original = {'witness': np.array([.5, .5]), 'errors': errors, 'content': np.ones((2, 2))}
        replacement = original | {'witness': np.array([.2, .2]), 'errors': ~errors, 'content': -original['content']}

        def estimate(offer, _monitor, _arm):
            np.testing.assert_array_equal(offer['errors'], errors)
            np.testing.assert_array_equal(offer['content'], original['content'])
            return np.broadcast_to(offer['witness'][:, None, None], errors.shape)

        with patch.object(study.addressed, 'estimate', estimate):
            gain = study.information(original, replacement, np.array([True, False]), None)
        np.testing.assert_allclose(gain, [.21, 0.])
        np.testing.assert_allclose(study.costs(np.ones(2), gain, 'TAGGED'), [.895, 1.])
        np.testing.assert_array_equal(study.costs(np.ones(2), gain, 'TASK_ONLY'), [1., 1.])

    def test_a_later_action_and_specialist_effects_alone_are_insufficient(self):
        n = 50
        data = {key: np.zeros(n, dtype=bool) for key in study.COUNTS}
        data |= {'eligible': np.ones(n, dtype=bool), 'booked': np.ones(n, dtype=bool)}
        data.update({f'{metric}_{arm}': np.zeros(n) for metric in ('task', 'gain', 'error', 'probe', 'spend') for arm in study.ARMS})
        data['specialists'][:2] = True
        data['returned'][2:4] = True
        data['continuing'][2] = True
        result = study.assess(data)
        self.assertTrue(result['two_consumers'] and result['earned_return'])
        self.assertFalse(result['same_life'] or result['continued_maintenance'])


if __name__ == '__main__':
    unittest.main()
