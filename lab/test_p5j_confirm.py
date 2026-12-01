import copy
import unittest

from run_p5j_confirm import SEEDS, holm, report, score, sign_p


class ConfirmationTests(unittest.TestCase):
    @staticmethod
    def synthetic(seeds=SEEDS):
        values = {"CARRY": .85, "RESET": .6, "CARRY_RESET_EVAL": .6,
                  "BAYES": .95, "WINDOW10": .75}
        return {"runs": [{"seed": seed, "metrics": {
            a: {"early": v, "late": v, "all": v, "by_step": [v]}
            for a, v in values.items()}} for seed in seeds]}

    def test_exact_sign(self):
        self.assertEqual(sign_p(28), 2 ** -28)
        self.assertEqual(sign_p(0), 1.)
        self.assertGreater(sign_p(14), .5)
        self.assertAlmostEqual(sign_p(14), .5747229903936386)

    def test_holm_monotonic_and_original_order(self):
        self.assertEqual(holm([.01, .04]), [.02, .04])
        self.assertEqual(holm([.04, .01]), [.04, .02])
        self.assertEqual(holm([.04, .05]), [.08, .08])

    def test_complete_positive_and_sorted(self):
        raw = self.synthetic(SEEDS[::-1])
        result = score(raw)
        self.assertEqual(result["status"], "SUPPORTED_BOUNDED_COMPETENCE")
        self.assertEqual([r["seed"] for r in result["rows"]], list(SEEDS))
        self.assertEqual(result["primaries"][0]["successes"], 28)
        self.assertEqual(report(result), report(score(copy.deepcopy(raw))))

    def test_incomplete_and_invalid(self):
        self.assertEqual(score(self.synthetic(SEEDS[:-1]))["status"], "INCOMPLETE")
        self.assertEqual(score(self.synthetic(range(6900, 6928)))["status"], "INCOMPLETE")
        raw = self.synthetic()
        raw["runs"][0]["metrics"]["BAYES"]["late"] = .85
        self.assertEqual(score(raw)["status"], "UNDETERMINED")
        raw = self.synthetic()
        for r in raw["runs"][:8]:
            r["metrics"]["RESET"]["late"] = .5
        self.assertEqual(score(raw)["status"], "UNDETERMINED")
        raw = self.synthetic()
        raw["runs"][0]["metrics"]["CARRY"]["by_step"] = [float("nan")]
        self.assertEqual(score(raw)["status"], "UNDETERMINED")

    def test_failed_primary_and_strict_ties(self):
        raw = self.synthetic()
        for r in raw["runs"]:
            r["metrics"]["CARRY_RESET_EVAL"]["late"] = .8
        self.assertEqual(score(raw)["status"], "NOT_ESTABLISHED")
        # Identical .10 constants subtract to exact zero at the frozen boundary.
        raw = self.synthetic()
        for r in raw["runs"]:
            r["metrics"]["CARRY"]["late"] = .10
            r["metrics"]["CARRY_RESET_EVAL"]["late"] = 0.
        result = score(raw)
        self.assertEqual(result["primaries"][1]["successes"], 0)


if __name__ == "__main__":
    unittest.main()
