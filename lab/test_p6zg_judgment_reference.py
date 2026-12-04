import unittest

import numpy as np

import run_p6zg_judgment_reference as reference


class TestJudgmentReference(unittest.TestCase):
    def test_purchases_are_restricted_to_an_exact_quota_of_eligible_checks(self):
        available = np.array([True, True, True, False, True, True, False, True, True, True, True, True])
        batch = np.repeat([4820, 4821], 6)
        ranking = np.arange(len(batch))
        selected = reference.assignments(available, batch, {'value': ranking, 'control': -ranking})
        np.testing.assert_array_equal(np.flatnonzero(selected['value']), [5, 11])
        np.testing.assert_array_equal(np.flatnonzero(selected['control']), [0, 7])
        for choice in selected.values():
            self.assertFalse(np.any(choice & ~available))

    def test_added_measurement_preserves_before_features(self):
        baseline = np.array([[0., 2.], [0., 5.]])
        revision = np.array([[-.2, .1], [.05, -.3]])
        augmented = reference.post_features(baseline, revision)
        np.testing.assert_array_equal(augmented[:, :2], baseline)
        np.testing.assert_array_equal(augmented[:, 2:4], revision)
        np.testing.assert_array_equal(augmented[:, 4:], np.abs(revision))


if __name__ == '__main__':
    unittest.main()
