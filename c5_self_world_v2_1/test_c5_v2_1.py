"""Unit, anti-shortcut binary-reafference, freeze-refusal, and smoke/audit/replay tests for C5 v2.1."""
from __future__ import annotations

import inspect
from pathlib import Path

import pytest
import torch

from c5_self_world_v2_1 import runner, substrate
from sub_a1_phase_a_v2.runner import TrainConfig as R21Config
from w1_n2_v1.data import load_population_table
from w1_n2_v1.models import W1RNN


def test_c5_v2_1_substrate_bit_accounting_and_seed_disjointness() -> None:
    assert sum(p.numel() for p in W1RNN(4).parameters()) == substrate.COG_PARAMS == 123
    assert sum(p.numel() for p in substrate.EvalNet().parameters()) == substrate.EVAL_PARAMS == 45
    assert sum(p.numel() for p in substrate.EffNet().parameters()) == substrate.EFF_PARAMS == 35
    assert sum(p.numel() for p in substrate.SelfGateNet().parameters()) == substrate.SELF_PARAMS == 47
    assert substrate.TOTAL_BITS == 984 + 360 + 280 + 376 + 21 == 2021
    assert substrate.DESTINATIONS == 6063
    assert substrate.BANK0_LEN == 3030 and substrate.BANK1_LEN == 3033

    layout = substrate.C5V21Layout.create(9001 + runner.LAYOUT_OFFSET)
    assert int(layout.eff_mask.sum().item()) == 840
    assert int(layout.self_mask.sum().item()) == 1128
    assert int((layout.self_mask & ~layout.bank1_mask).sum().item()) == 564
    assert int((layout.self_mask & layout.bank1_mask).sum().item()) == 564
    assert int((layout.eff_mask & layout.self_mask).sum().item()) == 0
    assert int((layout.eff_mask & layout.eval_mask).sum().item()) == 0

    prior = set(range(0, 8832)) | set(range(9001, 9017))
    eng = set(runner.ENGINEERING_SEEDS)
    conf = set(runner.CONFIRMATORY_SEEDS)
    assert eng.isdisjoint(prior) and conf.isdisjoint(prior) and eng.isdisjoint(conf)
    assert len(eng) == 8 and len(conf) == 32
    assert set(runner.AUDIT_SEEDS).issubset(conf)


def test_c5_v2_1_complete_deletion_and_strict_binary_reafference() -> None:
    pop = load_population_table()
    dc = runner.deletion_control(9001, pop)
    assert dc["zero_state_stays_zero"] is True
    assert abs(dc["zero_state_sum_brier"] - 0.75) < 1e-6
    assert abs(dc["zero_state_eval_output"] - 0.50) < 1e-6
    assert dc["zero_state_eff_max_abs"] == 0.0
    assert abs(dc["zero_state_self_output"] - 0.50) < 1e-6

    eff_zero = substrate.EffNet()
    for p in eff_zero.parameters():
        p.data.zero_()
    u0 = substrate.reafference_u_exo(torch.tensor([0.5, 0.1, 0.0]), torch.tensor([0.5, 0.1, 0.0]), eff_zero, 0.0)
    u1 = substrate.reafference_u_exo(torch.tensor([0.4, 0.2, 0.1]), torch.tensor([0.5, 0.1, 0.0]), eff_zero, 0.0)
    assert u0 == 0.0 and u1 == 1.0

    assert list(inspect.signature(substrate.internal_telemetry).parameters.keys()) == ["vals_1", "layout", "last_delta_abs"]
    assert list(inspect.signature(substrate.reafference_residual).parameters.keys()) == ["tel_now", "tel_prev", "eff_net", "a_prev"]


def test_c5_v2_1_refuses_without_freeze(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(runner, "FREEZE", "NONEXISTENT_C5_V21_FREEZE.json")
    with pytest.raises(RuntimeError, match="freeze"):
        runner.require_freeze()
    with pytest.raises(RuntimeError, match="freeze"):
        runner.engineering(tmp_path / "eng")


def test_c5_v2_1_fixture_smoke_train_eval_replay_and_audit(tmp_path: Path) -> None:
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    pop = load_population_table()
    cb, eb, fb, sb, r21, meta = runner.train_seed_components(
        9001, pop, w1_cap=2,
        allow_unfrozen_fixture=True,
        cog_n_train=1024, cog_epochs=4,
        r21_cfg=R21Config(meta_updates=8, traj_length=16, lr=0.05),
        eval_dev_half_ok=4, eval_dev_half_surge=2, eval_dev_ticks=4, eval_epochs=20,
        eff_dev_traj=2, eff_dev_steps=6, eff_epochs=20,
        self_dev_traj=2, self_dev_ep=8, self_restarts=1, self_epochs=15,
    )
    assert meta["persistent_cross_episode_identity"] is False
    assert meta["persistent_global_valence_broadcast"] is False
    assert meta["open_ended_goal_preservation"] is False
    res = runner.evaluate_c5_v2_1_suite(
        9001, cb, eb, fb, sb, r21, 2, pop,
        epochs=10, ticks_per_half=4, w1_start_range=(2, 2), w1_len=2, gap_range=(2, 2), w2_len=2,
        trace_dir=tmp_path,
    )
    assert res["i7"]["i7_eff_lesion_shift"] == 0.0
    assert res["i7"]["i7_eff_lesion_dbrier"] < 1e-6
    for arm in runner.ARMS:
        assert runner.audit_trace(tmp_path / f"trace_c5v21_9001_{arm}.jsonl", res["arms"][arm], 10)["passed"]
    rep = runner.evaluate_c5_v2_1_suite(
        9001, cb, eb, fb, sb, r21, 2, pop,
        epochs=10, ticks_per_half=4, w1_start_range=(2, 2), w1_len=2, gap_range=(2, 2), w2_len=2,
    )
    for arm in runner.ARMS:
        assert rep["arms"][arm]["trace_sha256"] == res["arms"][arm]["trace_sha256"]
