"""Unit, seed-disjointness, freeze-refusal, and smoke/audit/replay tests for W2 Source C4 v1.1."""
from __future__ import annotations

from pathlib import Path

import pytest
import torch

from sub_a1_phase_a_v2.runner import TrainConfig as R21Config
from w2_source_c4_v1_1 import runner


def test_w2_v1_1_seed_disjointness_and_remediation_constants() -> None:
    assert runner.EXT_NOISE_PROB == 0.18
    assert runner.FOC_ENT_THRESH == 0.12
    prior = set(range(0, 9932))
    eng = set(runner.ENGINEERING_SEEDS)
    conf = set(runner.CONFIRMATORY_SEEDS)
    assert eng.isdisjoint(prior) and conf.isdisjoint(prior) and eng.isdisjoint(conf)
    assert len(eng) == 8 and len(conf) == 32
    assert set(runner.AUDIT_SEEDS).issubset(conf)


def test_w2_v1_1_refuses_without_freeze(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(runner, "FREEZE", "NONEXISTENT_W2_V11_FREEZE.json")
    with pytest.raises(RuntimeError, match="freeze"):
        runner.require_freeze()
    with pytest.raises(RuntimeError, match="freeze"):
        runner.engineering(tmp_path / "eng")


def test_w2_v1_1_smoke_train_eval_audit_and_replay(tmp_path: Path) -> None:
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    cb, eb, r21, p1, meta = runner.train_seed_components(
        9001, b_base=845,
        allow_unfrozen_fixture=True,
        n_train=512, w2_epochs=3,
        r21_cfg=R21Config(meta_updates=8, traj_length=16, lr=0.05),
        eval_dev_half_ok=4, eval_dev_half_surge=2, eval_dev_ticks=4, eval_epochs=20,
    )
    assert meta["persistent_cross_episode_identity"] is False
    res = runner.evaluate_w2_source_suite(
        9001, cb, eb, r21, 845, p1,
        epochs=10, ticks_per_half=4, ext_start_range=(2, 2), ext_len=2, int_start_range=(5, 5), int_len=2,
        n_test_batch=32, trace_dir=tmp_path,
    )
    for arm in runner.ARMS:
        assert runner.audit_trace(tmp_path / f"trace_w2c411_9001_{arm}.jsonl", res["arms"][arm], 10)["passed"]
    rep = runner.evaluate_w2_source_suite(
        9001, cb, eb, r21, 845, p1,
        epochs=10, ticks_per_half=4, ext_start_range=(2, 2), ext_len=2, int_start_range=(5, 5), int_len=2,
        n_test_batch=32,
    )
    for arm in runner.ARMS:
        assert rep["arms"][arm]["trace_sha256"] == res["arms"][arm]["trace_sha256"]
