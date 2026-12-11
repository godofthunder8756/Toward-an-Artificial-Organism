"""Unit and falsification tests for NG-1 Endogenous Genesis ACO (`genesis_aco_v1`)."""
from __future__ import annotations

import torch

from genesis_aco_v1_1.runner import (
    ADULT_RATES, E_INIT, T_ADULT, build_poisson_events,
    check_zero_deletion_stillness, make_w2_pools, run_adult_arm,
    run_genesis_development,
)
from genesis_aco_v1.substrate import (
    D_BANK, D_TOT, GenesisLayout, P_TOT, active_plast_gain, decode_cog_model,
)


def test_genesis_rng_isolation_and_exact_replay() -> None:
    """Verify zero offline pretraining, exact 0.0 replay under scrambled RNG, and dev_plast_lesion block."""
    torch.manual_seed(888888)
    _ = torch.randn(999)
    za, la, ma = run_genesis_development(9901, lesion_dev_plast=False)

    torch.manual_seed(222222)
    _ = torch.randn(4321)
    zb, lb, mb = run_genesis_development(9901, lesion_dev_plast=False)

    assert torch.equal(za, zb)
    assert torch.equal(la.q0, lb.q0)
    assert ma == mb
    assert ma["b_birth"] >= 0.85
    assert ma["b_adult"] <= 0.15
    assert 0.80 <= ma["allee_eq"] <= 1.30

    _, _, m_les = run_genesis_development(9901, lesion_dev_plast=True)
    assert m_les["b_adult"] >= 0.90  # Thermal Brownian noise blocked by 0.40 biophysical threshold!

    evs, cv = build_poisson_events(9901 + 100000, ADULT_RATES, T_ADULT)
    assert len(evs) >= 2000 and 0.90 <= cv <= 1.12
    pools = make_w2_pools(9901 + 110000)
    r1, t1 = run_adult_arm("genesis_aco", za, la, evs[:200], pools, 9901, 0.45, record_trace=True)
    r2, t2 = run_adult_arm("genesis_aco", zb, lb, evs[:200], pools, 9901, 0.45, record_trace=True)
    assert r1 == r2 and t1 == t2 and E_INIT == 0.0 and t1[0]["energy"] == 0.0


def test_biophysical_threshold_and_zero_deletion_stillness() -> None:
    assert active_plast_gain(0.0, 1.0, 5.0) == 0.0
    assert active_plast_gain(0.35, 1.0, 5.0) == 0.0
    assert active_plast_gain(3.0, 1.0, 5.0) > 2.5
    layout = GenesisLayout.create(54321)
    assert layout.q0.shape == (D_BANK, P_TOT)
    assert decode_cog_model(torch.zeros(D_TOT), layout).head.weight.abs().max().item() == 0.0
    pools = make_w2_pools(54321)
    g4 = check_zero_deletion_stillness(layout, pools["eval_clean"]["obs"], pools["eval_clean"]["targets"], 54321)
    assert g4["passed"] is True
    assert g4["max_maint"] == 0.0 and g4["max_plast_gain"] == 0.0 and g4["valence_zero"] == 0.0
