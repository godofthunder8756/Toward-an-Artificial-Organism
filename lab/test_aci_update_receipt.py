"""Independent arithmetic and intervention checks on the engineering archive."""
import gzip
import hashlib
import json
from itertools import product
from pathlib import Path

import numpy as np
import pytest

from lab import aci_diagnostic_choice as diagnostic
from lab import aci_update_receipt as study


def test_diagnostic_abstains_on_overlap_and_uses_minimal_sufficient_contrast():
    coeff = ((0., 1.), (-1., 1.))
    share = diagnostic.choose(coeff, 0.06)
    assert share == 0.4
    values = diagnostic.forecast(coeff, share)
    assert diagnostic.identify(values, 0.45, 0.06) == 0
    assert diagnostic.identify(values, 0.5, 0.1) is None
    assert diagnostic.identify(values, 3., 0.1) is None
    assert diagnostic.choose(((0., 0.), (1., 0.)), 0.06) == 0.5


def test_diagnostic_archive_and_bounded_noise():
    path = Path(__file__).with_name("aci_update_receipt_results.json.gz")
    sensitivity = json.loads(path.with_name("aci_diagnostic_choice_results.json").read_bytes())
    assert sensitivity["archive_sha256"] == hashlib.sha256(path.read_bytes()).hexdigest()
    rows = json.loads(gzip.decompress(path.read_bytes()))["rows"]
    assert diagnostic.evaluate(rows) == sensitivity["results"]
    for panel in sensitivity["results"]:
        assert sum(s["total"] for s in panel["scores"]) == 1728
        for score in panel["scores"]:
            assert score["wrong"] == 0
            assert 3 * score["guaranteed"] <= score["correct"] <= score["total"]


def read(write, gain, interface):
    base = np.array([write["positive"], write["negative"]])
    increments = np.array([write["dp"], write["dn"]])
    pos, neg = np.clip(base + gain * increments, 0, 1.25)
    return float(np.clip((pos - neg) @ write["cues"][interface], -1.2, 1.2))


def price(write):
    return 0.015 * np.abs([write["dp"], write["dn"]]).sum()


def test_ambiguity_blocks_only_the_unidentified_repair():
    assert study.decide([[0.1, 0.3], [0.1, 0.4]], 0.1, True) == (None, 0)
    assert study.decide([[0.1, 0.1], [0.2, 0.3]], 0.1, True) == (0, None)
    assert study.decide([[0.1, 0.3], [0.2, 0.4]], 0.4, False) == (None, 1)


def test_insufficient_precursor_rejects_the_trial():
    w = study.Write((0.4,), (0.,), (0.1,), (0.,), ((1.,), (-1.,)))
    with pytest.raises(ValueError, match="precursor"):
        study.trial(dict(probe=w, next=w, supply=0.), 0, 0, True, 0, "receipt")


def test_recompute_engineering_archive():
    path = Path(__file__).with_name("aci_update_receipt_results.json.gz")
    report = json.loads(gzip.decompress(path.read_bytes()))
    for name, expected in report["sha256"].items():
        if name == "raw_trials.json":
            source = study.ROOT / "embodied_predictive_field_results_v1" / "confirmatory" / name
        else:
            source = (path.parent if name.endswith(".py") else study.ROOT) / name
        assert hashlib.sha256(source.read_bytes()).hexdigest() == expected
    assert report["status"] == "engineering_only" and report["governance"] == study.FLAGS
    assert [r["seed"] for r in report["rows"]] == list(range(26116, 26132))
    counts = {arm: 0 for arm in study.ARMS}
    active = abstained = 0
    for row in report["rows"]:
        assert row["native"]["short_cells"] == 0
        assert row["native"]["paid"] == row["native"]["demand"]
        assert [s["t"] for s in row["samples"]] == [400, 426, 450, 502, 503, 530, 560, 620, 621, 650]
        for sample in row["samples"]:
            probe, future = sample["probe"], sample["next"]
            grid = [(c["route"], c["interface"], c["limited"], c["order"]) for c in sample["cases"]]
            assert sorted(grid) == list(product((0, 1), (0, 1), (False, True), (0, 1)))
            target = read(future, 1., 0)
            for case in sample["cases"]:
                outcomes = case["outcomes"]
                assert set(outcomes) == set(study.ARMS)
                route, interface = case["route"], case["interface"]
                limited = case["limited"]
                gain = 0.25 if route == case["order"] else 0.75
                ref = outcomes["receipt"]
                assert ref == outcomes["rescue"] == outcomes["pooled"] == outcomes["recompute"]
                assert ref["paid"] == outcomes["divert"]["paid"]
                assert ref["observed"] == round(read(probe, gain, interface), 4)
                if limited and price(future) > 0:
                    active += 1
                    abstained += ref["selected"] is None
                    for arm, o in outcomes.items():
                        counts[arm] += o["selected"] == route
                for o in outcomes.values():
                    assert o["remaining"] >= 0
                    assert abs(o["paid"] + o["remaining"] - sample["supply"]) < 1e-12
                    if not limited:
                        assert o["selected"] is None
                    funded = not limited or o["selected"] == route or price(future) == 0
                    fraction = 1. if funded else 0.5
                    assert o["fraction"] == fraction
                    value = read(future, fraction, interface ^ int(o["flip"] == 1))
                    assert abs(abs(value - target) - o["error"]) < 1e-12
    assert (active, abstained) == (1152, 20)
    assert counts["receipt"] == 1132 and counts["follow_motion"] == 576
    assert counts["midpoint"] == 1124 and counts["no_interaction"] == 842
    assert counts["passive"] == counts["divert"] == counts["no_receipt"] == 0
