import unittest

import numpy as np

import run_p6zn_route_order_reduction as audit


class TestRouteOrderReduction(unittest.TestCase):
    def test_physical_audit_fields_are_in_the_timed_archive(self):
        fields = {*audit.FLOAT, *audit.FIELDS, *audit.EXACT, 'now_cal', 'now_cue', 'first_drop', 'drop'}
        self.assertTrue(fields <= set(audit.timed.KEEP), fields - set(audit.timed.KEEP))

    def test_coupling_is_required_for_this_constructed_order_effect(self):
        state = np.array([[.5, .25], [-.5, .2], [0., .5]], dtype=np.float32)
        d = .7
        zero, _ = audit.coupling_example(state, d, amount=0.)
        np.testing.assert_array_equal(zero, np.zeros_like(zero))
        actual, predicted = audit.coupling_example(state, d, amount=.1)
        np.testing.assert_allclose(actual, predicted, rtol=0, atol=1e-12)
        np.testing.assert_allclose(actual[:, 1], [+.0255, -.0255, 0.], rtol=0, atol=1e-12)


if __name__ == '__main__':
    unittest.main()
