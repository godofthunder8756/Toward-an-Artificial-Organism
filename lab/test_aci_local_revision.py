"""Local revision: independent distance calculations and paired archive checks."""
import gzip
import hashlib
import json
import math
from collections import Counter
from pathlib import Path
from statistics import mean

import pytest
import torch

from lab import aci_local_revision as study


def test_correct_the_rule_not_the_observed_sign():
    prior = torch.ones((5, 5), dtype=torch.float64)
    prior[:, 4] = -1
    anchors = torch.zeros_like(prior)
    anchors[0, 0] = anchors[0, 2] = 1
    check = torch.zeros_like(prior)
    check[4, 2] = -1
    choices = study.revise(prior, anchors, check)
    assert choices["local_flip"][4, 4] == 1
    assert choices["local_flip"][0, 4] == -1
    assert choices["local_flip"][2, 2] == 0
    assert choices["local_veto"][4, 4] == 0
    assert choices["global_veto"][0, 4] == 0
    for route in choices.values():
        assert torch.equal(route[anchors != 0], anchors[anchors != 0])
        assert route[4, 2] == -1
    assert torch.equal(study.revise(prior, anchors, -check)["local_flip"], prior)
    with pytest.raises(ValueError, match="separate"):
        study.revise(prior, anchors, anchors)


def test_no_unobserved_information_enters_decision():
    state = study.base.model.make_initial_state()
    state["intra"][3:9] += 0.03
    sources = torch.zeros_like(state["S"], dtype=torch.bool)
    sources[19:21, 10] = True
    third = torch.zeros_like(sources)
    third[21, 11] = True
    prior = torch.ones_like(state["S"])

    def estimate(access):
        paid, anchors, _ = study.observe(state, access, sources, 1)
        final, check, _ = study.observe(paid, access, third, 1)
        return final, study.revise(prior, anchors, check)

    access = torch.where(third, -prior, prior)
    a, policies = estimate(access)
    b, others = estimate(torch.where(sources | third, access, -access))
    assert all(torch.equal(a[k], b[k]) for k in a)
    assert all(torch.equal(policies[k], others[k]) for k in policies)


def check_forecasts(record):
    sites = record["anchors"] + record["third"]
    coords = record["unmeasured"]
    assert len(sites) == len(set(map(tuple, sites))) == 3
    assert len(set(map(tuple, coords))) == len(coords) == len(record["truth"])
    assert set(map(tuple, coords)).isdisjoint(map(tuple, sites))
    signals = record["signals"]
    assert len(signals) == 3 and set(signals) <= {-1., 1.}
    arms = record["outcomes"]
    for arm in arms.values():
        assert len(arm["prediction"]) == len(coords)
        assert 0 <= arm["delivery"] <= 1
        assert all(math.isfinite(arm[k]) and arm[k] >= 0 for k in ("motor_error", "catalyst_error"))
    for i, (x, y) in enumerate(coords):
        values = {k: o["prediction"][i] for k, o in arms.items()}
        d = [(x - a)**2 + (y - b)**2 for a, b in sites]
        original = values["unchanged"]
        assert -1 <= original <= 1 and values["split"] == 0
        change = record["opposed"]
        assert values["global_veto"] == (0 if change else original)
        a, b = min(d[:2]), d[2]
        assert values["local_veto"] == (0 if change and b < a else original)
        scale = (b - a) / (b + a) if change else 1.
        assert values["local_flip"] == original * ((scale > 0) - (scale < 0))
        assert math.isclose(values["graded"], original * scale, abs_tol=1e-12)
        weights = [1 / ((x - u)**2 + (y - v)**2) for u, v in sorted(sites)]
        expected = sum(w * s for w, s in zip(weights, signals)) / sum(weights)
        assert math.isclose(values["interpolate"], expected, abs_tol=1e-12)


def test_complete_paired_archive():
    source = Path(study.__file__)
    report = json.loads(gzip.decompress(source.with_name("aci_local_revision_results.json.gz").read_bytes()))
    for path in (source, study.ARCHIVE):
        assert report["sha256"][path.name] == hashlib.sha256(path.read_bytes()).hexdigest()
    assert report["governance"] == study.base.FLAGS and report["status"] == "engineering_only"
    assert [r["seed"] for r in report["rows"]] == list(range(26116, 26132))
    skipped = Counter()
    conflicts = Counter()
    scores = []
    for row in report["rows"]:
        assert [p["shape"] for p in row["panels"]] == ["halves", "quadrants"]
        for panel in row["panels"]:
            assert set(panel["frames"]) == {"body", "world", "reversed", "partial", "island", "mosaic"}
            for name, record in panel["frames"].items():
                if "skipped" in record:
                    skipped[name] += 1
                    assert record["ties"] > 1 and "outcomes" not in record
                    continue
                check_forecasts(record)
                conflicts[name] += record["opposed"]
                if name == "partial":
                    arms = record["outcomes"]
                    scores.append(arms["local_flip"]["motor_error"] / arms["split"]["motor_error"])
    assert skipped == {"reversed": 2, "island": 4, "mosaic": 10}
    assert conflicts == {"body": 3, "world": 2, "reversed": 2, "partial": 23, "island": 11, "mosaic": 8}
    assert len(scores) == 32 and round(mean(scores), 4) == 0.4341
