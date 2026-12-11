"""Unit, ethics-gate, deletion-control, I8/I9, freeze-refusal, and exact-replay tests for l6_valence_continuity_v1."""
from __future__ import annotations

from pathlib import Path

import pytest
import torch

from l6_valence_continuity_v1 import runner
from l6_valence_continuity_v1.substrate import (
    D_TOT, P_COG, P_EVAL, P_P_BANK, P_R_BANK, P_SELF, P_VAL, L6Layout,
    global_valence_broadcast,
)
from w1_n2_v1.data import load_population_table


def test_l6_layout_and_four_subsystem_valence_broadcast() -> None:
    layout = L6Layout.create(12345)
    assert D_TOT == 1024
    torch.manual_seed(7)
    wc = torch.randn(P_COG) * 0.3
    we = torch.randn(P_EVAL) * 0.3
    wr = torch.tensor([6.0, 2.5, 3.0, 6.0, 2.5, 3.0])
    wp = torch.tensor([0.5, 0.08, 0.5, 0.08])
    wv = torch.randn(P_VAL) * 0.3
    ws = torch.tensor([0.7, 0.0])
    z = layout.pack(wc, we, wr, wp, wv, ws)
    wc_d, we_d, wr_d, wp_d, wv_d, ws_d = layout.decode(z)
    assert float((wc_d - wc).abs().max()) < 1e-5
    assert float((wv_d - wv).abs().max()) < 1e-5
    assert float((ws_d - ws).abs().max()) < 1e-5

    m_n, sf_n, pg_n, ag_n = global_valence_broadcast(-0.85)
    m_p, sf_p, pg_p, ag_p = global_valence_broadcast(+0.60)
    assert (m_n - m_p) >= 0.70
    assert (sf_n - sf_p) >= 0.70
    assert (pg_p - pg_n) >= 0.70
    assert (ag_n - ag_p) >= 0.50


def test_deletion_control_exact_stillness() -> None:
    pop = load_population_table()
    dc = runner.deletion_control(99999, pop)
    assert dc["zero_state_stays_zero"] is True
    assert dc["zero_state_max_maint"] == 0.0
    assert abs(float(dc["zero_state_sum_brier"]) - 0.75) < 1e-6
    assert abs(float(dc["zero_state_valence_output"])) < 1e-6


def test_refuses_without_ethics_approved_freeze(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(runner, "FREEZE", "NONEXISTENT_L6_FREEZE.json")
    with pytest.raises(RuntimeError, match="freeze"):
        runner.require_freeze()
    with pytest.raises(RuntimeError, match="freeze"):
        runner.engineering(tmp_path / "eng")


def test_disjoint_seeds_and_smoke_exact_replay(tmp_path: Path) -> None:
    prior = set(range(0, 13704))
    eng = set(runner.ENGINEERING_SEEDS)
    conf = set(runner.CONFIRMATORY_SEEDS)
    assert eng.isdisjoint(prior) and conf.isdisjoint(prior) and eng.isdisjoint(conf)
    assert set(runner.AUDIT_SEEDS).issubset(conf)
    pop = load_population_table()
    wc, we, wr, wp, wv, ws, meta = runner.train_seed_components(
        88888, pop, allow_unfrozen_fixture=True,
        cog_n_train=512, cog_epochs=3, eval_n_steps=6, eval_n_orth=4, eval_epochs=15, val_epochs=30, substeps=2,
    )
    assert meta["bounded_finite_horizon"] is True
    assert meta["persistent_cross_episode_identity"] is True
    assert meta["persistent_global_valence_broadcast"] is True
    assert meta["open_ended_goal_preservation"] is False
    assert meta["c7_phenomenal_claim_made"] is False
    res = runner.evaluate_l6_suite(
        88888, wc, we, wr, wp, wv, ws, 0.30, pop, substeps=2, trace_dir=tmp_path,
    )
    assert len(res["criteria"]) == 10
    rep = runner.evaluate_l6_suite(
        88888, wc, we, wr, wp, wv, ws, 0.30, pop, substeps=2,
    )
    for arm in runner.ARMS:
        assert rep["arms"][arm]["trace_sha256"] == res["arms"][arm]["trace_sha256"]
