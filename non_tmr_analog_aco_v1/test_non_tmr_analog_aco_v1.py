"""Unit, orthonormality, zero-TMR, deletion-control, freeze-refusal, and exact-replay tests for non_tmr_analog_aco_v1."""
from __future__ import annotations

from pathlib import Path

import pytest
import torch

from non_tmr_analog_aco_v1 import runner
from non_tmr_analog_aco_v1.substrate import (
    D_BANK, D_TOT, P_COG, P_EVAL, P_R, AnalogLayout,
)
from w1_n2_v1.data import load_population_table


def test_analog_orthonormal_roundtrip_and_zero_orthogonal_interference() -> None:
    layout = AnalogLayout.create(12345)
    assert D_TOT == 1024
    assert float((layout.q0.T @ layout.q0 - torch.eye(layout.q0.shape[1])).abs().max()) < 1e-5
    assert float((layout.q1.T @ layout.q1 - torch.eye(layout.q1.shape[1])).abs().max()) < 1e-5
    torch.manual_seed(7)
    wc = torch.randn(P_COG) * 0.5
    we = torch.randn(P_EVAL) * 0.5
    wr = torch.tensor([2.0, 3.0, 2.5, 2.0, 3.0, 2.5])
    z = layout.pack(wc, we, wr)
    wc_d, we_d, wr_d = layout.decode_batched(z.unsqueeze(0))
    assert float((wc_d[0] - wc).abs().max()) < 1e-5
    assert float((we_d[0] - we).abs().max()) < 1e-5
    assert float((wr_d[0] - wr).abs().max()) < 1e-5

    # Orthogonal-subspace noise leaves decoded continuous parameters strictly invariant
    raw = torch.randn(D_BANK)
    orth = raw - layout.q0 @ (layout.q0.T @ raw)
    orth = orth / orth.norm() * 0.5
    z_pert = z.clone()
    z_pert[:D_BANK] += orth
    wc_p, we_p, wr_p = layout.decode_batched(z_pert.unsqueeze(0))
    assert float((wc_p[0] - wc).abs().max()) < 1e-5
    assert float((we_p[0] - we).abs().max()) < 1e-5
    assert float((wr_p[0] - wr).abs().max()) < 1e-5


def test_deletion_control_exact_stillness() -> None:
    pop = load_population_table()
    dc = runner.deletion_control(99999, pop)
    assert dc["zero_state_stays_zero"] is True
    assert dc["zero_state_max_maint"] == 0.0
    assert abs(float(dc["zero_state_sum_brier"]) - 0.75) < 1e-6
    assert abs(float(dc["zero_state_eval_output"]) - 0.50) < 1e-6


def test_refuses_without_freeze(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(runner, "FREEZE", "NONEXISTENT_ANALOG_FREEZE.json")
    with pytest.raises(RuntimeError, match="freeze"):
        runner.require_freeze()
    with pytest.raises(RuntimeError, match="freeze"):
        runner.engineering(tmp_path / "eng")


def test_disjoint_seeds_and_smoke_exact_replay(tmp_path: Path) -> None:
    prior = set(range(0, 13208))
    eng = set(runner.ENGINEERING_SEEDS)
    conf = set(runner.CONFIRMATORY_SEEDS)
    assert eng.isdisjoint(prior) and conf.isdisjoint(prior) and eng.isdisjoint(conf)
    assert set(runner.AUDIT_SEEDS).issubset(conf)
    pop = load_population_table()
    wc, we, wr, meta = runner.train_seed_components(
        88888, pop, allow_unfrozen_fixture=True,
        cog_n_train=512, cog_epochs=3, r_steps=4, r_horizon=4,
        eval_n_half=6, eval_n_orth=4, eval_epochs=15, substeps=2,
    )
    assert meta["uses_bit_planes"] is False
    assert meta["uses_tmr"] is False
    assert meta["uses_majority_voting"] is False
    assert meta["protected_weights"] == 0
    res = runner.evaluate_analog_suite(
        88888, wc, we, wr, 0.55, pop,
        epochs=10, substeps=2, storm_start_range=(3, 4), storm_len=2, trace_dir=tmp_path,
    )
    assert set(res["arms"].keys()) == set(runner.ARMS)
    assert len(res["criteria"]) == 9
    rep = runner.evaluate_analog_suite(
        88888, wc, we, wr, 0.55, pop,
        epochs=10, substeps=2, storm_start_range=(3, 4), storm_len=2,
    )
    for arm in runner.ARMS:
        assert rep["arms"][arm]["trace_sha256"] == res["arms"][arm]["trace_sha256"]
