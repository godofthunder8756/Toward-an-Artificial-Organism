"""Unit and falsification tests for Phase 8 Grand Unified Layer 0-6 ACO (`unified_aco_v1_1`)."""
from __future__ import annotations

import torch

from unified_aco_v1_1.runner import (
    E_INIT, build_organism_state, build_poisson_events,
    check_zero_deletion_stillness, make_w2_pools, run_arm, train_valence,
)
from unified_aco_v1_1.substrate import (
    D_BANK, D_TOT, P_TOT, UnifiedLayout, decode_cog_model,
    decode_valence_model, unified_valence_broadcast,
)


def test_worker_pool_rng_isolation_and_exact_replay() -> None:
    """Scramble global torch RNG differently before two fresh builds; verify exact 0.0 replay."""
    torch.manual_seed(999999)
    _ = torch.randn(1234)
    z0_a, layout_a, w2_a, vmse_a = build_organism_state(7701)

    torch.manual_seed(111111)
    _ = torch.randn(5678)
    z0_b, layout_b, w2_b, vmse_b = build_organism_state(7701)

    assert torch.equal(z0_a, z0_b)
    assert torch.equal(layout_a.q0, layout_b.q0)
    assert w2_a == w2_b
    assert vmse_a == vmse_b

    evs, cv = build_poisson_events(7701 + 100000)
    assert len(evs) >= 2000 and 0.90 <= cv <= 1.12
    pools = make_w2_pools(7701 + 110000)
    m1, tr1 = run_arm("unified_aco", z0_a, layout_a, evs[:250], pools, 7701, 0.45, record_trace=True)
    m2, tr2 = run_arm("unified_aco", z0_b, layout_b, evs[:250], pools, 7701, 0.45, record_trace=True)
    assert m1 == m2
    assert tr1 == tr2
    assert tr1[0]["energy"] == 0.0 and E_INIT == 0.0


def test_exact_zero_deletion_stillness() -> None:
    layout = UnifiedLayout.create(54321)
    pools = make_w2_pools(54321)
    g4 = check_zero_deletion_stillness(layout, pools["eval_clean"]["obs"], pools["eval_clean"]["targets"], 54321)
    assert g4["passed"] is True
    assert g4["max_maint"] == 0.0
    assert g4["max_plast_delta"] == 0.0
    assert g4["valence_zero"] == 0.0
    assert g4["b_zero"] >= 0.99


def test_three_band_global_valence_broadcast_separation() -> None:
    wv, mse = train_valence(777)
    assert mse < 0.005
    md1, sf1, pg1, ag1 = unified_valence_broadcast(+0.30)
    assert md1 < 0.01 and sf1 < 0.01 and pg1 > 0.99
    md2, sf2, pg2, ag2 = unified_valence_broadcast(-0.28)
    assert md2 < 0.01 and sf2 > 0.99 and pg2 > 0.99
    md3, sf3, pg3, ag3 = unified_valence_broadcast(-0.85)
    assert md3 > 0.99 and sf3 > 0.99 and pg3 < 0.01 and ag3 > ag1 + 0.50


def test_layout_and_zero_crosstalk_valence_lesion() -> None:
    layout = UnifiedLayout.create(12345)
    assert layout.q0.shape == (D_BANK, P_TOT)
    assert decode_cog_model(torch.zeros(D_TOT), layout).head.weight.abs().max().item() == 0.0
    z = torch.randn(D_TOT) * 0.1
    dc0 = layout.decode(z)[0]
    qv0, qv1 = layout.valence_basis()
    z_vl = z.clone()
    z_vl[:D_BANK] -= qv0 @ (qv0.T @ z_vl[:D_BANK])
    z_vl[D_BANK:] -= qv1 @ (qv1.T @ z_vl[D_BANK:])
    assert abs(float(decode_valence_model(z_vl, layout)(torch.tensor([[1.0, 0.2, 0.9]])).item())) < 1e-5
    assert float((layout.decode(z_vl)[0] - dc0).abs().max().item()) < 1e-5
