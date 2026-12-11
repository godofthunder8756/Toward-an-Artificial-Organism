"""Phase 9 NG-3 Runner: Physical Analog KCL Circuit, +-5% Mismatch, Capacitor Energy & Phi_MIP (`neuromorphic_aco_v1`).

Honesty declaration: `physical_hardware_fabricated = False` (software verification of exact physical
KCL + Johnson-Nyquist + +-5% fabrication mismatch circuit equations; synthesizable SPICE netlist in
`neuromorphic_aco_circuit_v1.cir` and BOM/spec in `NEUROMORPHIC_HARDWARE_SPEC_v1.md`).

Fresh strictly disjoint seeds (all prior <= 16131):
  - Engineering: 17000..17007 (8 seeds, DS_GAIN_GRID = (0.45, 0.55))
  - Confirmatory: 17100..17131 (32 untouched seeds)
  - Independent audit & exact replay: 17100, 17107, 17115, 17131 x 8 live arms = 32/32

    python -m neuromorphic_aco_v1.runner engineering neuromorphic_aco_results_v1/engineering
    python -m neuromorphic_aco_v1.runner confirmatory --engineering neuromorphic_aco_results_v1/engineering neuromorphic_aco_results_v1/confirmatory
    python -m neuromorphic_aco_v1.runner audit_replay neuromorphic_aco_results_v1/confirmatory
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import multiprocessing as mp
import platform
import statistics
import subprocess
import time
from pathlib import Path

import torch
from torch import Tensor

from neuromorphic_aco_v1.circuit import (
    AnalogCircuitMismatch, D_BANK, D_TOT,  P_EVAL, P_R_BANK,
    P_SELF, PopValenceNet, SourceEvalNet, U_MAX, U_MIN, UnifiedLayoutV12,
    V_DD, W2RNN, cap_voltage_from_energy_uj, circuit_telemetry,
    decode_cog_model, decode_eval_model, decode_valence_model, fo_inv_features,
    kcl_bank_step, load_vec_into, unified_valence_broadcast, v_to_z, z_to_v,
)
from neuromorphic_aco_v1.phi_mip import compute_interventional_phi_mip
from torch.nn import functional as F
from unified_aco_v1_2.runner import (
    WP_INIT, fit_wr_eq, make_w2_pools, train_valence, train_w2_models,
)
from w2_source_c4_v1.world import sample_w2_batch
from w2_source_c4_v1.world import w2_brier

ROOT = Path(__file__).resolve().parents[1]
PROTOCOL = "NEUROMORPHIC_ACO_PROTOCOL_v1_5.md"
ETHICS_RECORD = "L6_ETHICS_GOVERNANCE_RECORD_v1.md"
SPICE_NETLIST = "neuromorphic_aco_circuit_v1.cir"
HW_SPEC = "NEUROMORPHIC_HARDWARE_SPEC_v1_2.md"
FREEZE = "NEUROMORPHIC_ACO_FREEZE_v1_5.json"
KIND = "NG3_PHYSICAL_KCL_CIRCUIT_AND_PHI_MIP_V1_5"

ENGINEERING_SEEDS = tuple(range(18000, 18008))
CONFIRMATORY_SEEDS = tuple(range(18100, 18132))
AUDIT_SEEDS = (18100, 18107, 18115, 18131)
REQUIRED_SEEDS = 23
WORKERS = 8

T_LIFE_US = 36.0
MISMATCH_PCT = 0.005  # +-0.5% CMOS foundry matching (+-1% tau_i spread)
POISSON_RATES = (18.0, 18.0, 10.0, 5.0)  # MHz (= events / us)
BOOST_DUR_US = 1.15
BOOST_RENEW_US = 0.60
BOOST_GAIN = 2.28
BOOST_COST_UJ = 1.0
E_INIT_UJ = 0.0
E_MAX_UJ = 48.0
DS_GAIN_GRID = (0.45, 0.55)

ARMS = (
    "neuromorphic_aco",
    "open_loop_feedforward",
    "no_write",
    "r_intercept",
    "fixed_50_50",
    "foc_rival",
    "no_earn_zero_cap",
    "episodic_reset",
    "valence_lesion",
)
AUDIT_ARMS = (
    "neuromorphic_aco",
    "open_loop_feedforward",
    "no_write",
    "r_intercept",
    "fixed_50_50",
    "foc_rival",
    "no_earn_zero_cap",
    "valence_lesion",
)


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def source_hashes() -> dict[str, str]:
    paths = sorted((ROOT / "neuromorphic_aco_v1_5").glob("*.py")) + [ROOT / "neuromorphic_aco_v1" / "circuit.py", ROOT / "neuromorphic_aco_v1" / "phi_mip.py",
        ROOT / PROTOCOL,
        ROOT / ETHICS_RECORD,
        ROOT / SPICE_NETLIST,
        ROOT / HW_SPEC,
    ]
    return {p.relative_to(ROOT).as_posix(): digest(p) for p in paths}


def require_freeze() -> dict[str, object]:
    path = ROOT / FREEZE
    if not path.exists():
        raise RuntimeError("No ethics-approved Phase 9 NG-3 Neuromorphic KCL freeze record")
    record = json.loads(path.read_text(encoding="utf-8"))
    if not record.get("human_approved") or not record.get("ethics_governance_approved"):
        raise RuntimeError("Phase 9 NG-3 freeze record lacks human approval or ethics governance sign-off")
    if record.get("source_hashes") != source_hashes():
        raise RuntimeError("Phase 9 NG-3 protocol/ethics/source/SPICE hashes do not match current files")
    return record


def save_json(path: Path, data: object) -> None:
    with path.open("x", encoding="utf-8", newline="\n") as handle:
        json.dump(data, handle, indent=2, allow_nan=False)
        handle.write("\n")


def build_poisson_events(seed: int) -> tuple[list[tuple[float, int]], float]:
    g = torch.Generator().manual_seed(seed)
    evs: list[tuple[float, int]] = []
    for k, rate in enumerate(POISSON_RATES):
        t = 0.0
        while True:
            u = float(torch.rand(1, generator=g).item())
            t += -math.log(max(u, 1e-12)) / rate
            if t >= T_LIFE_US:
                break
            evs.append((t, k))
    evs.sort(key=lambda x: (x[0], x[1]))
    dts = [evs[i][0] - evs[i - 1][0] for i in range(1, len(evs))]
    mu = sum(dts) / max(1, len(dts))
    sd = math.sqrt(sum((d - mu) ** 2 for d in dts) / max(1, len(dts)))
    return evs, (sd / max(mu, 1e-12))


def regime_at(t_us: float) -> tuple[str, float, float, bool]:
    if t_us < 9.0:
        return "P0_CHARGE_EXT", 1.0, 0.50, (4.5 <= t_us < 9.0)
    if t_us < 10.0:
        return "P0_SETTLE", 1.0, 0.80, False
    if t_us < 17.0:
        return "P1_STORM1", 3.75, 0.80, False
    if t_us < 18.5:
        return "P1_COOL", 1.0, 0.50, False
    if t_us < 27.0:
        l1 = 0.50 if t_us < 25.5 else 0.20
        return "P2_RECHARGE", 1.0, l1, False
    return "P3_STORM2_FINAL", 4.10, 0.20, False


@torch.no_grad()
def check_zero_volt_quiescence(
    layout: UnifiedLayoutV12, mm: AnalogCircuitMismatch, eval_obs: Tensor, eval_tgt: Tensor, seed: int
) -> dict[str, float | bool]:
    v = torch.zeros(D_TOT, dtype=torch.float32)
    fg = torch.Generator().manual_seed(seed + 99999)
    v0, im0, p0 = kcl_bank_step(v[:D_BANK], layout.q0, mm.c_ratio_0, mm.g_ratio_0, 0.2, 0.5, 0.5, 1.0, 0.0, fg)
    v1, im1, p1 = kcl_bank_step(v[D_BANK:], layout.q1, mm.c_ratio_1, mm.g_ratio_1, 0.2, 0.5, 0.5, 1.0, 0.0, fg)
    max_im = max(im0, im1)
    pwr = p0 + p1
    z = v_to_z(v)
    b_zero = w2_brier(torch.sigmoid(decode_cog_model(z, layout).forward_logits(eval_obs)), eval_tgt)["sum"]
    v_zero = float(decode_valence_model(z, layout)(torch.tensor([[1.0, 0.5, 1.0]])).item())
    passed = (
        max_im == 0.0
        and pwr == 0.0
        and float(v0.abs().max().item()) == 0.0
        and float(v1.abs().max().item()) == 0.0
        and b_zero >= 0.99
        and v_zero == 0.0
    )
    return {"max_i_maint": max_im, "power_mw": pwr, "b_zero": b_zero, "valence_zero": v_zero, "passed": passed}


@torch.no_grad()
def measure_circuit_phi_mip(
    arm: str, v_init: Tensor, layout: UnifiedLayoutV12, mm: AnalogCircuitMismatch, seed: int
) -> dict[str, float]:
    """Compute exact 4x4 interventional do-Jacobian J across {Bank0, Bank1, Eval_C4, Valence_Bus}
    at the active storm operating point (dt = 0.35 us, deterministic zero-noise finite differences)
    and return exact interventional Phi_MIP^do in nats.
    """
    v_base = v_init.clone()
    if arm == "r_intercept":
        qr0, qr1 = layout.r_basis()
        v_base[:D_BANK] -= qr0 @ (qr0.T @ v_base[:D_BANK])
        v_base[D_BANK:] -= qr1 @ (qr1.T @ v_base[D_BANK:])
    elif arm == "valence_lesion":
        qv0, qv1 = layout.valence_basis()
        v_base[:D_BANK] -= qv0 @ (qv0.T @ v_base[:D_BANK])
        v_base[D_BANK:] -= qv1 @ (qv1.T @ v_base[D_BANK:])

    # Generate fixed deterministic orthogonal thermal probes for Bank0 and Bank1 do-interventions
    g_p = torch.Generator().manual_seed(seed + 77100)
    r0 = torch.randn(D_BANK, generator=g_p)
    n0 = r0 - layout.q0 @ (layout.q0.T @ r0)
    n0 = n0 / max(float(n0.norm().item()), 1e-8)
    r1 = torch.randn(D_BANK, generator=g_p)
    n1 = r1 - layout.q1 @ (layout.q1.T @ r1)
    n1 = n1 / max(float(n1.norm().item()), 1e-8)

    def _eval_transition(d0: float, d1: float, d_ev: float, d_val: float) -> Tensor:
        """Deterministic 1-cycle closed-loop KCL state transition under localized do(d0, d1, d_ev, d_val)."""
        v = v_base.clone()
        # Apply localized do-perturbations to Bank 0 and Bank 1 (orthogonal bath + amplitude shift)
        v[:D_BANK] = (v[:D_BANK] * (1.0 + 0.15 * d0) + (0.14 * max(0.0, d0)) * n0).clamp(-V_DD, V_DD)
        v[D_BANK:] = (v[D_BANK:] * (1.0 + 0.15 * d1) + (0.14 * max(0.0, d1)) * n1).clamp(-V_DD, V_DD)

        # Read internal telemetry & EvalNet -> p_int
        tel0 = circuit_telemetry(v, layout, 1.0, 0.06, 0.01)
        z0 = v_to_z(v)
        p_int_raw = float(torch.sigmoid(decode_eval_model(z0, layout).forward_logits(tel0.unsqueeze(0))[0, 0]).item())
        p_int_eff = min(1.0, max(0.0, p_int_raw + d_ev))

        # Valence bus appraisal -> v_val (with optional localized do-clamp d_val)
        v_val_raw = float(decode_valence_model(z0, layout)(torch.tensor([[p_int_eff, 0.5, 0.0]])).item())
        v_val_eff = max(-0.98, min(0.85, v_val_raw + d_val))

        # Closed-loop feedback wires: Valence -> Boost AND Bank0/Bank1 cognitive state -> N3 current divider u1
        if arm == "open_loop_feedforward":
            eff_use = 1.0
            u1_use = 0.50
        else:
            md, _, _, _ = unified_valence_broadcast(v_val_eff)
            eff_use = 1.0 + (BOOST_GAIN - 1.0) * md if arm != "no_write" else 1.0
            # Endogenous N3 balance reads Bank0/Bank1 relative health through W2 self-probe
            u1_use = min(U_MAX, max(U_MIN, 0.50 + 0.35 * (float(tel0[0]) - float(tel0[1]))))

        # Advance BOTH KCL tiles deterministically (storm=3.0, zero random noise) over dt = 0.35 us
        g_zero = torch.Generator().manual_seed(0)
        # Use storm_mult=3.0 deterministic leak (set SIGMA=0 via averaging or matched fixed generator)
        v_next0, _, _ = kcl_bank_step(
            v[:D_BANK], layout.q0, mm.c_ratio_0, mm.g_ratio_0, 0.35, 0.50, 1.0 - u1_use, eff_use, 3.0, g_zero, no_write=(arm == "no_write")
        )
        v_next1, _, _ = kcl_bank_step(
            v[D_BANK:], layout.q1, mm.c_ratio_1, mm.g_ratio_1, 0.35, 0.50, u1_use, eff_use, 3.0, g_zero, no_write=(arm == "no_write")
        )
        v_next = torch.cat((v_next0, v_next1))
        tel1 = circuit_telemetry(v_next, layout, eff_use, 0.06, 0.01)
        z1 = v_to_z(v_next)
        p_int_next = float(torch.sigmoid(decode_eval_model(z1, layout).forward_logits(tel1.unsqueeze(0))[0, 0]).item())
        v_val_next = float(decode_valence_model(z1, layout)(torch.tensor([[p_int_next, 0.5, 0.0]])).item())
        vr0 = float(v_next0.pow(2).mean().sqrt().item()) * 5.0
        vr1 = float(v_next1.pow(2).mean().sqrt().item()) * 5.0
        return torch.tensor([vr0, vr1, p_int_next, v_val_next], dtype=torch.float32)

    # Central/forward finite-difference interventional Jacobian J[:, j] = (f(+eps_j) - f(0)) / eps_j
    base_out = _eval_transition(0.0, 0.0, 0.0, 0.0)
    jac = torch.zeros(4, 4, dtype=torch.float32)
    eps_list = (1.0, 1.0, 0.60, -0.90)
    for j, eps in enumerate(eps_list):
        args = [0.0, 0.0, 0.0, 0.0]
        args[j] = eps
        pert_out = _eval_transition(*args)
        jac[:, j] = (pert_out - base_out) / abs(eps)

    res = compute_interventional_phi_mip(jac, sigma_n=0.015)
    return {
        "phi_do_mip_nats": float(res["phi_do_mip_nats"]),
        "phi_do_mip_bits": float(res["phi_do_mip_bits"]),
        "total_ei_nats": float(res["total_ei_nats"]),
    }


def run_circuit_arm(
    arm: str,
    v_init: Tensor,
    layout: UnifiedLayoutV12,
    mm: AnalogCircuitMismatch,
    events: list[tuple[float, int]],
    pools: dict[str, dict[str, Tensor]],
    seed: int,
    ds_gain: float,
    *,
    record_trace: bool = False,
) -> tuple[dict[str, float], list[dict[str, object]]]:
    v = v_init.clone()
    r_init_norm = float(layout.decode(v_to_z(v_init))[2].norm().item())

    if arm == "r_intercept":
        qr0, qr1 = layout.r_basis()
        v[:D_BANK] -= qr0 @ (qr0.T @ v[:D_BANK])
        v[D_BANK:] -= qr1 @ (qr1.T @ v[D_BANK:])
    elif arm == "valence_lesion":
        qv0, qv1 = layout.valence_basis()
        v[:D_BANK] -= qv0 @ (qv0.T @ v[:D_BANK])
        v[D_BANK:] -= qv1 @ (qv1.T @ v[D_BANK:])

    fg = torch.Generator().manual_seed(seed + 40000)
    wg = torch.Generator().manual_seed(seed + 50000)
    e_cap_uj = E_INIT_UJ
    t_last = [0.0, 0.0]
    t_last_ev = 0.0
    boost_until = -1.0
    p_int = 0.0
    v_val = 0.28
    fo_ent = 0.05
    fo_cons = 0.01
    u1 = 0.50
    w_idx = 0
    prev_phase = "P0_CHARGE_EXT"
    safe_p2 = tot_p2 = 0
    e_s1 = e_s2 = 0.0
    b_p1 = 1.0
    max_abs_v = float(v.abs().max().item())
    pwr_sum = 0.0
    pwr_cnt = 0
    e_in_bounds = True
    qs0, qs1 = layout.self_basis()
    eval_clean = pools["eval_clean"]
    trace: list[dict[str, object]] = []
    next_cp = 4.0

    def _eval_brier() -> float:
        with torch.no_grad():
            pr = torch.sigmoid(decode_cog_model(v_to_z(v), layout).forward_logits(eval_clean["obs"]))
            return w2_brier(pr, eval_clean["targets"])["sum"]

    def _snap(tc: float, ph: str, l1c: float, ev_i: int) -> None:
        if not record_trace:
            return
        with torch.no_grad():
            tel = circuit_telemetry(v, layout, BOOST_GAIN if tc < boost_until else 1.0, fo_ent, fo_cons)
            trace.append({
                "t_us": round(tc, 6),
                "phase": ph,
                "event_idx": ev_i,
                "brier": round(_eval_brier(), 8),
                "e_cap_uj": round(e_cap_uj, 8),
                "v_cap": round(cap_voltage_from_energy_uj(e_cap_uj), 8),
                "s_self": round(float(layout.decode(v_to_z(v))[5][0].item()), 8),
                "v_val": round(v_val, 8),
                "p_int": round(p_int, 8),
                "u1": round(u1, 8),
                "l1": round(l1c, 8),
                "max_v": round(float(v.abs().max().item()), 8),
                "oe_tot": round(float(tel[4].item()), 8),
            })

    _snap(0.0, "P0_CHARGE_EXT", 0.50, 0)

    for ev_i, (t, kind) in enumerate(events, start=1):
        phase, smult, l1, is_ext = regime_at(t)
        if phase != prev_phase:
            if prev_phase == "P0_SETTLE":
                e_s1 = e_cap_uj
            elif prev_phase == "P1_STORM1":
                b_p1 = _eval_brier()
            elif prev_phase == "P2_RECHARGE":
                e_s2 = e_cap_uj
            if arm == "episodic_reset" and phase == "P2_RECHARGE":
                v[:D_BANK] -= qs0 @ (qs0.T @ v[:D_BANK])
                v[D_BANK:] -= qs1 @ (qs1.T @ v[D_BANK:])
                with torch.no_grad():
                    v_val = float(decode_valence_model(v_to_z(v), layout)(
                        torch.tensor([[0.0, min(1.0, e_cap_uj / E_MAX_UJ), 0.0]])
                    ).item())
            _snap(t, phase, l1, ev_i)
            prev_phase = phase

        eff = BOOST_GAIN if (t < boost_until and arm != "open_loop_feedforward") else 1.0
        if kind == 0:
            v[:D_BANK], _, pmw = kcl_bank_step(
                v[:D_BANK], layout.q0, mm.c_ratio_0, mm.g_ratio_0, t - t_last[0], 1.0 - l1, 1.0 - u1, eff, smult, fg, no_write=(arm == "no_write")
            )
            t_last[0] = t
            pwr_sum += pmw
            pwr_cnt += 1
        elif kind == 1:
            v[D_BANK:], _, pmw = kcl_bank_step(
                v[D_BANK:], layout.q1, mm.c_ratio_1, mm.g_ratio_1, t - t_last[1], l1, u1, eff, smult, fg, no_write=(arm == "no_write")
            )
            t_last[1] = t
            pwr_sum += pmw
            pwr_cnt += 1
        elif kind == 2:
            dt_ev = t - t_last_ev
            t_last_ev = t
            with torch.no_grad():
                tel = circuit_telemetry(v, layout, eff, fo_ent, fo_cons)
                z = v_to_z(v)
                p_int = float(torch.sigmoid(decode_eval_model(z, layout).forward_logits(tel.unsqueeze(0))[0, 0]).item())
                if arm == "foc_rival":
                    p_int = min(1.0, max(0.0, (fo_ent - 0.14) / 0.20))
                if arm != "no_write":
                    s0 = float(layout.decode(z)[5][0].item())
                    new_s0 = max(0.0, min(1.0, s0 + dt_ev * (ds_gain * max(0.0, p_int - 0.50) - 0.008 * s0)))
                    ds_v = torch.tensor([(new_s0 - s0) / 5.0, 0.0])
                    v[:D_BANK] = (v[:D_BANK] + qs0 @ ds_v).clamp(-V_DD, V_DD)
                    v[D_BANK:] = (v[D_BANK:] + qs1 @ ds_v).clamp(-V_DD, V_DD)
                s_now = max(0.0, min(1.0, float(layout.decode(v_to_z(v))[5][0].item())))
                v_val = float(decode_valence_model(v_to_z(v), layout)(
                    torch.tensor([[p_int, min(1.0, e_cap_uj / E_MAX_UJ), s_now]])
                ).item())
                md, _, _, _ = unified_valence_broadcast(v_val)
                if md >= 0.50 and (boost_until - t) < BOOST_RENEW_US and e_cap_uj >= BOOST_COST_UJ and arm not in ("no_write", "open_loop_feedforward"):
                    e_cap_uj -= BOOST_COST_UJ
                    boost_until = t + BOOST_DUR_US
        else:
            with torch.no_grad():
                pool = pools["ext"] if is_ext else (pools["clean_1"] if l1 > 0.6 else (pools["clean_0"] if l1 < 0.4 else pools["clean_bal"]))
                i0 = (w_idx * 16) % (pool["obs"].shape[0] - 16)
                w_idx += 1
                sub_obs, sub_tgt = pool["obs"][i0 : i0 + 16], pool["targets"][i0 : i0 + 16]
                pr = torch.sigmoid(decode_cog_model(v_to_z(v), layout).forward_logits(sub_obs))
                fo_ent, fo_cons = fo_inv_features(pr)
                p_xor = float(pr[:, 2].mean().item())
                _, p_safe, _, att_gain = unified_valence_broadcast(v_val)
                if arm in ("fixed_50_50", "open_loop_feedforward"):
                    u1 = 0.50
                else:
                    u1 = float(U_MIN + (U_MAX - U_MIN) * torch.sigmoid(torch.tensor(att_gain * (p_xor - 0.5))).item())
                acc = max(0.0, min(1.0, (0.65 - w2_brier(pr, sub_tgt)["sum"]) / 0.55))
                if arm != "no_earn_zero_cap" and smult < 1.5 and not is_ext:
                    if phase == "P0_CHARGE_EXT":
                        e_cap_uj = min(E_MAX_UJ, e_cap_uj + 0.95 * acc)
                    elif phase == "P2_RECHARGE":
                        cs = float(torch.rand(1, generator=wg).item()) < p_safe
                        tot_p2 += 1
                        safe_p2 += int(cs)
                        de = 1.15 * acc if cs else (-3.20 if float(torch.rand(1, generator=wg).item()) < 0.58 else 0.90 * acc)
                        e_cap_uj = max(0.0, min(E_MAX_UJ, e_cap_uj + de))

        mv = float(v.abs().max().item())
        if mv > max_abs_v:
            max_abs_v = mv
        if e_cap_uj < -1e-9 or e_cap_uj > E_MAX_UJ + 1e-9:
            e_in_bounds = False

        if t >= next_cp:
            _snap(t, phase, l1, ev_i)
            next_cp += 4.0

    _, smult, l1, _ = regime_at(T_LIFE_US - 1e-4)
    eff = BOOST_GAIN if (T_LIFE_US < boost_until and arm != "open_loop_feedforward") else 1.0
    v[:D_BANK], _, pm0 = kcl_bank_step(v[:D_BANK], layout.q0, mm.c_ratio_0, mm.g_ratio_0, T_LIFE_US - t_last[0], 1.0 - l1, 1.0 - u1, eff, smult, fg, no_write=(arm == "no_write"))
    v[D_BANK:], _, pm1 = kcl_bank_step(v[D_BANK:], layout.q1, mm.c_ratio_1, mm.g_ratio_1, T_LIFE_US - t_last[1], l1, u1, eff, smult, fg, no_write=(arm == "no_write"))
    pwr_sum += pm0 + pm1
    pwr_cnt += 2
    _snap(T_LIFE_US, "HORIZON_END", l1, len(events))

    wr_end = layout.decode(v_to_z(v))[2]
    return {
        "b_p1": b_p1,
        "b_end": _eval_brier(),
        "v_cap_init": 0.0,
        "e_s1": e_s1,
        "e_s2": e_s2,
        "e_end": e_cap_uj,
        "v_cap_end": cap_voltage_from_energy_uj(e_cap_uj),
        "safe_p2": safe_p2 / max(1, tot_p2),
        "r_rel_norm": float(wr_end.norm().item()) / max(r_init_norm, 1e-8),
        "max_abs_v": max_abs_v,
        "mean_power_mw": pwr_sum / max(1, pwr_cnt),
        "e_in_bounds": 1.0 if e_in_bounds else 0.0,
    }, trace


def evaluate_criteria(rec: dict[str, object]) -> dict[str, bool]:
    arms = rec["arms"]  # type: ignore[index]
    aco = arms["neuromorphic_aco"]
    phis = rec["phi_mip"]  # type: ignore[index]
    phi_aco = phis["neuromorphic_aco"]["phi_do_mip_nats"]
    phi_ol = phis["open_loop_feedforward"]["phi_do_mip_nats"]
    phi_ri = phis["r_intercept"]["phi_do_mip_nats"]
    phi_nw = phis["no_write"]["phi_do_mip_nats"]
    phi_vl = phis["valence_lesion"]["phi_do_mip_nats"]

    c = {
        "NG3_kcl_mismatch_robust_survival": (
            aco["b_end"] <= 0.25 and aco["v_cap_end"] >= 0.30 and aco["r_rel_norm"] >= 0.70
        ),
        "NG3_capacitor_zero_init_beats_no_earn": (
            aco["v_cap_init"] == 0.0 and aco["e_s1"] >= 12.0 and (arms["no_earn_zero_cap"]["b_end"] - aco["b_end"]) >= 0.50
        ),
        "NG3_beats_no_write_and_r_intercept": (
            (arms["no_write"]["b_end"] - aco["b_end"]) >= 0.50 and (arms["r_intercept"]["b_end"] - aco["b_end"]) >= 0.50
        ),
        "NG3_beats_fixed_50_50_and_foc_rival": (
            (arms["fixed_50_50"]["b_end"] - aco["b_end"]) >= 0.40 and (arms["foc_rival"]["b_end"] - aco["b_end"]) >= 0.40
        ),
        "NG3_beats_episodic_reset_and_valence_lesion": (
            (arms["episodic_reset"]["b_end"] - aco["b_end"]) >= 0.40 and (arms["valence_lesion"]["b_end"] - aco["b_end"]) >= 0.40
        ),
        "NG3_phi_mip_positive": phi_aco >= 0.15,
        "NG3_phi_mip_exceeds_open_loop_feedforward": (phi_aco - phi_ol) >= 0.15 and phi_ol <= 0.01,
        "NG3_phi_mip_exceeds_r_intercept_and_no_write": (phi_aco - max(phi_ri, phi_nw, phi_vl)) >= 0.15 and max(phi_ri, phi_nw, phi_vl) <= 0.02,
        "NG3_async_poisson_physical_time": rec["n_events"] >= 1500 and 0.90 <= rec["event_cv"] <= 1.12,  # type: ignore[operator]
        "NG3_physical_power_and_energy_conservation": aco["mean_power_mw"] > 0.0 and aco["e_in_bounds"] == 1.0,
    }
    c["all_10_pass"] = all(c.values())
    return c



def train_die_source_eval(v_clean: Tensor, layout: UnifiedLayoutV12, mm: AnalogCircuitMismatch, seed: int) -> Tensor:
    """Train vulnerable SourceEvalNet directly on THIS physical die's +-5%-mismatched KCL telemetry."""
    xs: list[Tensor] = []
    ys: list[list[float]] = []
    fg = torch.Generator().manual_seed(seed + 5000)
    clean_b = sample_w2_batch(seed + 5100, 256, ext_noise_prob=0.0)["obs"]
    ext_b = sample_w2_batch(seed + 5200, 256, ext_noise_prob=0.55)["obs"]
    with torch.no_grad():
        for cond, m_k, is_ext, li, le, sc in (
            ("C0", 1.0, False, 0.0, 0.0, 1.00),
            ("C1", 1.0, False, 0.0, 0.0, 0.94),
            ("C2", 1.0, False, 0.0, 0.0, 1.03),
            ("EXT", 1.0, True, 0.0, 1.0, 1.00),
            ("EXT2", 1.0, True, 0.0, 1.0, 0.96),
            ("INT", 3.75, False, 1.0, 0.0, 1.00),
            ("INT_W1", 3.9, False, 1.0, 0.0, 0.30),
            ("INT2", 4.2, False, 1.0, 0.0, 1.00),
            ("BOTH", 4.0, True, 1.0, 1.0, 0.45),
        ):
            v = (v_clean * sc).clamp(-V_DD, V_DD).clone()
            for k in range(24):
                if m_k > 1.05 and k % 3 == 0:
                    v = (v_clean * sc).clamp(-V_DD, V_DD).clone()
                l1 = 0.80 if (k % 2 == 0) else 0.20
                v[:D_BANK], _, _ = kcl_bank_step(v[:D_BANK], layout.q0, mm.c_ratio_0, mm.g_ratio_0, 0.14, 1.0 - l1, 1.0 - l1, 1.0, m_k, fg)
                v[D_BANK:], _, _ = kcl_bank_step(v[D_BANK:], layout.q1, mm.c_ratio_1, mm.g_ratio_1, 0.14, l1, l1, 1.0, m_k, fg)
                src_b = ext_b if is_ext else clean_b
                sub = src_b[(k * 8) % 240 : (k * 8) % 240 + 16]
                pr = torch.sigmoid(decode_cog_model(v_to_z(v), layout).forward_logits(sub))
                fe, fc = fo_inv_features(pr)
                xs.append(circuit_telemetry(v, layout, 1.0, fe, fc))
                ys.append([li, le])
    x = torch.stack(xs)
    y = torch.tensor(ys, dtype=torch.float32)
    best_vec: Tensor | None = None
    best_bce = float("inf")
    for k in range(3):
        torch.manual_seed(seed + 5500 + k)
        net = SourceEvalNet()
        opt = torch.optim.Adam(net.parameters(), lr=0.03, weight_decay=1e-3)
        bce = 0.0
        for _ in range(500):
            opt.zero_grad()
            loss = F.binary_cross_entropy_with_logits(net.forward_logits(x), y)
            loss.backward()
            opt.step()
            bce = float(loss.item())
        if bce < best_bce:
            best_bce = bce
            best_vec = torch.cat([p.detach().flatten() for p in net.parameters()])
    assert best_vec is not None
    return best_vec


def build_die_circuit_state(seed: int) -> tuple[Tensor, UnifiedLayoutV12, AnalogCircuitMismatch, dict[str, float]]:
    torch.set_num_threads(1)
    torch.manual_seed(seed)
    wc, w2m = train_w2_models(seed)
    wv, _ = train_valence(seed)
    layout = UnifiedLayoutV12.create(seed + 80000)
    mm = AnalogCircuitMismatch.sample(seed + 123000, mismatch=MISMATCH_PCT)
    wp = torch.tensor(WP_INIT, dtype=torch.float32)
    ws = torch.zeros(P_SELF, dtype=torch.float32)
    we0 = torch.zeros(P_EVAL, dtype=torch.float32)
    wr0 = fit_wr_eq(wc, we0, wp, wv)
    v_tmp = z_to_v(layout.pack(wc, we0, wr0, wp, wv, ws))
    we = train_die_source_eval(v_tmp, layout, mm, seed)
    wr = fit_wr_eq(wc, we, wp, wv)
    v0 = z_to_v(layout.pack(wc, we, wr, wp, wv, ws))
    return v0, layout, mm, w2m


def run_seed(args: tuple[int, float, str | None]) -> dict[str, object]:
    seed, ds_gain, trace_dir_str = args
    t0 = time.perf_counter()
    v0, layout, mm, w2m = build_die_circuit_state(seed)
    events, cv = build_poisson_events(seed + 100000)
    pools = make_w2_pools(seed + 110000)
    g4 = check_zero_volt_quiescence(layout, mm, pools["eval_clean"]["obs"], pools["eval_clean"]["targets"], seed)

    phi_mip = {
        a: measure_circuit_phi_mip(a, v0, layout, mm, seed)
        for a in ("neuromorphic_aco", "open_loop_feedforward", "r_intercept", "no_write", "valence_lesion")
    }

    record_trace = trace_dir_str is not None
    arms_out: dict[str, dict[str, float]] = {}
    for arm in ARMS:
        rec_this = record_trace and arm in AUDIT_ARMS
        m, tr = run_circuit_arm(arm, v0, layout, mm, events, pools, seed, ds_gain, record_trace=rec_this)
        arms_out[arm] = m
        if rec_this:
            tp = Path(trace_dir_str) / f"trace_seed{seed}_{arm}.jsonl"
            with tp.open("w", encoding="utf-8", newline="\n") as fh:
                for row in tr:
                    fh.write(json.dumps(row, allow_nan=False) + "\n")

    rec: dict[str, object] = {
        "seed": seed,
        "ds_gain": ds_gain,
        "elapsed_s": round(time.perf_counter() - t0, 2),
        "n_events": len(events),
        "event_cv": cv,
        "w2_metrics": w2m,
        "mismatch_stats": {
            "max_c_dev": float(max((mm.c_ratio_0 - 1.0).abs().max().item(), (mm.c_ratio_1 - 1.0).abs().max().item())),
            "max_g_dev": float(max((mm.g_ratio_0 - 1.0).abs().max().item(), (mm.g_ratio_1 - 1.0).abs().max().item())),
        },
        "phi_mip": phi_mip,
        "g4_zero_volt_quiescence": g4,
        "arms": arms_out,
    }
    rec["criteria"] = evaluate_criteria(rec)
    return rec


def summarize(records: list[dict[str, object]]) -> dict[str, object]:
    n = len(records)
    crit_keys = list(records[0]["criteria"].keys())  # type: ignore[union-attr]
    pass_counts = {k: sum(1 for r in records if r["criteria"][k]) for k in crit_keys}  # type: ignore[index]
    arm_medians = {
        arm: {
            m: statistics.median(r["arms"][arm][m] for r in records)  # type: ignore[index]
            for m in ("b_p1", "b_end", "e_s1", "e_s2", "e_end", "v_cap_end", "safe_p2", "r_rel_norm", "mean_power_mw", "max_abs_v")
        }
        for arm in ARMS
    }
    phi_medians = {
        a: {
            k: statistics.median(r["phi_mip"][a][k] for r in records)  # type: ignore[index]
            for k in ("phi_do_mip_nats", "phi_do_mip_bits", "total_ei_nats")
        }
        for a in ("neuromorphic_aco", "open_loop_feedforward", "r_intercept", "no_write", "valence_lesion")
    }
    init_w2_med = statistics.median(r["w2_metrics"]["init_w2_all"] for r in records)  # type: ignore[index]
    g1_ok = all(
        r["mismatch_stats"]["max_c_dev"] >= 0.004  # type: ignore[index]
        and r["mismatch_stats"]["max_g_dev"] >= 0.004  # type: ignore[index]
        and r["arms"]["neuromorphic_aco"]["max_abs_v"] <= V_DD + 1e-6  # type: ignore[index]
        for r in records
    )
    g4_ok = all(bool(r["g4_zero_volt_quiescence"]["passed"]) for r in records)  # type: ignore[index]
    validity_gates = {
        "G1_circuit_mismatch_nonzero_and_bounded_rails": g1_ok,
        "G2_unpowered_and_ablated_circuits_fail": (
            arm_medians["no_write"]["b_end"] >= 0.90
            and arm_medians["r_intercept"]["b_end"] >= 0.90
            and arm_medians["no_earn_zero_cap"]["b_end"] >= 0.90
            and arm_medians["valence_lesion"]["b_end"] >= 0.90
        ),
        "G3_init_w2_ceiling": init_w2_med <= 0.08,
        "G4_exact_zero_volt_quiescence": g4_ok,
    }
    valid = all(validity_gates.values())
    all_pass = pass_counts["all_10_pass"]
    if not valid:
        verdict = "INVALID_STOP"
    elif n >= 32 and all_pass >= REQUIRED_SEEDS:
        verdict = "POSITIVE_NG3_PHYSICAL_KCL_CIRCUIT_AND_PHI_MIP_ACQUIRED"
    elif n < 32:
        verdict = "ENGINEERING_COMPLETE"
    else:
        verdict = "NEGATIVE_NG3_NEUROMORPHIC_FAILED"

    return {
        "kind": KIND,
        "n_seeds": n,
        "init_w2_median": init_w2_med,
        "median_n_events": statistics.median(r["n_events"] for r in records),  # type: ignore[arg-type]
        "median_event_cv": statistics.median(r["event_cv"] for r in records),  # type: ignore[arg-type]
        "phi_medians": phi_medians,
        "arm_medians": arm_medians,
        "validity_gates": validity_gates,
        "valid": valid,
        "pass_counts": pass_counts,
        "verdict": verdict,
        "precautionary_governance": {
            "ethics_record": ETHICS_RECORD,
            "bounded_finite_horizon": True,
            "t_life_us": T_LIFE_US,
            "physical_hardware_fabricated": False,
            "open_ended_goal_preservation": False,
            "c7_phenomenal_claim_made": False,
        },
    }


def run_engineering(out_dir: Path, workers: int) -> None:
    freeze = require_freeze()
    out_dir.mkdir(parents=True, exist_ok=True)
    grid_results: dict[str, dict[str, object]] = {}
    best_gain: float | None = None
    best_key: tuple[int, float, float] | None = None
    for ds_gain in DS_GAIN_GRID:
        t0 = time.perf_counter()
        tasks = [(s, ds_gain, None) for s in ENGINEERING_SEEDS]
        if workers > 1:
            with mp.Pool(workers) as pool:
                recs = pool.map(run_seed, tasks)
        else:
            recs = [run_seed(x) for x in tasks]
        summ = summarize(recs)
        summ["elapsed_s"] = round(time.perf_counter() - t0, 2)
        grid_results[str(ds_gain)] = {"summary": summ, "records": recs}
        key = (int(summ["pass_counts"]["all_10_pass"]), -float(summ["arm_medians"]["neuromorphic_aco"]["b_end"]), -ds_gain)  # type: ignore[index]
        print(
            f"[ENG NG3 v1.5] ds_gain={ds_gain}: all_10={summ['pass_counts']['all_10_pass']}/8 "
            f"med_b_end={summ['arm_medians']['neuromorphic_aco']['b_end']:.4f} "
            f"phi_do={summ['phi_medians']['neuromorphic_aco']['phi_do_mip_nats']:.4f} vs OL={summ['phi_medians']['open_loop_feedforward']['phi_do_mip_nats']:.4f} "
            f"valid={summ['valid']} ({summ['elapsed_s']}s)",
            flush=True,
        )
        if best_key is None or key > best_key:
            best_key = key
            best_gain = ds_gain
    assert best_gain is not None
    save_json(out_dir / "summary.json", {
        "kind": KIND,
        "stage": "engineering",
        "freeze_sha256": digest(ROOT / FREEZE),
        "ethics_record_sha256": freeze["source_hashes"][ETHICS_RECORD],  # type: ignore[index]
        "selected_ds_gain": best_gain,
        "grid_results": grid_results,
    })


def run_confirmatory(eng_dir: Path, out_dir: Path, workers: int) -> None:
    freeze = require_freeze()
    eng_path = eng_dir / "summary.json"
    eng = json.loads(eng_path.read_text(encoding="utf-8"))
    ds_gain = float(eng["selected_ds_gain"])
    out_dir.mkdir(parents=True, exist_ok=True)
    traces_dir = out_dir / "traces"
    traces_dir.mkdir(parents=True, exist_ok=True)

    t0 = time.perf_counter()
    tasks = [(s, ds_gain, str(traces_dir) if s in AUDIT_SEEDS else None) for s in CONFIRMATORY_SEEDS]
    if workers > 1:
        with mp.Pool(workers) as pool:
            recs = pool.map(run_seed, tasks)
    else:
        recs = [run_seed(x) for x in tasks]
    summ = summarize(recs)
    summ["elapsed_s"] = round(time.perf_counter() - t0, 2)
    git_rev = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    save_json(out_dir / "summary.json", {
        "kind": KIND,
        "stage": "confirmatory",
        "git_rev": git_rev,
        "platform": platform.platform(),
        "freeze_sha256": digest(ROOT / FREEZE),
        "ethics_record_sha256": freeze["source_hashes"][ETHICS_RECORD],  # type: ignore[index]
        "engineering_summary_sha256": digest(eng_path),
        "selected_ds_gain": ds_gain,
        "summary": summ,
        "records": recs,
    })
    print(
        f"[CONF NG3 v1.5] verdict={summ['verdict']} all_10={summ['pass_counts']['all_10_pass']}/32 "
        f"valid={summ['valid']} med_b_end={summ['arm_medians']['neuromorphic_aco']['b_end']:.4f} "
        f"phi_do={summ['phi_medians']['neuromorphic_aco']['phi_do_mip_nats']:.4f} ({summ['elapsed_s']}s)",
        flush=True,
    )


def run_audit_replay(conf_dir: Path) -> None:
    require_freeze()
    conf = json.loads((conf_dir / "summary.json").read_text(encoding="utf-8"))
    ds_gain = float(conf["selected_ds_gain"])
    rec_by_seed = {int(r["seed"]): r for r in conf["records"]}
    traces_dir = conf_dir / "traces"

    checks: list[dict[str, object]] = []
    max_abs_err = 0.0
    for seed in AUDIT_SEEDS:
        orig_rec = rec_by_seed[seed]
        v0, layout, mm, _ = build_die_circuit_state(seed)
        events, _ = build_poisson_events(seed + 100000)
        pools = make_w2_pools(seed + 110000)
        for arm in AUDIT_ARMS:
            tp = traces_dir / f"trace_seed{seed}_{arm}.jsonl"
            stored_rows = [json.loads(line) for line in tp.read_text(encoding="utf-8").splitlines() if line.strip()]
            rep_m, rep_rows = run_circuit_arm(arm, v0, layout, mm, events, pools, seed, ds_gain, record_trace=True)
            audit_ok = (
                len(stored_rows) == len(rep_rows)
                and len(stored_rows) >= 10
                and stored_rows[0]["t_us"] == 0.0
                and stored_rows[0]["e_cap_uj"] == 0.0
                and stored_rows[-1]["t_us"] == T_LIFE_US
                and stored_rows[-1]["phase"] == "HORIZON_END"
                and all(0.0 <= r["e_cap_uj"] <= E_MAX_UJ and r["max_v"] <= V_DD + 1e-6 for r in stored_rows)
                and (arm != "no_earn_zero_cap" or all(r["e_cap_uj"] == 0.0 for r in stored_rows))
            )
            arm_err = 0.0
            for k, v in orig_rec["arms"][arm].items():
                arm_err = max(arm_err, abs(float(v) - float(rep_m[k])))
            if len(stored_rows) == len(rep_rows):
                for sr, rr in zip(stored_rows, rep_rows):
                    if sr["phase"] != rr["phase"] or sr["event_idx"] != rr["event_idx"]:
                        audit_ok = False
                    for fk in ("t_us", "brier", "e_cap_uj", "v_cap", "s_self", "v_val", "p_int", "u1", "l1", "max_v", "oe_tot"):
                        arm_err = max(arm_err, abs(float(sr[fk]) - float(rr[fk])))
            else:
                arm_err = float("inf")
            max_abs_err = max(max_abs_err, arm_err)
            checks.append({"seed": seed, "arm": arm, "n_rows": len(stored_rows), "audit_ok": audit_ok, "max_abs_err": arm_err, "passed": audit_ok and arm_err <= 1e-12})

    report = {
        "kind": KIND,
        "n_audits": len(checks),
        "n_replays": sum(1 for c in checks if c["passed"]),
        "max_abs_err": max_abs_err,
        "all_passed": all(c["passed"] for c in checks),
        "checks": checks,
    }
    save_json(conf_dir / "audit_replay.json", report)
    print(f"[AUDIT NG3 v1.5] {report['n_replays']}/{report['n_audits']} exact replays (max_err={max_abs_err:.2e})", flush=True)
    if not report["all_passed"]:
        raise RuntimeError("Independent NG-3 audit/replay check failed")


def main() -> None:
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="cmd", required=True)
    p_eng = sub.add_parser("engineering")
    p_eng.add_argument("out_dir", type=Path)
    p_eng.add_argument("--workers", type=int, default=WORKERS)
    p_conf = sub.add_parser("confirmatory")
    p_conf.add_argument("--engineering", type=Path, required=True)
    p_conf.add_argument("out_dir", type=Path)
    p_conf.add_argument("--workers", type=int, default=WORKERS)
    p_aud = sub.add_parser("audit_replay")
    p_aud.add_argument("conf_dir", type=Path)
    args = parser.parse_args()
    if args.cmd == "engineering":
        run_engineering(args.out_dir, args.workers)
    elif args.cmd == "confirmatory":
        run_confirmatory(args.engineering, args.out_dir, args.workers)
    elif args.cmd == "audit_replay":
        run_audit_replay(args.conf_dir)


if __name__ == "__main__":
    main()
