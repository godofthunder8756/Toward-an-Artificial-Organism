import unittest

import numpy as np

from run_p6g_live_cue_and_repair import choose, coherent


class LivePairingTests(unittest.TestCase):
    def test_paired_outcomes_select_whole_rows(self):
        a = np.arange(6).reshape(3, 2)
        b = -a
        np.testing.assert_array_equal(choose(a, b, np.array([True, False, True])),
                                      [[0, -1], [2, 3], [-4, -5]])

    def test_a_live_payoff_mismatch_breaks_pairing(self):
        locked = ("batch", "target", "query", "current", "nominal", "first", "map", "prediction", "score", "fault",
                  "residual", "history_audit", "when", "work")
        outcomes = ("payoff", "live_state", "choice", "risk", "answer", "clear")
        base = dict.fromkeys(locked, np.zeros(3))
        stay = base | dict.fromkeys(outcomes, np.zeros(3)) | {"spent": np.zeros(3, dtype=bool)}
        paid = base | dict.fromkeys(outcomes, np.ones(3)) | {"spent": np.ones(3, dtype=bool)}
        use = np.array([False, True, False])
        local = base | {k: choose(stay[k], paid[k], use) for k in outcomes} | {"spent": use}
        self.assertTrue(coherent(stay, paid, local))
        local["payoff"][0] = 3.
        self.assertFalse(coherent(stay, paid, local))
