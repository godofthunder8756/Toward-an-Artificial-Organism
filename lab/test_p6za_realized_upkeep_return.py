import unittest

import numpy as np

import run_p6z_repeated_observer_upkeep as upkeep
from run_p6za_realized_upkeep_return import return_targets, train_rollout


class TestRealizedUpkeepReturn(unittest.TestCase):
    def test_parent_targets_use_realized_child_loss_in_each_branch(self):
        loss = np.array([[2., 3., 4., 5.], [1., 0., 3., 7.]])
        future = {(2, a): np.array([float(a), float(9 - a)]) for a in range(4)}
        x = return_targets((2,), loss, future, .5)
        np.testing.assert_array_equal(x, [[1., 2.5, 4., 5.5], [9.5, 8., 8.5, 9.5]])

    def test_paired_return_uses_wait_as_zero_and_respects_feasibility(self):
        worlds = upkeep.weather(6, np.repeat([1, 2], 64), 34100)
        levels = upkeep.tree(worlds)
        fitted = train_rollout(levels, paired=True)
        for step, nodes in enumerate(levels):
            for node in nodes.values():
                score = upkeep.actions(node['features'], node['legal'], fitted[step])
                np.testing.assert_array_equal(score[:, upkeep.WAIT], 0.)
                self.assertTrue(np.all(np.isinf(score[~node['legal']])))
        result = upkeep.run(worlds, fitted, None, 'HORIZON')
        np.testing.assert_array_equal((result['action'] != upkeep.WAIT).sum(axis=1) + result['unspent'],
                                      1 + worlds['replenish'])


if __name__ == '__main__':
    unittest.main()
