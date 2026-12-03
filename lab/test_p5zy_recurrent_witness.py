import unittest

import numpy as np

import run_p5zy_recurrent_witness as r


class TwoStageTests(unittest.TestCase):
    def test_yoked_funding_is_row_local_to_batches(self):
        groups = np.repeat([3300, 3301], 16)
        a, b = (r.events_for(6300, groups, shift) for shift in (0, 10_000))
        np.testing.assert_array_equal(groups, groups[a["partner"]])
        np.testing.assert_array_equal(groups, groups[b["partner"]])
        self.assertFalse(np.array_equal(a["coord"], b["coord"]))
        spend = np.arange(len(groups)) % 3 == 0
        np.testing.assert_array_equal(np.bincount(groups, weights=spend),
                                      np.bincount(groups, weights=spend[a["partner"]]))

    def test_stage_uses_two_maintenance_slots_for_the_witness(self):
        state = np.ones((4, 24), dtype=np.float32)
        mask = np.zeros_like(state)
        mask[:, :6] = 1
        projection = np.eye(24, 2, dtype=np.float32)
        event = {"jitter": np.zeros_like(state), "witness_noise": np.zeros((4, 2), dtype=np.float32)}
        measured, prediction, work = r.stage(state, mask, projection, event, 4)
        np.testing.assert_array_equal(measured[:, :4], state[:, :4])
        self.assertTrue((measured[:, 4:] < 1).all())
        np.testing.assert_array_equal(prediction, state[:, :2])
        np.testing.assert_array_equal(work, np.full(4, 24))

    def test_damage_uses_the_common_donor_and_recipient_coordinates(self):
        healthy = np.arange(12, dtype=np.float32).reshape(3, 4)
        event = {"type": np.array([0, 1, 2]), "coord": np.array([[0, 2], [0, 1], [1, 3]]),
                 "partner": np.array([1, 2, 0])}
        observed = r.damage(healthy, healthy + 20, event)
        np.testing.assert_array_equal(observed, [[0, 1, 2, 3], [28, 29, 6, 7], [8, 0, 10, 0]])
        np.testing.assert_array_equal(healthy, np.arange(12).reshape(3, 4))
