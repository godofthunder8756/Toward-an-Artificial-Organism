import unittest

import numpy as np

from live_dual_record_readers import OLDER_AGE, OLDER_WITNESS, world_view


class DualRecordReadersTests(unittest.TestCase):
    def test_world_only_view_keeps_primary_cues_and_uses_displaced_age(self):
        current = {'witness': np.array([.51, .42, .31, -.43]), 'elapsed': np.array([1, 1, 2, 1]),
                   'port': np.array([1, 0, 1, 0]), OLDER_WITNESS: np.array([-.51, -.6, .001, .48]),
                   OLDER_AGE: np.array([3, 7, 4, 4])}
        eligible = np.array([True, True, True, False])
        split, chosen = world_view(current, eligible, 'SPLIT')
        np.testing.assert_array_equal(chosen, [True, False, False, False])
        np.testing.assert_array_equal(split['witness'], [-.51, .42, .31, -.43])
        np.testing.assert_array_equal(split['elapsed'], [3, 1, 2, 1])
        np.testing.assert_array_equal(split['port'], current['port'])
        np.testing.assert_array_equal(current['witness'], [.51, .42, .31, -.43])
        mirror, mirrored = world_view(current, eligible, 'MIRROR')
        np.testing.assert_array_equal(mirrored, chosen)
        np.testing.assert_array_equal(mirror['witness'], [.51, .42, .31, -.43])
        latest, unavailable = world_view(current, eligible, 'LATEST')
        self.assertIs(latest, current)
        self.assertFalse(unavailable.any())


if __name__ == '__main__':
    unittest.main()
