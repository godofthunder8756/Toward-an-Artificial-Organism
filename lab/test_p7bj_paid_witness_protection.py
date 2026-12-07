import unittest
from unittest.mock import patch

import numpy as np

from live_paid_witness_protection import GUARD, PaidWitnessProtection
import run_p7bj_paid_witness_protection as experiment


class WitnessProtectionTests(unittest.TestCase):
    def test_paid_protection_preserves_the_previous_charge_for_one_interval(self):
        life = PaidWitnessProtection.__new__(PaidWitnessProtection)
        life.read_witness = lambda carrier: carrier['charge']
        life.write_witness = lambda carrier, values: carrier | {'charge': values}
        charged = {'charge': np.array([.4, .4, 0.]), GUARD: np.array([True, False, True])}

        def age(carrier, phase):
            return carrier | {'charge': .5 * carrier['charge']}

        with patch.object(PaidWitnessProtection.__base__, 'age', side_effect=age):
            once = life.age(charged, 11)
            twice = life.age(once, 12)
        np.testing.assert_array_equal(once['charge'], [.4, .2, 0.])
        self.assertNotIn(GUARD, once)
        np.testing.assert_array_equal(twice['charge'], [.2, .1, 0.])

    def test_same_debit_for_witness_and_dummy_and_no_simultaneous_data_protection(self):
        life = PaidWitnessProtection.__new__(PaidWitnessProtection)
        life.eligible = np.array([True, True, False])
        initial = {'balance': np.array([2, 1, 1])}
        action = np.array([experiment.study.shared.PROTECT, 0, experiment.study.shared.PROTECT])
        payment = {'choice': action, 'purchase': action, 'spent': action != 0}

        def step(funded, phase, purchase, *args):
            np.testing.assert_array_equal(funded['balance'], [1, 1, 1])
            np.testing.assert_array_equal(purchase['purchase'], [0, 0, experiment.study.shared.PROTECT])
            return funded, purchase

        with patch.object(PaidWitnessProtection.__base__, 'act_prepared', side_effect=step):
            life.protection = 'WITNESS'
            held, receipt = life.act_prepared(initial, 10, payment, None, None, None, None, None)
            life.protection = 'DUMMY'
            dummy, control = life.act_prepared(initial, 10, payment, None, None, None, None, None)
        np.testing.assert_array_equal(held[GUARD], [True, False, False])
        self.assertNotIn(GUARD, dummy)
        np.testing.assert_array_equal(receipt['purchase'], control['purchase'])
        np.testing.assert_array_equal(control['witness_protected'], False)


if __name__ == '__main__':
    unittest.main()
