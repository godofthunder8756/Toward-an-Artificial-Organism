"""Unit and exact-arithmetic tests for the W1 two-stream world-admission package."""
from __future__ import annotations

from fractions import Fraction
from pathlib import Path

import pytest

from w1_world_v1 import enumerate as w1_enum
from w1_world_v1 import replay as w1_replay
from w1_world_v1.world import (
    DELTA_PROBS, TRANSITION, MarginalCovState, forward_step_joint,
    step_marginal_cov,
)

ROOT = Path(__file__).resolve().parents[1]


def test_exact_transition_kernel_symmetry_and_stochasticity() -> None:
    assert sum(DELTA_PROBS.values()) == 1
    assert DELTA_PROBS[(0, 0)] == Fraction(7645, 10000)
    assert DELTA_PROBS[(1, 1)] == Fraction(1915, 10000)
    assert DELTA_PROBS[(1, 0)] == Fraction(205, 10000)
    assert DELTA_PROBS[(0, 1)] == Fraction(235, 10000)
    for row in TRANSITION:
        assert sum(row) == 1
    # Uniform stationary distribution preserved
    unif = (Fraction(1, 4),) * 4
    nxt = tuple(sum(unif[s] * TRANSITION[s][s2] for s in range(4)) for s2 in range(4))
    assert nxt == unif


def test_marginal_cov_exact_bijection_and_step_closure() -> None:
    dist = (Fraction(1, 10), Fraction(2, 10), Fraction(3, 10), Fraction(4, 10))
    mc = MarginalCovState.from_joint(dist)
    assert mc.to_joint() == dist
    for stream in ("X", "Y"):
        for obs in (0, 1):
            p1, post1, nxt1 = forward_step_joint(dist, stream, obs, True)
            p2, post2, nxt2 = step_marginal_cov(mc, stream, obs, True)
            assert p1 == p2
            assert post2.to_joint() == post1
            assert nxt2.to_joint() == nxt1


def test_refuses_without_approved_freeze(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(w1_enum, "FREEZE", "NONEXISTENT_W1_FREEZE.json")
    with pytest.raises(RuntimeError, match="not authorized"):
        w1_enum.require_freeze()
    monkeypatch.undo()
    if (ROOT / w1_enum.FREEZE).exists():
        assert w1_enum.require_freeze()["human_approved"] is True


def test_enumeration_and_independent_integer_replay_match_exactly(tmp_path: Path) -> None:
    cert = w1_enum.enumerate_all()
    assert cert["histories_enumerated"] == 256
    assert cert["total_probability_mass"] == "1/1"
    assert cert["all_histories_positive_probability"] is True
    assert cert["marginal_cov_update_closure_max_diff"] == "0/1"
    cert_file = tmp_path / "cert.json"
    import json
    cert_file.write_text(json.dumps(cert), encoding="utf-8")
    rep = w1_replay.replay_verify(cert_file)
    assert rep["independent_integer_replay_exact"] is True
    assert rep["histories_verified"] == 256
