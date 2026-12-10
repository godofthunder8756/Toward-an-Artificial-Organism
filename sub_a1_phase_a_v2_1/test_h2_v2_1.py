"""Governance and disjointness tests for Gate H2 v2.1 (H=2896 cascade addendum)."""
from __future__ import annotations

from pathlib import Path

import pytest

from sub_a1_phase_a_v2_1 import run_h2896 as v21

ROOT = Path(__file__).resolve().parents[1]


def test_h2_v2_1_seeds_disjoint_from_all_prior_sets() -> None:
    prior = set(range(1000, 1032)) | set(range(5000, 5332)) | set(range(6000, 6132))
    conf = set(v21.CONFIRMATORY_SEEDS)
    assert len(conf) == 32 and not (conf & prior)
    assert v21.HORIZON == 2896


def test_h2_v2_1_refuses_without_freeze(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(v21, "FREEZE", "NONEXISTENT_H2_V2_1_FREEZE.json")
    with pytest.raises(RuntimeError, match="not authorized"):
        v21.require_freeze()
    monkeypatch.undo()
    if (ROOT / v21.FREEZE).exists():
        _, rec = v21.require_freeze()
        assert rec["human_approved"] is True
