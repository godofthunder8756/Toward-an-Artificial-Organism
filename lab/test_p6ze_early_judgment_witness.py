import unittest

import numpy as np
import torch

import run_p6ze_early_judgment_witness as witness


class TestEarlyJudgmentWitness(unittest.TestCase):
    def test_cache_and_acquired_use_one_bounded_scalar(self):
        generator = torch.Generator().manual_seed(43)
        early = torch.randn((20, 25), generator=generator)
        late = torch.randn((20, 10), generator=generator)
        for mode in ('CACHE', 'ACQUIRED'):
            model = witness.Witness(mode, early, late)
            code = model.code(early)
            self.assertEqual(code.shape, (20, 1))
            self.assertTrue(torch.all(code.abs() <= .55))
            self.assertEqual(model.read(late, code).shape, (20, 2))
        model = witness.Witness('LATE', early, late)
        torch.testing.assert_close(model.code(early), model.code(early.flip(0)))

    def test_fixed_coverage_query_selection(self):
        risk = np.column_stack((np.array([.8, .1, .2, .3, .3, .6, .2, .1]), np.full(8, .3)))
        errors = np.column_stack((np.array([True, False, False, False, False, True, False, False]), np.ones(8, bool)))
        result, path = witness.decision_metrics(risk, errors, np.repeat([4200, 4201], 4))
        self.assertEqual(result['error_75'], 0.)
        self.assertEqual(path.shape, (8, 4))


if __name__ == '__main__':
    unittest.main()
