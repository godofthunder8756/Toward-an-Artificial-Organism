import unittest

import numpy as np

import prospective_upkeep as planner
from run_p6z_repeated_observer_upkeep import run, weather


class TestProspectiveUpkeep(unittest.TestCase):
    def setUp(self):
        self.world = weather(6300, np.repeat([1, 2], 14), 34170)

    def test_first_decision_cannot_see_future_fields_or_unpaid_reference(self):
        replacement = weather(6301, np.repeat([1, 2], 14), 34171)
        alternate = {k: v.copy() for k, v in self.world.items()}
        for field in ('truth', 'pulse', 'replenish'):
            alternate[field] = replacement[field]
        for field in ('port', 'hint', 'lesion', 'witness_noise', 'measurement_noise'):
            alternate[field][:, 1:] = replacement[field][:, 1:]
        original = planner.run(self.world, 'PROSPECTIVE', samples=4)
        changed = planner.run(alternate, 'PROSPECTIVE', samples=4)
        np.testing.assert_array_equal(original['action'][:, 0], changed['action'][:, 0])
        np.testing.assert_array_equal(original['port_flip'][:, 0], False)

    def test_planners_conserve_tokens_and_paths_match_the_exact_tree(self):
        optimum = run(self.world, None, None, 'HINDSIGHT')['cost'] @ planner.WEIGHT
        for mode in planner.MODES:
            with self.subTest(mode=mode):
                trace = planner.run(self.world, mode, samples=4)
                paid = trace['action'] != planner.WAIT
                np.testing.assert_array_equal(paid.sum(axis=1) + trace['unspent'], 1 + self.world['replenish'])
                self.assertTrue(np.all((trace['action'] != 2) | self.world['port']))
                np.testing.assert_allclose(trace['cost'], np.square(trace['states'] - self.world['truth']).mean(axis=2))
                self.assertTrue(np.all(trace['cost'] @ planner.WEIGHT >= optimum - 1e-12))

    def test_final_cost_only_accounts_for_legal_actions_and_current_belief(self):
        seen = np.zeros((2, 2))
        witness = np.ones_like(seen)
        belief = planner.Belief(.8 * witness, np.zeros_like(seen), np.zeros(2))
        engine = planner.Planner('PROSPECTIVE', samples=4)
        score = engine.scores(2, seen, witness, np.array([True, False]), np.array([1, 0]), belief)
        np.testing.assert_array_equal(score.argmin(axis=1), [2, planner.WAIT])


if __name__ == '__main__':
    unittest.main()
