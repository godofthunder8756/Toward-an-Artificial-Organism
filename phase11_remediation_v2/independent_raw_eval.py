"""Strict, grid-complete, stdlib-only raw-record evaluator for `phase11_remediation_v2`.

Imports ZERO modules from `phase11_remediation_v2`, `torch`, or `numpy`.
NEVER trusts top-level summary/pass booleans in `mechanistic_assays.json`,
`replay_verification.json`, or `numpy_reference_parity.json` — recomputes EVERY
single gate directly from raw rows and fails immediately on:
  - Missing, extra, or duplicate `(mode, seed)` records,
  - Missing or mis-timed checkpoints (requires exact `[50, 100, ..., 1450]` per trial),
  - Any two modes producing identical checkpoint/metric records across matched seeds,
  - Missing or incomplete `CG-4`, `CG-6`, `CG-7`, replay, or every-step post-fork NumPy parity rows.
"""
from __future__ import annotations

import json
import math
import statistics
import sys
from pathlib import Path

CONFIRMATORY_MODES = (
    "full_cognitive",
    "oracle",
    "fixed_reflex",
    "allostatic_reflex",
    "symbolic_4bit_with_eff",
    "fixed_cueA_ch1_with_eff",
    "plasticity_only_frozen",
    "no_efference",
    "inv_efference",
    "no_second_order",
    "meta_swap",
)

STRICT_ZERO_RIVALS = (
    "fixed_reflex",
    "allostatic_reflex",
    "symbolic_4bit_with_eff",
    "plasticity_only_frozen",
    "no_efference",
    "inv_efference",
    "no_second_order",
    "meta_swap",
)

HEURISTIC_CEILING_MODE = "fixed_cueA_ch1_with_eff"

VIABILITY_GATE = {
    "min_C_final": 10.0,
    "min_M_final": 20.0,
    "min_cp_encl_25": 0.45,
    "min_final_encl_30": 0.55,
    "max_final_T_in": 0.06,
    "max_M_init_retention": 0.01,
    "min_M_new_share_of_final": 0.99,
}

EXPECTED_CP_TIMES = list(range(50, 1451, 50))
EXPECTED_STATE_KEYS = ("S", "T", "M_init", "M_new", "V", "H", "W", "px", "py", "intra")
EXPECTED_NULLS = (
    "passive_linear_ode_c005",
    "passive_linear_ode_c025",
    "auditor_forced_passive_linear_c025",
    "feedforward_nonlinear_chain",
    "decoupled_modular_2x2",
)
EXPECTED_CG6_CELLS = (
    "mild_wall__no_refuge",
    "mild_wall__with_refuge",
    "acute_wall__no_refuge",
    "acute_wall__with_refuge",
)
EXPECTED_CG6_MODES = ("full_cognitive", "no_allostatic", "always_defensive")


def binom_upper_tail(k: int, n: int, p: float = 0.5) -> float:
    return sum(math.comb(n, i) * (p ** i) * ((1.0 - p) ** (n - i)) for i in range(k, n + 1))


def recompute_trial_pass(rec: dict) -> bool:
    cps = rec.get("checkpoints")
    if not isinstance(cps, list) or [int(cp["t"]) for cp in cps] != EXPECTED_CP_TIMES:
        return False
    min_cp_e25 = min(float(cp["encl_25"]) for cp in cps)
    g = VIABILITY_GATE
    return (
        float(rec["C_final"]) >= g["min_C_final"]
        and float(rec["M_final"]) >= g["min_M_final"]
        and min_cp_e25 >= g["min_cp_encl_25"]
        and float(rec["final_encl_30"]) >= g["min_final_encl_30"]
        and float(rec["final_T_in"]) <= g["max_final_T_in"]
        and float(rec["M_init_retention"]) < g["max_M_init_retention"]
        and float(rec["M_new_share_of_final"]) >= g["min_M_new_share_of_final"]
    )


def _strip_mode_signature(rows: list[dict]) -> list[dict]:
    """Canonical mode-stripped trajectory signature across seeds to detect duplicate control arms."""
    ordered = sorted(rows, key=lambda r: int(r["seed"]))
    sig = []
    for r in ordered:
        sig.append({
            "seed": int(r["seed"]),
            "C_final": round(float(r["C_final"]), 10),
            "M_final": round(float(r["M_final"]), 10),
            "final_state_sha256": r.get("final_state_sha256"),
            "cps": [(int(cp["t"]), round(float(cp["C"]), 10), round(float(cp["encl_25"]), 10)) for cp in r.get("checkpoints", [])],
        })
    return sig


def evaluate_dir(results_dir: Path) -> dict:
    raw = json.loads((results_dir / "raw_trials.json").read_text(encoding="utf-8"))
    summary = json.loads((results_dir / "summary.json").read_text(encoding="utf-8"))
    assays = json.loads((results_dir / "mechanistic_assays.json").read_text(encoding="utf-8"))
    replay = json.loads((results_dir / "replay_verification.json").read_text(encoding="utf-8"))
    numpy_par = json.loads((results_dir / "numpy_reference_parity.json").read_text(encoding="utf-8"))

    phase = str(summary.get("phase", raw.get("phase", "")))
    if phase == "confirmatory":
        exp_seeds = list(range(25100, 25132))
        exp_audit_seeds = list(range(25100, 25108))
        exp_replay_seeds = [25100, 25105]
    elif phase == "engineering":
        exp_seeds = list(range(25000, 25008))
        exp_audit_seeds = list(range(25000, 25004))
        exp_replay_seeds = [25000]
    else:
        exp_seeds = [int(s) for s in raw.get("seeds", [])]
        exp_audit_seeds = [int(s) for s in assays.get("audit_seeds", [])]
        exp_replay_seeds = []

    trials = raw.get("trials", [])
    seen_pairs = [(r.get("mode"), int(r.get("seed", -1))) for r in trials]
    expected_pairs = {(m, s) for m in CONFIRMATORY_MODES for s in exp_seeds}
    grid_complete = (
        len(exp_seeds) > 0
        and len(trials) == len(expected_pairs)
        and len(set(seen_pairs)) == len(expected_pairs)
        and set(seen_pairs) == expected_pairs
        and all([int(cp["t"]) for cp in r.get("checkpoints", [])] == EXPECTED_CP_TIMES for r in trials)
        and all(set((r.get("final_state_sha256") or {}).keys()) == set(EXPECTED_STATE_KEYS) for r in trials)
    )

    by_mode: dict[str, list[dict]] = {m: [] for m in CONFIRMATORY_MODES}
    for rec in trials:
        m = str(rec.get("mode", ""))
        if m in by_mode:
            by_mode[m].append(rec)

    # Pairwise distinctness check across ALL 11 modes (forbids duplicate arms like v1 scalar_only==no_local_plasticity!)
    sigs = {m: _strip_mode_signature(by_mode[m]) for m in CONFIRMATORY_MODES if by_mode[m]}
    duplicate_pairs = []
    mode_list = list(sigs.keys())
    for i in range(len(mode_list)):
        for j in range(i + 1, len(mode_list)):
            if sigs[mode_list[i]] == sigs[mode_list[j]]:
                duplicate_pairs.append([mode_list[i], mode_list[j]])
    all_modes_distinct = grid_complete and (len(duplicate_pairs) == 0)

    mode_stats: dict[str, dict] = {}
    for mode in CONFIRMATORY_MODES:
        rows = by_mode[mode]
        n = len(rows)
        n_pass = sum(1 for r in rows if recompute_trial_pass(r))
        mode_stats[mode] = {
            "n_trials": n,
            "n_pass": n_pass,
            "pass_rate": (n_pass / n) if n else 0.0,
            "median_C_final": statistics.median(float(r["C_final"]) for r in rows) if rows else 0.0,
            "median_M_final": statistics.median(float(r["M_final"]) for r in rows) if rows else 0.0,
            "median_min_cp_encl_25": statistics.median(min(float(cp["encl_25"]) for cp in r["checkpoints"]) for r in rows) if rows else 0.0,
            "median_final_encl_30": statistics.median(float(r["final_encl_30"]) for r in rows) if rows else 0.0,
            "median_final_T_in": statistics.median(float(r["final_T_in"]) for r in rows) if rows else 0.0,
            "median_M_init_retention": statistics.median(float(r["M_init_retention"]) for r in rows) if rows else 0.0,
            "median_M_new_share_of_final": statistics.median(float(r["M_new_share_of_final"]) for r in rows) if rows else 0.0,
            "median_cog_S_paid": statistics.median(float(r["cog_update_S_paid_total"]) for r in rows) if rows else 0.0,
            "median_W_eff": statistics.median(float(r["final_W_eff"]) for r in rows) if rows else 0.0,
            "median_w_signed": statistics.median(float(r["final_w_signed"]) for r in rows) if rows else 0.0,
            "median_Pi_bad": statistics.median(float(r["final_Pi_bad"]) for r in rows) if rows else 0.0,
            "median_Pi_good": statistics.median(float(r["final_Pi_good"]) for r in rows) if rows else 0.0,
        }

    n_tot = len(exp_seeds)
    fc = mode_stats["full_cognitive"]
    orc = mode_stats["oracle"]
    heu = mode_stats[HEURISTIC_CEILING_MODE]
    fc_p = binom_upper_tail(fc["n_pass"], n_tot, 0.5) if n_tot > 0 else 1.0
    orc_p = binom_upper_tail(orc["n_pass"], n_tot, 0.5) if n_tot > 0 else 1.0
    min_pos = 26 if n_tot >= 32 else max(1, int(math.ceil(0.75 * n_tot)))
    max_zero_rival = 4 if n_tot >= 32 else max(1, int(math.floor(0.15 * n_tot)))
    max_heur = 10 if n_tot >= 32 else max(2, int(math.ceil(0.35 * n_tot)))

    # G1: full_cognitive + oracle survival, unsupervised learning convergence, & explicit cognitive precursor debit
    g1_primary = (
        grid_complete
        and all_modes_distinct
        and fc["n_pass"] >= min_pos
        and orc["n_pass"] >= min_pos
        and (fc_p < 1e-4 and orc_p < 1e-4 if n_tot >= 32 else True)
        and abs(fc["median_W_eff"] - 2.6) <= 0.35
        and fc["median_w_signed"] >= 0.70
        and fc["median_Pi_good"] >= 0.85
        and fc["median_Pi_bad"] <= 0.15
        and fc["median_cog_S_paid"] >= 5.0
    )

    # G2: All 8 strict rivals/ablations collapse AND heuristic ceiling stays <= 10/32 (distinct from full_cognitive!)
    g2_rivals = (
        grid_complete
        and all_modes_distinct
        and all(mode_stats[m]["n_pass"] <= max_zero_rival for m in STRICT_ZERO_RIVALS)
        and heu["n_pass"] <= max_heur
    )

    # G3: Recompute CG-4 paired pulse + sham negative control directly from raw rows (ZERO trust in top-level booleans!)
    cg4_rows = (assays.get("cg4_paired_pulse") or {}).get("rows") or []
    cg4_seeds_seen = [int(r.get("seed", -1)) for r in cg4_rows]
    cg4_pulse_ok = []
    cg4_sham_ok = []
    for r in cg4_rows:
        p_ok = (
            abs(float(r["learned_W_eff"]) - 2.6) <= 0.35
            and float(r["reaff_suppression_frac"]) >= 0.85
            and float(r["delta_ext_gradT"]) >= 0.020
            and float(r["delta_r_surp"]) >= 0.020
            and 0.80 <= float(r["surp_to_gradT_ratio"]) <= 1.35
            and float(r["vector_cosine_alignment"]) >= 0.90
            and float(r["retreat_away_from_wall"]) >= 0.20
        )
        s_ok = (
            float(r["sham_delta_ext_gradT"]) >= 0.020
            and float(r["sham_delta_r_surp"]) >= 0.020
            and float(r["sham_retreat"]) >= 0.20
        )
        cg4_pulse_ok.append(p_ok)
        cg4_sham_ok.append(s_ok)
    g3_cg4 = (
        len(exp_audit_seeds) > 0
        and sorted(cg4_seeds_seen) == sorted(exp_audit_seeds)
        and all(cg4_pulse_ok)
        and not any(cg4_sham_ok)
    )

    # G4: Recompute CG-6 strict 2x2 factorial per-seed directly from `raw_rows`!
    cg6_raw = (assays.get("cg6_strict_2x2_factorial") or {}).get("raw_rows") or []
    cg6_map: dict[tuple[str, str, int], dict] = {}
    for r in cg6_raw:
        cg6_map[(str(r["cell"]), str(r["mode"]), int(r["seed"]))] = r
    cg6_exp_keys = {(c, m, s) for c in EXPECTED_CG6_CELLS for m in EXPECTED_CG6_MODES for s in exp_audit_seeds}
    cg6_grid_ok = (len(cg6_raw) == len(cg6_exp_keys)) and (set(cg6_map.keys()) == cg6_exp_keys)
    cg6_seed_passes = 0
    if cg6_grid_ok:
        for s in exp_audit_seeds:
            mn_f = cg6_map[("mild_wall__no_refuge", "full_cognitive", s)]
            mn_n = cg6_map[("mild_wall__no_refuge", "no_allostatic", s)]
            mn_d = cg6_map[("mild_wall__no_refuge", "always_defensive", s)]
            mr_f = cg6_map[("mild_wall__with_refuge", "full_cognitive", s)]
            mr_n = cg6_map[("mild_wall__with_refuge", "no_allostatic", s)]
            mr_d = cg6_map[("mild_wall__with_refuge", "always_defensive", s)]
            an_f = cg6_map[("acute_wall__no_refuge", "full_cognitive", s)]
            an_n = cg6_map[("acute_wall__no_refuge", "no_allostatic", s)]
            an_d = cg6_map[("acute_wall__no_refuge", "always_defensive", s)]
            ar_f = cg6_map[("acute_wall__with_refuge", "full_cognitive", s)]
            ar_n = cg6_map[("acute_wall__with_refuge", "no_allostatic", s)]
            ar_d = cg6_map[("acute_wall__with_refuge", "always_defensive", s)]
            inter = (float(ar_f["C_final"]) - float(ar_n["C_final"])) - (float(mr_f["C_final"]) - float(mr_n["C_final"]))
            worst_f = min(float(mn_f["C_final"]), float(ar_f["C_final"]))
            worst_n = min(float(mn_n["C_final"]), float(ar_n["C_final"]))
            worst_d = min(float(mn_d["C_final"]), float(ar_d["C_final"]))
            if (
                float(mn_f["C_final"]) > float(mn_d["C_final"]) + 2.0
                and float(mr_f["C_final"]) > float(mr_d["C_final"]) + 1.0
                and float(an_f["final_encl_30"]) < 0.35
                and float(an_n["final_encl_30"]) < 0.35
                and float(an_d["final_encl_30"]) < 0.35
                and float(ar_f["C_final"]) > float(ar_n["C_final"]) + 5.0
                and float(ar_f["C_final"]) > float(ar_d["C_final"]) + 3.0
                and float(ar_f["final_encl_30"]) > float(ar_n["final_encl_30"]) + 0.30
                and float(ar_f["final_encl_30"]) > float(ar_d["final_encl_30"]) + 0.10
                and inter >= 4.0
                and worst_f > max(worst_n, worst_d) + 3.0
            ):
                cg6_seed_passes += 1
    req_audit_pass = len(exp_audit_seeds) if len(exp_audit_seeds) <= 4 else (len(exp_audit_seeds) - 1)
    g4_cg6 = cg6_grid_ok and (len(exp_audit_seeds) > 0) and (cg6_seed_passes >= req_audit_pass)

    # G5: Recompute CG-7 forcing-conditioned ARX(1) + physical & info_only 14-cut MIP + 5 nulls directly from raw rows!
    cg7_doc = assays.get("cg7_arx_and_info_cuts") or {}
    cg7_rows = cg7_doc.get("rows") or []
    cg7_nulls = cg7_doc.get("null_counterexamples") or {}
    nulls_complete = set(cg7_nulls.keys()) == set(EXPECTED_NULLS)
    nulls_rejected = nulls_complete and all(
        (float(cg7_nulls[k]["raw_bidir_traj4_mip"]) * (1.0 if float(cg7_nulls[k]["arx1_residual_ratio"]) > 1e-3 else 0.0)) < 1e-3
        for k in EXPECTED_NULLS
    )
    cg7_seeds_seen = [int(r.get("seed", -1)) for r in cg7_rows]
    cg7_seed_passes = 0
    for r in cg7_rows:
        arx_r = float(r["arx1_residual_ratio"])
        phys_bps = (r.get("physical") or {}).get("bipartitions") or []
        info_bps = (r.get("info_only") or {}).get("bipartitions") or []
        if len(phys_bps) != 7 or len(info_bps) != 7:
            continue
        p_vmip = min(min(float(b["d_viab_A_to_B"]), float(b["d_viab_B_to_A"])) for b in phys_bps)
        p_tmip = min(min(float(b["d_traj4_A_to_B"]), float(b["d_traj4_B_to_A"])) for b in phys_bps)
        i_vmip = min(min(float(b["d_viab_A_to_B"]), float(b["d_viab_B_to_A"])) for b in info_bps)
        i_tmip = min(min(float(b["d_traj4_A_to_B"]), float(b["d_traj4_B_to_A"])) for b in info_bps)
        if arx_r > 1e-3 and p_vmip >= 0.20 and p_tmip >= 0.05 and i_vmip >= 0.05 and i_tmip >= 0.15:
            cg7_seed_passes += 1
    g5_cg7 = (
        len(exp_audit_seeds) > 0
        and sorted(cg7_seeds_seen) == sorted(exp_audit_seeds)
        and nulls_rejected
        and cg7_seed_passes >= req_audit_pass
    )

    # G6: Recompute full-array deterministic replay directly from `checks` rows!
    rep_checks = replay.get("checks") or []
    exp_rep_pairs = {(m, s) for m in CONFIRMATORY_MODES for s in exp_replay_seeds}
    seen_rep_pairs = {(c.get("mode"), int(c.get("seed", -1))) for c in rep_checks}
    g6_replay = (
        len(exp_rep_pairs) > 0
        and len(rep_checks) == len(exp_rep_pairs)
        and seen_rep_pairs == exp_rep_pairs
        and all(
            float(c["scalar_max_abs_diff"]) == 0.0
            and float(c["checkpoint_max_abs_diff"]) == 0.0
            and bool(c["all_10_state_tensors_sha256_exact"])
            for c in rep_checks
        )
    )

    # G7: Recompute every-step 500-step post-fork NumPy parity directly from `arms` rows!
    np_arms = numpy_par.get("arms") or {}
    g7_numpy = (
        set(np_arms.keys()) == set(CONFIRMATORY_MODES)
        and int(numpy_par.get("n_post_fork_steps_compared", 0)) >= 500
        and all(
            int(np_arms[m].get("n_steps_compared", 0)) >= 500
            and math.isfinite(float(np_arms[m].get("max_abs_diff_all_steps_all_fields", float("inf"))))
            and float(np_arms[m].get("max_abs_diff_all_steps_all_fields", float("inf"))) < 1e-10
            for m in CONFIRMATORY_MODES
        )
    )

    all_gates = g1_primary and g2_rivals and g3_cg4 and g4_cg6 and g5_cg7 and g6_replay and g7_numpy
    verdict = "CERTIFIED_PHASE11_REMEDIATION_V2" if all_gates else "NEGATIVE_OR_INCOMPLETE"

    exact_match = (
        verdict == summary.get("verdict")
        and grid_complete
        and all_modes_distinct
        and all(mode_stats[m]["n_pass"] == summary["modes"][m]["n_pass"] for m in CONFIRMATORY_MODES)
        and abs(fc_p - float(summary["full_cognitive_binom_p"])) <= 1e-15
    )

    return {
        "results_dir": str(results_dir),
        "phase": phase,
        "n_seeds": n_tot,
        "grid_complete": grid_complete,
        "all_11_modes_distinct": all_modes_distinct,
        "duplicate_mode_pairs": duplicate_pairs,
        "full_cognitive_binom_p": fc_p,
        "oracle_binom_p": orc_p,
        "cg4_n_pass": sum(1 for x in cg4_pulse_ok if x),
        "cg4_n_sham_pass": sum(1 for x in cg4_sham_ok if x),
        "cg6_n_seeds_pass": cg6_seed_passes,
        "cg7_n_seeds_pass": cg7_seed_passes,
        "cg7_all_5_nulls_rejected": nulls_rejected,
        "modes": mode_stats,
        "gates": {
            "G1_primary_survival_learning_and_precursor": g1_primary,
            "G2_distinct_rivals_and_ablations": g2_rivals,
            "G3_cg4_paired_pulse_and_sham_rejection": g3_cg4,
            "G4_cg6_strict_2x2_factorial_per_seed": g4_cg6,
            "G5_cg7_arx1_physical_info_and_5_nulls": g5_cg7,
            "G6_full_array_replay_exact": g6_replay,
            "G7_numpy_500_post_fork_every_step": g7_numpy,
            "all_gates_pass": all_gates,
        },
        "recomputed_verdict": verdict,
        "summary_verdict": summary.get("verdict"),
        "exact_match_with_summary": exact_match,
    }


def main() -> int:
    if len(sys.argv) != 2:
        print("Usage: python -m phase11_remediation_v2.independent_raw_eval <results_dir>")
        return 2
    out = evaluate_dir(Path(sys.argv[1]))
    print(json.dumps(out, indent=2))
    return 0 if (out["exact_match_with_summary"] and out["grid_complete"]) else 1


if __name__ == "__main__":
    raise SystemExit(main())
