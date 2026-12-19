"""Checks for the exploratory port-mirror experiment, not certification gates."""
import hashlib
import json
import math
from itertools import product
from pathlib import Path

import torch

from lab import aci_port_mirror as mirror


def test_bias_is_bounded_conservative_and_address_dependent():
    state = mirror.model.make_initial_state()
    pi = state["intra"][15:17]
    pi[0].fill_(0.97)
    pi[1].fill_(0.04)
    before = pi.clone()
    for direction in (1, -1):
        result = mirror.bias(state, direction, 0.6)
        updated = result["intra"][15:17]
        assert (updated[0] - pi[0]).mul(direction).min() > 0
        assert updated.min() >= 0.02 and updated.max() <= 1
        torch.testing.assert_close(updated.sum(0), pi.sum(0))
        opposite = mirror.bias(mirror.swap(state), -direction, 0.6)
        assert torch.equal(mirror.swap(result)["intra"], opposite["intra"])
    assert torch.equal(before, pi)


def test_pulse_train_rejects_linear_drift_and_preserves_port_sign():
    state = mirror.model.make_initial_state()
    state["intra"][15:17].fill_(0.5)

    def step(st, t, external):
        diff = st["intra"][15] - st["intra"][16]
        return {**state, "px": 3 + t + (-diff if external else diff)}

    for order in (-1, 1):
        _, sham = mirror.pulse_train(step, state, 1, False, order, 0)
        _, live = mirror.pulse_train(step, state, 1, False, order, 0.6)
        _, flipped = mirror.pulse_train(step, state, 1, True, order, 0.6)
        assert mirror.cosine(live, sham) is None
        assert live.sum() > 0
        assert math.isclose(mirror.cosine(live, flipped), -1)


def test_archived_pairs_and_independent_sign_counts():
    report = json.loads(Path(__file__).with_name("aci_port_mirror_results.json").read_bytes())
    source = Path(mirror.__file__)
    assert report["sha256"][source.name] == hashlib.sha256(source.read_bytes()).hexdigest()
    assert report["governance"] == mirror.FLAGS
    rows = report["rows"]
    assert sorted(r["seed"] for r in rows) == list(range(26116, 26132))
    for row in rows:
        assert row["worst_aligned_error"] < 1e-12
        assert [p["delay"] for p in row["paired"]] == [0, 1, 5, 16, 32]
        for p in row["paired"]:
            assert abs(p["self_swap"]["alignment"] + p["interface_swap"]["alignment"]) < 1e-12
    grid = sorted(product((-1, 1), (-1, 1), (False, True), (False, True)))
    for arm, detected, preferred in (("live", 256, 256), ("equal_gain", 248, 246)):
        for row in rows:
            assert sorted((a["first"], a["second"], a["internal"], a["external"])
                          for a in row[arm]) == grid
        trials = [a for r in rows for a in r[arm]]
        assert sum((a["alignment"] < 0) == a["external"] for a in trials) == detected
        assert sum(a["alignment"] * a["choice_margin"] > 0 for a in trials) == preferred
        assert sum((a["alignment"] < 0) == a["internal"] for a in trials) == 128
        assert all((a["immediate_pi_product"] < 0) == a["internal"] for a in trials)
