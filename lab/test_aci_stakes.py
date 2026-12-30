"""Checks of decision provenance, feedback-only fits and held-site scoring."""
import gzip
import hashlib
import itertools
import json
import math

import pytest

from lab import aci_stakes as study
from lab import aci_stakes_check as check
from lab import aci_stakes_ties as ties
from lab import aci_stakes_transfer as transfer


def archive(suffix):
    path = study.HERE / f"aci_stakes{suffix}_results.json"
    report = json.loads(path.read_bytes() if suffix == "_ties"
                        else gzip.decompress(path.with_suffix(".json.gz").read_bytes()))
    assert report["governance"] == study.parent.base.FLAGS
    for name, value in report["sha256"].items():
        assert hashlib.sha256((study.HERE / name).read_bytes()).hexdigest() == value
    return report


def test_feedback_and_disjoint_grid():
    rows = study.records()
    data = archive("")
    test = {(s, p, f): rec for s, p, f, rec in study.cases(rows[8:])}
    assert len(test) == 89
    for panel in data["panels"]:
        fit = panel["fit"]
        assert fit == study.calibrate(rows[:8], panel["costs"])
        assert sum(map(sum, fit["counts"])) == 5049
        assert all(fit["counts"][b % 4][b] == 0 for b in range(5))
        assert fit["losses"] == panel["costs"]
        grid = set()
        for trial in panel["trials"]:
            context = trial["context"]
            key = trial["seed"], trial["shape"], trial["frame"]
            grid.add((key, context))
            record = test[key]
            values = record["outcomes"]["graded"]["prediction"]
            assert trial["decisions"]["learned"] == trial["decisions"]["known"]
            assert set(trial["decisions"]) == set(study.ARMS)
            for arm, bits in trial["decisions"].items():
                assert set(bits) <= {"0", "1"}
                total = 0
                for bit, v, y in zip(bits, values, record["truth"], strict=True):
                    if bit == "1":
                        assert v != 0
                        total += 1 if v*y > 0 else -panel["costs"][context]
                assert total == trial["gains"][arm]
        assert grid == set(itertools.product(test, range(4)))
        assert len(grid) == len(panel["trials"])
        assert sum(t["gains"]["learned"] for t in panel["trials"]) == 6735
    assert data["panels"][0]["fit"]["reliability"] == data["panels"][1]["fit"]["reliability"]
    assert data["panels"][0]["fit"]["losses"] == data["panels"][1]["fit"]["losses"][::-1]


def test_fractional_choice_and_abstention():
    for p, k in itertools.product((0.4, 0.8, 0.93), study.COSTS):
        chosen = transfer.dose(p, k)

        def loss(d):
            return p * (1 - d)**2 + (1 - p) * (1 + k*d)**2

        assert 0 <= chosen <= 1
        assert loss(chosen) <= min(loss(i/100) for i in range(101)) + 1e-12
    with pytest.raises(ValueError):
        transfer.dose(1.01, 4)


def test_spatial_masks_and_native_scores():
    sources = {(s, p, f): rec for s, p, f, rec in study.cases(study.records()[8:])}
    for label in ("_transfer", "_check"):
        rows = archive(label)["rows"]
        assert [r["seed"] for r in rows] == list(range(26124, 26132))
        seen = []
        for row in rows:
            for case in row["cases"]:
                key = row["seed"], case["shape"], case["frame"]
                seen.append(key)
                record = sources[key]
                values = record["outcomes"]["graded"]["prediction"]
                if label == "_check":
                    measured = set()
                    assert set(case["reports"]) == {"high", "low", "spread"}
                    for name, report in case["reports"].items():
                        points = report["points"]
                        assert len(set(points)) == 4
                        assert points == check.select(values, record["unmeasured"])[name]
                        assert report["responses"] == [record["truth"][i] for i in points]
                        wrong = sum(values[i] * record["truth"][i] < 0 for i in points)
                        assert report["veto"] == (wrong >= 2)
                        measured.update(points)
                    assert case["remaining"] == sorted(set(range(len(values))) - measured)
                assert case["paid"] > 0
                assert [t["context"] for t in case["trials"]] == list(range(4))
                for trial in case["trials"]:
                    scores = trial["scores"]
                    assert scores["reserve"]["dose"] == 0
                    assert all(math.isfinite(v) and v >= 0 for s in scores.values() for v in s.values())
                    if label == "_transfer":
                        assert scores["learned"] == scores["known"]
                    if trial["context"] == 3:
                        assert scores["learned"] == scores["reserve"]
        assert len(seen) == len(sources) and set(seen) == set(sources)


def test_exact_ties_against_enumeration():
    sample = [(1., True), (1., False), (0.5, False), (0.5, True),
              (-0.5, True), (-0.5, False), (0.25, False)]
    combos = list(itertools.combinations(sample, 4))
    for policy, sign in (("high", 1), ("low", -1), ("random", 0)):
        scores = [sign * sum(abs(v) for v, _ in c) for c in combos]
        best = [c for s, c in zip(scores, combos) if s == max(scores)]
        expected = sum(sum(miss for _, miss in c) >= 2 for c in best) / len(best)
        assert ties.veto_probability(sample, policy) == pytest.approx(expected)
    assert archive("_ties")["cases"] == ties.run()
