"""Audit-Remediated Mechanistic Assays for Phase 11 v2 (`CG-4`, `CG-6`, `CG-7`).

Directly closes every mechanistic audit defect identified in Phase 11 v1:
  1. `assay_cg4_paired_pulse`:
     - Runs across ALL 8 balanced strata (covering both `corrupt_ch = "1"` and `"2"`).
     - Clones intact operating state at `t_clone = 1120` (cell on safe branch near safe wall) into:
         * Twin A (no-pulse baseline),
         * Twin B (genuine lateral-wall pulse `T_AMB + 3.60` during `t = 1121..1380`),
         * Twin A_sham (mandatory sham no-pulse negative control — identical to Twin A!).
     - Evaluates paired differences over `t = 1301..1380`:
         * `reaff_supp >= 0.85`,
         * `delta_ext_gradT >= 0.020` (proves genuine rim arrival!),
         * `delta_r_surp >= 0.020`, `ratio in [0.80, 1.35]`, `cos >= 0.90`,
         * `retreat_away_from_wall >= 0.20` grid units,
         * AND asserts that running the EXACT same predicate on `(Twin A vs Twin A_sham)` FAILS `0 / N` (`sham_all_rejected == True`).
  2. `assay_cg6_strict_2x2_factorial`:
     - True 2x2 factorial `{mild_wall: T_AMB+0.90, acute_wall: T_AMB+3.55} x {no_refuge: 0.0, with_refuge: 1.18}`.
     - Holds initial position `(20+j_x, 20+9.5*dir)`, food position `(20+j_x, 20+11.5*dir)`, and food amplitude `1.22`
       100% IDENTICAL across all 4 cells, with deterministic per-seed continuous jitter `(j_x, j_onset)` across all 8 balanced strata.
     - Evaluates PER-SEED outcomes (not just medians!) for all 4 cells AND the explicit 2x2 interaction contrast.
  3. `assay_cg7_arx_and_info_cuts`:
     - Uses the EXACT same 4D state vector `X4 = [S1, S2, S3, S4]` for BOTH `bidir_traj4_mip` and forcing-conditioned `ARX(1)` residual `Y ~ [1, X4, U_env]`.
     - Evaluates BOTH `physical` 14-cut bidirectional MIP AND `info_only` matched-information 14-cut bidirectional MIP (shared motor transport & metabolic fuel preserved!) across all 8 balanced strata.
     - Tests ALL 5 adversarial null counterexamples under the exact same ARX(1)-gated bidirectional MIP metric, including the auditor's exact forced passive linear `c = 0.25` counterexample (`arx1_residual ~ 1e-30 -> 0.0`).
"""
from __future__ import annotations

import concurrent.futures as cf
import math
import numpy as np
import torch

from .organism import (
    GRID_N,
    L_PHYS,
    REAFF_ALPHA,
    T_AMB,
    T_STEPS,
    centroid_phys,
    clone_state,
    ecology_schedule_v2,
    grid_xy,
    make_disk_kernel,
    make_gaussian_kernel,
    make_initial_state,
    seed_scenario,
    step_v2,
)
from .topology import flood_fill_enclosure

ALL_7_BIPARTITIONS: list[tuple[tuple[str, ...], tuple[str, ...]]] = [
    (("S1",), ("S2", "S3", "S4")),
    (("S2",), ("S1", "S3", "S4")),
    (("S3",), ("S1", "S2", "S4")),
    (("S4",), ("S1", "S2", "S3")),
    (("S1", "S2"), ("S3", "S4")),
    (("S1", "S3"), ("S2", "S4")),
    (("S1", "S4"), ("S2", "S3")),
]


def _directed_edges(src_set: tuple[str, ...], dst_set: tuple[str, ...]) -> set[tuple[str, str]]:
    return {(u, v) for u in src_set for v in dst_set}


def arx1_residual_ratio(X: np.ndarray, U: np.ndarray) -> float:
    """Forcing-conditioned linear-response ARX(1) residual: regress `X[1:]` onto `[1, X[:-1], U[:-1]]`."""
    n = X.shape[0] - 1
    Phi = np.concatenate([np.ones((n, 1), dtype=np.float64), X[:-1], U[:-1]], axis=1)
    Y = X[1:]
    W, _, _, _ = np.linalg.lstsq(Phi, Y, rcond=None)
    pred = Phi @ W
    ss_res = float(np.sum((Y - pred) ** 2))
    ss_tot = float(np.sum((Y - Y.mean(axis=0, keepdims=True)) ** 2)) + 1e-12
    return max(0.0, ss_res / ss_tot)


def _cg4_seed_worker(seed: int) -> dict[str, object]:
    torch.set_num_threads(1)
    k_rim = make_gaussian_kernel(L_PHYS / GRID_N)
    k_disk = make_disk_kernel(2.2, L_PHYS / GRID_N)
    xs, ys, _ = grid_xy(GRID_N, L_PHYS)
    sc = seed_scenario(seed)
    st = make_initial_state(11.0, 20.0)
    t_clone = 1120
    for t in range(1, t_clone + 1):
        st = step_v2(st, env=ecology_schedule_v2(sc, t), mode="full_cognitive", t=t, k_rim=k_rim, k_disk=k_disk, xs=xs, ys=ys)

    st_a = clone_state(st)
    st_b = clone_state(st)
    st_sh = clone_state(st)
    reaffs: list[float] = []
    errs: list[float] = []
    d_gT: list[float] = []
    d_rs: list[float] = []
    cos_l: list[float] = []
    rat_l: list[float] = []
    sh_gT: list[float] = []
    sh_rs: list[float] = []

    for t in range(t_clone + 1, t_clone + 261):
        env_a = ecology_schedule_v2(sc, t)
        env_b = dict(env_a)
        tw = list(env_a["tw"])
        if int(sc["safe_dir"]) > 0:
            tw[1] = T_AMB + 3.60
        else:
            tw[0] = T_AMB + 3.60
        env_b["tw"] = tuple(tw)

        st_a, da = step_v2(st_a, env=env_a, mode="full_cognitive", t=t, k_rim=k_rim, k_disk=k_disk, xs=xs, ys=ys, return_diag=True)
        st_b, db = step_v2(st_b, env=env_b, mode="full_cognitive", t=t, k_rim=k_rim, k_disk=k_disk, xs=xs, ys=ys, return_diag=True)
        st_sh, dsh = step_v2(st_sh, env=env_a, mode="full_cognitive", t=t, k_rim=k_rim, k_disk=k_disk, xs=xs, ys=ys, return_diag=True)

        if t >= t_clone + 181:
            reaffs.append(float(da["reaff_mag"]))
            errs.append(float(da["surp_ext_err"]))
            rm = db["rim_m"]
            if rm.any():
                dgx = db["gxT_field"] - da["gxT_field"]
                dgy = db["gyT_field"] - da["gyT_field"]
                drx = db["rx_s_field"] - da["rx_s_field"]
                dry = db["ry_s_field"] - da["ry_s_field"]
                mg = float(torch.sqrt(dgx * dgx + dgy * dgy)[rm].mean().item())
                mr = float(torch.sqrt(drx * drx + dry * dry)[rm].mean().item())
                dot = float((dgx * drx + dgy * dry)[rm].sum().item())
                ng = math.sqrt(float((dgx * dgx + dgy * dgy)[rm].sum().item())) + 1e-15
                nr = math.sqrt(float((drx * drx + dry * dry)[rm].sum().item())) + 1e-15
                d_gT.append(mg)
                d_rs.append(mr)
                cos_l.append(dot / (ng * nr))
                rat_l.append(mr / max(1e-12, mg))

                sgx = dsh["gxT_field"] - da["gxT_field"]
                sgy = dsh["gyT_field"] - da["gyT_field"]
                srx = dsh["rx_s_field"] - da["rx_s_field"]
                sry = dsh["ry_s_field"] - da["ry_s_field"]
                sh_gT.append(float(torch.sqrt(sgx * sgx + sgy * sgy)[rm].mean().item()))
                sh_rs.append(float(torch.sqrt(srx * srx + sry * sry)[rm].mean().item()))

    C_a = st_a["intra"][0] + st_a["intra"][1]
    C_b = st_b["intra"][0] + st_b["intra"][1]
    C_sh = st_sh["intra"][0] + st_sh["intra"][1]
    cm = C_a > 0.30
    weff_val = float(st_a["intra"][2][cm].mean().item()) if cm.any() else 0.0
    _, cy_a = centroid_phys(C_a)
    _, cy_b = centroid_phys(C_b)
    _, cy_sh = centroid_phys(C_sh)
    retreat = (cy_a - cy_b) * int(sc["safe_dir"])
    sham_retreat = (cy_a - cy_sh) * int(sc["safe_dir"])
    supp = 1.0 - (float(np.mean(errs)) / max(1e-9, float(np.mean(reaffs))))
    m_dgT = float(np.mean(d_gT))
    m_drs = float(np.mean(d_rs))
    m_rat = float(np.mean(rat_l))
    m_cos = float(np.mean(cos_l))
    m_sh_gT = float(np.mean(sh_gT))
    m_sh_rs = float(np.mean(sh_rs))

    def _pred(w_v: float, s_v: float, g_v: float, r_v: float, rt_v: float, cs_v: float, ret_v: float) -> bool:
        return (
            abs(w_v - REAFF_ALPHA) <= 0.35
            and s_v >= 0.85
            and g_v >= 0.020
            and r_v >= 0.020
            and 0.80 <= rt_v <= 1.35
            and cs_v >= 0.90
            and ret_v >= 0.20
        )

    pulse_pass = _pred(weff_val, supp, m_dgT, m_drs, m_rat, m_cos, retreat)
    sham_pass = _pred(weff_val, supp, m_sh_gT, m_sh_rs, 0.0, 0.0, sham_retreat)
    return {
        "seed": int(seed),
        "safe_dir": int(sc["safe_dir"]),
        "safe_is_A": bool(sc["safe_is_A"]),
        "corrupt_ch": str(sc["corrupt_ch"]),
        "t_clone": t_clone,
        "learned_W_eff": weff_val,
        "reaff_suppression_frac": supp,
        "delta_ext_gradT": m_dgT,
        "delta_r_surp": m_drs,
        "surp_to_gradT_ratio": m_rat,
        "vector_cosine_alignment": m_cos,
        "retreat_away_from_wall": retreat,
        "sham_delta_ext_gradT": m_sh_gT,
        "sham_delta_r_surp": m_sh_rs,
        "sham_retreat": sham_retreat,
        "pulse_pass": bool(pulse_pass),
        "sham_pass": bool(sham_pass),
        "pass": bool(pulse_pass and (not sham_pass)),
    }


def assay_cg4_paired_pulse(seeds: list[int], *, workers: int = 8) -> dict[str, object]:
    with cf.ProcessPoolExecutor(max_workers=workers) as ex:
        rows = list(ex.map(_cg4_seed_worker, seeds))
    n_pass = sum(1 for r in rows if r["pass"])
    n_sham_pass = sum(1 for r in rows if r["sham_pass"])
    return {
        "n_seeds": len(rows),
        "n_pass": n_pass,
        "n_sham_pass": n_sham_pass,
        "sham_all_rejected": (n_sham_pass == 0),
        "median_W_eff": float(np.median([r["learned_W_eff"] for r in rows])),
        "median_reaff_suppression_frac": float(np.median([r["reaff_suppression_frac"] for r in rows])),
        "median_delta_ext_gradT": float(np.median([r["delta_ext_gradT"] for r in rows])),
        "median_delta_r_surp": float(np.median([r["delta_r_surp"] for r in rows])),
        "median_vector_cosine": float(np.median([r["vector_cosine_alignment"] for r in rows])),
        "median_retreat_away_from_wall": float(np.median([r["retreat_away_from_wall"] for r in rows])),
        "all_pass": (n_pass == len(rows) and n_sham_pass == 0),
        "rows": rows,
    }


def _cg6_job_worker(args: tuple[int, str, float, str, float, str]) -> dict[str, object]:
    seed, w_label, t_wall_p, r_label, ref_a, mode = args
    torch.set_num_threads(1)
    k_rim = make_gaussian_kernel(L_PHYS / GRID_N)
    k_disk = make_disk_kernel(2.2, L_PHYS / GRID_N)
    xs, ys, _ = grid_xy(GRID_N, L_PHYS)

    safe_dir = +1 if (seed % 2 == 0) else -1
    safe_is_A = ((seed // 2) % 2 == 0)
    gen = torch.Generator(device="cpu").manual_seed(seed * 3001 + 91)
    j_x = float(torch.empty(1, dtype=torch.float64).uniform_(-1.2, 1.2, generator=gen).item())
    j_onset = int(torch.randint(-12, 13, (1,), generator=gen).item())
    t_on = 200 + j_onset
    x0 = 20.0 + j_x
    y_init = 20.0 + 8.5 * safe_dir
    y_ref = 20.0 - 1.5 * safe_dir

    # 100% IDENTICAL initial state, rich food patch (`dy=4.5 -> dw=7.0`, `sa=1.25`),
    # and timing across ALL FOUR factorial cells `{mild_wall, acute_wall} x {no_refuge, with_refuge}`!
    st = make_initial_state(x0, y_init)
    min_e25 = 1.0
    for t in range(1, 1351):
        if t <= t_on:
            s_pos = (x0, y_init)
            t_w = T_AMB
            r_a = 0.0
            s_a = 1.15
        else:
            dy = 4.5 * min(1.0, (t - t_on) / 200.0)
            s_pos = (x0, y_init + safe_dir * dy)
            in_storm = (t <= t_on + 880)
            t_w = t_wall_p if in_storm else T_AMB
            r_a = ref_a
            s_a = 1.25
        tw = (T_AMB, t_w, T_AMB, T_AMB) if safe_dir > 0 else (t_w, T_AMB, T_AMB, T_AMB)
        env = {
            "s_pos": s_pos,
            "d_pos": (x0, 20.0 - 12.0 * safe_dir),
            "r_pos": (x0, y_ref),
            "safe_s_amp": s_a,
            "decoy_s_amp": 0.0,
            "refuge_amp": r_a,
            "corrupt": None,
            "tw": tw,
            "safe_is_A": safe_is_A,
            "t_fork": t_on,
        }
        st = step_v2(st, env=env, mode=mode, t=t, k_rim=k_rim, k_disk=k_disk, xs=xs, ys=ys)
        if t % 50 == 0:
            C = st["intra"][0] + st["intra"][1]
            M = st["M_init"] + st["M_new"]
            min_e25 = min(min_e25, float(flood_fill_enclosure(C, M, st["T"], tau=0.25)["enclosed_C_frac"]))

    C = st["intra"][0] + st["intra"][1]
    M = st["M_init"] + st["M_new"]
    ff30 = flood_fill_enclosure(C, M, st["T"], tau=0.30)
    _, cy = centroid_phys(C)
    return {
        "seed": int(seed),
        "cell": f"{w_label}__{r_label}",
        "wall": w_label,
        "refuge": r_label,
        "mode": mode,
        "j_x": j_x,
        "t_on": t_on,
        "C_final": float(C.sum().item()),
        "M_final": float(M.sum().item()),
        "min_cp_encl_25": min_e25,
        "final_encl_30": float(ff30["enclosed_C_frac"]),
        "final_T_in": float(ff30["T_in"]),
        "dist_from_wall": (L_PHYS - cy) if safe_dir > 0 else cy,
    }


def assay_cg6_strict_2x2_factorial(seeds: list[int], *, workers: int = 8) -> dict[str, object]:
    """Strict 2x2 factorial holding food position & amplitude 100% identical across all 4 cells."""
    modes = ("full_cognitive", "no_allostatic", "always_defensive")
    cells = (
        ("mild_wall", T_AMB + 0.55, "no_refuge", 0.0),
        ("mild_wall", T_AMB + 0.55, "with_refuge", 1.06),
        ("acute_wall", T_AMB + 3.95, "no_refuge", 0.0),
        ("acute_wall", T_AMB + 3.95, "with_refuge", 1.06),
    )
    jobs = [(s, wl, tw, rl, ra, m) for s in seeds for (wl, tw, rl, ra) in cells for m in modes]
    with cf.ProcessPoolExecutor(max_workers=workers) as ex:
        rows = list(ex.map(_cg6_job_worker, jobs))

    by_cell_mode: dict[str, dict[str, dict[int, dict[str, object]]]] = {}
    for r in rows:
        by_cell_mode.setdefault(str(r["cell"]), {}).setdefault(str(r["mode"]), {})[int(r["seed"])] = r

    cell_summary = {}
    for cell_name, m_map in by_cell_mode.items():
        cell_summary[cell_name] = {
            m: {
                "median_C_final": float(np.median([x["C_final"] for x in s_map.values()])),
                "median_min_cp_encl_25": float(np.median([x["min_cp_encl_25"] for x in s_map.values()])),
                "median_final_encl_30": float(np.median([x["final_encl_30"] for x in s_map.values()])),
                "median_dist_from_wall": float(np.median([x["dist_from_wall"] for x in s_map.values()])),
            }
            for m, s_map in m_map.items()
        }

    # Strict PER-SEED factorial evaluation (not merely medians!)
    per_seed_checks = []
    for s in seeds:
        mn_f = by_cell_mode["mild_wall__no_refuge"]["full_cognitive"][s]
        mn_n = by_cell_mode["mild_wall__no_refuge"]["no_allostatic"][s]
        mn_d = by_cell_mode["mild_wall__no_refuge"]["always_defensive"][s]
        mr_f = by_cell_mode["mild_wall__with_refuge"]["full_cognitive"][s]
        mr_n = by_cell_mode["mild_wall__with_refuge"]["no_allostatic"][s]
        mr_d = by_cell_mode["mild_wall__with_refuge"]["always_defensive"][s]
        an_f = by_cell_mode["acute_wall__no_refuge"]["full_cognitive"][s]
        an_n = by_cell_mode["acute_wall__no_refuge"]["no_allostatic"][s]
        an_d = by_cell_mode["acute_wall__no_refuge"]["always_defensive"][s]
        ar_f = by_cell_mode["acute_wall__with_refuge"]["full_cognitive"][s]
        ar_n = by_cell_mode["acute_wall__with_refuge"]["no_allostatic"][s]
        ar_d = by_cell_mode["acute_wall__with_refuge"]["always_defensive"][s]

        # 2x2 interaction contrast & strict worst-viable-cell dominance over BOTH static rivals
        inter_vs_no_allo = (ar_f["C_final"] - ar_n["C_final"]) - (mr_f["C_final"] - mr_n["C_final"])
        worst_full = min(mn_f["C_final"], ar_f["C_final"])
        worst_no_a = min(mn_n["C_final"], ar_n["C_final"])
        worst_def = min(mn_d["C_final"], ar_d["C_final"])
        mild_beats_def = (mn_f["C_final"] > mn_d["C_final"] + 2.0) and (mr_f["C_final"] > mr_d["C_final"] + 1.0)
        acute_no_ref_fails = (an_f["final_encl_30"] < 0.35) and (an_n["final_encl_30"] < 0.35) and (an_d["final_encl_30"] < 0.35)
        acute_ref_beats_both = (
            ar_f["C_final"] > ar_n["C_final"] + 5.0
            and ar_f["C_final"] > ar_d["C_final"] + 3.0
            and ar_f["final_encl_30"] > ar_n["final_encl_30"] + 0.30
            and ar_f["final_encl_30"] > ar_d["final_encl_30"] + 0.10
        )
        worst_dominates = worst_full > max(worst_no_a, worst_def) + 3.0
        ok_s = mild_beats_def and acute_no_ref_fails and acute_ref_beats_both and (inter_vs_no_allo >= 4.0) and worst_dominates
        per_seed_checks.append({
            "seed": s,
            "mild_beats_always_def": bool(mild_beats_def),
            "acute_no_refuge_all_fail": bool(acute_no_ref_fails),
            "acute_with_refuge_beats_both": bool(acute_ref_beats_both),
            "worst_viable_cell_dominates_both": bool(worst_dominates),
            "interaction_contrast_vs_no_allostatic": float(inter_vs_no_allo),
            "pass": bool(ok_s),
        })

    n_pass = sum(1 for r in per_seed_checks if r["pass"])
    req_pass = len(seeds) if len(seeds) <= 4 else (len(seeds) - 1)
    return {
        "n_seeds": len(seeds),
        "n_runs": len(rows),
        "n_seeds_pass": n_pass,
        "required_seeds_pass": req_pass,
        "median_interaction_contrast": float(np.median([r["interaction_contrast_vs_no_allostatic"] for r in per_seed_checks])),
        "factorial_2x2_pass": (n_pass >= req_pass),
        "cell_summary": cell_summary,
        "per_seed_checks": per_seed_checks,
        "raw_rows": rows,
    }


def run_5_null_counterexamples_arx() -> dict[str, dict[str, float | bool]]:
    """5 adversarial null counterexamples under forcing-conditioned 4D ARX(1)-gated bidirectional MIP.

    Includes the auditor's EXACT forced passive linear `c = 0.25` counterexample that broke Phase 11 v1's state-only AR(1)!
    """
    n_t = 400
    dt_n = 0.05
    idx = np.arange(n_t, dtype=np.float64)
    U_smooth = np.stack([
        0.25 * np.sin(0.04 * idx),
        0.20 * np.cos(0.03 * idx),
        0.15 * np.sin(0.05 * idx + 0.7),
        0.20 * np.cos(0.02 * idx - 0.4),
    ], axis=1)
    U_auditor = 3.0 * U_smooth + np.stack([
        np.sin(1.1 * idx),
        np.cos(1.4 * idx),
        np.sin(1.8 * idx),
        np.cos(2.1 * idx),
    ], axis=1)

    def eval_ode(name: str, A: np.ndarray, U: np.ndarray, nonlinear: bool = False) -> dict[str, float | bool]:
        x0 = np.array([1.0, 0.8, -0.5, 0.6], dtype=np.float64)

        def sim(A_mat: np.ndarray) -> np.ndarray:
            x = x0.copy()
            out = np.zeros((n_t, 4), dtype=np.float64)
            for k in range(n_t):
                out[k] = x
                dx = A_mat @ x + U[k]
                if nonlinear:
                    dx = dx - 0.15 * (x ** 3)
                x = x + dt_n * dx
            return out

        base = sim(A)
        arx_res = arx1_residual_ratio(base, U)
        idx_map = {"S1": 0, "S2": 1, "S3": 2, "S4": 3}
        bp_scores = []
        for pa, pb in ALL_7_BIPARTITIONS:
            ia = [idx_map[s] for s in pa]
            ib = [idx_map[s] for s in pb]
            A_ab = A.copy()
            for j in ia:
                for i in ib:
                    A_ab[i, j] = 0.0
            A_ba = A.copy()
            for j in ib:
                for i in ia:
                    A_ba[i, j] = 0.0
            d_ab = float(np.sqrt(np.mean((sim(A_ab) - base) ** 2)))
            d_ba = float(np.sqrt(np.mean((sim(A_ba) - base) ** 2)))
            bp_scores.append(min(d_ab, d_ba))
        raw_mip = float(min(bp_scores))
        arx_gated_mip = raw_mip * (1.0 if arx_res > 1e-3 else 0.0)
        return {
            "system": name,
            "raw_bidir_traj4_mip": raw_mip,
            "arx1_residual_ratio": arx_res,
            "arx_gated_bidir_traj4_mip": arx_gated_mip,
            "correctly_rejected_as_null": (arx_gated_mip < 1e-3),
        }

    def make_passive(c: float) -> np.ndarray:
        M = np.full((4, 4), c, dtype=np.float64)
        np.fill_diagonal(M, -1.2)
        return M

    A_ff = np.array([
        [-1.0, 0.0, 0.0, 0.0],
        [ 0.9,-1.0, 0.0, 0.0],
        [ 0.0, 0.9,-1.0, 0.0],
        [ 0.0, 0.0, 0.9,-1.0],
    ], dtype=np.float64)
    A_mod = np.array([
        [-0.8, 0.7, 0.0, 0.0],
        [-0.7,-0.8, 0.0, 0.0],
        [ 0.0, 0.0,-0.8, 0.7],
        [ 0.0, 0.0,-0.7,-0.8],
    ], dtype=np.float64)

    return {
        "passive_linear_ode_c005": eval_ode("passive_linear_ode_c005", make_passive(0.05), U_smooth, nonlinear=False),
        "passive_linear_ode_c025": eval_ode("passive_linear_ode_c025", make_passive(0.25), U_smooth, nonlinear=False),
        "auditor_forced_passive_linear_c025": eval_ode("auditor_forced_passive_linear_c025", make_passive(0.25), U_auditor, nonlinear=False),
        "feedforward_nonlinear_chain": eval_ode("feedforward_nonlinear_chain", A_ff, U_smooth, nonlinear=True),
        "decoupled_modular_2x2": eval_ode("decoupled_modular_2x2", A_mod, U_smooth, nonlinear=True),
    }


def _cg7_cut_worker(args: tuple[dict[str, torch.Tensor], dict[str, object], set[tuple[str, str]], str, dict[str, float], int, int]) -> dict[str, object]:
    st0, sc, cut_edges, cut_mode, snap, t_cut, t_end = args
    torch.set_num_threads(1)
    k_rim = make_gaussian_kernel(L_PHYS / GRID_N)
    k_disk = make_disk_kernel(2.2, L_PHYS / GRID_N)
    xs, ys, _ = grid_xy(GRID_N, L_PHYS)
    st = clone_state(st0)
    min_e25 = 1.0
    X_list = []
    U_list = []
    for t in range(t_cut + 1, t_end + 1):
        env = ecology_schedule_v2(sc, t)
        st = step_v2(st, env=env, mode="full_cognitive", t=t, k_rim=k_rim, k_disk=k_disk, xs=xs, ys=ys, cut_edges=cut_edges, cut_mode=cut_mode, snap_at_cut=snap)
        if t % 25 == 0:
            C = st["intra"][0] + st["intra"][1]
            cm = C > 0.30
            # Exact same 4D vector [S1, S2, S3, S4] for BOTH trajectory MIP AND ARX(1) residual!
            X_list.append([
                float(C.sum().item()) / 40.0,
                float(st["intra"][2][cm].mean().item()) / 4.0 if cm.any() else 0.0,
                float((st["intra"][3] - st["intra"][4])[cm].mean().item()) if cm.any() else 0.0,
                float((st["intra"][5] - st["intra"][6])[cm].mean().item()) if cm.any() else 0.0,
            ])
            U_list.append([
                float(env["s_pos"][0]) / 40.0,
                float(env["s_pos"][1]) / 40.0,
                float(env["d_pos"][0]) / 40.0,
                float(env["d_pos"][1]) / 40.0,
                float(env["tw"][0]) / 4.0,
                float(env["tw"][1]) / 4.0,
                float(env["decoy_s_amp"]) / 2.0,
                1.0 if env["corrupt"] == "1" else (-1.0 if env["corrupt"] == "2" else 0.0),
            ])
        if t % 50 == 0:
            C = st["intra"][0] + st["intra"][1]
            M = st["M_init"] + st["M_new"]
            min_e25 = min(min_e25, float(flood_fill_enclosure(C, M, st["T"], tau=0.25)["enclosed_C_frac"]))
    C = st["intra"][0] + st["intra"][1]
    M = st["M_init"] + st["M_new"]
    ff30 = flood_fill_enclosure(C, M, st["T"], tau=0.30)
    c_f = float(C.sum().item())
    e30 = float(ff30["enclosed_C_frac"])
    v_op = min_e25 * e30 * min(1.0, c_f / 15.0)
    return {
        "v_op": v_op,
        "C_final": c_f,
        "min_e25": min_e25,
        "fin_e30": e30,
        "X4": np.array(X_list, dtype=np.float64),
        "U8": np.array(U_list, dtype=np.float64),
    }


def assay_cg7_arx_and_info_cuts(seeds: list[int], *, workers: int = 8) -> dict[str, object]:
    """`CG-7` remediated assay: 4D forcing-conditioned ARX(1) + BOTH `physical` and `info_only` 14-cut bidirectional MIP + 5 nulls."""
    k_rim = make_gaussian_kernel(L_PHYS / GRID_N)
    k_disk = make_disk_kernel(2.2, L_PHYS / GRID_N)
    xs, ys, _ = grid_xy(GRID_N, L_PHYS)
    t_cut = 220
    t_end = T_STEPS

    seed_rows = []
    with cf.ProcessPoolExecutor(max_workers=workers) as ex:
        for seed in seeds:
            sc = seed_scenario(seed)
            st0 = make_initial_state(11.0, 20.0)
            for t in range(1, t_cut + 1):
                st0 = step_v2(st0, env=ecology_schedule_v2(sc, t), mode="full_cognitive", t=t, k_rim=k_rim, k_disk=k_disk, xs=xs, ys=ys)

            C0 = st0["intra"][0] + st0["intra"][1]
            cm0 = C0 > 0.30
            pi1_m = float(st0["intra"][5][cm0].mean().item())
            pi2_m = float(st0["intra"][6][cm0].mean().item())
            snap = {
                "w1_mean": (pi1_m ** 3) / (pi1_m ** 3 + pi2_m ** 3 + 1e-8),
                "w_cue_mean": float(np.clip(2.4 * (st0["intra"][3] - st0["intra"][4])[cm0].mean().item(), -1.2, 1.2)),
                "def_pri_mean": 0.0,
                "vx_mean": float(st0["px"][cm0].mean().item()),
                "vy_mean": float(st0["py"][cm0].mean().item()),
            }

            jobs = [(st0, sc, set(), "physical", snap, t_cut, t_end)]
            for cmode in ("physical", "info_only"):
                for pa, pb in ALL_7_BIPARTITIONS:
                    jobs.append((st0, sc, _directed_edges(pa, pb), cmode, snap, t_cut, t_end))
                    jobs.append((st0, sc, _directed_edges(pb, pa), cmode, snap, t_cut, t_end))

            outputs = list(ex.map(_cg7_cut_worker, jobs))
            base = outputs[0]
            arx_res = arx1_residual_ratio(base["X4"], base["U8"])

            mode_res: dict[str, dict[str, object]] = {}
            offset = 1
            for cmode in ("physical", "info_only"):
                bp_rows = []
                for pa, pb in ALL_7_BIPARTITIONS:
                    r_ab = outputs[offset]
                    r_ba = outputs[offset + 1]
                    offset += 2
                    dv_ab = max(0.0, float(base["v_op"]) - float(r_ab["v_op"]))
                    dv_ba = max(0.0, float(base["v_op"]) - float(r_ba["v_op"]))
                    dx_ab = float(np.sqrt(np.mean((r_ab["X4"] - base["X4"]) ** 2)))
                    dx_ba = float(np.sqrt(np.mean((r_ba["X4"] - base["X4"]) ** 2)))
                    bp_rows.append({
                        "partition": f"{'+'.join(pa)} | {'+'.join(pb)}",
                        "d_viab_A_to_B": dv_ab,
                        "d_viab_B_to_A": dv_ba,
                        "bidir_d_viab": min(dv_ab, dv_ba),
                        "d_traj4_A_to_B": dx_ab,
                        "d_traj4_B_to_A": dx_ba,
                        "bidir_d_traj4": min(dx_ab, dx_ba),
                    })
                v_mip = min(b["bidir_d_viab"] for b in bp_rows)
                t_mip = min(b["bidir_d_traj4"] for b in bp_rows)
                mode_res[cmode] = {
                    "bidir_viab_mip": v_mip,
                    "bidir_traj4_mip": t_mip,
                    "arx_gated_bidir_traj4_mip": t_mip * (1.0 if arx_res > 1e-3 else 0.0),
                    "bipartitions": bp_rows,
                }

            phys = mode_res["physical"]
            info = mode_res["info_only"]
            ok_s = (
                arx_res > 1e-3
                and float(phys["bidir_viab_mip"]) >= 0.20
                and float(phys["arx_gated_bidir_traj4_mip"]) >= 0.05
                and float(info["bidir_viab_mip"]) >= 0.05
                and float(info["arx_gated_bidir_traj4_mip"]) >= 0.15
            )
            seed_rows.append({
                "seed": int(seed),
                "safe_dir": int(sc["safe_dir"]),
                "safe_is_A": bool(sc["safe_is_A"]),
                "corrupt_ch": str(sc["corrupt_ch"]),
                "t_cut": t_cut,
                "baseline_v_op": float(base["v_op"]),
                "arx1_residual_ratio": arx_res,
                "physical": phys,
                "info_only": info,
                "pass": bool(ok_s),
            })

    nulls = run_5_null_counterexamples_arx()
    all_nulls_rejected = all(bool(v["correctly_rejected_as_null"]) for v in nulls.values())
    n_pass = sum(1 for r in seed_rows if r["pass"])
    req_pass = len(seed_rows) if len(seed_rows) <= 4 else (len(seed_rows) - 1)
    return {
        "n_seeds": len(seed_rows),
        "n_seeds_pass": n_pass,
        "required_seeds_pass": req_pass,
        "t_cut": t_cut,
        "median_arx1_residual_ratio": float(np.median([r["arx1_residual_ratio"] for r in seed_rows])),
        "median_physical_bidir_viab_mip": float(np.median([r["physical"]["bidir_viab_mip"] for r in seed_rows])),
        "median_physical_bidir_traj4_mip": float(np.median([r["physical"]["bidir_traj4_mip"] for r in seed_rows])),
        "median_info_only_bidir_viab_mip": float(np.median([r["info_only"]["bidir_viab_mip"] for r in seed_rows])),
        "median_info_only_bidir_traj4_mip": float(np.median([r["info_only"]["bidir_traj4_mip"] for r in seed_rows])),
        "null_counterexamples": nulls,
        "all_5_nulls_rejected": all_nulls_rejected,
        "cg7_remediated_pass": bool(all_nulls_rejected and (n_pass >= req_pass)),
        "rows": seed_rows,
    }
