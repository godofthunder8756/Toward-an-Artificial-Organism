"""Unit, zero-initial-energy, freeze-refusal, and smoke/audit/replay tests for Earned ACO v1.2."""
from __future__ import annotations

from pathlib import Path

import pytest
import torch

from earned_aco_v1_2 import runner
from sub_a1_phase_a_v2.runner import TrainConfig as R21Config
from w1_n2_v1.data import load_population_table


def test_earned_aco_v1_2_zero_endowment_and_seed_disjointness() -> None:
    assert runner.E_INIT == 0.0
    assert runner.E_MAX == 3.8
    assert runner.E_THRESH == 0.50
    assert runner.earned_income(0.75) == 0.0
    assert runner.earned_income(0.69) == 0.0
    assert runner.earned_income(0.585) > 0.30

    prior = set(range(0, 9732))
    eng = set(runner.ENGINEERING_SEEDS)
    conf = set(runner.CONFIRMATORY_SEEDS)
    assert eng.isdisjoint(prior) and conf.isdisjoint(prior) and eng.isdisjoint(conf)
    assert len(eng) == 8 and len(conf) == 32
    assert set(runner.AUDIT_SEEDS).issubset(conf)


def test_earned_aco_v1_2_deletion_control_earns_zero() -> None:
    pop = load_population_table()
    dc = runner.deletion_control(9001, pop)
    assert dc["zero_state_stays_zero"] is True
    assert abs(dc["zero_state_sum_brier"] - 0.75) < 1e-6
    assert dc["zero_state_earned_income"] == 0.0
    assert abs(dc["zero_state_eval_output"] - 0.50) < 1e-6


def test_earned_aco_v1_2_refuses_without_freeze(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(runner, "FREEZE", "NONEXISTENT_EARNED12_FREEZE.json")
    with pytest.raises(RuntimeError, match="freeze"):
        runner.require_freeze()
    with pytest.raises(RuntimeError, match="freeze"):
        runner.engineering(tmp_path / "eng")


def test_earned_aco_v1_2_smoke_train_eval_audit_and_replay(tmp_path: Path) -> None:
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    pop = load_population_table()
    cb, eb, r21, meta = runner.train_seed_components(
        9001, pop, b_base=475,
        allow_unfrozen_fixture=True,
        cog_n_train=1024, cog_epochs=4,
        r21_cfg=R21Config(meta_updates=8, traj_length=16, lr=0.05),
        eval_dev_half_ok=4, eval_dev_half_surge=2, eval_dev_ticks=4, eval_epochs=20,
    )
    assert meta["persistent_cross_episode_identity"] is False
    assert meta["persistent_global_valence_broadcast"] is False
    res = runner.evaluate_earned_suite(
        9001, cb, eb, r21, 475, pop,
        epochs=14, ticks_per_half=4, s1_start_range=(3, 3), surge_len=2, inter_gap=3, n_lives=2,
        trace_dir=tmp_path,
    )
    assert res["arms"]["yoked_degraded_income"]["w0_earned"] == 0.0
    assert res["arms"]["cycle1_earnings_cut"]["w0_earned"] == 0.0
    for arm in runner.ARMS:
        assert runner.audit_trace(tmp_path / f"trace_earned12_9001_{arm}.jsonl", res["arms"][arm], 14)["passed"]
    rep = runner.evaluate_earned_suite(
        9001, cb, eb, r21, 475, pop,
        epochs=14, ticks_per_half=4, s1_start_range=(3, 3), surge_len=2, inter_gap=3, n_lives=2,
    )
    for arm in runner.ARMS:
        assert rep["arms"][arm]["life0_trace_sha256"] == res["arms"][arm]["life0_trace_sha256"]
