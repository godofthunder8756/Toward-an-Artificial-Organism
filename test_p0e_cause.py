"""Tests for P0e (run_p0e_cause.py): P0b's frozen tests on P0d's agents."""
import inspect
import json
import unittest
from unittest import mock

import run_p0a_repair as P0A
import run_p0b_cause as P0B
import run_p0d_acquire as D
import run_p0e_cause as E


def _p0b(overall, n1=28, n2=28):
    return {"overall": overall, "P0B_1": {"n": n1}, "P0B_2": {"n": n2}}


class TestP0e(unittest.TestCase):
    def test_agents_are_p0ds_confirmation_agents(self):
        self.assertEqual(E.SEEDS, list(range(6300, 6328)))
        self.assertEqual(E.SEEDS, D.CONF_SEEDS)
        self.assertEqual(D.SELECTED, "ent")
        self.assertFalse(set(E.SEEDS) & (set(P0B.SETS["discovery"]) | set(P0B.SETS["confirm"])))

    def test_weights_are_the_ones_p0d_analysed(self):
        self.assertEqual(E.check_weights(), [])

    def test_reference_is_p0ds_analysis(self):
        ref = E.reference()
        self.assertEqual(sorted(ref, key=int), [str(s) for s in E.SEEDS])
        with open(E.P0D_RAW) as fh:
            ev = {str(r["seed"]): r["arms"]["SELF"] for r in json.load(fh)["raw"]["eval"]}
        for s, v in ref.items():
            self.assertEqual(v["own"], ev[s]["natural"]["payoff_life"])
            self.assertEqual(v["cause"], ev[s]["push"]["cause"])

    def test_p0b_is_reused_unchanged(self):
        src = inspect.getsource(E)
        self.assertIn("P0B.analyse_seed", src)
        self.assertIn("P0B.score(raw)", src)
        self.assertEqual(P0B.VERSION, 2)
        self.assertEqual(P0B.FIT_SHARE, 0.8)
        self.assertTrue(set(P0B.SOURCES) <= set(E.SOURCES))
        self.assertIn("P0E_CAUSE_PROTOCOL.md", E.SOURCES)

    def test_label_rules(self):
        cases = [(_p0b("INTEGRITY_VARIABLE_DRIVES_MAINTENANCE"), "INTEGRITY_VARIABLE_DRIVES_MAINTENANCE"),
                 (_p0b("INTEGRITY_VARIABLE_DRIVES_MAINTENANCE", n1=19), "UNDETERMINED"),
                 (_p0b("NECESSARY_NOT_SHOWN_CAUSAL", n2=19), "UNDETERMINED"),
                 (_p0b("INVALID", n1=5), "INVALID"),
                 (_p0b("OFF_THE_INTEGRITY_AXIS", n1=20, n2=20), "OFF_THE_INTEGRITY_AXIS"),
                 (_p0b("CAUSAL_NOT_NECESSARY"), "CAUSAL_NOT_NECESSARY")]
        for sc, want in cases:
            with mock.patch.object(P0B, "score", return_value=sc):
                got = E.score({})
            self.assertEqual(got["p0e"], want)
            self.assertEqual(got["p0b_printed"], sc["overall"])
            self.assertIn(got["p0e"], E.LABELS)

    def test_report_keeps_p0bs_body(self):
        sc = {"p0e": "X", "p0b_printed": "Y", "n_min_ok": {"P0B_1": True, "P0B_2": True}, "p0b": {}}
        with mock.patch.object(P0B, "report", return_value="# t\n\n**Overall: Y.** body\n"):
            rep = E.report(sc, "T")
        self.assertTrue(rep.startswith("# T\n\n**P0e: X.**"))
        self.assertTrue(rep.endswith("**Overall: Y.** body\n"))
        self.assertEqual(rep.count("# "), 1)

    def test_iters_match_p0ds_weights(self):
        self.assertEqual(D.VARIANTS["ent"]["iters"], P0A.ITERS)
        self.assertTrue(E.weight_path(6300).endswith(f"seed6300_SELF_{P0A.ITERS}.pt"))

    def test_no_operator_variables(self):
        src = inspect.getsource(E).lower()
        for word in ("operator_", "shutdown_", "host_", "kill", "terminate("):
            self.assertNotIn(word, src)


if __name__ == "__main__":
    unittest.main()
