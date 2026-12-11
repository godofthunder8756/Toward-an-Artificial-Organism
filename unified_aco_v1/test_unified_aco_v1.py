"""Unit and falsification tests for Phase 8 Grand Unified Layer 0-6 ACO (`unified_aco_v1`)."""
from __future__ import annotations

import torch

from unified_aco_v1.runner import (
    E_INIT, build_poisson_events, check_zero_deletion_stillness, fit_wr_eq,
    make_w2_pools, run_arm, train_valence,
)
from unified_aco_v1.substrate import (
    D_BANK, D_TOT, P_COG, P_EVAL, P_P_BANK, P_SELF, P_TOT, P_VAL,
    UnifiedLayout, decode_cog_model, decode_valence_model,
    unified_valence_broadcast,
)


def test_layout_orthogonality_and_hardware_subspace_lesions() -> None:
    """Verify Q0/Q1 exact orthonormality and zero-crosstalk hardware lesions (R, P, V, S)."""
    layout = UnifiedLayout.create(12345)
    assert layout.q0.shape == (D_BANK, P_TOT)
    assert layout.q1.shape == (D_BANK, P_TOT)
    assert float((layout.q0.T @ layout.q0 - torch.eye(P_TOT)).abs().max().item()) < 1e-5
    assert float((layout.q1.T @ layout.q1 - torch.eye(P_TOT)).abs().max().item()) < 1e-5

    g = torch.Generator().manual_seed(99)
    wc = 0.2 * torch.randn(P_COG, generator=g)
    we = 0.2 * torch.randn(P_EVAL, generator=g)
    wp = torch.tensor([1.5, 0.04, 1.5, 0.04])
    wv = 0.2 * torch.randn(P_VAL, generator=g)
    ws = torch.tensor([0.75, 0.0])
    wr = fit_wr_eq(wc, we, wp, wv)
    z = layout.pack(wc, we, wr, wp, wv, ws)

    dc, de, dr, dp, dv, ds = layout.decode(z)
    assert float((dc - wc).abs().max().item()) < 1e-5
    assert float((de - we).abs().max().item()) < 1e-5
    assert float((dr - wr).abs().max().item()) < 1e-5
    assert float((dp - wp[:P_P_BANK]).abs().max().item()) < 1e-5
    assert float((dv - wv).abs().max().item()) < 1e-5
    assert float((ds - ws).abs().max().item()) < 1e-5

    # Hardware valence lesion zeroes v_out without touching W2RNN cognitive weights
    qv0, qv1 = layout.valence_basis()
    z_vl = z.clone()
    z_vl[:D_BANK] -= qv0 @ (qv0.T @ z_vl[:D_BANK])
    z_vl[D_BANK:] -= qv1 @ (qv1.T @ z_vl[D_BANK:])
    assert abs(float(decode_valence_model(z_vl, layout)(torch.tensor([[1.0, 0.2, 0.8]])).item())) < 1e-5
    assert float((layout.decode(z_vl)[0] - dc).abs().max().item()) < 1e-5


def test_exact_zero_deletion_stillness() -> None:
    """Verify G4 exact 0 -> 0 deletion stillness across maintenance, plasticity, W2, and valence."""
    layout = UnifiedLayout.create(54321)
    pools = make_w2_pools(54321)
    g4 = check_zero_deletion_stillness(layout, pools["eval_clean"]["obs"], pools["eval_clean"]["targets"], 54321)
    assert g4["passed"] is True
    assert g4["max_maint"] == 0.0
    assert g4["max_plast_delta"] == 0.0
    assert g4["valence_zero"] == 0.0
    assert g4["b_zero"] >= 0.99


def test_three_band_global_valence_broadcast_separation() -> None:
    """Verify single scalar valence v produces 3 non-overlapping operational bands across all 4 targets."""
    wv, mse = train_valence(777)
    assert mse < 0.01
    # Band 1: naive calm (p_int=0, s=0) -> maint OFF, safe OFF, plast OPEN
    md1, sf1, pg1, ag1 = unified_valence_broadcast(+0.30)
    assert md1 < 0.01 and sf1 < 0.01 and pg1 > 0.99
    # Band 2: post-storm calm (p_int=0, s=0.90) -> maint OFF, safe ON, plast OPEN
    md2, sf2, pg2, ag2 = unified_valence_broadcast(-0.24)
    assert md2 < 0.01 and sf2 > 0.99 and pg2 > 0.99
    # Band 3: acute INT storm (p_int=0.98) -> maint ON, safe ON, plast CLOSED, att sharpened
    md3, sf3, pg3, ag3 = unified_valence_broadcast(-0.85)
    assert md3 > 0.99 and sf3 > 0.99 and pg3 < 0.01 and ag3 > ag1 + 0.50


def test_exact_bitwise_determinism_and_zero_endowment() -> None:
    """Verify E_INIT == 0.0 and exact deterministic replay across fresh invocations."""
    assert E_INIT == 0.0
    layout = UnifiedLayout.create(2026)
    g = torch.Generator().manual_seed(2026)
    wc = 0.25 * torch.randn(P_COG, generator=g)
    we = 0.25 * torch.randn(P_EVAL, generator=g)
    wp = torch.tensor([1.0, 0.04, 1.0, 0.04])
    wv = 0.25 * torch.randn(P_VAL, generator=g)
    ws = torch.zeros(P_SELF)
    wr = fit_wr_eq(wc, we, wp, wv)
    z0 = layout.pack(wc, we, wr, wp, wv, ws)

    evs, cv = build_poisson_events(2026)
    assert len(evs) >= 2000 and 0.90 <= cv <= 1.12
    pools = make_w2_pools(2026)

    m1, tr1 = run_arm("unified_aco", z0, layout, evs[:300], pools, 2026, 0.50, record_trace=True)
    m2, tr2 = run_arm("unified_aco", z0, layout, evs[:300], pools, 2026, 0.50, record_trace=True)
    assert m1 == m2
    assert tr1 == tr2
    assert tr1[0]["energy"] == 0.0
    assert decode_cog_model(torch.zeros(D_TOT), layout).head.weight.abs().max().item() == 0.0
