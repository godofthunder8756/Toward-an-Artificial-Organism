import unittest

import numpy as np

import run_p5zs_internal_witness as study


class WitnessTests(unittest.TestCase):
    def test_exactly_two_powered_slots_transfer_to_the_witness(self):
        m = np.zeros((2, 24), dtype=np.float32)
        m[0, :6] = 1
        m[1, -6:] = 1
        result = study.payload(m)
        np.testing.assert_array_equal(result.sum(axis=1), 4)
        self.assertFalse(result[~m.astype(bool)].any())

    def test_projection_and_balanced_state_interventions(self):
        rng = np.random.default_rng(2)
        states = rng.normal(size=(24, 24)).astype(np.float32)
        w = study.projection(states)
        np.testing.assert_allclose(w.T @ w, np.eye(2), atol=1e-6)
        arms, _, donor = study.observations(1, {"batch": np.repeat([1, 2], 12)}, states, w)
        h, witness = arms["HEALTHY"]
        self.assertFalse(np.any(donor == np.arange(len(donor))))
        np.testing.assert_array_equal(arms["WITNESS_SWAP"][0], h)
        np.testing.assert_array_equal(arms["CARRIER_SWAP"][0], arms["BOTH_SWAP"][0])
        np.testing.assert_array_equal(arms["BOTH_SWAP"][1], witness[donor])

    def test_auc_for_tied_predictions_is_chance(self):
        self.assertEqual(study.auc(np.zeros(10), np.zeros(10)), .5)


if __name__ == "__main__":
    unittest.main()
