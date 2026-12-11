"""Unit and falsification tests for NG-2 Content-Rich GWT + AST ACO (`gwt_ast_aco_v1`)."""
from __future__ import annotations

import torch

from gwt_ast_aco_v1_2.runner import (
    E_INIT, build_organism, build_poisson_events, check_zero_deletion_stillness,
    make_w3_pools, run_arm, run_direct_probes,
)
from gwt_ast_aco_v1_2.substrate import (
    D_BANK, D_TOT, GwtAstLayout, P_TOT, decode_ast, decode_cog,
)


def test_gwt_ast_rng_isolation_i10_i11_and_exact_replay() -> None:
    """Verify RNG isolation, GWT beating scalar/modular rivals, I10 transplant, I11 illusion, and exact replay."""
    torch.manual_seed(999111)
    _ = torch.randn(500)
    z0_a, la, ma = build_organism(15999)

    torch.manual_seed(111999)
    _ = torch.randn(1500)
    z0_b, lb, mb = build_organism(15999)

    assert torch.equal(z0_a, z0_b) and ma == mb
    assert ma["gw_sum"] <= 0.12
    assert ma["scalar_sum"] - ma["gw_sum"] >= 0.35
    assert ma["local_xor"] - ma["gw_xor"] >= 0.15
    assert ma["schema_acc"] >= 0.90 and ma["rep_auroc"] >= 0.90

    dp = run_direct_probes(z0_a, la, 15999)
    assert dp["i10_dtask"] >= 0.50 and dp["i10_dxor"] >= 0.60 and dp["i10_dand"] >= 0.60 and dp["i10_du1"] >= 0.35
    assert dp["i11_drep"] >= 0.40 and dp["i11_dattn"] >= 0.25

    evs, cv = build_poisson_events(15999 + 100000)
    assert len(evs) >= 1500 and 0.90 <= cv <= 1.12
    pools = make_w3_pools(15999 + 110000)
    m1, tr1 = run_arm("gwt_ast_aco", z0_a, la, evs[:200], pools, 15999, 0.45, record_trace=True)
    m2, tr2 = run_arm("gwt_ast_aco", z0_b, lb, evs[:200], pools, 15999, 0.45, record_trace=True)
    assert m1 == m2 and tr1 == tr2 and E_INIT == 0.0 and tr1[0]["energy"] == 0.0


def test_exact_zero_deletion_and_ast_subspace_lesion() -> None:
    layout = GwtAstLayout.create(54321)
    assert layout.q0.shape == (D_BANK, P_TOT)
    pools = make_w3_pools(54321)
    g4 = check_zero_deletion_stillness(layout, pools["eval_dist"], 54321)
    assert g4["passed"] is True
    assert g4["max_maint"] == 0.0 and g4["ast_corr_zero"] == 0.0 and g4["valence_zero"] == 0.0

    # Zero-crosstalk AST hardware lesion inside z
    z = torch.randn(D_TOT) * 0.1
    dc0 = layout.decode(z)[0]
    qa0, qa1 = layout.ast_basis()
    z_al = z.clone()
    z_al[:D_BANK] -= qa0 @ (qa0.T @ z_al[:D_BANK])
    z_al[D_BANK:] -= qa1 @ (qa1.T @ z_al[D_BANK:])
    _, _, corr, _ = decode_ast(z_al, layout).forward_full(torch.ones(1, 12))
    assert float(corr.abs().max().item()) < 1e-4
    assert float((layout.decode(z_al)[0] - dc0).abs().max().item()) < 1e-5
    assert decode_cog(torch.zeros(D_TOT), layout).w_ign.weight.abs().max().item() == 0.0
