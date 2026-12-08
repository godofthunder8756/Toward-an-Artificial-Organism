import unittest

import numpy as np

import run_p7bp_state_observability_audit as trial


class StateObservabilityAuditTests(unittest.TestCase):
    def test_archive_matching_disambiguates_identical_coordinates(self):
        tape = {'offset': [1, 1], 'phase': [12, 12], 'batch_row': [0, 0],
                'raw_cues': np.array([[1.], [2.]])}
        missed, cursor = trial.match_rows(tape, 0, (1, 12), [0], np.array([[9.]]))
        np.testing.assert_array_equal(missed, [])
        first, cursor = trial.match_rows(tape, cursor, (1, 12), [0], np.array([[1.]]))
        np.testing.assert_array_equal(first, [0])
        second, cursor = trial.match_rows(tape, cursor, (1, 12), [0], np.array([[2.]]))
        np.testing.assert_array_equal(second, [0])
        self.assertEqual(cursor, 2)


if __name__ == '__main__':
    unittest.main()
