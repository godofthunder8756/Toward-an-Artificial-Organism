import unittest

import numpy as np

from live_record_port_maintenance import prefer_record_work, study


class RecordPortMaintenanceTests(unittest.TestCase):
    def test_address_assay_tracks_the_physical_port_with_fixed_history(self):
        renew, protect, switch = study.joint.RENEW, study.joint.PROTECT, study.shared.LEFT
        ordinary = np.array([protect, protect, switch, renew, protect, renew])
        offer = {'port': np.array([0, 1, 0, 0, 1, 0]), 'elapsed': np.array([2, 2, 2, 5, 2, 2]),
                 'balance': np.array([1, 1, 1, 1, 0, 1]), 'last_switch': np.zeros(6, bool)}
        cue = {'witness': np.full(6, -.4)}
        ready = np.ones(6, bool)
        choice = prefer_record_work(ordinary, offer, cue, np.ones(6), ready, ready, 'ADDRESS')
        np.testing.assert_array_equal(choice, [protect, renew, switch, renew, protect, renew])
        switched = offer | {'port': 1 - offer['port']}
        choice = prefer_record_work(ordinary, switched, cue, np.ones(6), ready, ready, 'ADDRESS')
        np.testing.assert_array_equal(choice, [renew, protect, switch, renew, protect, renew])
        history = prefer_record_work(ordinary, switched, cue, np.ones(6), ready, ready, 'HISTORY')
        np.testing.assert_array_equal(history, [protect, protect, switch, renew, protect, renew])


if __name__ == '__main__':
    unittest.main()
