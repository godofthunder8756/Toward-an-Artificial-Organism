import unittest
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np

from live_route_conditioned_probe import RouteConditionedProbe, study
import run_p7bk_route_conditioned_renewal as experiment


class RouteConditionedRenewalTests(unittest.TestCase):
    def test_adjustment_changes_only_affordable_renewal_after_a_physical_switch(self):
        mode = SimpleNamespace(controller=SimpleNamespace(inherited=lambda q, b, p: np.zeros(3, dtype=int)),
                               monitor=None, allocator=None, repair_model=None)
        allocator = RouteConditionedProbe(mode, None, 2., 1.)
        offer = {'balance': np.array([1, 0, 1]), 'port': np.array([0, 0, 0]), 'last_switch': np.array([True, True, False])}
        eligible = np.ones(3, dtype=bool)
        with patch('live_route_conditioned_probe.allocator_features', return_value=np.zeros((3, 2))), \
                patch.object(study, 'predict', return_value=np.full((3, 3), -1.)):
            observed = allocator.choose(offer, None, 15, eligible, eligible)
        np.testing.assert_array_equal(observed, [study.joint.RENEW, study.joint.KEEP, study.joint.KEEP])

    def test_probe_value_uses_the_same_error_targets_after_a_cut(self):
        loop = SimpleNamespace(assess=lambda quote: quote['score'])
        quote = {'score': np.full((1, 2, 2), .8), 'errors': np.ones((1, 2, 2), dtype=bool)}
        cut = {'score': np.full((1, 2, 2), .3), 'errors': np.zeros((1, 2, 2), dtype=bool)}
        np.testing.assert_allclose(experiment.information_gain(loop, quote, cut), [.45])

    def test_delayed_return_requires_the_first_probe_to_remain_the_source(self):
        history = [SimpleNamespace(phase=p) for p in range(10, 17)]
        observed = {'source': np.array([12, 13, 12]), 'wire': np.ones(3, dtype=bool), 'returned': np.ones(3, dtype=bool),
                    'motor_error': np.ones(3, dtype=bool), 'port_exchanges_work_15': np.ones(3, dtype=bool),
                    'rollout_timing_return_15': np.ones(3, dtype=bool)}
        with patch.object(experiment, 'renewal_stages', return_value=observed):
            outcome = experiment.one_offer_later(None, None, history, 1, np.array([True, True, False]), None, None)
        for value in outcome.values():
            np.testing.assert_array_equal(value, [True, False, False])


if __name__ == '__main__':
    unittest.main()
