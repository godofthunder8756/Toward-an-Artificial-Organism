import unittest

import numpy as np

import run_p5zh_specialists as study


class SpecialistContactTests(unittest.TestCase):
    def test_balanced_six_contact_training_masks(self):
        mask = study.MASKS
        self.assertEqual(mask.shape, (96, 6))
        self.assertEqual(len(np.unique(mask, axis=0)), 96)
        np.testing.assert_array_equal(np.bincount(mask.ravel()), 24)

    def test_marginal_is_positive_for_a_coordinate_that_reduces_loss(self):
        losses = np.ones((3, 96, 2))
        include = (study.MASKS == 5).any(axis=1)
        losses[:, include, 0] = 0
        gains = study.contributions(losses)
        np.testing.assert_allclose(gains[:, 0, 5], 1.)
        np.testing.assert_allclose(gains[:, 1], 0., atol=1e-12)

    def test_split_and_shared_choose_different_contacts_under_same_partition(self):
        scores = np.zeros((1, 2, 24))
        scores[0, 0, [0, 1, 2]] = -1.
        scores[0, 1, [6, 7, 8]] = -3.
        partition = np.arange(24).reshape(2, 12)
        split = study.choose(scores, partition, "SPLIT")
        shared = study.choose(scores, partition, "SHARED")
        np.testing.assert_array_equal(split[0, :3], [0, 1, 2])
        np.testing.assert_array_equal(shared[0, :3], [6, 7, 8])
        live, work = study.maintain(np.ones((1, 24), dtype=np.float32), split)
        self.assertEqual(work, 96)
        np.testing.assert_array_equal(np.flatnonzero(live[0] == 1), split[0])


if __name__ == "__main__":
    unittest.main()
