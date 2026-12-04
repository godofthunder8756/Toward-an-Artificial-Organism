import unittest

import numpy as np

import run_p6zi_selective_witness_upkeep as upkeep


class TestSelectiveWitnessUpkeep(unittest.TestCase):
    def test_ranked_power_matches_each_batch_quota(self):
        batch = np.array([4, 4, 4, 5, 5, 5, 5])
        benefit = np.array([.1, .5, .1, .1, .4, .2, .1])
        mask = upkeep.half_quota(batch, {'oracle': benefit})['oracle']
        np.testing.assert_array_equal(np.flatnonzero(mask), [1, 4, 5])

    def test_held_batches_cannot_supply_their_own_labels(self):
        rng = np.random.default_rng(82)
        n = 48
        batch = np.repeat([1, 2, 3, 4], 12)
        power, halt = rng.uniform(.5, 1., (2, n))
        data = {'batch': batch, 'raw': rng.normal(size=n), 'context': rng.normal(size=(n, 2)), 'stratum': np.zeros(n),
                'power': power, 'halt': halt, 'difference': power - halt, 'legacy': np.ones((n, 2))}
        _, original = upkeep.allocate(6300, data, data)
        revised = data | {'difference': data['difference'] + (batch == 2) * 100.}
        _, altered = upkeep.allocate(6300, revised, data)
        np.testing.assert_array_equal(original['LEARNED_score'][batch == 2], altered['LEARNED_score'][batch == 2])


if __name__ == '__main__':
    unittest.main()
