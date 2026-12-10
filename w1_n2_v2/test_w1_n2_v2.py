"""Governance and Bayes-floor tests for Gate H1 v1.1 (w1_n2_v2)."""
from __future__ import annotations

from pathlib import Path

import pytest

from w1_n2_v1 import data as v1_data, runner as v1_runner
from w1_n2_v2 import runner as v2

ROOT = Path(__file__).resolve().parents[1]


def test_h1_v2_seeds_disjoint_from_v1_and_all_other_sets() -> None:
    prior = set(v1_runner.ENGINEERING_SEEDS) | set(v1_runner.CONFIRMATORY_SEEDS) | set(range(1000, 1032))
    eng = set(v2.ENGINEERING_SEEDS)
    conf = set(v2.CONFIRMATORY_SEEDS)
    assert len(eng) == 8 and len(conf) == 32
    assert not (eng & conf) and not (eng & prior) and not (conf & prior)


def test_h1_v2_bayes_floors_exact() -> None:
    pop = v1_data.load_population_table()
    fl = v2.bayes_i2_floors(pop)
    assert fl["cov_xy_floor"] == pytest.approx(0.037868, abs=1e-4)
    assert fl["marg_xor_floor"] == pytest.approx(0.024584, abs=1e-4)


def test_h1_v2_refuses_without_freeze(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(v2, "FREEZE", "NONEXISTENT_H1_V2_FREEZE.json")
    with pytest.raises(RuntimeError, match="not authorized"):
        v2.require_freeze()
    monkeypatch.undo()
    if (ROOT / v2.FREEZE).exists():
        assert v2.require_freeze()["human_approved"] is True
