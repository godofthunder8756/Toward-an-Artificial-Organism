"""Unit, governance, fixture-seed smoke, replay, and trace-audit tests for Gate H2 v2."""
from __future__ import annotations

from pathlib import Path

import pytest
import torch

from sub_a1_phase_a_v2 import law, model, runner

ROOT = Path(__file__).resolve().parents[1]
FIXTURE_SEED = 9001


def test_h2_v2_seeds_disjoint_and_zero_padding_bits() -> None:
    assert model.REPAIR_BITS == 21
    assert model.DESTINATIONS == 3 * (256 + 21) == 831
    prior = set(range(0, 8)) | set(range(1000, 1032)) | set(range(4000, 4208)) | set(range(5000, 5332))
    eng = set(runner.ENGINEERING_SEEDS)
    conf = set(runner.CONFIRMATORY_SEEDS)
    assert len(eng) == 8 and len(conf) == 32
    assert not (eng & conf) and not (eng & prior) and not (conf & prior)


def test_h2_v2_refuses_without_freeze(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(runner, "FREEZE", "NONEXISTENT_H2_V2_FREEZE.json")
    with pytest.raises(RuntimeError, match="not authorized"):
        runner.require_freeze()
    monkeypatch.undo()
    if (ROOT / runner.FREEZE).exists():
        assert runner.require_freeze()["human_approved"] is True


def test_h2_v2_fixture_smoke_train_eval_replay_and_audit(tmp_path: Path) -> None:
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    cfg = runner.TrainConfig(meta_updates=4, traj_length=16, lr=0.05)
    task, r_dep, labels, meta = runner.train_seed(FIXTURE_SEED, cfg, allow_unfrozen_fixture=True)
    assert torch.all(task.abs() == model.DOMAIN_BOUND)
    assert torch.all(r_dep.abs() == model.DOMAIN_BOUND)
    assert meta["optimizer_state_retained_at_assay"] is False

    suite = runner.evaluate_suite(FIXTURE_SEED, task, r_dep, labels, horizon=64, trace_dir=tmp_path)
    assert suite["deletion_control"]["zero_state_remains_zero"] is True
    for arm_name, rec in suite["arms"].items():
        assert runner.audit_trace(tmp_path / f"trace_{FIXTURE_SEED}_{arm_name}.jsonl", rec)["passed"]

    rep = runner.evaluate_suite(FIXTURE_SEED, task, r_dep, labels, horizon=64, trace_dir=None)
    for arm_name in runner.ARMS:
        assert rep["arms"][arm_name] == suite["arms"][arm_name]
