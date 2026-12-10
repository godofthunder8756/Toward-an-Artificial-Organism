"""Unit, seed-disjointness, freeze-refusal, and fixture smoke/audit/replay tests for Gate H4 v1.1."""
from __future__ import annotations

from pathlib import Path

import pytest
import torch

from c4_n4_v1_1 import runner
from sub_a1_phase_a_v2.runner import TrainConfig as R21Config
from w1_n2_v1.data import load_population_table


def test_h4_v1_1_seed_disjointness_and_constants() -> None:
    prior = set(range(0, 8132)) | set(range(9001, 9017))
    eng = set(runner.ENGINEERING_SEEDS)
    conf = set(runner.CONFIRMATORY_SEEDS)
    assert eng.isdisjoint(prior) and conf.isdisjoint(prior) and eng.isdisjoint(conf)
    assert len(eng) == 8 and len(conf) == 32
    assert set(runner.AUDIT_SEEDS).issubset(conf)
    assert runner.N4_B_BOOST == 350 and runner.N4_INCIPIENT_WINDOW == 3


def test_h4_v1_1_refuses_without_freeze(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(runner, "FREEZE", "NONEXISTENT_C4_V1_1_FREEZE.json")
    with pytest.raises(RuntimeError, match="freeze"):
        runner.require_freeze()
    with pytest.raises(RuntimeError, match="freeze"):
        runner.engineering(tmp_path / "eng")


def test_h4_v1_1_fixture_smoke_train_eval_replay_and_audit(tmp_path: Path) -> None:
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    pop = load_population_table()
    cog_bits, eval_bits, r21_dep, r1_sd, meta = runner.train_seed_components(
        9001, pop,
        allow_unfrozen_fixture=True,
        cog_n_train=1024,
        cog_epochs=4,
        r21_cfg=R21Config(meta_updates=8, traj_length=16, lr=0.05),
        eval_dev_half_ok=4,
        eval_dev_half_surge=2,
        eval_dev_ticks_per_half=4,
        eval_epochs=20,
    )
    assert meta["persistent_global_valence_broadcast"] is False
    res = runner.evaluate_full_h4_v11_seed(
        9001, cog_bits, eval_bits, r21_dep, r1_sd, 345, pop,
        epochs=6, ticks_per_epoch=8, surge_start_range=(2, 3), surge_len=2, incipient_window=2, i4_eq_half=4,
        trace_dir=tmp_path,
    )
    assert "N4_incipient_onset_auroc" in res["n4_criteria"]
    for arm in runner.O3_ARMS:
        assert runner.audit_trace_file(tmp_path / f"trace_o3_9001_{arm}.jsonl", res["o3"]["arms"][arm], 6, is_n4=False)["passed"]
    for arm in runner.N4_ARMS:
        assert runner.audit_trace_file(tmp_path / f"trace_n4_9001_{arm}.jsonl", res["n4"]["arms"][arm], 6, is_n4=True)["passed"]

    rep = runner.evaluate_full_h4_v11_seed(
        9001, cog_bits, eval_bits, r21_dep, r1_sd, 345, pop,
        epochs=6, ticks_per_epoch=8, surge_start_range=(2, 3), surge_len=2, incipient_window=2, i4_eq_half=4,
    )
    for arm in runner.O3_ARMS:
        assert rep["o3"]["arms"][arm]["trace_sha256"] == res["o3"]["arms"][arm]["trace_sha256"]
    for arm in runner.N4_ARMS:
        assert rep["n4"]["arms"][arm]["trace_sha256"] == res["n4"]["arms"][arm]["trace_sha256"]
