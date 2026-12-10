"""Unit, bit-accounting, zero-deletion, freeze-refusal, and smoke/audit/replay tests for W2 Source C4 v1."""
from __future__ import annotations

from pathlib import Path

import pytest
import torch

from sub_a1_phase_a_v2.runner import TrainConfig as R21Config
from w2_source_c4_v1 import runner, substrate, world


def test_w2_substrate_accounting_and_seed_disjointness() -> None:
    assert sum(p.numel() for p in substrate.W2RNN().parameters()) == substrate.COG_PARAMS == 244
    assert sum(p.numel() for p in substrate.SourceEvalNet().parameters()) == substrate.EVAL_PARAMS == 86
    assert sum(p.numel() for p in substrate.FFHistNet8().parameters()) == 263 > substrate.COG_PARAMS
    assert sum(p.numel() for p in substrate.SplitChannelW2RNN().parameters()) == 228
    assert substrate.TOTAL_BITS == 1952 + 688 + 21 == 2661
    assert substrate.DESTINATIONS == 7983
    assert substrate.BANK0_LEN == 3990 and substrate.BANK1_LEN == 3993

    lay = substrate.W2C4Layout.create(9001 + runner.LAYOUT_OFFSET)
    assert int(lay.eval_mask.sum().item()) == 2064
    assert int(lay.repair_mask.sum().item()) == 63

    batch = world.sample_w2_batch(9001, 512)
    assert float(batch["long_lag_mask"].float().mean().item()) > 0.45

    prior = set(range(0, 9532))
    eng = set(runner.ENGINEERING_SEEDS)
    conf = set(runner.CONFIRMATORY_SEEDS)
    assert eng.isdisjoint(prior) and conf.isdisjoint(prior) and eng.isdisjoint(conf)
    assert len(eng) == 8 and len(conf) == 32
    assert set(runner.AUDIT_SEEDS).issubset(conf)


def test_w2_complete_deletion_control() -> None:
    dc = runner.deletion_control(9001)
    assert dc["zero_state_stays_zero"] is True
    assert abs(dc["zero_state_sum_brier"] - 1.0) < 1e-6
    assert abs(dc["zero_state_eval_int"] - 0.50) < 1e-6
    assert abs(dc["zero_state_eval_ext"] - 0.50) < 1e-6


def test_w2_refuses_without_freeze(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(runner, "FREEZE", "NONEXISTENT_W2_C4_FREEZE.json")
    with pytest.raises(RuntimeError, match="freeze"):
        runner.require_freeze()
    with pytest.raises(RuntimeError, match="freeze"):
        runner.engineering(tmp_path / "eng")


def test_w2_smoke_train_eval_audit_and_replay(tmp_path: Path) -> None:
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    cb, eb, r21, p1, meta = runner.train_seed_components(
        9001, b_base=860,
        allow_unfrozen_fixture=True,
        n_train=512, w2_epochs=3,
        r21_cfg=R21Config(meta_updates=8, traj_length=16, lr=0.05),
        eval_dev_half_ok=4, eval_dev_half_surge=2, eval_dev_ticks=4, eval_epochs=20,
    )
    assert meta["persistent_cross_episode_identity"] is False
    assert meta["persistent_global_valence_broadcast"] is False
    res = runner.evaluate_w2_source_suite(
        9001, cb, eb, r21, 860, p1,
        epochs=10, ticks_per_half=4, ext_start_range=(2, 2), ext_len=2, int_start_range=(5, 5), int_len=2,
        n_test_batch=32, trace_dir=tmp_path,
    )
    for arm in runner.ARMS:
        assert runner.audit_trace(tmp_path / f"trace_w2c4_9001_{arm}.jsonl", res["arms"][arm], 10)["passed"]
    rep = runner.evaluate_w2_source_suite(
        9001, cb, eb, r21, 860, p1,
        epochs=10, ticks_per_half=4, ext_start_range=(2, 2), ext_len=2, int_start_range=(5, 5), int_len=2,
        n_test_batch=32,
    )
    for arm in runner.ARMS:
        assert rep["arms"][arm]["trace_sha256"] == res["arms"][arm]["trace_sha256"]
