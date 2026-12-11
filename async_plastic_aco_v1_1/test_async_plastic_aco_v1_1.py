"""Unit, async-Poisson, deletion-control, freeze-refusal, and exact-replay tests for async_plastic_aco_v1_1."""
from __future__ import annotations

from pathlib import Path

import pytest
import torch

from async_plastic_aco_v1_1 import runner
from async_plastic_aco_v1_1.substrate import (
    D_TOT, P_COG, P_EVAL, P_P_BANK, P_R_BANK, AsyncPlasticLayout,
    online_vulnerable_plasticity_step,
)
from w1_n2_v1.data import load_population_table


def test_async_plastic_layout_and_zero_plast_lesion_stillness() -> None:
    layout = AsyncPlasticLayout.create(12345)
    assert D_TOT == 1024
    torch.manual_seed(7)
    wc = torch.randn(P_COG) * 0.4
    we = torch.randn(P_EVAL) * 0.4
    wr = torch.tensor([6.0, 2.5, 3.0, 6.0, 2.5, 3.0])
    wp = torch.tensor([0.8, 0.15, 0.8, 0.15])
    z = layout.pack(wc, we, wr, wp)
    wc_d, we_d, wr_d, wp_d = layout.decode(z)
    assert float((wc_d - wc).abs().max()) < 1e-5
    assert float((we_d - we).abs().max()) < 1e-5
    assert float((wr_d - wr).abs().max()) < 1e-5
    assert float((wp_d - wp[:P_P_BANK]).abs().max()) < 1e-5

    # Physical plast_lesion zeroes w_p -> online_vulnerable_plasticity_step is strictly a no-op!
    qp0, qp1 = layout.plast_basis()
    z_pl = z.clone()
    z_pl[:512] -= qp0 @ (qp0.T @ z_pl[:512])
    z_pl[512:] -= qp1 @ (qp1.T @ z_pl[512:])
    pop = load_population_table()
    z_after = online_vulnerable_plasticity_step(z_pl, layout, pop["obs_all"][:8], pop["true_post"][:8].float())
    assert float((z_after - z_pl).abs().max()) == 0.0


def test_deletion_control_exact_stillness() -> None:
    pop = load_population_table()
    dc = runner.deletion_control(99999, pop)
    assert dc["zero_state_stays_zero"] is True
    assert dc["zero_state_max_maint"] == 0.0
    assert dc["zero_state_plasticity_delta"] == 0.0
    assert abs(float(dc["zero_state_sum_brier"]) - 0.75) < 1e-6


def test_refuses_without_freeze(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(runner, "FREEZE", "NONEXISTENT_ASYNC_PLAST11_FREEZE.json")
    with pytest.raises(RuntimeError, match="freeze"):
        runner.require_freeze()
    with pytest.raises(RuntimeError, match="freeze"):
        runner.engineering(tmp_path / "eng")


def test_disjoint_seeds_and_smoke_exact_replay(tmp_path: Path) -> None:
    prior = set(range(0, 13568))
    eng = set(runner.ENGINEERING_SEEDS)
    conf = set(runner.CONFIRMATORY_SEEDS)
    assert eng.isdisjoint(prior) and conf.isdisjoint(prior) and eng.isdisjoint(conf)
    assert set(runner.AUDIT_SEEDS).issubset(conf)
    pop = load_population_table()
    wc, we, wr, wp, meta = runner.train_seed_components(
        88888, pop, allow_unfrozen_fixture=True,
        cog_n_train=512, cog_epochs=3, eval_n_steps=6, eval_n_orth=4, eval_epochs=15,
    )
    assert meta["supplied_synchronous_clock"] is False
    assert meta["online_post_deployment_plasticity"] is True
    assert meta["external_optimizer_at_assay"] is False
    res = runner.evaluate_async_plastic_suite(
        88888, wc, we, wr, wp, 0.55, pop,
        t_life=10.0, shift_time_range=(2.5, 3.0), adapt_gap_range=(2.5, 3.0), storm_dur=2.0,
        trace_dir=tmp_path,
    )
    assert res["interarrival_cv"] >= 0.70
    assert len(res["criteria"]) == 10
    rep = runner.evaluate_async_plastic_suite(
        88888, wc, we, wr, wp, 0.55, pop,
        t_life=10.0, shift_time_range=(2.5, 3.0), adapt_gap_range=(2.5, 3.0), storm_dur=2.0,
    )
    for arm in runner.ARMS:
        assert rep["arms"][arm]["trace_sha256"] == res["arms"][arm]["trace_sha256"]
