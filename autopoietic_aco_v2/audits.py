"""Dedicated Remediation Audit Sub-Experiments (`P10-01` through `P10-09`) for `autopoietic_aco_v2`.

Every experiment runs with identical fixed `v2` organism parameters (ZERO per-family retuning)
and preserves every negative result and reduction honestly.
"""
from __future__ import annotations

import math
import statistics
import torch

from autopoietic_aco_v1_1 import chemistry as legacy_v11
from autopoietic_aco_v2 import chemistry as chem
from autopoietic_aco_v2 import topology as topo


# ==============================================================================
# P10-02: 5-Factor Constitutive Closure Factorial (Legacy v1_1 vs Pure Lateral v2)
# ==============================================================================
def _step_legacy_factorial(
    st: dict[str, torch.Tensor],
    *,
    membrane_diff_block: bool = True,
    c_bath_suppress: bool = True,
    m_bath_suppress: bool = True,
    c_scavenging: bool = True,
    h_protect: bool = True,
    enable_membrane_synth: bool = True,
) -> dict[str, torch.Tensor]:
    S, T, C, M, V, H, W, px, py = (
        st["S"], st["T"], st["C"], st["M"], st["V"], st["H"], st["W"], st["px"], st["py"]
    )
    dt = legacy_v11.DT
    H_eff = H if h_protect else torch.zeros_like(H)
    H_nbr, V_nbr = legacy_v11.nbr8_mean(H_eff), legacy_v11.nbr8_mean(V)

    D_S = 0.48 / (1.0 + 0.08 * M)
    D_T = (0.50 * torch.exp(-(8.0 + 30.0 * (H_eff + H_nbr)) * M)) if membrane_diff_block else torch.full_like(M, 0.50)
    D_C = 0.58 * torch.exp(-10.5 * M)
    D_V = 0.36 * torch.exp(-9.5 * M)
    D_H = 0.72 * torch.exp(-10.5 * M)
    D_M = torch.full_like(M, 0.005)
    D_W = torch.full_like(W, 0.30)

    S = legacy_v11.conservative_diffuse(S, D_S, dt)
    T = legacy_v11.conservative_diffuse(T, D_T, dt)
    C = legacy_v11.conservative_diffuse(C, D_C, dt)
    M = legacy_v11.conservative_diffuse(M, D_M, dt)
    V = legacy_v11.conservative_diffuse(V, D_V, dt)
    H = legacy_v11.conservative_diffuse(H, D_H, dt)
    W = legacy_v11.conservative_diffuse(W, D_W, dt)

    C_nbr, M_nbr = legacy_v11.nbr8_mean(C), legacy_v11.nbr8_mean(M)
    H_eff = H if h_protect else torch.zeros_like(H)
    H_nbr, V_nbr = legacy_v11.nbr8_mean(H_eff), legacy_v11.nbr8_mean(V)

    c3 = C * C * C
    r_C = 1.64 * torch.exp(-2.65 * M) * S * (c3 / (0.32 + c3)) * torch.clamp(1.50 - C, min=0.0)
    rim = torch.clamp(C_nbr - 0.18, min=0.0) * torch.exp(-5.0 * C)
    m_coop = 0.50 + 0.90 * torch.clamp(M_nbr, 0.0, 1.3)
    v_boost = 1.0 + 11.0 * torch.clamp(V + V_nbr, 0.0, 1.4)
    h_boost = 1.0 + 0.50 * torch.clamp(H_eff + H_nbr, 0.0, 0.8)
    r_M = (2.40 * rim * m_coop * v_boost * h_boost * S * torch.clamp(1.42 - M, min=0.0)) if enable_membrane_synth else torch.zeros_like(M)
    toxin_in = C * torch.clamp(T - 0.095, min=0.0) + 0.65 * M * torch.clamp(T - 0.54, min=0.0)
    r_V = 20.0 * toxin_in * S * torch.clamp(0.95 - V, min=0.0)

    tot_S = (r_C + r_M + r_V) * dt
    s_sc = torch.where(tot_S > S, S / (tot_S + 1e-12), torch.ones_like(S))
    S = S - (r_C + r_M + r_V) * dt * s_sc
    C = C + r_C * dt * s_sc
    M = M + r_M * dt * s_sc
    V = V + r_V * dt * s_sc

    if h_protect:
        dH = torch.minimum(0.26 * V * torch.clamp(0.55 - H, min=0.0) * torch.clamp((C + M) / 0.25, 0.0, 1.0) * dt, V)
        V = V - dH
        H = H + dH

    t_exc = torch.clamp(T - (legacy_v11.T_AMBIENT + 0.04), min=0.0)
    m_shield = 1.0 / (1.0 + 35.0 * (H_eff + H_nbr))
    c_h_shield = 1.0 / (1.0 + 10.0 * H_eff)
    dCd = torch.minimum(C, (0.13 + 2.35 * c_h_shield * T) * C * dt)
    dMd = torch.minimum(M, (0.055 + 0.65 * C + 3.85 * m_shield * t_exc) * M * dt)
    dVd = torch.minimum(V, 0.22 * V * dt)
    dHd = torch.minimum(H, (0.0004 + 6.5 * torch.clamp(T - 0.16, min=0.0) + 0.25 * torch.exp(-6.0 * (C + M))) * H * dt)
    C -= dCd; M -= dMd; V -= dVd; H -= dHd; W = W + dCd + dMd + dVd + dHd

    _, _, r2_f = legacy_v11.torus_dist2(16.0, 16.0)
    S = torch.clamp(S + dt * (0.84 * torch.exp(-r2_f / (2.0 * 4.5 * 4.5)) * torch.clamp(1.50 - S, min=0.0) - 0.045 * S), min=0.0)
    W = W * (1.0 - 0.12 * dt)
    occ = (C if c_bath_suppress else 0.0) + (M if m_bath_suppress else 0.0)
    bath_open = torch.exp(-12.0 * occ) if (c_bath_suppress or m_bath_suppress) else torch.ones_like(T)
    scav = ((0.06 + (0.45 * H_eff if h_protect else 0.0)) * C * T) if c_scavenging else 0.0
    T = torch.clamp(T + dt * (0.28 * bath_open * (legacy_v11.T_AMBIENT - T) - scav), min=0.0)
    return {"S": S, "T": T, "C": C, "M": M, "V": V, "H": H, "W": W, "px": px, "py": py}


def run_p10_02_factorial() -> dict[str, object]:
    """Direct 5-factor isolation on legacy v1_1 vs pure lateral-bath v2 (ZERO bath_open, ZERO C-scav)."""
    legacy_out = {}
    for name, kw in (
        ("v1_1_full", dict()),
        ("v1_1_no_C_bath_suppress", dict(c_bath_suppress=False)),
        ("v1_1_no_bath_suppress_at_all", dict(c_bath_suppress=False, m_bath_suppress=False)),
        ("v1_1_no_membrane_diff_block", dict(membrane_diff_block=False)),
        ("v1_1_no_membrane_synth_calm", dict(enable_membrane_synth=False)),
        ("v1_1_no_C_scavenging", dict(c_scavenging=False)),
        ("v1_1_no_H_protect", dict(h_protect=False)),
    ):
        st = legacy_v11.make_initial_state(16.0, 16.0)
        for _ in range(700):
            st = _step_legacy_factorial(st, **kw)
        ff = topo.flood_fill_enclosure(st["C"], st["M"], st["T"], tau=0.30, periodic=True)
        legacy_out[name] = {
            "C_tot": round(float(st["C"].sum().item()), 4),
            "M_tot": round(float(st["M"].sum().item()), 4),
            "enclosed_C_frac": round(float(ff["enclosed_C_frac"]), 4),
            "T_in": round(float(ff["T_in"]), 4),
        }

    v2_out = {}
    k_rim = chem.make_neighborhood_kernel("gaussian", 1.0)
    k_disk = chem.make_disk_kernel(2.2, 1.0)
    for name, kw in (
        ("v2_intact_pure_lateral_bath", dict()),
        ("v2_no_membrane_synth", dict(enable_membrane_synth=False)),
        ("v2_permeable_membrane_D_T_open", dict(membrane_blocks_T=False)),
        ("v2_no_catalyst_regen", dict(enable_catalyst_regen=False)),
        ("v2_no_H_protect", dict(enable_h=False)),
        ("v2_with_optional_C_scav_0_03", dict(c_scav_k=0.03)),
    ):
        st = chem.make_initial_state(20.0, 20.0)
        for _ in range(1200):
            st, _ = chem.step_v2(
                st, food_pos=(20.0, 20.0), enable_chemotaxis=False,
                k_rim=k_rim, k_disk=k_disk, **kw,
            )
        C = st["C_init"] + st["C_new"]
        M = st["M_init"] + st["M_new"]
        ff = topo.flood_fill_enclosure(C, M, st["T"], tau=0.30)
        v2_out[name] = {
            "C_tot": round(float(C.sum().item()), 4),
            "M_tot": round(float(M.sum().item()), 4),
            "enclosed_C_frac": round(float(ff["enclosed_C_frac"]), 4),
            "T_in": round(float(ff["T_in"]), 4),
            "T_out": round(float(ff["T_out"]), 4),
        }

    return {"legacy_v1_1_factorial": legacy_out, "v2_pure_lateral_bath_factorial": v2_out}


# ==============================================================================
# P10-03: Constitutive Lineage Replacement Trajectory + 4 Developmental-Origin Probes
# ==============================================================================
def run_p10_03_lineage_and_origins() -> dict[str, object]:
    """Track time-resolved passive material replacement (< 1% initial retention) + 4 origin probes."""
    k_rim = chem.make_neighborhood_kernel("gaussian", 1.0)
    k_disk = chem.make_disk_kernel(2.2, 1.0)

    # 1. Long-horizon calm material replacement trajectory (2,400 steps = T_phys 144.0)
    st = chem.make_initial_state(20.0, 20.0, init_mode="standard_protocell")
    c0 = float(st["C_init"].sum().item())
    m0 = float(st["M_init"].sum().item())
    traj = []
    cum_s_in = cum_w_out = cum_c_synth = cum_m_synth = cum_w_dec = 0.0
    for t in range(1, 2401):
        st, fl = chem.step_v2(st, food_pos=(20.0, 20.0), enable_chemotaxis=False, k_rim=k_rim, k_disk=k_disk)
        cum_s_in += fl["S_in_net"]
        cum_w_out += fl["W_wall_out"]
        cum_c_synth += fl["dC_new_synth"]
        cum_m_synth += fl["dM_new_synth"]
        cum_w_dec += fl["dW_decay"]
        if t in (1, 150, 300, 600, 900, 1200, 1800, 2400):
            C = st["C_init"] + st["C_new"]
            M = st["M_init"] + st["M_new"]
            ff = topo.flood_fill_enclosure(C, M, st["T"], tau=0.30)
            traj.append({
                "step": t,
                "t_phys": round(t * chem.DT_DEFAULT, 2),
                "C_init_retained_frac": round(float(st["C_init"].sum().item()) / c0, 6),
                "M_init_retained_frac": round(float(st["M_init"].sum().item()) / m0, 6),
                "C_new_mass": round(float(st["C_new"].sum().item()), 4),
                "M_new_mass": round(float(st["M_new"].sum().item()), 4),
                "enclosed_C_frac": round(float(ff["enclosed_C_frac"]), 4),
                "n_mem_components": int(ff["n_mem_components"]),
                "cum_C_synthesized": round(cum_c_synth, 3),
                "cum_M_synthesized": round(cum_m_synth, 3),
                "cum_W_decay": round(cum_w_dec, 3),
                "cum_S_influx_net": round(cum_s_in, 3),
                "cum_W_wall_efflux": round(cum_w_out, 3),
            })

    # 2. Developmental-origin probes (honestly testing spontaneous self-organization from non-closed ICs!)
    origins = {}
    for mode in ("catalyst_only", "incomplete_240deg_membrane", "randomized_patches", "uniform_seeded"):
        st_o = chem.make_initial_state(20.0, 20.0, init_mode=mode, seed=20000)
        for _ in range(1200):
            st_o, _ = chem.step_v2(st_o, food_pos=(20.0, 20.0), enable_chemotaxis=False, k_rim=k_rim, k_disk=k_disk)
        C = st_o["C_init"] + st_o["C_new"]
        M = st_o["M_init"] + st_o["M_new"]
        ff = topo.flood_fill_enclosure(C, M, st_o["T"], tau=0.30)
        origins[mode] = {
            "final_C": round(float(C.sum().item()), 4),
            "final_M": round(float(M.sum().item()), 4),
            "enclosed_C_frac": round(float(ff["enclosed_C_frac"]), 4),
            "topologically_closed": bool(ff["topologically_closed"]),
            "self_assembled": (float(C.sum().item()) >= 15.0 and bool(ff["topologically_closed"])),
        }

    return {
        "replacement_trajectory": traj,
        "final_both_lt_1pct": (traj[-1]["C_init_retained_frac"] < 0.01 and traj[-1]["M_init_retained_frac"] < 0.01),
        "developmental_origin_probes": origins,
    }


# ==============================================================================
# P10-04: Common-State Cloned Wound Repair (Zero Pre-Injury History Confound!)
# ==============================================================================
def run_p10_04_common_state_wound(seeds: tuple[int, ...] = (20000, 20001, 20002, 20003)) -> dict[str, object]:
    """Develop ONE intact cell -> clone before injury -> apply identical cuts across 3 severities."""
    k_rim = chem.make_neighborhood_kernel("gaussian", 1.0)
    k_disk = chem.make_disk_kernel(2.2, 1.0)
    severities = (90.0, 135.0, 170.0)
    arms = ("unwounded", "intact_V", "selective_V_to_M_lesion", "full_V_lesion")
    by_sev: dict[str, dict[str, list[dict]]] = {f"arc_{int(a)}deg": {arm: [] for arm in arms} for a in severities}

    for seed in seeds:
        gen = torch.Generator(device="cpu").manual_seed(seed + 4400)
        ang = float(torch.rand((), generator=gen, dtype=torch.float64).item() * 360.0)
        # 1. Develop ONE common intact parent cell (350 steps)
        st_parent = chem.make_initial_state(20.0, 20.0)
        for _ in range(350):
            st_parent, _ = chem.step_v2(st_parent, food_pos=(20.0, 20.0), enable_chemotaxis=False, k_rim=k_rim, k_disk=k_disk)
        c_pre = float((st_parent["C_init"] + st_parent["C_new"]).sum().item())

        for arc in severities:
            sk = f"arc_{int(arc)}deg"
            st_wounded_base = chem.wound_membrane_conserved(st_parent, angle_deg=ang, arc_deg=arc)
            ff_cut = topo.flood_fill_enclosure(
                st_wounded_base["C_init"] + st_wounded_base["C_new"],
                st_wounded_base["M_init"] + st_wounded_base["M_new"],
                st_wounded_base["T"],
                tau=0.30,
            )
            for arm in arms:
                st = chem.clone_state(st_parent if arm == "unwounded" else st_wounded_base)
                en_v = (arm != "full_V_lesion")
                en_v2m = (arm not in ("selective_V_to_M_lesion", "full_V_lesion"))
                closure_step = -1
                max_t_in = 0.0
                min_c = c_pre
                s_spent_m = 0.0
                for tw in range(1, 651):
                    # Mild outer wall toxin pulse during recovery (steps 1..200)
                    twall = (chem.T_AMBIENT + 0.55) if tw <= 200 else chem.T_AMBIENT
                    st, fl = chem.step_v2(
                        st,
                        food_pos=(20.0, 20.0),
                        t_walls=(twall, twall, twall, twall),
                        enable_chemotaxis=False,
                        enable_v=en_v,
                        enable_v_to_m=en_v2m,
                        k_rim=k_rim,
                        k_disk=k_disk,
                    )
                    s_spent_m += fl["dM_new_synth"]
                    if tw % 25 == 0 or tw == 650:
                        C = st["C_init"] + st["C_new"]
                        M = st["M_init"] + st["M_new"]
                        c_now = float(C.sum().item())
                        min_c = min(min_c, c_now)
                        ff = topo.flood_fill_enclosure(C, M, st["T"], tau=0.30)
                        max_t_in = max(max_t_in, float(ff["T_in"]))
                        if closure_step == -1 and bool(ff["topologically_closed"]) and float(ff["enclosed_C_frac"]) >= 0.80:
                            closure_step = tw
                C = st["C_init"] + st["C_new"]
                M = st["M_init"] + st["M_new"]
                ff_end = topo.flood_fill_enclosure(C, M, st["T"], tau=0.30)
                by_sev[sk][arm].append({
                    "seed": seed,
                    "cut_encl": round(float(ff_cut["enclosed_C_frac"]), 4),
                    "post_C": round(float(C.sum().item()), 4),
                    "min_C": round(min_c, 4),
                    "post_encl": round(float(ff_end["enclosed_C_frac"]), 4),
                    "closure_step": closure_step,
                    "max_T_in": round(max_t_in, 4),
                    "M_synth_precursor": round(s_spent_m, 3),
                })

    summary = {}
    for sk, arm_map in by_sev.items():
        summary[sk] = {}
        for arm, rows in arm_map.items():
            closed_steps = [r["closure_step"] for r in rows if r["closure_step"] > 0]
            summary[sk][arm] = {
                "median_post_C": round(statistics.median(r["post_C"] for r in rows), 4),
                "median_min_C": round(statistics.median(r["min_C"] for r in rows), 4),
                "median_post_encl": round(statistics.median(r["post_encl"] for r in rows), 4),
                "n_closed": len(closed_steps),
                "median_closure_step": round(statistics.median(closed_steps), 1) if closed_steps else -1,
                "median_max_T_in": round(statistics.median(r["max_T_in"] for r in rows), 4),
                "median_M_precursor_spent": round(statistics.median(r["M_synth_precursor"] for r in rows), 3),
            }
    return {"summary_by_severity": summary, "raw": by_sev}


# ==============================================================================
# P10-05: Strictly Mass-Matched & Material-Conserving I12 / I13 Interventions
# ==============================================================================
def run_p10_05_mass_matched_interventions(seeds: tuple[int, ...] = (20000, 20001, 20002, 20003)) -> dict[str, object]:
    """Mass-matched I12 and I13 isolating chemical identity, spatial organization, and history."""
    k_rim = chem.make_neighborhood_kernel("gaussian", 1.0)
    k_disk = chem.make_disk_kernel(2.2, 1.0)

    i12_arms = ("sham", "V_inj_additive", "equal_mass_S", "equal_mass_inert_W", "scrambled_V", "conserved_S_to_V")
    i13_arms = ("sham_naive", "aligned_endogenous_H", "equal_mass_S", "equal_mass_inert_W", "synthetic_uniform_H", "scrambled_H", "conserved_S_to_H")
    i12_rec = {a: [] for a in i12_arms}
    i13_rec = {a: [] for a in i13_arms}

    for seed in seeds:
        gen = torch.Generator(device="cpu").manual_seed(seed + 5500)
        # Common calm baseline (350 steps)
        st_calm = chem.make_initial_state(20.0, 20.0)
        for _ in range(350):
            st_calm, _ = chem.step_v2(st_calm, food_pos=(20.0, 20.0), enable_chemotaxis=False, k_rim=k_rim, k_disk=k_disk)

        C_c = st_calm["C_init"] + st_calm["C_new"]
        M_c = st_calm["M_init"] + st_calm["M_new"]
        core_mask = (C_c > 0.30).to(torch.float64)
        body_mask = ((C_c + M_c) > 0.08).to(torch.float64)

        # --- I12: Mass-matched V injection in calm unwounded cell ---
        dV_pat = 0.65 * core_mask
        # Spatially scrambled V placed in exterior (same mass, outside core!)
        ext_mask = (body_mask < 0.5).to(torch.float64)
        idx_ext = torch.nonzero(ext_mask > 0.5, as_tuple=False)
        perm_e = torch.randperm(idx_ext.shape[0], generator=gen)[: int(core_mask.sum().item())]
        dV_scram = torch.zeros_like(dV_pat)
        for r_i, c_i in idx_ext[perm_e].tolist():
            dV_scram[r_i, c_i] = 0.65

        for arm in i12_arms:
            st = chem.clone_state(st_calm)
            if arm == "V_inj_additive":
                st["V"] = st["V"] + dV_pat
            elif arm == "equal_mass_S":
                st["S"] = st["S"] + dV_pat
            elif arm == "equal_mass_inert_W":
                st["W"] = st["W"] + dV_pat
            elif arm == "scrambled_V":
                st["V"] = st["V"] + dV_scram
            elif arm == "conserved_S_to_V":
                # Strictly mass-conserving conversion of existing interior S -> V!
                conv = torch.minimum(st["S"], dV_pat)
                st["S"] = st["S"] - conv
                st["V"] = st["V"] + conv
            for _ in range(150):
                st, _ = chem.step_v2(st, food_pos=(20.0, 20.0), enable_chemotaxis=False, k_rim=k_rim, k_disk=k_disk)
            M_end = float((st["M_init"] + st["M_new"]).sum().item())
            i12_rec[arm].append(M_end)

        # --- I13: Temporally matched donor (Wave-1 primed) vs naive twin facing severe wall Wave 2 ---
        # Both donor and recipient evolve for the EXACT same 350 steps (temporally matched!):
        # Donor sees mild Wave 1 (steps 1..250, t_wall = T_AMB + 0.65) + 100 steps recovery (V decays -> durable H remains!).
        st_donor = chem.clone_state(st_calm)
        st_recip = chem.clone_state(st_calm)
        for t in range(350):
            tw_d = (chem.T_AMBIENT + 0.65) if t < 250 else chem.T_AMBIENT
            st_donor, _ = chem.step_v2(st_donor, food_pos=(20.0, 20.0), t_walls=(tw_d, tw_d, tw_d, tw_d), enable_chemotaxis=False, k_rim=k_rim, k_disk=k_disk)
            st_recip, _ = chem.step_v2(st_recip, food_pos=(20.0, 20.0), enable_chemotaxis=False, enable_h=False, k_rim=k_rim, k_disk=k_disk)

        H_donor = st_donor["H"].clone()
        C_r = st_recip["C_init"] + st_recip["C_new"]
        M_r = st_recip["M_init"] + st_recip["M_new"]
        body_r = ((C_r + M_r) > 0.08).to(torch.float64)
        H_al = H_donor * body_r
        h_mass = float(H_al.sum().item())
        # Synthetic uniform H with exact matched mass inside body_r
        H_unif = (h_mass / max(1.0, float(body_r.sum().item()))) * body_r
        # Spatially scrambled H (permuted pixel values strictly inside body_r!)
        b_coords = torch.nonzero(body_r > 0.5, as_tuple=False)
        vals = H_al[body_r > 0.5]
        perm_b = torch.randperm(vals.numel(), generator=gen)
        H_scram = torch.zeros_like(H_al)
        H_scram[body_r > 0.5] = vals[perm_b]

        for arm in i13_arms:
            st = chem.clone_state(st_recip)
            if arm == "aligned_endogenous_H":
                st["H"] = H_al.clone()
            elif arm == "equal_mass_S":
                st["S"] = st["S"] + H_al
            elif arm == "equal_mass_inert_W":
                st["W"] = st["W"] + H_al
            elif arm == "synthetic_uniform_H":
                st["H"] = H_unif.clone()
            elif arm == "scrambled_H":
                st["H"] = H_scram.clone()
            elif arm == "conserved_S_to_H":
                conv = torch.minimum(st["S"], H_al)
                st["S"] = st["S"] - conv
                st["H"] = st["H"] + conv
            # Challenge all identical twins under severe wall Wave 2 (450 steps, consolidate_h=False)
            for t in range(450):
                tw = (chem.T_AMBIENT + 2.30) if t < 300 else chem.T_AMBIENT
                st, _ = chem.step_v2(
                    st, food_pos=(20.0, 20.0), t_walls=(tw, tw, tw, tw),
                    enable_chemotaxis=False, consolidate_h=False, k_rim=k_rim, k_disk=k_disk,
                )
            i13_rec[arm].append(float((st["C_init"] + st["C_new"]).sum().item()))

    i12_sham_med = statistics.median(i12_rec["sham"])
    i13_sham_med = statistics.median(i13_rec["sham_naive"])
    return {
        "i12_median_M_and_delta": {
            a: {"median_M": round(statistics.median(v), 4), "delta_vs_sham": round(statistics.median(v) - i12_sham_med, 4)}
            for a, v in i12_rec.items()
        },
        "i13_median_C_and_delta": {
            a: {"median_C": round(statistics.median(v), 4), "delta_vs_sham": round(statistics.median(v) - i13_sham_med, 4)}
            for a, v in i13_rec.items()
        },
    }


# ==============================================================================
# P10-06: Conventional Chemical-Memory Reductions at Matched Material Budget
# ==============================================================================
def run_p10_06_memory_reductions() -> dict[str, object]:
    """Compare spatial H against scalar leaky accumulator, homogeneous H, inducible, constitutive, threshold hormesis."""
    k_rim = chem.make_neighborhood_kernel("gaussian", 1.0)
    k_disk = chem.make_disk_kernel(2.2, 1.0)

    def _eval_mode(label: str, kw: dict, scalar_leaky: bool = False) -> dict[str, float]:
        st = chem.make_initial_state(20.0, 20.0)
        h_scalar = 0.0
        for t in range(1400):
            if 200 <= t < 480:
                tw = chem.T_AMBIENT + 0.65  # Wave 1 priming
            elif 780 <= t < 1150:
                tw = chem.T_AMBIENT + 2.30  # Severe Wave 2
            else:
                tw = chem.T_AMBIENT
            if scalar_leaky:
                # Conventional 1-float leaky stress accumulator modulating uniform H inside body (matched budget!)
                v_mean = float(st["V"].mean().item()) * 15.0
                h_scalar = max(0.0, min(0.45, h_scalar + chem.DT_DEFAULT * (0.32 * v_mean - 0.0004 * h_scalar)))
                body_m = (((st["C_init"] + st["C_new"] + st["M_init"] + st["M_new"]) > 0.08).to(torch.float64))
                st["H"] = h_scalar * body_m
                st, _ = chem.step_v2(
                    st, food_pos=(20.0, 20.0), t_walls=(tw, tw, tw, tw),
                    enable_chemotaxis=False, consolidate_h=False, k_rim=k_rim, k_disk=k_disk,
                )
            else:
                st, _ = chem.step_v2(
                    st, food_pos=(20.0, 20.0), t_walls=(tw, tw, tw, tw),
                    enable_chemotaxis=False, k_rim=k_rim, k_disk=k_disk, **kw,
                )
        C = st["C_init"] + st["C_new"]
        M = st["M_init"] + st["M_new"]
        ff = topo.flood_fill_enclosure(C, M, st["T"], tau=0.30)
        return {
            "final_C": round(float(C.sum().item()), 4),
            "final_M": round(float(M.sum().item()), 4),
            "enclosed_C_frac": round(float(ff["enclosed_C_frac"]), 4),
            "final_H_mass": round(float(st["H"].sum().item()), 4),
        }

    return {
        "spatial_H_default": _eval_mode("spatial", dict(h_mode="spatial")),
        "no_H_lesion": _eval_mode("no_H", dict(enable_h=False)),
        "spatially_homogeneous_H": _eval_mode("homog", dict(h_mode="homogeneous")),
        "scalar_leaky_stress_accumulator": _eval_mode("scalar", dict(), scalar_leaky=True),
        "fast_inducible_defense": _eval_mode("fast_ind", dict(h_mode="fast_inducible")),
        "constitutive_defense": _eval_mode("constit", dict(h_mode="constitutive")),
        "threshold_hormesis": _eval_mode("thresh", dict(h_mode="threshold_hormesis")),
        "slow_consolidation_k0_12": _eval_mode("slow_k", dict(h_mode="spatial", h_rate_k=0.12)),
        "faster_decay_d0_004": _eval_mode("fast_d", dict(h_mode="spatial", h_decay_d=0.004)),
    }


# ==============================================================================
# P10-07: Motility Cost & Conventional Chemotaxis Reductions
# ==============================================================================
def run_p10_07_motility_reductions() -> dict[str, object]:
    """Compare precursor-paid elastic-cortex motility vs zero-cost, simpler local gradient, unbiased RW, non-motile."""
    k_rim = chem.make_neighborhood_kernel("gaussian", 1.0)
    k_disk = chem.make_disk_kernel(2.2, 1.0)
    gen = torch.Generator(device="cpu").manual_seed(20777)
    rw_angles = torch.rand((20,), generator=gen, dtype=torch.float64) * (2.0 * math.pi)
    rw_vels = [(0.16 * math.cos(float(a)), 0.16 * math.sin(float(a))) for a in rw_angles]

    out = {}
    for label, kw, use_rw in (
        ("precursor_paid_cortex_chemotaxis", dict(motility_mode="cortex", motility_cost_k=chem.MOTILITY_COST_K), False),
        ("zero_cost_cortex_chemotaxis", dict(motility_mode="cortex", motility_cost_k=0.0), False),
        ("high_cost_cortex_k0_40", dict(motility_mode="cortex", motility_cost_k=0.40), False),
        ("simpler_local_gradient_paid", dict(motility_mode="local_simple", motility_cost_k=chem.MOTILITY_COST_K), False),
        ("unbiased_run_and_tumble_paid", dict(enable_chemotaxis=False, motility_cost_k=chem.MOTILITY_COST_K), True),
        ("non_motile_passive", dict(enable_chemotaxis=False), False),
    ):
        st = chem.make_initial_state(13.0, 20.0)
        mot_paid = 0.0
        for t in range(1600):
            fx = 13.0 + 14.0 * min(1.0, t / 1350.0)
            tw = (chem.T_AMBIENT + 0.55) if (250 <= t < 500) else ((chem.T_AMBIENT + 1.65) if (900 <= t < 1250) else chem.T_AMBIENT)
            rw_v = rw_vels[t // 100] if use_rw else None
            st, fl = chem.step_v2(
                st, food_pos=(fx, 20.0), t_walls=(tw, tw, tw, tw),
                random_walk_vel=rw_v, k_rim=k_rim, k_disk=k_disk, **kw,
            )
            mot_paid += fl["mot_S_paid"]
        C = st["C_init"] + st["C_new"]
        M = st["M_init"] + st["M_new"]
        cx, cy = chem.centroid_phys(C)
        ff = topo.flood_fill_enclosure(C, M, st["T"], tau=0.30)
        out[label] = {
            "final_C": round(float(C.sum().item()), 4),
            "final_M": round(float(M.sum().item()), 4),
            "disp": round(math.hypot(cx - 13.0, cy - 20.0), 3) if float(C.sum().item()) > 1e-4 else 0.0,
            "enclosed_C_frac": round(float(ff["enclosed_C_frac"]), 4),
            "motility_S_paid": round(mot_paid, 3),
        }
    return out


# ==============================================================================
# P10-08: Seven Held-Out Environmental Families (ZERO Per-Family Retuning!)
# ==============================================================================
def run_p10_08_env_generalization(seeds: tuple[int, ...] = (20000, 20001, 20002, 20003)) -> dict[str, object]:
    """Evaluate fixed intact v2 organism across 7 held-out environmental families, reporting viability limits."""
    k_rim = chem.make_neighborhood_kernel("gaussian", 1.0)
    k_disk = chem.make_disk_kernel(2.2, 1.0)
    families = (
        "F1_independent_orthogonal_food_and_toxin_wall",
        "F2_reversing_nutrient_trajectory",
        "F3_intermittent_nutrient_flashing",
        "F4_two_competing_nutrient_patches",
        "F5_unpredictable_toxin_timing",
        "F6_spatially_heterogeneous_rough_medium",
        "F7a_priming_costly_clean_only",
        "F7b_priming_beneficial_severe_surge",
    )
    results = {f: [] for f in families}

    for seed in seeds:
        gen = torch.Generator(device="cpu").manual_seed(seed + 8800)
        rough = torch.clamp(1.0 + 0.25 * torch.randn((40, 40), generator=gen, dtype=torch.float64), 0.55, 1.45)
        rand_tox_start = int(torch.randint(300, 900, (1,), generator=gen).item())
        rand_tox_dur = int(torch.randint(250, 450, (1,), generator=gen).item())

        for fam in families:
            st = chem.make_initial_state(14.0, 20.0)
            for t in range(1500):
                fx, fy = 14.0, 20.0
                f2 = None
                f_str = 0.88
                tN = tS = tW = tE = chem.T_AMBIENT
                d_r = None
                if fam == "F1_independent_orthogonal_food_and_toxin_wall":
                    # Food moves East (+x), independent toxin wave hits orthogonally from North wall!
                    fx = 14.0 + 12.0 * min(1.0, t / 1200.0)
                    if 400 <= t < 950:
                        tN = chem.T_AMBIENT + 1.60
                elif fam == "F2_reversing_nutrient_trajectory":
                    # Food moves +10 right then reverses -10 back left!
                    frac = (t / 700.0) if t < 700 else max(0.0, 1.0 - (t - 700) / 700.0)
                    fx = 14.0 + 10.0 * frac
                    if 500 <= t < 850:
                        tE = chem.T_AMBIENT + 1.20
                elif fam == "F3_intermittent_nutrient_flashing":
                    # Nutrient switches ON for 250 steps, OFF for 150 steps repeatedly!
                    fx = 14.0 + 8.0 * min(1.0, t / 1300.0)
                    f_str = 0.88 if (t % 400) < 250 else 0.0
                elif fam == "F4_two_competing_nutrient_patches":
                    # Patch 1 drifts NE, Patch 2 drifts SE (two competing patches!)
                    fx = 14.0 + 10.0 * min(1.0, t / 1200.0)
                    fy = 20.0 + 6.0 * min(1.0, t / 1200.0)
                    f2 = (14.0 + 10.0 * min(1.0, t / 1200.0), 20.0 - 6.0 * min(1.0, t / 1200.0))
                elif fam == "F5_unpredictable_toxin_timing":
                    fx = 14.0 + 11.0 * min(1.0, t / 1250.0)
                    if rand_tox_start <= t < (rand_tox_start + rand_tox_dur):
                        tN = tS = tW = tE = chem.T_AMBIENT + 1.75
                elif fam == "F6_spatially_heterogeneous_rough_medium":
                    fx = 14.0 + 11.0 * min(1.0, t / 1250.0)
                    d_r = rough
                    if 600 <= t < 1000:
                        tW = chem.T_AMBIENT + 1.20
                elif fam == "F7a_priming_costly_clean_only":
                    fx = 14.0 + 11.0 * min(1.0, t / 1250.0)
                elif fam == "F7b_priming_beneficial_severe_surge":
                    fx = 14.0 + 11.0 * min(1.0, t / 1250.0)
                    if 200 <= t < 450:
                        tN = tS = tW = tE = chem.T_AMBIENT + 0.65
                    elif 850 <= t < 1250:
                        tN = tS = tW = tE = chem.T_AMBIENT + 2.20

                st, _ = chem.step_v2(
                    st, food_pos=(fx, fy), food_pos_2=f2, food_strength=f_str,
                    t_walls=(tN, tS, tW, tE), diff_roughness=d_r, k_rim=k_rim, k_disk=k_disk,
                )
            C = st["C_init"] + st["C_new"]
            M = st["M_init"] + st["M_new"]
            ff = topo.flood_fill_enclosure(C, M, st["T"], tau=0.30)
            c_tot = float(C.sum().item())
            results[fam].append({
                "seed": seed,
                "final_C": round(c_tot, 4),
                "enclosed_C_frac": round(float(ff["enclosed_C_frac"]), 4),
                "viable": (c_tot >= 15.0 and float(ff["enclosed_C_frac"]) >= 0.80),
            })

    summary = {
        fam: {
            "n_viable": sum(1 for r in rows if r["viable"]),
            "n_seeds": len(rows),
            "median_C": round(statistics.median(r["final_C"] for r in rows), 4),
            "median_encl": round(statistics.median(r["enclosed_C_frac"] for r in rows), 4),
        }
        for fam, rows in results.items()
    }
    return {"summary_by_family": summary, "raw": results}


# ==============================================================================
# P10-09: Numerical Validity (dt, dx, Domain Size, Stencil, Positivity, Open Balance, Long Horizon)
# ==============================================================================
def run_p10_09_numerical_validity() -> dict[str, object]:
    """Run full numerical convergence & open-system material-balance audit."""
    def _run_calm(n: int, L: float, dt: float, t_phys: float, stencil: str) -> dict[str, float]:
        dx = L / n
        st = chem.make_initial_state(L / 2.0, L / 2.0, n=n, L_phys=L)
        m_start = chem.total_conserved_mass(st, L)
        c0 = float(st["C_init"].sum().item())
        m0 = float(st["M_init"].sum().item())
        k_rim = chem.make_neighborhood_kernel(stencil, dx)
        k_disk = chem.make_disk_kernel(2.2, dx)
        steps = int(round(t_phys / dt))
        s_in_tot = w_out_tot = 0.0
        min_val = 0.0
        for _ in range(steps):
            st, fl = chem.step_v2(
                st, dt=dt, L_phys=L, food_pos=(L / 2.0, L / 2.0),
                enable_chemotaxis=False, stencil=stencil, k_rim=k_rim, k_disk=k_disk,
            )
            s_in_tot += fl["S_in_net"]
            w_out_tot += fl["W_wall_out"]
            for k in ("S", "T", "C_init", "C_new", "M_init", "M_new", "V", "H", "W"):
                mv = float(st[k].min().item())
                if mv < min_val:
                    min_val = mv
        m_end = chem.total_conserved_mass(st, L)
        open_bal_err = abs((m_end - m_start) - (s_in_tot - w_out_tot))
        C = st["C_init"] + st["C_new"]
        M = st["M_init"] + st["M_new"]
        ff = topo.flood_fill_enclosure(C, M, st["T"], tau=0.30)
        return {
            "C_mass": round(float(C.sum().item()) * dx * dx, 4),
            "M_mass": round(float(M.sum().item()) * dx * dx, 4),
            "C_init_frac": round(float(st["C_init"].sum().item()) / max(c0, 1e-12), 6),
            "M_init_frac": round(float(st["M_init"].sum().item()) / max(m0, 1e-12), 6),
            "enclosed_C_frac": round(float(ff["enclosed_C_frac"]), 4),
            "min_field_value": min_val,
            "open_material_balance_err": open_bal_err,
        }

    # 1. Time-step convergence (T_phys = 48.0, N=40, L=40)
    dt_conv = {
        "dt_0.06": _run_calm(40, 40.0, 0.06, 48.0, "gaussian"),
        "dt_0.03": _run_calm(40, 40.0, 0.03, 48.0, "gaussian"),
        "dt_0.015": _run_calm(40, 40.0, 0.015, 48.0, "gaussian"),
    }
    # 2. Spatial-resolution convergence (T_phys = 48.0, fixed L_phys = 40.0)
    dx_conv = {
        "N32_dx1.25": _run_calm(32, 40.0, 0.06, 48.0, "gaussian"),
        "N40_dx1.00": dt_conv["dt_0.06"],
        "N60_dx0.67": _run_calm(60, 40.0, 0.06, 48.0, "gaussian"),
    }
    # 3. Domain-size sensitivity (fixed dx = 1.0)
    dom_conv = {
        "L32_N32": _run_calm(32, 32.0, 0.06, 48.0, "gaussian"),
        "L40_N40": dt_conv["dt_0.06"],
        "L56_N56": _run_calm(56, 56.0, 0.06, 48.0, "gaussian"),
    }
    # 4. Neighborhood-stencil sensitivity
    stencil_conv = {
        "gaussian": dt_conv["dt_0.06"],
        "moore_8": _run_calm(40, 40.0, 0.06, 48.0, "moore_8"),
        "von_neumann_4": _run_calm(40, 40.0, 0.06, 48.0, "von_neumann_4"),
    }
    # 5. Long-horizon turnover viability (T_phys = 180.0 = 3,000 steps!)
    long_horizon = _run_calm(40, 40.0, 0.06, 180.0, "gaussian")

    return {
        "time_step_convergence": dt_conv,
        "spatial_resolution_convergence": dx_conv,
        "domain_size_sensitivity": dom_conv,
        "stencil_sensitivity": stencil_conv,
        "long_horizon_3000_steps": long_horizon,
    }
