"""Unit, zero-leak telemetry boundary, freeze-refusal, and smoke/audit/replay tests for Gate H4."""
from __future__ import annotations

import inspect
from pathlib import Path

import pytest
import torch

from c4_n4_v1 import runner, substrate
from sub_a1_phase_a_v2.runner import TrainConfig as R21Config
from w1_n2_v1.data import load_population_table
from w1_n2_v1.models import W1RNN


def test_h4_substrate_bit_accounting_and_seed_disjointness() -> None:
    assert sum(p.numel() for p in W1RNN(4).parameters()) == substrate.COG_PARAMS == 123
    assert sum(p.numel() for p in substrate.EvalNet().parameters()) == substrate.EVAL_PARAMS == 45
    assert substrate.N_COG_BITS == 984
    assert substrate.N_EVAL_BITS == 360
    assert substrate.TOTAL_BITS == 984 + 360 + 21 == 1365
    assert substrate.DESTINATIONS == 4095
    assert substrate.BANK0_LEN == 2046 and substrate.BANK1_LEN == 2049

    layout = substrate.C4Layout.create(9001 + runner.LAYOUT_OFFSET)
    assert int(layout.repair_mask.sum().item()) == 63
    assert int(layout.eval_mask.sum().item()) == 1080
    assert int((layout.eval_mask & ~layout.bank1_mask).sum().item()) == 540
    assert int((layout.eval_mask & layout.bank1_mask).sum().item()) == 540
    assert int((layout.repair_mask & layout.eval_mask).sum().item()) == 0

    # Strict seed disjointness from ALL prior blocks (0..7331 and 9001..9016)
    prior = set(range(0, 7332)) | set(range(9001, 9017))
    eng = set(runner.ENGINEERING_SEEDS)
    conf = set(runner.CONFIRMATORY_SEEDS)
    assert eng.isdisjoint(prior) and conf.isdisjoint(prior) and eng.isdisjoint(conf)
    assert len(eng) == 8 and len(conf) == 32
    assert set(runner.AUDIT_SEEDS).issubset(conf)


def test_h4_complete_deletion_and_zero_external_leak_boundary() -> None:
    pop = load_population_table()
    dc = runner.deletion_control(9001, pop)
    assert dc["zero_state_stays_zero"] is True
    assert abs(dc["zero_state_sum_brier"] - 0.75) < 1e-6
    assert abs(dc["zero_state_eval_output"] - 0.50) < 1e-6

    # Static boundary verification: internal_telemetry accepts ONLY internal state
    params = list(inspect.signature(substrate.internal_telemetry).parameters.keys())
    assert params == ["vals_1", "layout", "last_delta_abs"]
    layout = substrate.C4Layout.create(9001 + runner.LAYOUT_OFFSET)
    assert set(layout.wiring.__dataclass_fields__.keys()) == {"r_addresses", "peer1", "peer2"}


def test_h4_refuses_without_freeze_and_precautionary_signoff(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(runner, "FREEZE", "NONEXISTENT_C4_FREEZE.json")
    with pytest.raises(RuntimeError, match="freeze"):
        runner.require_freeze()
    with pytest.raises(RuntimeError, match="freeze"):
        runner.engineering(tmp_path / "eng")


def test_h4_fixture_smoke_train_eval_replay_and_audit(tmp_path: Path) -> None:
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
    assert meta["optimizer_state_retained_at_assay"] is False
    assert meta["hazard_labels_used_in_cog_training"] is False
    assert meta["persistent_global_valence_broadcast"] is False

    res = runner.evaluate_full_h4_seed(
        9001, cog_bits, eval_bits, r21_dep, r1_sd, 345, pop,
        epochs=6, ticks_per_epoch=8, surge_start_range=(2, 3), surge_len=2, i4_eq_half=4,
        trace_dir=tmp_path,
    )
    for arm in runner.O3_ARMS:
        assert runner.audit_trace_file(tmp_path / f"trace_o3_9001_{arm}.jsonl", res["o3"]["arms"][arm], 6, is_n4=False)["passed"]
    for arm in runner.N4_ARMS:
        assert runner.audit_trace_file(tmp_path / f"trace_n4_9001_{arm}.jsonl", res["n4"]["arms"][arm], 6, is_n4=True)["passed"]

    rep = runner.evaluate_full_h4_seed(
        9001, cog_bits, eval_bits, r21_dep, r1_sd, 345, pop,
        epochs=6, ticks_per_epoch=8, surge_start_range=(2, 3), surge_len=2, i4_eq_half=4,
    )
    for arm in runner.O3_ARMS:
        assert rep["o3"]["arms"][arm]["trace_sha256"] == res["o3"]["arms"][arm]["trace_sha256"]
    for arm in runner.N4_ARMS:
        assert rep["n4"]["arms"][arm]["trace_sha256"] == res["n4"]["arms"][arm]["trace_sha256"]
