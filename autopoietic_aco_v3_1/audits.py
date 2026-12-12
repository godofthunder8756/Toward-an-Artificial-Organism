"""Complete Tier 0-5 (`P10-01` through `P10-10`) Audit Battery for `autopoietic_aco_v3_1`.

Strictly self-contained (zero imports from legacy `v1`/`v2`/`v3` packages), runs ALL stochastic
sub-assays on strictly disjoint confirmatory audit seeds `22100..22103` (`N = 4`), tests single
frozen `v3_1` parameters across all environmental families (zero per-family retuning), and verifies
clean-room pure-NumPy solver parity to `< 1e-10` across all 5 calm arms + 600-step dynamic storm arm.
"""
from __future__ import annotations

import math
import statistics
import torch

from autopoietic_aco_v3_1 import chemistry as chem
from autopoietic_aco_v3_1 import reference_solver_numpy as np_ref
from autopoietic_aco_v3_1 import topology as topo

CONFIRMATORY_AUDIT_SEEDS: tuple[int, ...] = (22100, 22101, 22102, 22103)


# ==============================================================================
# P10-02: Unconfounded Pure Lateral-Bath Constitutive Closure Factorial
# ==============================================================================
def run_p10_02_factorial() -> dict[str, object]:
    k_rim = chem.make_neighborhood_kernel("gaussian", 1.0)
    k_disk = chem.make_disk_kernel(2.2, 1.0)
    out = {}
    for name, kw in (
        ("v3_1_intact_pure_lateral_bath", dict()),
        ("v3_1_no_membrane_synth", dict(enable_membrane_synth=False)),
        ("v3_1_permeable_membrane_D_T_open", dict(membrane_blocks_T=False)),
        ("v3_1_no_catalyst_regen", dict(enable_catalyst_regen=False)),
        ("v3_1_starvation_control", dict(food_strength=0.0)),
        ("v3_1_no_H_protect_calm", dict(enable_h=False)),
        ("v3_1_with_optional_C_scav_0_03", dict(c_scav_k=0.03)),
    ):
        st = chem.make_initial_state(20.0, 20.0)
        for _ in range(1200):
            st, _ = chem.step_v3(
                st, food_pos=(20.0, 20.0), enable_chemotaxis=False,
                k_rim=k_rim, k_disk=k_disk, **kw,
            )
        C = st["C_init"] + st["C_new"]
        M = st["M_init"] + st["M_new"]
        ff = topo.flood_fill_enclosure(C, M, st["T"], tau=0.30)
        out[name] = {
            "C_tot": round(float(C.sum().item()), 4),
            "M_tot": round(float(M.sum().item()), 4),
            "enclosed_C_frac": round(float(ff["enclosed_C_frac"]), 4),
            "exterior_C_frac": round(float(ff["exterior_C_frac"]), 6),
            "T_in": round(float(ff["T_in"]), 5),
            "T_out": round(float(ff["T_out"]), 4),
        }
    return {"v3_1_pure_lateral_bath_factorial": out}


# ==============================================================================
# P10-03: Constitutive Lineage Replacement Trajectory + 4 Developmental-Origin Probes (N=4 on random)
# ==============================================================================
def run_p10_03_lineage_and_origins(seeds: tuple[int, ...] = CONFIRMATORY_AUDIT_SEEDS) -> dict[str, object]:
    k_rim = chem.make_neighborhood_kernel("gaussian", 1.0)
    k_disk = chem.make_disk_kernel(2.2, 1.0)

    st = chem.make_initial_state(20.0, 20.0, init_mode="standard_protocell")
    c0 = float(st["C_init"].sum().item())
    m0 = float(st["M_init"].sum().item())
    traj = []
    min_encl_all = 1.0
    max_ext_all = 0.0
    cum_s_in = cum_w_out = cum_c_synth = cum_m_synth = cum_w_dec = 0.0
    for t in range(1, 2401):
        st, fl = chem.step_v3(st, food_pos=(20.0, 20.0), enable_chemotaxis=False, k_rim=k_rim, k_disk=k_disk)
        cum_s_in += fl["S_in_net"]
        cum_w_out += fl["W_wall_out"]
        cum_c_synth += fl["dC_new_synth"]
        cum_m_synth += fl["dM_new_synth"]
        cum_w_dec += fl["dW_decay"]
        if t % 50 == 0 or t == 1:
            C = st["C_init"] + st["C_new"]
            M = st["M_init"] + st["M_new"]
            ff = topo.flood_fill_enclosure(C, M, st["T"], tau=0.30)
            min_encl_all = min(min_encl_all, float(ff["enclosed_C_frac"]))
            max_ext_all = max(max_ext_all, float(ff["exterior_C_frac"]))
            if t in (1, 150, 300, 600, 900, 1200, 1800, 2400):
                traj.append({
                    "step": t,
                    "t_phys": round(t * chem.DT_DEFAULT, 2),
                    "C_init_retained_frac": round(float(st["C_init"].sum().item()) / c0, 6),
                    "M_init_retained_frac": round(float(st["M_init"].sum().item()) / m0, 6),
                    "C_new_mass": round(float(st["C_new"].sum().item()), 4),
                    "M_new_mass": round(float(st["M_new"].sum().item()), 4),
                    "enclosed_C_frac": round(float(ff["enclosed_C_frac"]), 4),
                    "exterior_C_frac": round(float(ff["exterior_C_frac"]), 6),
                    "n_mem_components": int(ff["n_mem_components"]),
                    "cum_C_synthesized": round(cum_c_synth, 3),
                    "cum_M_synthesized": round(cum_m_synth, 3),
                    "cum_W_decay": round(cum_w_dec, 3),
                    "cum_S_influx_net": round(cum_s_in, 3),
                    "cum_W_wall_efflux": round(cum_w_out, 3),
                })

    origins: dict[str, object] = {}
    for mode in ("catalyst_only", "incomplete_240deg_membrane", "uniform_seeded"):
        st_o = chem.make_initial_state(20.0, 20.0, init_mode=mode, seed=seeds[0])
        for _ in range(1200):
            st_o, _ = chem.step_v3(st_o, food_pos=(20.0, 20.0), enable_chemotaxis=False, k_rim=k_rim, k_disk=k_disk)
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

    # N=4 disjoint confirmatory seeds for stochastic randomized_patches
    rp_rows = []
    for s in seeds:
        st_o = chem.make_initial_state(20.0, 20.0, init_mode="randomized_patches", seed=s)
        for _ in range(1200):
            st_o, _ = chem.step_v3(st_o, food_pos=(20.0, 20.0), enable_chemotaxis=False, k_rim=k_rim, k_disk=k_disk)
        C = st_o["C_init"] + st_o["C_new"]
        M = st_o["M_init"] + st_o["M_new"]
        ff = topo.flood_fill_enclosure(C, M, st_o["T"], tau=0.30)
        rp_rows.append({
            "seed": s,
            "final_C": round(float(C.sum().item()), 4),
            "final_M": round(float(M.sum().item()), 4),
            "enclosed_C_frac": round(float(ff["enclosed_C_frac"]), 4),
            "self_assembled": (float(C.sum().item()) >= 15.0 and bool(ff["topologically_closed"])),
        })
    origins["randomized_patches"] = {
        "n_seeds": len(rp_rows),
        "n_self_assembled": sum(1 for r in rp_rows if r["self_assembled"]),
        "median_final_C": round(statistics.median(r["final_C"] for r in rp_rows), 4),
        "median_final_M": round(statistics.median(r["final_M"] for r in rp_rows), 4),
        "median_enclosed_C_frac": round(statistics.median(r["enclosed_C_frac"] for r in rp_rows), 4),
    }

    return {
        "audit_seeds": list(seeds),
        "replacement_trajectory": traj,
        "min_encl_every_50_steps": round(min_encl_all, 4),
        "max_ext_every_50_steps": round(max_ext_all, 6),
        "final_both_lt_1pct": (traj[-1]["C_init_retained_frac"] < 0.01 and traj[-1]["M_init_retained_frac"] < 0.01),
        "developmental_origin_probes": origins,
    }


# ==============================================================================
# P10-04: Common-State Cloned Wound Repair (Calm Ambient AND Direct Wound-Site Bolus)
# ==============================================================================
def run_p10_04_common_state_wound(seeds: tuple[int, ...] = CONFIRMATORY_AUDIT_SEEDS) -> dict[str, object]:
    k_rim = chem.make_neighborhood_kernel("gaussian", 1.0)
    k_disk = chem.make_disk_kernel(2.2, 1.0)
    xs, ys, _ = chem.grid_xy(chem.GRID_N_DEFAULT, chem.L_PHYS_DEFAULT)

    summary: dict[str, dict[str, dict[str, float]]] = {}
    for regime, tw_val, degs in (
        ("calm_T0.42", chem.T_AMBIENT, (90, 135, 170)),
        ("wound_bolus_T2.40", 2.40, (120, 150)),
    ):
        for deg in degs:
            arm_rows: dict[str, list[dict[str, float]]] = {
                "unwounded": [], "intact_V": [], "selective_V_to_M_lesion": [], "full_V_lesion": [],
            }
            for seed in seeds:
                gen = torch.Generator(device="cpu").manual_seed(seed + 500)
                ang0 = float(torch.rand((), generator=gen, dtype=torch.float64).item() * 2.0 * math.pi)
                base = chem.make_initial_state(20.0, 20.0)
                for _ in range(300):
                    base, _ = chem.step_v3(base, food_pos=(20.0, 20.0), enable_chemotaxis=False, k_rim=k_rim, k_disk=k_disk)

                theta = torch.atan2(ys - 20.0, xs - 20.0)
                dtheta = torch.atan2(torch.sin(theta - ang0), torch.cos(theta - ang0))
                r = torch.sqrt((xs - 20.0) ** 2 + (ys - 20.0) ** 2)
                cut_mask = (torch.abs(dtheta) < math.radians(deg / 2.0)) & (r >= 2.0) & (r <= 5.5)

                for arm, kw in (
                    ("unwounded", dict(enable_v=True, enable_v_to_m=True)),
                    ("intact_V", dict(enable_v=True, enable_v_to_m=True)),
                    ("selective_V_to_M_lesion", dict(enable_v=True, enable_v_to_m=False)),
                    ("full_V_lesion", dict(enable_v=False, enable_v_to_m=False)),
                ):
                    st = chem.clone_state(base)
                    if arm != "unwounded":
                        st["M_init"][cut_mask] = 0.0
                        st["M_new"][cut_mask] = 0.0
                        st["T"][cut_mask] = tw_val
                    close_step = -1
                    max_t_in = 0.0
                    min_c = float((st["C_init"] + st["C_new"]).sum().item())
                    m_spent = 0.0
                    for t in range(1, 351):
                        tw = tw_val if t <= 120 else chem.T_AMBIENT
                        st, fl = chem.step_v3(
                            st, food_pos=(20.0, 20.0), t_walls=(tw, tw, tw, tw),
                            enable_chemotaxis=False, k_rim=k_rim, k_disk=k_disk, **kw,
                        )
                        m_spent += fl["dM_new_synth"]
                        if t % 15 == 0:
                            C = st["C_init"] + st["C_new"]
                            M = st["M_init"] + st["M_new"]
                            ff = topo.flood_fill_enclosure(C, M, st["T"], tau=0.30)
                            min_c = min(min_c, float(C.sum().item()))
                            max_t_in = max(max_t_in, float(ff["T_in"]))
                            if close_step < 0 and float(ff["enclosed_C_frac"]) >= 0.85:
                                close_step = t
                    C = st["C_init"] + st["C_new"]
                    M = st["M_init"] + st["M_new"]
                    ff = topo.flood_fill_enclosure(C, M, st["T"], tau=0.30)
                    arm_rows[arm].append({
                        "post_C": float(C.sum().item()),
                        "min_C": min_c,
                        "post_encl": float(ff["enclosed_C_frac"]),
                        "closed": float(ff["enclosed_C_frac"] >= 0.85 and float(C.sum().item()) >= 5.0),
                        "closure_step": float(close_step if close_step > 0 else 999),
                        "max_T_in": max_t_in,
                        "M_precursor_spent": m_spent,
                    })
            summary[f"{regime}_arc_{deg}deg"] = {
                arm: {
                    "median_post_C": round(statistics.median(x["post_C"] for x in rows), 4),
                    "median_min_C": round(statistics.median(x["min_C"] for x in rows), 4),
                    "median_post_encl": round(statistics.median(x["post_encl"] for x in rows), 4),
                    "n_survived_and_closed": int(sum(x["closed"] for x in rows)),
                    "median_closure_step": round(statistics.median(x["closure_step"] for x in rows), 1),
                    "median_max_T_in": round(statistics.median(x["max_T_in"] for x in rows), 4),
                    "median_M_precursor_spent": round(statistics.median(x["M_precursor_spent"] for x in rows), 3),
                }
                for arm, rows in arm_rows.items()
            }
    return {"audit_seeds": list(seeds), "summary_by_regime_and_severity": summary}


# ==============================================================================
# P10-05: Mass-Matched & Material-Conserving I12 and I13 Interventions
# ==============================================================================
def run_p10_05_mass_matched_interventions() -> dict[str, object]:
    k_rim = chem.make_neighborhood_kernel("gaussian", 1.0)
    k_disk = chem.make_disk_kernel(2.2, 1.0)
    xs, ys, _ = chem.grid_xy(chem.GRID_N_DEFAULT, chem.L_PHYS_DEFAULT)

    base = chem.make_initial_state(20.0, 20.0)
    for _ in range(300):
        base, _ = chem.step_v3(base, food_pos=(20.0, 20.0), enable_chemotaxis=False, k_rim=k_rim, k_disk=k_disk)
    r = torch.sqrt((xs - 20.0) ** 2 + (ys - 20.0) ** 2)
    theta = torch.atan2(ys - 20.0, xs - 20.0)
    arc_patch = (torch.abs(theta) < math.radians(35.0)) & (r >= 2.2) & (r <= 4.4)
    scram_patch = (r >= 9.0) & (r <= 11.2) & (torch.abs(theta) < math.radians(35.0))
    inj_amt = 0.50
    n_arc = int(arc_patch.sum().item())
    n_scram = max(1, int(scram_patch.sum().item()))
    total_inj = inj_amt * n_arc

    i12_out = {}
    for label in ("sham", "V_injected_arc", "equal_mass_S_arc", "equal_mass_inert_W_arc", "scrambled_V_exterior", "conserved_S_to_V_arc"):
        st = chem.clone_state(base)
        if label == "V_injected_arc":
            st["V"][arc_patch] += inj_amt
        elif label == "equal_mass_S_arc":
            st["S"][arc_patch] += inj_amt
        elif label == "equal_mass_inert_W_arc":
            st["W"][arc_patch] += inj_amt
        elif label == "scrambled_V_exterior":
            st["V"][scram_patch] += total_inj / n_scram
        elif label == "conserved_S_to_V_arc":
            conv = torch.minimum(st["S"][arc_patch], torch.full((n_arc,), inj_amt, dtype=torch.float64))
            st["S"][arc_patch] -= conv
            st["V"][arc_patch] += conv
        m_before = float((st["M_init"] + st["M_new"])[arc_patch].sum().item())
        for _ in range(30):
            st, _ = chem.step_v3(st, food_pos=(20.0, 20.0), enable_chemotaxis=False, k_rim=k_rim, k_disk=k_disk)
        m_after = float((st["M_init"] + st["M_new"])[arc_patch].sum().item())
        i12_out[label] = {"M_arc_before": round(m_before, 4), "M_arc_after": round(m_after, 4), "delta_M_arc": round(m_after - m_before, 4)}

    sham_dM = i12_out["sham"]["delta_M_arc"]
    for v in i12_out.values():
        v["net_vs_sham"] = round(v["delta_M_arc"] - sham_dM, 4)

    xs22, _, _ = chem.grid_xy(22, 22.0)
    donor = chem.make_initial_state(11.0, 11.0, n=22, L_phys=22.0)
    recip0 = chem.make_initial_state(11.0, 11.0, n=22, L_phys=22.0)
    for t in range(1, 551):
        tw_d = (chem.T_AMBIENT, chem.T_AMBIENT, 3.20, chem.T_AMBIENT) if 200 <= t < 500 else (chem.T_AMBIENT,) * 4
        donor, _ = chem.step_v3(donor, L_phys=22.0, food_pos=(11.0, 11.0), t_walls=tw_d, enable_chemotaxis=False, k_rim=k_rim, k_disk=k_disk)
        recip0, _ = chem.step_v3(recip0, L_phys=22.0, food_pos=(11.0, 11.0), t_walls=(chem.T_AMBIENT,) * 4, enable_chemotaxis=False, k_rim=k_rim, k_disk=k_disk)

    h_donor = donor["H"].clone()
    mem_r = ((recip0["M_init"] + recip0["M_new"]) > 0.15).to(torch.float64)
    h_west_arc = mem_r * (xs22 < 11.0).to(torch.float64)
    h_east_arc = mem_r * (xs22 >= 11.0).to(torch.float64)
    h_template = 0.45 * h_west_arc
    h_mass = float(h_template.sum().item())

    i13_out = {}
    for label in (
        "sham_naive_recipient",
        "aligned_west_H_transplant",
        "opposite_east_H_transplant",
        "uniform_ring_H_matched_mass",
        "equal_mass_S_west_arc",
        "equal_mass_inert_W_west_arc",
        "conserved_S_to_H_west_arc",
    ):
        st = chem.clone_state(recip0)
        if label == "aligned_west_H_transplant":
            st["H"] = st["H"] + h_template
        elif label == "opposite_east_H_transplant":
            st["H"] = st["H"] + h_east_arc * (h_mass / max(1.0, float(h_east_arc.sum().item())))
        elif label == "uniform_ring_H_matched_mass":
            st["H"] = st["H"] + mem_r * (h_mass / max(1.0, float(mem_r.sum().item())))
        elif label == "equal_mass_S_west_arc":
            st["S"] = st["S"] + h_template
        elif label == "equal_mass_inert_W_west_arc":
            st["W"] = st["W"] + h_template
        elif label == "conserved_S_to_H_west_arc":
            conv = torch.minimum(st["S"], h_template)
            st["S"] = st["S"] - conv
            st["H"] = st["H"] + conv
        for t in range(1, 451):
            tw = (chem.T_AMBIENT, chem.T_AMBIENT, 16.0, chem.T_AMBIENT) if t <= 350 else (chem.T_AMBIENT,) * 4
            st, _ = chem.step_v3(
                st, L_phys=22.0, food_pos=(11.0, 11.0), t_walls=tw,
                enable_chemotaxis=False, consolidate_h=False, k_rim=k_rim, k_disk=k_disk,
            )
        C = st["C_init"] + st["C_new"]
        M = st["M_init"] + st["M_new"]
        ff = topo.flood_fill_enclosure(C, M, st["T"], tau=0.30)
        i13_out[label] = {
            "final_C": round(float(C.sum().item()), 4),
            "final_M": round(float(M.sum().item()), 4),
            "enclosed_C_frac": round(float(ff["enclosed_C_frac"]), 4),
            "T_in": round(float(ff["T_in"]), 4),
        }
    return {
        "I12_local_V_mass_matched": i12_out,
        "I13_synthetic_coat_under_lethal_west_surge_no_denovo_H": i13_out,
        "I13_donor_natural_H_mass_at_t550": round(float(h_donor.sum().item()), 4),
        "I13_transplanted_synthetic_H_mass": round(h_mass, 4),
    }


# ==============================================================================
# P10-06: Conventional Chemical-Memory Reductions (Budget-Matched + Directional)
# ==============================================================================
def run_p10_06_memory_reductions() -> dict[str, object]:
    k_rim = chem.make_neighborhood_kernel("gaussian", 1.0)
    k_disk = chem.make_disk_kernel(2.2, 1.0)
    results = {}
    for side_label, w2_walls in (
        ("same_side_W_to_W", (chem.T_AMBIENT, chem.T_AMBIENT, 16.0, chem.T_AMBIENT)),
        ("opposite_side_W_to_E", (chem.T_AMBIENT, chem.T_AMBIENT, chem.T_AMBIENT, 16.0)),
    ):
        arm_out = {}
        for label, kw in (
            ("spatial_H_default", dict(enable_h=True, h_mode="spatial", h_rate_k=0.55, h_decay_d=0.0025)),
            ("no_H_lesion", dict(enable_h=False)),
            ("spatially_homogeneous_H_matched", dict(enable_h=True, h_mode="homogeneous", h_rate_k=0.55, h_decay_d=0.0025)),
            ("scalar_leaky_stress_accumulator", dict(enable_h=True, h_mode="scalar_leaky", h_rate_k=0.55, h_decay_d=0.0025)),
            ("fast_inducible_defense", dict(enable_h=True, h_mode="fast_inducible")),
            ("constitutive_defense", dict(enable_h=True, h_mode="constitutive")),
            ("threshold_hormesis", dict(enable_h=True, h_mode="threshold_hormesis")),
            ("slow_consolidation_k0_20", dict(enable_h=True, h_mode="spatial", h_rate_k=0.20, h_decay_d=0.0025)),
            ("faster_decay_d0_015", dict(enable_h=True, h_mode="spatial", h_rate_k=0.55, h_decay_d=0.015)),
        ):
            st = chem.make_initial_state(11.0, 11.0, n=22, L_phys=22.0)
            sc = [0.0]
            for t in range(1, 1301):
                if 200 <= t < 500:
                    tw = (chem.T_AMBIENT, chem.T_AMBIENT, 3.20, chem.T_AMBIENT)
                elif 750 <= t < 1150:
                    tw = w2_walls
                else:
                    tw = (chem.T_AMBIENT,) * 4
                st, _ = chem.step_v3(
                    st, L_phys=22.0, food_pos=(11.0, 11.0), t_walls=tw,
                    enable_chemotaxis=False, k_rim=k_rim, k_disk=k_disk, scalar_h_state=sc, **kw,
                )
            C = st["C_init"] + st["C_new"]
            M = st["M_init"] + st["M_new"]
            ff = topo.flood_fill_enclosure(C, M, st["T"], tau=0.30)
            arm_out[label] = {
                "final_C": round(float(C.sum().item()), 4),
                "final_M": round(float(M.sum().item()), 4),
                "enclosed_C_frac": round(float(ff["enclosed_C_frac"]), 4),
                "T_in": round(float(ff["T_in"]), 4),
                "final_H_mass": round(float(st["H"].sum().item()), 4),
            }
        results[side_label] = arm_out
    return results


# ==============================================================================
# P10-07: Motility Embodiment, Energetic Precursor Cost & Simpler Reductions (N=4 + tau25/30)
# ==============================================================================
def run_p10_07_motility_reductions(seeds: tuple[int, ...] = CONFIRMATORY_AUDIT_SEEDS) -> dict[str, object]:
    """Compare precursor-paid cortex vs rivals across N=4 disjoint seeds, reporting BOTH tau=0.25 and tau=0.30."""
    k_rim = chem.make_neighborhood_kernel("gaussian", 1.0)
    k_disk = chem.make_disk_kernel(2.2, 1.0)

    arm_defs = (
        ("precursor_paid_cortex_chemotaxis", dict(enable_chemotaxis=True, motility_mode="cortex", motility_cost_k=chem.MOTILITY_COST_K, cortex_maint_k=chem.CORTEX_MAINT_K)),
        ("zero_cost_cortex_chemotaxis", dict(enable_chemotaxis=True, motility_mode="cortex", motility_cost_k=0.0, cortex_maint_k=0.0)),
        ("high_cost_cortex_5x", dict(enable_chemotaxis=True, motility_mode="cortex", motility_cost_k=0.40, cortex_maint_k=0.010)),
        ("simpler_local_gradient_paid", dict(enable_chemotaxis=True, motility_mode="local_simple", motility_cost_k=chem.MOTILITY_COST_K, cortex_maint_k=chem.CORTEX_MAINT_K)),
        ("unbiased_run_and_tumble_paid", dict(enable_chemotaxis=False, motility_cost_k=chem.MOTILITY_COST_K, cortex_maint_k=chem.CORTEX_MAINT_K)),
        ("non_motile_passive", dict(enable_chemotaxis=False, motility_cost_k=0.0, cortex_maint_k=0.0)),
    )
    out: dict[str, object] = {"audit_seeds": list(seeds), "arms": {}}
    for label, kw in arm_defs:
        rows = []
        # Deterministic arms only vary across seeds if RW or noise is active; vary trajectory angle across seeds for true N=4!
        for s in seeds:
            gen = torch.Generator(device="cpu").manual_seed(s + 2_000_000)
            th = float(torch.rand((), generator=gen, dtype=torch.float64).item() * 2.0 * math.pi)
            ux, uy = math.cos(th), math.sin(th)
            x0, y0 = 20.0 - 6.75 * ux, 20.0 - 6.75 * uy
            rw_gen = torch.Generator(device="cpu").manual_seed(s + 3_000_000)
            rw_angles = torch.rand((20,), generator=rw_gen, dtype=torch.float64) * (2.0 * math.pi)
            rw_vels = [(0.16 * math.cos(float(a)), 0.16 * math.sin(float(a))) for a in rw_angles]

            st = chem.make_initial_state(x0, y0)
            mot_paid = 0.0
            n_breach25 = 0
            n_breach30 = 0
            for t in range(1, 1401):
                frac = min(1.0, (t - 1) / 1200.0)
                fx, fy = x0 + 13.5 * frac * ux, y0 + 13.5 * frac * uy
                tw = chem.T_AMBIENT + (0.90 if 450 <= t < 900 else 0.0)
                rw = rw_vels[(t - 1) // 100] if label == "unbiased_run_and_tumble_paid" else None
                st, fl = chem.step_v3(
                    st, food_pos=(fx, fy), t_walls=(tw, tw, tw, tw),
                    random_walk_vel=rw, k_rim=k_rim, k_disk=k_disk, **kw,
                )
                mot_paid += fl["mot_S_paid"]
                if t % 50 == 0:
                    C_cp = st["C_init"] + st["C_new"]
                    M_cp = st["M_init"] + st["M_new"]
                    if float(topo.flood_fill_enclosure(C_cp, M_cp, st["T"], tau=0.25)["enclosed_C_frac"]) < 0.65:
                        n_breach25 += 1
                    if float(topo.flood_fill_enclosure(C_cp, M_cp, st["T"], tau=0.30)["enclosed_C_frac"]) < 0.65:
                        n_breach30 += 1
            C = st["C_init"] + st["C_new"]
            M = st["M_init"] + st["M_new"]
            ff25 = topo.flood_fill_enclosure(C, M, st["T"], tau=0.25)
            ff30 = topo.flood_fill_enclosure(C, M, st["T"], tau=0.30)
            cx, cy = chem.centroid_phys(C)
            disp = math.hypot(cx - x0, cy - y0) if float(C.sum().item()) > 1e-4 else 0.0
            rows.append({
                "final_C": float(C.sum().item()),
                "final_M": float(M.sum().item()),
                "disp": disp,
                "encl_tau25": float(ff25["enclosed_C_frac"]),
                "encl_tau30": float(ff30["enclosed_C_frac"]),
                "ext_tau30": float(ff30["exterior_C_frac"]),
                "n_cp_breach_tau25": n_breach25,
                "n_cp_breach_tau30": n_breach30,
                "motility_S_paid": mot_paid,
            })
        out["arms"][label] = {
            "median_final_C": round(statistics.median(r["final_C"] for r in rows), 4),
            "median_final_M": round(statistics.median(r["final_M"] for r in rows), 4),
            "median_disp": round(statistics.median(r["disp"] for r in rows), 3),
            "median_encl_tau25": round(statistics.median(r["encl_tau25"] for r in rows), 4),
            "median_encl_tau30": round(statistics.median(r["encl_tau30"] for r in rows), 4),
            "median_ext_tau30": round(statistics.median(r["ext_tau30"] for r in rows), 6),
            "median_cp_breaches_tau25_of_28": round(statistics.median(r["n_cp_breach_tau25"] for r in rows), 1),
            "median_cp_breaches_tau30_of_28": round(statistics.median(r["n_cp_breach_tau30"] for r in rows), 1),
            "median_motility_S_paid": round(statistics.median(r["motility_S_paid"] for r in rows), 3),
        }
    return out


# ==============================================================================
# P10-08: Held-Out Environmental Generalization (All 7 Families + Primed vs Unprimed F7b/c)
# ==============================================================================
def run_p10_08_env_generalization(seeds: tuple[int, ...] = CONFIRMATORY_AUDIT_SEEDS) -> dict[str, object]:
    """Evaluate single fixed v3_1 organism (ZERO per-family retuning) on disjoint confirmatory seeds."""
    k_rim = chem.make_neighborhood_kernel("gaussian", 1.0)
    k_disk = chem.make_disk_kernel(2.2, 1.0)
    families = (
        "F1_independent_orthogonal_food_and_toxin_wall",
        "F2_reversing_nutrient_trajectory",
        "F3a_intermittent_flashing_80off",
        "F3b_intermittent_flashing_150off",
        "F3c_extreme_starvation_limit_260off",
        "F4_two_competing_nutrient_patches",
        "F5_unpredictable_toxin_timing",
        "F6_spatially_heterogeneous_rough_medium",
        "F7a_priming_costly_clean_only",
        "F7b_primed_W1_then_severe_W2_surge",
        "F7c_unprimed_severe_W2_surge",
    )
    summary = {}
    for fam in families:
        rows = []
        for s in seeds:
            gen = torch.Generator(device="cpu").manual_seed(s + 900)
            st = chem.make_initial_state(14.0, 20.0)
            rough = None
            if fam == "F6_spatially_heterogeneous_rough_medium":
                raw = torch.randn((chem.GRID_N_DEFAULT, chem.GRID_N_DEFAULT), generator=gen, dtype=torch.float64)
                rough = torch.clamp(1.0 + 0.35 * chem.blur_local(raw, chem.make_neighborhood_kernel("gaussian", 0.6)), 0.55, 1.45)
            for t in range(1, 1501):
                frac = min(1.0, (t - 1) / 1200.0)
                fpos = (14.0 + 12.0 * frac, 20.0)
                fpos2 = None
                fstr = 0.88
                tw = (chem.T_AMBIENT,) * 4
                if fam == "F1_independent_orthogonal_food_and_toxin_wall":
                    tw = (2.10 if 300 <= t < 1100 else chem.T_AMBIENT, chem.T_AMBIENT, chem.T_AMBIENT, chem.T_AMBIENT)
                elif fam == "F2_reversing_nutrient_trajectory":
                    u = 2.0 * frac if frac <= 0.5 else 2.0 * (1.0 - frac)
                    fpos = (14.0 + 12.0 * u, 20.0)
                    tw = (chem.T_AMBIENT + 0.85,) * 4 if 500 <= t < 900 else (chem.T_AMBIENT,) * 4
                elif fam == "F3a_intermittent_flashing_80off":
                    fpos = (14.0 + 10.0 * frac, 20.0)
                    fstr = 0.88 if (t % 200) < 120 else 0.0
                elif fam == "F3b_intermittent_flashing_150off":
                    fpos = (14.0 + 10.0 * frac, 20.0)
                    fstr = 0.88 if (t % 300) < 150 else 0.0
                elif fam == "F3c_extreme_starvation_limit_260off":
                    fpos = (14.0 + 10.0 * frac, 20.0)
                    fstr = 0.88 if (t % 360) < 100 else 0.0
                elif fam == "F4_two_competing_nutrient_patches":
                    fpos = (14.0 + 10.0 * frac, 16.5)
                    fpos2 = (26.0 - 10.0 * frac, 23.5)
                    tw = (chem.T_AMBIENT + 0.80,) * 4 if 500 <= t < 900 else (chem.T_AMBIENT,) * 4
                elif fam == "F5_unpredictable_toxin_timing":
                    t1 = 220 + (s % 4) * 140
                    t2 = t1 + 380
                    tw = (chem.T_AMBIENT + 1.35,) * 4 if (t1 <= t < t1 + 200 or t2 <= t < t2 + 240) else (chem.T_AMBIENT,) * 4
                elif fam == "F6_spatially_heterogeneous_rough_medium":
                    tw = (chem.T_AMBIENT + 0.90,) * 4 if 450 <= t < 850 else (chem.T_AMBIENT,) * 4
                elif fam == "F7b_primed_W1_then_severe_W2_surge":
                    if 250 <= t < 500:
                        tw = (chem.T_AMBIENT + 0.55,) * 4
                    elif 700 <= t < 1100:
                        tw = (chem.T_AMBIENT + 1.85,) * 4
                elif fam == "F7c_unprimed_severe_W2_surge":
                    if 700 <= t < 1100:
                        tw = (chem.T_AMBIENT + 1.85,) * 4
                st, _ = chem.step_v3(
                    st, food_pos=fpos, food_pos_2=fpos2, food_strength=fstr,
                    t_walls=tw, diff_roughness=rough, k_rim=k_rim, k_disk=k_disk,
                )
            C = st["C_init"] + st["C_new"]
            M = st["M_init"] + st["M_new"]
            ff25 = topo.flood_fill_enclosure(C, M, st["T"], tau=0.25)
            ff30 = topo.flood_fill_enclosure(C, M, st["T"], tau=0.30)
            c_tot = float(C.sum().item())
            encl30 = float(ff30["enclosed_C_frac"])
            rows.append({
                "seed": s,
                "C_tot": round(c_tot, 4),
                "encl_tau25": round(float(ff25["enclosed_C_frac"]), 4),
                "encl_tau30": round(encl30, 4),
                "exterior_C_frac": round(float(ff30["exterior_C_frac"]), 6),
                "viable": (c_tot >= 12.0 and encl30 >= 0.80),
            })
        summary[fam] = {
            "n_viable": sum(1 for r in rows if r["viable"]),
            "n_seeds": len(rows),
            "median_C": round(statistics.median(r["C_tot"] for r in rows), 4),
            "median_encl_tau25": round(statistics.median(r["encl_tau25"] for r in rows), 4),
            "median_encl_tau30": round(statistics.median(r["encl_tau30"] for r in rows), 4),
            "median_ext": round(statistics.median(r["exterior_C_frac"] for r in rows), 6),
        }
    return {"audit_seeds": list(seeds), "summary_by_family": summary}


# ==============================================================================
# P10-09: Numerical Validity (dt, N, L, Stencils, Positivity, Material Balance, 3000-step)
# ==============================================================================
def run_p10_09_numerical_validity() -> dict[str, object]:
    t_phys = 48.0
    dt_res = {}
    for dt in (0.06, 0.03, 0.015):
        n_steps = int(round(t_phys / dt))
        st = chem.make_initial_state(20.0, 20.0)
        k_rim = chem.make_neighborhood_kernel("gaussian", 1.0)
        k_disk = chem.make_disk_kernel(2.2, 1.0)
        m0 = chem.total_conserved_mass(st)
        net_s = net_w = 0.0
        min_val = 0.0
        for _ in range(n_steps):
            st, fl = chem.step_v3(st, dt=dt, food_pos=(20.0, 20.0), enable_chemotaxis=False, k_rim=k_rim, k_disk=k_disk)
            net_s += fl["S_in_net"]
            net_w += fl["W_wall_out"]
            for k in ("S", "T", "C_init", "C_new", "M_init", "M_new", "V", "H", "W"):
                min_val = min(min_val, float(st[k].min().item()))
        m1 = chem.total_conserved_mass(st)
        C = st["C_init"] + st["C_new"]
        M = st["M_init"] + st["M_new"]
        ff = topo.flood_fill_enclosure(C, M, st["T"], tau=0.30)
        dt_res[f"dt_{dt:.3f}"] = {
            "C_mass": round(float(C.sum().item()), 4),
            "M_mass": round(float(M.sum().item()), 4),
            "enclosed_C_frac": round(float(ff["enclosed_C_frac"]), 4),
            "min_field_value": min_val,
            "open_material_balance_err": abs((m1 - m0) - (net_s - net_w)),
        }

    res_out = {}
    for n_grid in (32, 40, 60):
        dx = chem.L_PHYS_DEFAULT / n_grid
        dx2 = dx * dx
        st = chem.make_initial_state(20.0, 20.0, n=n_grid, L_phys=chem.L_PHYS_DEFAULT)
        k_rim = chem.make_neighborhood_kernel("gaussian", dx)
        k_disk = chem.make_disk_kernel(2.2, dx)
        for _ in range(800):
            st, _ = chem.step_v3(st, dt=0.06, L_phys=chem.L_PHYS_DEFAULT, food_pos=(20.0, 20.0), enable_chemotaxis=False, k_rim=k_rim, k_disk=k_disk)
        C = st["C_init"] + st["C_new"]
        M = st["M_init"] + st["M_new"]
        ff = topo.flood_fill_enclosure(C, M, st["T"], tau=0.30)
        res_out[f"N_{n_grid}"] = {
            "dx": round(dx, 4),
            "C_phys_mass": round(float(C.sum().item()) * dx2, 4),
            "M_phys_mass": round(float(M.sum().item()) * dx2, 4),
            "enclosed_C_frac": round(float(ff["enclosed_C_frac"]), 4),
            "T_in": round(float(ff["T_in"]), 5),
        }

    dom_out = {}
    for L_sz in (32, 40, 56):
        c_mid = L_sz / 2.0
        st = chem.make_initial_state(c_mid, c_mid, n=L_sz, L_phys=float(L_sz))
        k_rim = chem.make_neighborhood_kernel("gaussian", 1.0)
        k_disk = chem.make_disk_kernel(2.2, 1.0)
        for _ in range(800):
            st, _ = chem.step_v3(st, dt=0.06, L_phys=float(L_sz), food_pos=(c_mid, c_mid), enable_chemotaxis=False, k_rim=k_rim, k_disk=k_disk)
        C = st["C_init"] + st["C_new"]
        M = st["M_init"] + st["M_new"]
        ff = topo.flood_fill_enclosure(C, M, st["T"], tau=0.30)
        dom_out[f"L_{L_sz}"] = {
            "C_mass": round(float(C.sum().item()), 4),
            "M_mass": round(float(M.sum().item()), 4),
            "enclosed_C_frac": round(float(ff["enclosed_C_frac"]), 4),
            "T_in": round(float(ff["T_in"]), 5),
        }

    stencil_out = {}
    for st_name in ("gaussian", "moore_8", "von_neumann_4"):
        st = chem.make_initial_state(20.0, 20.0)
        k_rim = chem.make_neighborhood_kernel(st_name, 1.0)
        k_disk = chem.make_disk_kernel(2.2, 1.0)
        for _ in range(800):
            st, _ = chem.step_v3(st, dt=0.06, food_pos=(20.0, 20.0), enable_chemotaxis=False, stencil=st_name, k_rim=k_rim, k_disk=k_disk)
        C = st["C_init"] + st["C_new"]
        M = st["M_init"] + st["M_new"]
        ff = topo.flood_fill_enclosure(C, M, st["T"], tau=0.30)
        stencil_out[st_name] = {
            "C_mass": round(float(C.sum().item()), 4),
            "M_mass": round(float(M.sum().item()), 4),
            "enclosed_C_frac": round(float(ff["enclosed_C_frac"]), 4),
            "T_in": round(float(ff["T_in"]), 5),
        }

    st_long = chem.make_initial_state(20.0, 20.0)
    c0_l = float(st_long["C_init"].sum().item())
    m0_l = float(st_long["M_init"].sum().item())
    k_rim = chem.make_neighborhood_kernel("gaussian", 1.0)
    k_disk = chem.make_disk_kernel(2.2, 1.0)
    for _ in range(3000):
        st_long, _ = chem.step_v3(st_long, dt=0.06, food_pos=(20.0, 20.0), enable_chemotaxis=False, k_rim=k_rim, k_disk=k_disk)
    Cl = st_long["C_init"] + st_long["C_new"]
    Ml = st_long["M_init"] + st_long["M_new"]
    ffl = topo.flood_fill_enclosure(Cl, Ml, st_long["T"], tau=0.30)

    return {
        "time_step_convergence": dt_res,
        "spatial_resolution_convergence": res_out,
        "domain_size_sensitivity": dom_out,
        "stencil_sensitivity": stencil_out,
        "long_horizon_3000_steps": {
            "C_mass": round(float(Cl.sum().item()), 4),
            "M_mass": round(float(Ml.sum().item()), 4),
            "C_init_retained_frac": round(float(st_long["C_init"].sum().item()) / c0_l, 6),
            "M_init_retained_frac": round(float(st_long["M_init"].sum().item()) / m0_l, 6),
            "enclosed_C_frac": round(float(ffl["enclosed_C_frac"]), 4),
            "T_in": round(float(ffl["T_in"]), 5),
        },
    }


# ==============================================================================
# P10-10: Clean-Room Pure-NumPy Reference Solver Cross-Verification (< 1e-10 ALL 6 ARMS!)
# ==============================================================================
def run_p10_10_reference_solver() -> dict[str, object]:
    """Compare PyTorch vs clean-room pure-NumPy solver across all 5 calm arms + 600-step dynamic storm arm (unrounded float64)."""
    np_res = np_ref.run_reference_constitutive_closure(steps=1200)
    k_rim = chem.make_neighborhood_kernel("gaussian", 1.0)
    k_disk = chem.make_disk_kernel(2.2, 1.0)
    arms = {
        "intact": dict(enable_membrane_synth=True, membrane_blocks_T=True, enable_catalyst_regen=True, food_strength=0.88),
        "no_membrane_synth": dict(enable_membrane_synth=False, membrane_blocks_T=True, enable_catalyst_regen=True, food_strength=0.88),
        "permeable_membrane": dict(enable_membrane_synth=True, membrane_blocks_T=False, enable_catalyst_regen=True, food_strength=0.88),
        "no_catalyst_regen": dict(enable_membrane_synth=True, membrane_blocks_T=True, enable_catalyst_regen=False, food_strength=0.88),
        "starvation": dict(enable_membrane_synth=True, membrane_blocks_T=True, enable_catalyst_regen=True, food_strength=0.0),
    }
    diffs = {}
    for name, kw in arms.items():
        st = chem.make_initial_state(20.0, 20.0)
        for _ in range(1200):
            st, _ = chem.step_v3(st, food_pos=(20.0, 20.0), enable_chemotaxis=False, k_rim=k_rim, k_disk=k_disk, **kw)
        C = st["C_init"] + st["C_new"]
        M = st["M_init"] + st["M_new"]
        ff = topo.flood_fill_enclosure(C, M, st["T"], tau=0.30)
        diffs[name] = {
            "abs_diff_C": abs(float(C.sum().item()) - np_res[name]["C_tot"]),
            "abs_diff_M": abs(float(M.sum().item()) - np_res[name]["M_tot"]),
            "abs_diff_encl": abs(float(ff["enclosed_C_frac"]) - np_res[name]["enclosed_C_frac"]),
        }

    st_m = chem.make_initial_state(14.0, 20.0)
    for t in range(1, 601):
        frac = (t - 1) / 600.0
        tw = chem.T_AMBIENT + (1.20 if 250 <= t < 450 else 0.0)
        st_m, _ = chem.step_v3(
            st_m, food_pos=(14.0 + 7.5 * frac, 20.0), t_walls=(tw, tw, tw, tw),
            enable_chemotaxis=True, k_rim=k_rim, k_disk=k_disk,
        )
    Cm = st_m["C_init"] + st_m["C_new"]
    Mm = st_m["M_init"] + st_m["M_new"]
    ffm = topo.flood_fill_enclosure(Cm, Mm, st_m["T"], tau=0.30)
    diffs["dynamic_migrating_storm"] = {
        "abs_diff_C": abs(float(Cm.sum().item()) - np_res["dynamic_migrating_storm"]["C_tot"]),
        "abs_diff_M": abs(float(Mm.sum().item()) - np_res["dynamic_migrating_storm"]["M_tot"]),
        "abs_diff_encl": abs(float(ffm["enclosed_C_frac"]) - np_res["dynamic_migrating_storm"]["enclosed_C_frac"]),
    }

    max_diff = max(max(d.values()) for d in diffs.values())
    np_res_rounded = {
        arm: {k: round(v, 6) for k, v in vals.items()} for arm, vals in np_res.items()
    }
    return {
        "numpy_reference_results": np_res_rounded,
        "torch_vs_numpy_diffs": diffs,
        "max_abs_diff": max_diff,
        "agrees_within_1e_10": max_diff < 1e-10,
    }


def run_all_audit_experiments(audit_seeds: tuple[int, ...] = CONFIRMATORY_AUDIT_SEEDS) -> dict[str, object]:
    """Execute the complete P10-01 through P10-10 audit battery on strictly disjoint seeds."""
    return {
        "audit_seeds": list(audit_seeds),
        "p10_01_topology_controls": topo.run_synthetic_topology_controls(),
        "p10_02_factorial": run_p10_02_factorial(),
        "p10_03_lineage_and_origins": run_p10_03_lineage_and_origins(audit_seeds),
        "p10_04_common_state_wound": run_p10_04_common_state_wound(audit_seeds),
        "p10_05_mass_matched_interventions": run_p10_05_mass_matched_interventions(),
        "p10_06_memory_reductions": run_p10_06_memory_reductions(),
        "p10_07_motility_reductions": run_p10_07_motility_reductions(audit_seeds),
        "p10_08_env_generalization": run_p10_08_env_generalization(audit_seeds),
        "p10_09_numerical_validity": run_p10_09_numerical_validity(),
        "p10_10_reference_solver": run_p10_10_reference_solver(),
    }
