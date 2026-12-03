import unittest

from run_p6o_live_observer_upkeep import gate


class LiveObserverGateTests(unittest.TestCase):
    def test_operational_mediation_and_joint_payoff_are_separate(self):
        own = {"auc": [.95, .96], "query": .03, "payoff": 3., "cal_mse": .001}
        yoke = {"auc": [.80, .81], "query": .031, "payoff": 2.99, "cal_mse": .04}
        arms = {"OWN": own, "YOKE": yoke, "OWN_CROSS": yoke, "YOKE_CROSS": own}
        r = gate(arms, .08)
        self.assertTrue(r["observer"])
        self.assertFalse(r["joint"])
        self.assertFalse(gate(arms, .01)["observer"])

    def test_improved_fault_detection_without_crossed_effect_is_insufficient(self):
        own = {"auc": [.98, .97], "query": .01, "payoff": 3.03, "cal_mse": .001}
        yoke = {"auc": [.81, .82], "query": .03, "payoff": 3., "cal_mse": .04}
        arms = {"OWN": own, "YOKE": yoke, "OWN_CROSS": own, "YOKE_CROSS": yoke}
        r = gate(arms, .09)
        self.assertFalse(r["observer"])
        self.assertTrue(r["joint"])
