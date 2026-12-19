"""Exact identification, continuing-path and retrospective factorial checks."""
import gzip
import hashlib
from itertools import product
import json
from pathlib import Path

import pytest

from lab import aci_identity_admission as identity
from lab import aci_precision_paths as precision
from lab import aci_reuse_screen as reuse


def test_identity_and_cause_are_independently_decodable_only_with_evidence():
    for bits in product((0, 1), repeat=7):
        event = identity.Pair(*bits)
        prior, relabel, _, readout, parity, _, changes, calibrated = event.evidence("testable", True)
        observed = changes[readout], changes[1-readout]
        assert observed.index(1) == event.sustaining
        assert observed.index(1) ^ prior ^ relabel == event.remap
        assert (1-calibrated, parity ^ (1-calibrated)) == (event.internal, event.external)
        opposite = identity.Pair(*bits[:2], 1-event.remap, *bits[3:5], 1-event.internal, 1-event.external)
        assert opposite.sustaining != event.sustaining
        assert opposite.evidence("masked", True) == event.evidence("masked", True)
        assert opposite.evidence("testable", False) == event.evidence("testable", False)
        assert event.capacity("testable", None) == 0
        assert event.capacity("testable", event.sustaining) == 1
        assert event.capacity("testable", 1-event.sustaining) == 0


def test_pooled_ambiguity_and_no_forced_identity():
    result = identity.examine()
    for key in ("support", "cause", "continuity"):
        assert result["panels"]["testable_active"][key] == "1"
        assert result["panels"]["masked_active"][key] == "1/2"
    assert result["one_site_ambiguous"] > result["ambiguous_cells"] > 0
    assert result["nonunique_support_cells"] > 0


def test_full_f5_corner_matches_and_independent_channels():
    report = load("aci_precision_paths_results.json.gz")
    source = precision.ROOT / "embodied_predictive_field_results_v1" / "confirmatory" / "raw_trials.json"
    assert hashlib.sha256(source.read_bytes()).hexdigest() == report["archive_sha256"]
    archived = {(x["seed"], x["mode"]): x for x in json.loads(source.read_bytes())["trials"]
                if x["family"] == precision.FAMILY}
    assert len(report["rows"]) == 16
    for seed in precision.SEEDS:
        cells = {(x["equal_learning"], x["equal_steering"]): x for x in report["rows"] if x["seed"] == seed}
        assert set(cells) == set(product((False, True), repeat=2))
        for flag, mode in ((False, "full_predictive"), (True, "no_second_order_pi")):
            old = archived[seed, mode]
            assert all(cells[flag, flag][k] == v for k, v in old.items() if k != "mode")
            assert cells[flag, True]["fork_weights"] == cells[flag, False]["fork_weights"]
        for row in cells.values():
            assert reuse.model.evaluate_trial_pass(row) == row["passed"]
            assert min(x["encl_25"] for x in row["checkpoints"]) == row["min_cp_encl_25"]


def load(name):
    data = json.loads(gzip.decompress(Path(__file__).with_name(name).read_bytes()))
    assert data["status"] == "engineering_only" and data["governance"] == reuse.v6.FLAGS
    return data


def test_reuse_archive_balance_and_decision_coverage():
    rows = load("aci_reuse_screen_results.json.gz")["rows"]
    assert [(r["seed"], r["link"]) for r in rows] == list(product(range(29600, 29604), (0, 1)))
    for row in rows:
        assert len(row["trajectories"]) == 2*len(reuse.PLANS)
        indexed = {(t["plan"], t["switch"]): t["checkpoints"] for t in row["trajectories"]}
        assert set(indexed) == set(product(reuse.PLANS, (False, True)))
        for (plan, switch), points in indexed.items():
            assert [c["n"] for c in points] == [1, 4, 8]
            for c in points:
                n, flow = c["n"], c["flows"]
                assert flow["steps"] == 50 + 2*n
                assert 0 <= c["hits"] <= n
                net = flow["influx"] - flow["loss"] - flow["efflux"]
                assert c["snapshot"]["material"] - row["initial"]["material"] == pytest.approx(net, abs=1e-8)
                counts = {"first_four_balanced": 4, "first_eight": 8, "all": 32, "incidental": 0}
                spend = .019 * (counts.get(plan, 0) + (0 if plan in ("sensor", "world", "free_oracle") else n))
                assert flow.get("diagnostic", 0) == pytest.approx(spend + .003*(plan in counts))
            assert points[:2] == indexed[plan, not switch][:2]
        if row["seed"] != 29600:
            assert not row["trees"]
            continue
        assert {(x["paid"], x["switch"]) for x in row["trees"]} == set(product((False, True), repeat=2))
        for tree in row["trees"]:
            paths = {leaf["actions"]: leaf for leaf in tree["leaves"]}
            assert len(paths) == len(tree["leaves"]) == 274
            for i, n in enumerate((1, 4, 8)):
                keys = {"".join(bits) for bits in product("sw", repeat=n)}
                assert keys <= paths.keys()
                for plan in (("first_four_balanced",) if tree["paid"] else ("sensor", "world", "free_oracle")):
                    case = indexed[plan, tree["switch"]][i]
                    assert any(paths[k]["hits"] == case["hits"] and
                               paths[k]["reserve"] == case["snapshot"]["reserve"] for k in keys)
