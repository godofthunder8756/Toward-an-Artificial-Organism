import unittest

import numpy as np
import torch

from run_p6m_persistent_wear_evidence import footprints, regimes, select, shifted_events


class WearEvidenceTests(unittest.TestCase):
    def test_partition_covers_all_addresses_without_overlap(self):
        p = torch.eye(24)[:, :2]
        g = torch.eye(24)[:, -2:]
        banks = footprints({"CUE": p, "LEGACY": g})
        np.testing.assert_array_equal(np.sort(banks.ravel()), np.arange(24))
        self.assertTrue({0, 1}.issubset(banks[1]))
        self.assertTrue({22, 23}.issubset(banks[0]))

    def test_regime_keeps_event_count_and_selects_only_its_footprint(self):
        loc = np.arange(24).reshape(2, 12)
        batch = np.repeat([31, 32], 10)
        mode = regimes(6300, batch, 100)
        a = shifted_events(6300, batch, 25_100, loc, mode)
        b = shifted_events(6300, batch, 25_100, loc, 1 - mode)
        np.testing.assert_array_equal(a["type"], b["type"])
        np.testing.assert_array_equal(a["partner"], b["partner"])
        np.testing.assert_array_equal(a["coord"] // 12, np.broadcast_to(mode[:, None], (len(mode), 6)))
        self.assertTrue((np.diff(np.sort(a["coord"], axis=1), axis=1) > 0).all())
        self.assertEqual([int(mode[batch == b].sum()) for b in (31, 32)], [5, 5])

    def test_selection_marginalizes_over_unknown_regime(self):
        table = np.array([[.10, .20, .17], [.30, .15, .16]])
        np.testing.assert_array_equal(select(table, np.array([0., .5, 1.])), [0, 2, 1])
