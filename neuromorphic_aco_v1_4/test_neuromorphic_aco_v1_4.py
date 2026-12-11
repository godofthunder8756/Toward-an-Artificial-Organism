"""Unit and falsification tests for NG-3 Physical Analog KCL Circuit & Phi_MIP (`neuromorphic_aco_v1`)."""
from __future__ import annotations

from pathlib import Path
import torch

from neuromorphic_aco_v1.circuit import (
    AnalogCircuitMismatch, D_BANK, MISMATCH_PCT, UnifiedLayoutV12, V_DD,
    cap_voltage_from_energy_uj,
)
from neuromorphic_aco_v1.phi_mip import compute_interventional_phi_mip
from neuromorphic_aco_v1_4.runner import (
    MISMATCH_PCT as RUN_MM,
    SPICE_NETLIST, check_zero_volt_quiescence, make_w2_pools,
)


def test_interventional_phi_mip_zero_on_feedforward_and_positive_on_closed_loop() -> None:
    """Prove interventional Phi_MIP^do is EXACTLY 0.0 on strictly feedforward Jacobians and > 0 on closed-loop."""
    # Strictly feedforward Jacobian: lower-triangular (zero feedback from {2,3} to {0,1})
    j_ff = torch.tensor([
        [0.8, 0.0, 0.0, 0.0],
        [0.0, 0.8, 0.0, 0.0],
        [0.6, 0.6, 0.5, 0.0],
        [0.0, 0.0, 0.9, 0.4],
    ])
    assert compute_interventional_phi_mip(j_ff)["phi_do_mip_nats"] == 0.0

    # Bidirectional closed-loop Jacobian
    j_cl = torch.tensor([
        [0.7, 0.3, 0.2, 0.5],
        [0.3, 0.7, 0.2, 0.5],
        [0.6, 0.6, 0.5, 0.2],
        [0.3, 0.3, 0.8, 0.4],
    ])
    assert compute_interventional_phi_mip(j_cl)["phi_do_mip_nats"] > 1.0


def test_kcl_mismatch_zero_volt_quiescence_and_spice_netlist() -> None:
    layout = UnifiedLayoutV12.create(12345)
    mm = AnalogCircuitMismatch.sample(12345, mismatch=RUN_MM)
    assert mm.c_ratio_0.shape == (D_BANK,)
    assert float((mm.c_ratio_0 - 1.0).abs().max().item()) >= 0.004
    assert float((mm.g_ratio_1 - 1.0).abs().max().item()) >= 0.004
    assert cap_voltage_from_energy_uj(0.0) == 0.0
    assert abs(cap_voltage_from_energy_uj(50.0) - V_DD) < 1e-6

    pools = make_w2_pools(12345)
    g4 = check_zero_volt_quiescence(layout, mm, pools["eval_clean"]["obs"], pools["eval_clean"]["targets"], 12345)
    assert g4["passed"] is True
    assert g4["max_i_maint"] == 0.0 and g4["power_mw"] == 0.0 and g4["valence_zero"] == 0.0

    cir = (Path(__file__).resolve().parents[1] / SPICE_NETLIST).read_text(encoding="utf-8")
    assert ".subckt ANALOG_NODE" in cir and ".subckt POP_VALENCE_BUS" in cir and ".tran" in cir and ".end" in cir
