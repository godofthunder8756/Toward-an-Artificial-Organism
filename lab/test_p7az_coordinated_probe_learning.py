import unittest
from unittest.mock import Mock, patch

import numpy as np

import run_p7az_coordinated_probe_learning as study


class CoordinatedProbeTests(unittest.TestCase):
    def test_action_value_is_measured_against_saving(self):
        loss = np.array([[.2, .1, .25, .05], [.35, .27, .29, .5]])
        np.testing.assert_allclose(study.score_costs(loss), [[.1, -.05, .15], [.08, .06, -.15]])

    def test_decision_immediately_after_rewiring_observes_the_once_aged_state(self):
        life, control = Mock(), Mock()
        initial, after, aged = {'state': 'start'}, {'state': 'written'}, {'state': 'aged'}
        choice = np.array([study.shared.LEFT, study.shared.RENEW, study.shared.KEEP])
        paid = {'choice': choice, 'spent': np.array([True, True, False]), 'bought': np.array([False, True, False])}
        life.age.return_value = aged
        control.step.return_value = after, paid
        quote = {'port': np.array([0, 0, 1])}
        with patch.object(study.study, 'inspect', return_value=quote) as inspect:
            physical, prepared, observed, trace = study.first_step(life, control, initial,
                                                                  {'elapsed': np.array([1, 4, 2])}, choice)
        self.assertIs(physical, after)
        self.assertIs(prepared, aged)
        self.assertIs(trace, paid)
        life.age.assert_called_once_with(after, study.study.MEASURE)
        np.testing.assert_array_equal(inspect.call_args.args[3], [2, 1, 3])
        np.testing.assert_array_equal(observed['last_switch'], [True, False, False])
        np.testing.assert_array_equal(observed['last_probe'], [False, True, False])
