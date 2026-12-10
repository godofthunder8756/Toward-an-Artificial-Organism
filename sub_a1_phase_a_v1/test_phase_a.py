"""Unit, governance, replay, and trace-audit tests for SUB-A1 Phase A (fixture seed 9001 only)."""
from __future__ import annotations

from pathlib import Path

import pytest
import torch

from sub_a1_phase_a_v1 import audit, evaluate, train
from sub_a1_phase_a_v1.train import TrainConfig
from sub_a1_v1.law import Cell
from sub_a1_v1.model import DOMAIN_BOUND, REPAIR_BITS, TASK_BITS

ROOT = Path(__file__).resolve().parents[1]
FIXTURE_SEED = 9001


def test_phase_a_refuses_registered_seeds_without_gate_h2_freeze() -> None:
    if not (ROOT / train.FREEZE).exists():
        cfg = TrainConfig(meta_updates=1, traj_length=4)
        with pytest.raises(RuntimeError, match="Gate H2"):
            train.train_seed(4200, cfg, allow_unfrozen_fixture=True)
        with pytest.raises(RuntimeError, match="Gate H2"):
            train.train_seed(1000, cfg, allow_unfrozen_fixture=True)
        with pytest.raises(RuntimeError, match="Gate H2"):
            train.train_seed(FIXTURE_SEED, cfg, allow_unfrozen_fixture=False)


def test_phase_a_fixture_smoke_train_eval_replay_and_audit(tmp_path: Path) -> None:
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    # Tiny fixture-only smoke check on seed 9001 (zero registered seeds!)
    cfg = TrainConfig(meta_updates=2, traj_length=8, budget=80)
    task, r_dep, labels, meta = train.train_seed(FIXTURE_SEED, cfg, allow_unfrozen_fixture=True)

    assert task.shape == (TASK_BITS,) and r_dep.shape == (REPAIR_BITS,)
    assert torch.all(task.abs() == DOMAIN_BOUND)
    assert torch.all(r_dep.abs() == DOMAIN_BOUND)
    assert meta["acquisition_accuracy"] == 1.0
    assert meta["optimizer_state_retained_at_assay"] is False

    # Short horizon smoke suite + raw JSONL traces
    suite = evaluate.evaluate_seed_suite(
        FIXTURE_SEED, task, r_dep, labels,
        cell=Cell(2, 4, 8), horizon=64, budget=80, trace_dir=tmp_path,
    )
    assert suite["deletion_control"]["zero_state_remains_zero"] is True
    assert set(suite["arms"]) == set(evaluate.PHASE_A_ARMS)

    # Independent trace audit on EVERY arm
    for arm_name, arm_rec in suite["arms"].items():
        res = audit.audit_trace(tmp_path / f"trace_{FIXTURE_SEED}_{arm_name}.jsonl", arm_rec)
        assert res["passed"] is True

    # Exact fresh-instance replay without retraining
    replay_suite = evaluate.evaluate_seed_suite(
        FIXTURE_SEED, task, r_dep, labels,
        cell=Cell(2, 4, 8), horizon=64, budget=80, trace_dir=None,
    )
    for arm_name in evaluate.PHASE_A_ARMS:
        assert replay_suite["arms"][arm_name] == suite["arms"][arm_name]


def test_phase_a_source_hashes_cover_boundary_protocol_and_gate() -> None:
    hashes = train.source_hashes()
    for required in (
        "SUB_A1_SUBSTRATE_BOUNDARY_v1.md",
        train.PROTOCOL,
        train.VALIDITY_GATE,
        "sub_a1_phase_a_v1/train.py",
        "sub_a1_phase_a_v1/evaluate.py",
        "sub_a1_phase_a_v1/audit.py",
        "sub_a1_v1/model.py",
    ):
        assert required in hashes and len(hashes[required]) == 64
