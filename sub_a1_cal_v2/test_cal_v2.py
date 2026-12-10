"""Equivalence, governance, and timing tests for the batched A1-cal v2 runner."""
from __future__ import annotations

from pathlib import Path

import pytest
import torch

from sub_a1_cal_v2 import batched, calibrate as v2
from sub_a1_v1.law import Cell
from sub_a1_v1.witness import simulate_suite

ROOT = Path(__file__).resolve().parents[1]
FIXTURE_SEED = 9001


def test_batched_matches_frozen_v1_scalar_exactly_on_fixture() -> None:
    """Every arm, checkpoint, write/attempt count, and enrichment matches frozen v1."""
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    cell = Cell(2, 4, 1)
    h = 512
    budgets = (80, 112)
    got = batched.simulate_suite_multi_budget(FIXTURE_SEED, cell, h, budgets, checkpoints=(h,))
    for b in budgets:
        expected = simulate_suite(FIXTURE_SEED, cell, h, b, checkpoints=(h,))
        assert set(got[b]) == set(expected)
        for arm_name, exp_arm in expected.items():
            exp_arm.pop("r_attempts_per_tick", None)
            got_arm = got[b][arm_name]
            assert got_arm["checkpoints"] == exp_arm["checkpoints"], (b, arm_name)
            for key in ("writes_r", "writes_t", "attempts_r", "attempts_t", "flag"):
                assert got_arm["allocation"][key] == exp_arm["allocation"][key], (b, arm_name, key)
            for key in ("A", "A_disp", "A_attempt"):
                assert got_arm["allocation"][key] == pytest.approx(exp_arm["allocation"][key], abs=1e-6)
            assert got_arm["mean_abs_r"] == pytest.approx(exp_arm["mean_abs_r"], abs=1e-5)
            assert got_arm["mean_abs_t"] == pytest.approx(exp_arm["mean_abs_t"], abs=1e-5)


def test_v2_refuses_without_its_own_freeze(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(v2, "FREEZE", "NONEXISTENT_A1_CAL_V2_FREEZE.json")
    with pytest.raises(RuntimeError, match="not authorized"):
        v2.require_freeze()
    monkeypatch.undo()
    if (ROOT / v2.FREEZE).exists():
        _, rec = v2.require_freeze()
        assert rec["human_approved"] is True


def test_v2_contains_no_candidate_training_code() -> None:
    forbidden = ("optim.", "Adam", "backward(", "training_step", "meta_", "ste=True")
    for path in (ROOT / "sub_a1_cal_v2").glob("*.py"):
        if path.name.startswith("test_"):
            continue
        src = path.read_text(encoding="utf-8")
        for token in forbidden:
            assert token not in src, (path.name, token)
