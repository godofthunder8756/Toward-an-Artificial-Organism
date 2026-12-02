"""Small fixtures exercise data boundaries and forecast interventions."""
import unittest

import numpy as np
import torch

from trackc_swap.monitor_forecast import Forecast, donors, partitions, select_rows, transplant


class ForecastTests(unittest.TestCase):
    def test_features_exclude_target_and_hidden_fields(self):
        rows = np.arange(2 * 9 * 8).reshape(2, 9, 8)
        audit = np.zeros((2, 9, 9))
        audit[0, 8, :2] = 1
        x, y, b = select_rows({"features": rows, "audit_labels": audit, "ids": np.array([[52, 1], [52, 2]])})
        np.testing.assert_array_equal(x, rows[:1, :8, :5])
        np.testing.assert_array_equal(y, [1])
        np.testing.assert_array_equal(b, [52])

    def test_donors_preserve_suffix_and_precede_target(self):
        x = torch.arange(18 * 8 * 5).reshape(18, 8, 5).float()
        batches = np.repeat([52, 53], 9)
        idx, dist = donors(x.numpy(), batches, 51)
        self.assertTrue(np.all(batches != batches[idx]))
        self.assertTrue(np.isfinite(dist).all())
        changed = transplant(x, idx)
        torch.testing.assert_close(changed[:, 6:], x[:, 6:])
        torch.testing.assert_close(changed[:, :6, 4], x[:, :6, 4])
        torch.testing.assert_close(changed[:, :6, :4], x[idx, :6, :4])

    def test_matched_restrictions(self):
        x = torch.randn(4, 8, 5)
        changed = x.clone()
        changed[:, :6, 0] += 10
        for arm in ("suffix_gru", "suffix_mlp", "suffix_logistic", "confidence"):
            model = Forecast(arm)
            torch.testing.assert_close(model(x), model(changed), rtol=0, atol=0)
        self.assertEqual([int(m.sum()) for m in partitions(np.arange(80))], [40, 12, 28])


if __name__ == "__main__":
    unittest.main()
