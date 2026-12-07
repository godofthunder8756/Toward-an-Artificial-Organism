import unittest

import numpy as np

import run_p7bh_record_consequence_credit as experiment


class RecordCreditTests(unittest.TestCase):
    def test_state_conditional_credit_has_the_same_mean_as_the_yoked_control(self):
        data = {'immediate': np.ones((3, 2)), 'late': np.ones((3, 2)),
                'without_record': np.array([[1., 1.5], [1., .5], [1., 7.]]),
                'paired': np.array([[False, True], [False, True], [False, False]])}
        labels = experiment.training_targets(data)
        relative = labels['RECORD'] - labels['HORIZON']
        np.testing.assert_allclose(relative[:, 1], experiment.DISCOUNT * np.array([-.5, .5, 0.]))
        np.testing.assert_array_equal(relative[:, 0], 0.)
        np.testing.assert_allclose(labels['YOKED'].mean(0), labels['RECORD'].mean(0))
        np.testing.assert_array_equal(labels['IMMEDIATE'], data['immediate'])

    def test_a_timed_record_requires_the_same_source_and_reciprocal_port_mediation(self):
        stages = {'port_exchanges_work_14': np.array([True, True, False, True]),
                  'rollout_timing_return_14': np.array([True, False, True, True]),
                  'wiring_only_timing_return_14': np.array([False, True, True, False])}
        kept, suppressed = experiment.directions(stages, np.array([True, True, True, False]), 11)
        np.testing.assert_array_equal(kept, [True, False, False, False])
        np.testing.assert_array_equal(suppressed, [False, True, False, False])

    def test_two_stages_of_one_life_count_only_once_toward_replication(self):
        n = 38
        use = np.ones(n, dtype=bool)
        use[-1] = False
        data = {'eligible': use, 'booked': use}
        for arm in experiment.ARMS:
            data.update({f'{arm}_{p}_{k}': np.zeros(n, dtype=bool)
                         for p in experiment.previous.DECISIONS for k in experiment.COUNTS})
            data.update({f'{arm}_{metric}': np.zeros(n) for metric in experiment.METRICS})
        for p in (11, 12):
            data[f'RECORD_{p}_earlier_original'][[0, n - 1]] = True
        result = experiment.assess(data)
        self.assertEqual(result['RECORD']['earlier_original'], 2)
        self.assertEqual(result['RECORD']['lives']['earlier_original'], 1)
        self.assertTrue(result['RECORD']['passes']['earlier_original'])
        self.assertFalse(result['causal_advantage'])


if __name__ == '__main__':
    unittest.main()
