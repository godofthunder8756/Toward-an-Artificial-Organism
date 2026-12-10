"""Unit, boundary, I3 zero-shift rival, freeze, replay, and trace-audit tests for Gate H3."""
from __future__ import annotations

from pathlib import Path

import pytest
import torch

from aco_bridge_v1 import runner, substrate
from sub_a1_phase_a_v2.runner import TrainConfig as R21Config
from w1_n2_v1.data import load_population_table

ROOT = Path(__file__).resolve().parents[1]
FIXTURE_SEED = 9001


def test_h3_substrate_exact_bit_accounting_and_seed_disjointness() -> None:
    assert substrate.COG_PARAMS == 128
    assert substrate.N_COG_BITS == 768
    assert substrate.DESTINATIONS == 3 * (768 + 21) == 2367
    assert substrate.BANK0_LEN + substrate.BANK1_LEN == substrate.DESTINATIONS
    prior = set(range(0, 8)) | set(range(1000, 1032)) | set(range(5000, 5332)) | set(range(6000, 6232))
    eng = set(runner.ENGINEERING_SEEDS)
    conf = set(runner.CONFIRMATORY_SEEDS)
    assert len(eng) == 8 and len(conf) == 32
    assert not (eng & conf) and not (eng & prior) and not (conf & prior)


def test_h3_complete_deletion_and_propose_boundary() -> None:
    pop = load_population_table()
    layout = substrate.BridgeLayout.create(FIXTURE_SEED)
    assert not hasattr(layout.wiring, "repair_mask")
    assert not hasattr(layout.wiring, "bank1_mask")
    res = runner.deletion_control(FIXTURE_SEED, pop)
    assert res["zero_state_stays_zero"] is True
    assert res["zero_state_sum_brier"] == pytest.approx(0.75, abs=1e-6)


def test_h3_refuses_without_freeze(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(runner, "FREEZE", "NONEXISTENT_H3_FREEZE.json")
    with pytest.raises(RuntimeError, match="not authorized"):
        runner.require_freeze()
    monkeypatch.undo()
    if (ROOT / runner.FREEZE).exists():
        assert runner.require_freeze()["human_approved"] is True


def test_h3_fixture_smoke_train_eval_replay_and_audit(tmp_path: Path) -> None:
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    pop = load_population_table()
    cog_bits, r21_dep, r1_sd, meta = runner.train_seed_components(
        FIXTURE_SEED, allow_unfrozen_fixture=True,
        cog_n_train=1024, cog_epochs=5,
        r21_cfg=R21Config(meta_updates=4, traj_length=16, lr=0.05),
    )
    assert meta["optimizer_state_retained_at_assay"] is False
    suite = runner.evaluate_bridge_suite(
        FIXTURE_SEED, cog_bits, r21_dep, r1_sd, budget=195, pop=pop,
        epochs=4, ticks_per_epoch=16, trace_dir=tmp_path,
    )
    assert set(suite["arms"]) == set(runner.ARMS)
    for arm in runner.ARMS:
        assert runner.audit_epoch_trace(tmp_path / f"trace_{FIXTURE_SEED}_{arm}.jsonl", suite["arms"][arm], 4)["passed"]
    rep = runner.evaluate_bridge_suite(
        FIXTURE_SEED, cog_bits, r21_dep, r1_sd, budget=195, pop=pop,
        epochs=4, ticks_per_epoch=16, trace_dir=None,
    )
    for arm in runner.ARMS:
        assert rep["arms"][arm] == suite["arms"][arm]
