"""Engineering checks for paid, delayed transfer and limited revalidation."""
import hashlib
import json
import math
from pathlib import Path

import torch

from lab import aci_carried_map as study


def test_only_memory_can_distinguish_the_counterbalanced_acquisitions():
    state = study.model.make_initial_state()
    state["intra"][3:9] += 0.03
    access = study.layout(state, (1., 0.), "halves")
    a, learned, probe, held = study.acquire(state, access, 1)
    b, opposite, _, _ = study.acquire(state, -access, 1)
    _, reversed_order, _, _ = study.acquire(state, access, -1)
    assert all(torch.equal(a[k], b[k]) for k in a)
    assert torch.equal(learned, opposite.flip(0))
    assert torch.equal(learned, reversed_order)
    assert held > 0 and probe > 0
    assert math.isclose(float((state["S"] - a["S"]).sum()), probe + held)
    torch.testing.assert_close(a["S"] + a["W"], state["S"] + state["W"])
    # Sensor drift without a command-dependent response conveys no route.
    silent = study.learn([torch.full((2, 2), 123. + i) for i in range(4)], -1)
    assert not silent.any()


def test_two_locations_resolve_three_predictions_but_cannot_certify_the_model():
    state = study.model.make_initial_state()
    state["intra"][3:9] += 0.03
    body = study.layout(state, (1., 0.), "halves")
    world = study.layout(state, (0., 1.), "halves")
    alternatives = torch.stack((body, world, -body))
    mask = study.sentinel_sites(state, alternatives, True)
    assert mask.sum() == 2
    for access in alternatives:
        readings, _ = study.probe(state, access, 1, mask)
        assert all(not x[~mask].any() for x in readings)
        positive, negative = study.learn(readings, 1)
        result, ties = study.revise(alternatives, positive - negative)
        assert ties == 1 and torch.equal(result, access)
    impostor = torch.where(mask, body, -body)
    assert all(torch.equal(a, b) for a, b in zip(study.probe(state, body, 1, mask)[0],
                                               study.probe(state, impostor, 1, mask)[0]))


def test_all_recorded_repairs_and_matched_costs():
    path = Path(__file__).with_name("aci_carried_map_results.json")
    report = json.loads(path.read_bytes())
    assert report["governance"] == study.FLAGS and report["status"] == "engineering_only"
    for name, digest in report["sha256"].items():
        if name == "raw_trials.json":
            source = study.ROOT / "embodied_predictive_field_results_v1" / "confirmatory" / name
        else:
            source = (path.parent if name.endswith(".py") else study.ROOT) / name
        assert hashlib.sha256(source.read_bytes()).hexdigest() == digest

    def check(outcomes):
        cost = outcomes["oracle"]["paid"]
        assert cost > 0 and outcomes["oracle"]["motor_error"] < 1e-12
        for outcome in outcomes.values():
            assert outcome["paid"] == cost
            assert 0 <= outcome["delivered"] <= cost
            assert math.isfinite(outcome["motor_error"])
            assert math.isclose(outcome["delivered"] + 0.015 * outcome["residual"], cost)

    assert [r["seed"] for r in report["rows"]] == list(range(26116, 26132))
    unique_partial = skipped = central = spread = 0
    for row in report["rows"]:
        assert [p["shape"] for p in row["panels"]] == ["halves", "quadrants"]
        for panel in row["panels"]:
            assert [t["delay"] for t in panel["times"]] == [0, 40, 160]
            for t in panel["times"]:
                assert set(t["outcomes"]) == {"body", "world", "reversed"}
                for group in t["outcomes"].values():
                    assert len(group) == 9
                    check(group)
                body = t["outcomes"]["body"]
                assert body["divert"] == t["outcomes"]["reversed"]["carried"]
                assert body["carried"]["motor_error"] < body["no_history"]["motor_error"]
            assert set(panel["checks"]) == {"body", "world", "reversed", "partial"}
            for frame, pair in panel["checks"].items():
                assert pair["targeted"]["cost"] == pair["central"]["cost"]
                for record in pair.values():
                    assert record["sites"] == record["signals"] == 2
                    assert len(record["outcomes"]) == 6
                    check(record["outcomes"])
                challenge = pair["targeted"]["challenge"]
                if "skipped" in challenge:
                    assert frame == "reversed" and pair["targeted"]["ties"] > 1
                    skipped += 1
                    continue
                assert challenge["central"]["cost"] == challenge["spread"]["cost"]
                for variant in challenge.values():
                    outcomes = variant["outcomes"]
                    check(outcomes)
                    expected = "unchecked" if variant["agrees"] else "blind"
                    assert outcomes["guarded"] == outcomes[expected]
                if frame == "partial":
                    central += not challenge["central"]["agrees"]
                    spread += not challenge["spread"]["agrees"]
            unique_partial += panel["checks"]["partial"]["targeted"]["ties"] == 1
    assert unique_partial == 31
    assert (skipped, central, spread) == (2, 3, 23)
