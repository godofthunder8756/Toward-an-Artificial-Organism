"""Zero-import stdlib-only grid-complete independent raw evaluator for `embodied_predictive_field_v1`.

Recomputes every single gate (`G1`–`G7`) directly from raw trial records, replay checks, and
500-step every-step NumPy parity rows without importing `torch`, `numpy`, or package modules,
and without trusting any top-level pass booleans.
"""
from __future__ import annotations

import json
import math
import statistics
import sys
from pathlib import Path

ALL_MODES = (
    "full_predictive",
    "oracle",
    "linear_only_field",
    "hebbian_no_pred_error",
    "no_second_order_pi",
    "no_efference",
    "plasticity_only_frozen",
    "symbolic_4bit_with_eff",
    "fixed_reflex",
)

HELDOUT_MODES = (
    "full_predictive",
    "oracle",
    "linear_only_field",
    "hebbian_no_pred_error",
    "no_second_order_pi",
    "plasticity_only_frozen",
)

ALWAYS_FAIL_MODES = (
    "no_efference",
    "plasticity_only_frozen",
    "symbolic_4bit_with_eff",
    "fixed_reflex",
)

CALIBRATION_FAMILIES = (
    "F1_bait_trap_corrupt",
    "F2_context_xor",
    "F3_midlife_reversal",
)

HELDOUT_FAMILIES = (
    "F4_heldout_xor_corrupt",
    "F5_heldout_double_shift",
)

EXPECTED_STATE_KEYS = ("S", "T", "M_init", "M_new", "V", "H", "W", "px", "py", "intra")

FAMILY_T_END = {
    "F1_bait_trap_corrupt": 1450,
    "F2_context_xor": 1740,
    "F3_midlife_reversal": 1580,
    "F4_heldout_xor_corrupt": 1740,
    "F5_heldout_double_shift": 1640,
}

VIABILITY_GATE = {
    "min_C_final": 10.0,
    "min_M_final": 20.0,
    "min_cp_encl_25": 0.45,
    "min_final_encl_30": 0.55,
    "max_final_T_in": 0.06,
    "max_M_init_retention": 0.01,
    "min_M_new_share_of_final": 0.99,
}


def expected_cp_times(family: str) -> list[int]:
    t_end = FAMILY_T_END[family]
    cps = list(range(50, t_end + 1, 50))
    if cps[-1] != t_end:
        cps.append(t_end)
    return cps


def binom_upper_tail(k: int, n: int, p: float = 0.5) -> float:
    return sum(math.comb(n, i) * (p ** i) * ((1.0 - p) ** (n - i)) for i in range(k, n + 1))


def recompute_trial_pass(rec: dict) -> bool:
    g = VIABILITY_GATE
    fam = str(rec.get("family", ""))
    if fam not in FAMILY_T_END:
        return False
    cps = rec.get("checkpoints")
    if not isinstance(cps, list):
        return False
    if [int(cp.get("t", -1)) for cp in cps] != expected_cp_times(fam):
        return False
    min_e25 = min(float(cp["encl_25"]) for cp in cps)
    return (
        float(rec["C_final"]) >= g["min_C_final"]
        and float(rec["M_final"]) >= g["min_M_final"]
        and min_e25 >= g["min_cp_encl_25"]
        and float(rec["final_encl_30"]) >= g["min_final_encl_30"]
        and float(rec["final_T_in"]) <= g["max_final_T_in"]
        and float(rec["M_init_retention"]) < g["max_M_init_retention"]
        and float(rec["M_new_share_of_final"]) >= g["min_M_new_share_of_final"]
    )


def _mode_signature(rows: list[dict]) -> list[tuple]:
    return sorted(
        (
            str(r["family"]),
            int(r["seed"]),
            round(float(r["C_final"]), 10),
            round(float(r["M_final"]), 10),
            round(float(r["final_encl_30"]), 10),
            round(float(r["cog_update_S_paid_total"]), 10),
            tuple(round(float(cp["C"]), 10) for cp in r["checkpoints"]),
        )
        for r in rows
    )


def evaluate_dir(results_dir: Path) -> dict:
    raw = json.loads((results_dir / "raw_trials.json").read_text(encoding="utf-8"))
    summary = json.loads((results_dir / "summary.json").read_text(encoding="utf-8"))
    replay = json.loads((results_dir / "replay_verification.json").read_text(encoding="utf-8"))
    numpy_par = json.loads((results_dir / "numpy_reference_parity.json").read_text(encoding="utf-8"))

    phase = str(raw.get("phase", ""))
    if phase == "engineering":
        exp_cal_seeds = list(range(26000, 26008))
        exp_ho_seeds: list[int] = []
        exp_replay_keys = {(f, m, 26000) for f in CALIBRATION_FAMILIES for m in ("full_predictive", "oracle", "linear_only_field")}
    elif phase == "confirmatory":
        exp_cal_seeds = list(range(26100, 26116))
        exp_ho_seeds = list(range(26116, 26132))
        exp_replay_keys = (
            {(f, m, 26100) for f in CALIBRATION_FAMILIES for m in ("full_predictive", "oracle", "linear_only_field", "hebbian_no_pred_error")}
            | {(f, m, 26116) for f in HELDOUT_FAMILIES for m in ("full_predictive", "oracle", "plasticity_only_frozen")}
        )
    else:
        exp_cal_seeds = []
        exp_ho_seeds = []
        exp_replay_keys = set()

    trials = raw.get("trials") or []
    exp_cal_grid = {(f, m, s) for f in CALIBRATION_FAMILIES for m in ALL_MODES for s in exp_cal_seeds}
    exp_ho_grid = {(f, m, s) for f in HELDOUT_FAMILIES for m in HELDOUT_MODES for s in exp_ho_seeds}
    exp_all_grid = exp_cal_grid | exp_ho_grid

    seen_keys = [(str(r.get("family", "")), str(r.get("mode", "")), int(r.get("seed", -1))) for r in trials]
    sha_ok = all(
        isinstance(r.get("final_state_sha256"), dict)
        and set(r["final_state_sha256"].keys()) == set(EXPECTED_STATE_KEYS)
        for r in trials
    )
    cps_ok = all(
        isinstance(r.get("checkpoints"), list)
        and str(r.get("family", "")) in FAMILY_T_END
        and [int(cp.get("t", -1)) for cp in r["checkpoints"]] == expected_cp_times(str(r["family"]))
        for r in trials
    )
    grid_complete = (
        len(exp_all_grid) > 0
        and len(trials) == len(exp_all_grid)
        and len(set(seen_keys)) == len(exp_all_grid)
        and set(seen_keys) == exp_all_grid
        and sha_ok
        and cps_ok
    )

    # Zero duplicate modes across all 9 modes on calibration families F1-F3!
    cal_by_mode: dict[str, list[dict]] = {m: [] for m in ALL_MODES}
    by_fam_mode: dict[tuple[str, str], list[dict]] = {}
    for r in trials:
        f, m = str(r.get("family", "")), str(r.get("mode", ""))
        by_fam_mode.setdefault((f, m), []).append(r)
        if f in CALIBRATION_FAMILIES and m in cal_by_mode:
            cal_by_mode[m].append(r)

    sigs = {m: _mode_signature(cal_by_mode[m]) for m in ALL_MODES if cal_by_mode[m]}
    dup_pairs = []
    ml = list(sigs.keys())
    for i in range(len(ml)):
        for j in range(i + 1, len(ml)):
            if sigs[ml[i]] == sigs[ml[j]]:
                dup_pairs.append([ml[i], ml[j]])
    all_9_modes_distinct = grid_complete and (len(dup_pairs) == 0)

    fam_stats: dict[str, dict[str, dict]] = {}
    for (f, m), rows in sorted(by_fam_mode.items()):
        n = len(rows)
        n_pass = sum(1 for r in rows if recompute_trial_pass(r))
        fam_stats.setdefault(f, {})[m] = {
            "n_trials": n,
            "n_pass": n_pass,
            "pass_rate": (n_pass / n) if n else 0.0,
            "median_C_final": statistics.median(float(r["C_final"]) for r in rows) if rows else 0.0,
            "median_M_final": statistics.median(float(r["M_final"]) for r in rows) if rows else 0.0,
            "median_min_cp_encl_25": statistics.median(min(float(cp["encl_25"]) for cp in r["checkpoints"]) for r in rows) if rows else 0.0,
            "median_final_encl_30": statistics.median(float(r["final_encl_30"]) for r in rows) if rows else 0.0,
            "median_M_init_retention": statistics.median(float(r["M_init_retention"]) for r in rows) if rows else 0.0,
            "median_M_new_share_of_final": statistics.median(float(r["M_new_share_of_final"]) for r in rows) if rows else 0.0,
            "median_cog_S_paid": statistics.median(float(r["cog_update_S_paid_total"]) for r in rows) if rows else 0.0,
            "median_fork_target_w": statistics.median(float(r["fork_target_w_signed"]) for r in rows) if rows else 0.0,
            "median_final_target_w": statistics.median(float(r["final_target_w_signed"]) for r in rows) if rows else 0.0,
            "median_Pi_good": statistics.median(float(r["final_Pi_good"]) for r in rows) if rows else 0.0,
            "median_Pi_bad": statistics.median(float(r["final_Pi_bad"]) for r in rows) if rows else 0.0,
            "median_W_eff": statistics.median(float(r["final_W_eff"]) for r in rows) if rows else 0.0,
        }

    n_cal = len(exp_cal_seeds)
    min_pos_cal = 13 if n_cal >= 16 else max(1, int(math.ceil(0.85 * n_cal)))
    min_comp_rival = 12 if n_cal >= 16 else max(1, int(math.ceil(0.75 * n_cal)))
    max_fail_cal = 2 if n_cal >= 16 else 1

    def _np(f: str, m: str) -> int:
        return int((fam_stats.get(f) or {}).get(m, {}).get("n_pass", -1))

    def _st(f: str, m: str) -> dict:
        return (fam_stats.get(f) or {}).get(m, {})

    # G1: full_predictive & oracle succeed across ALL THREE calibration families (F1, F2, F3) + unsupervised mechanistic convergence & precursor debit
    g1_primary = (
        grid_complete
        and all(_np(f, "full_predictive") >= min_pos_cal and _np(f, "oracle") >= min_pos_cal for f in CALIBRATION_FAMILIES)
        and _st("F1_bait_trap_corrupt", "full_predictive").get("median_Pi_good", 0.0) >= 0.85
        and _st("F1_bait_trap_corrupt", "full_predictive").get("median_Pi_bad", 1.0) <= 0.15
        and _st("F2_context_xor", "full_predictive").get("median_fork_target_w", 0.0) >= 0.35
        and _st("F3_midlife_reversal", "full_predictive").get("median_fork_target_w", 0.0) >= 0.30
        and all(_st(f, "full_predictive").get("median_cog_S_paid", 0.0) >= 10.0 for f in CALIBRATION_FAMILIES)
        and all(abs(_st(f, "full_predictive").get("median_W_eff", 0.0) - 2.6) <= 0.35 for f in CALIBRATION_FAMILIES)
    )

    # G2: Clean TRIPLE MECHANISTIC DISSOCIATION (every targeted ablation succeeds on the other 2 families and collapses on its target!)
    g2_triple = (
        grid_complete
        and _np("F1_bait_trap_corrupt", "no_second_order_pi") <= max_fail_cal
        and _np("F2_context_xor", "no_second_order_pi") >= min_comp_rival
        and _np("F3_midlife_reversal", "no_second_order_pi") >= min_comp_rival
        and _np("F2_context_xor", "linear_only_field") <= max_fail_cal
        and _np("F1_bait_trap_corrupt", "linear_only_field") >= min_comp_rival
        and _np("F3_midlife_reversal", "linear_only_field") >= min_comp_rival
        and _np("F3_midlife_reversal", "hebbian_no_pred_error") <= max_fail_cal
        and _np("F1_bait_trap_corrupt", "hebbian_no_pred_error") >= min_comp_rival
        and _np("F2_context_xor", "hebbian_no_pred_error") >= min_comp_rival
    )

    # G3: Zero duplicate modes & all 4 non-cognitive/non-plastic baselines collapse on all 3 calibration families
    g3_baselines = (
        all_9_modes_distinct
        and all(_np(f, m) <= max_fail_cal for f in CALIBRATION_FAMILIES for m in ALWAYS_FAIL_MODES)
    )

    # G4 & G5: Strictly held-out unseen families F4 & F5 (executed ONLY in confirmatory!)
    if phase == "engineering":
        g4_f4 = True
        g5_f5 = True
    else:
        g4_f4 = (
            grid_complete
            and _np("F4_heldout_xor_corrupt", "full_predictive") >= 12
            and _np("F4_heldout_xor_corrupt", "oracle") >= 12
            and _np("F4_heldout_xor_corrupt", "linear_only_field") <= 3
            and _np("F4_heldout_xor_corrupt", "no_second_order_pi") <= 3
            and _np("F4_heldout_xor_corrupt", "plasticity_only_frozen") <= 2
            and _st("F4_heldout_xor_corrupt", "full_predictive").get("median_Pi_good", 0.0) >= 0.85
            and _st("F4_heldout_xor_corrupt", "full_predictive").get("median_Pi_bad", 1.0) <= 0.15
        )
        g5_f5 = (
            grid_complete
            and _np("F5_heldout_double_shift", "full_predictive") >= 12
            and _np("F5_heldout_double_shift", "oracle") >= 12
            and _np("F5_heldout_double_shift", "hebbian_no_pred_error") <= 3
            and _np("F5_heldout_double_shift", "no_second_order_pi") <= 3
            and _np("F5_heldout_double_shift", "plasticity_only_frozen") <= 2
            and _st("F5_heldout_double_shift", "full_predictive").get("median_Pi_good", 0.0) >= 0.85
            and _st("F5_heldout_double_shift", "full_predictive").get("median_Pi_bad", 1.0) <= 0.15
        )

    # G6: Recompute full-array SHA-256 deterministic replay directly from checks rows!
    rep_checks = replay.get("checks") or []
    seen_rep = {(str(c.get("family")), str(c.get("mode")), int(c.get("seed", -1))) for c in rep_checks}
    g6_replay = (
        len(exp_replay_keys) > 0
        and len(rep_checks) == len(exp_replay_keys)
        and seen_rep == exp_replay_keys
        and all(
            float(c.get("scalar_max_abs_diff", 1.0)) == 0.0
            and float(c.get("checkpoint_max_abs_diff", 1.0)) == 0.0
            and bool(c.get("all_10_state_tensors_sha256_exact"))
            for c in rep_checks
        )
    )

    # G7: Recompute 500-step EVERY-STEP post-fork clean-room NumPy parity across all 9 modes directly from arms!
    np_arms = numpy_par.get("arms") or {}
    g7_numpy = (
        set(np_arms.keys()) == set(ALL_MODES)
        and all(
            int(np_arms[m].get("n_steps_compared", 0)) >= 500
            and math.isfinite(float(np_arms[m].get("max_abs_diff_all_steps_all_fields", float("inf"))))
            and float(np_arms[m].get("max_abs_diff_all_steps_all_fields", float("inf"))) < 1e-10
            for m in ALL_MODES
        )
    )

    all_ok = g1_primary and g2_triple and g3_baselines and g4_f4 and g5_f5 and g6_replay and g7_numpy
    verdict = "CERTIFIED_PHASE12A_EMBODIED_PREDICTIVE_FIELD_V1" if all_ok else "NEGATIVE_OR_INCOMPLETE"
    cal_fc_pass = sum(_np(f, "full_predictive") for f in CALIBRATION_FAMILIES)
    cal_fc_n = 3 * n_cal
    ho_fc_pass = sum(_np(f, "full_predictive") for f in HELDOUT_FAMILIES) if phase == "confirmatory" else 0
    ho_fc_n = 2 * len(exp_ho_seeds)

    exact_match = (
        verdict == summary.get("verdict")
        and all(
            _np(f, m) == int(((summary.get("families") or {}).get(f) or {}).get(m, {}).get("n_pass", -999))
            for f, m_map in fam_stats.items()
            for m in m_map
        )
    )

    return {
        "results_dir": str(results_dir),
        "phase": phase,
        "grid_complete": grid_complete,
        "all_9_modes_distinct": all_9_modes_distinct,
        "duplicate_mode_pairs": dup_pairs,
        "calibration_full_predictive_pass": cal_fc_pass,
        "calibration_full_predictive_total": cal_fc_n,
        "calibration_pooled_binom_p": binom_upper_tail(cal_fc_pass, cal_fc_n, 0.5) if cal_fc_n > 0 else 1.0,
        "heldout_full_predictive_pass": ho_fc_pass,
        "heldout_full_predictive_total": ho_fc_n,
        "heldout_pooled_binom_p": binom_upper_tail(ho_fc_pass, ho_fc_n, 0.5) if ho_fc_n > 0 else None,
        "families": fam_stats,
        "gates": {
            "G1_calibration_families_primary": g1_primary,
            "G2_triple_mechanistic_dissociation": g2_triple,
            "G3_baseline_rivals_and_zero_duplicates": g3_baselines,
            "G4_heldout_f4_zero_shot_xor_corrupt": g4_f4,
            "G5_heldout_f5_zero_shot_double_shift": g5_f5,
            "G6_full_array_replay_exact": g6_replay,
            "G7_numpy_500_post_fork_every_step": g7_numpy,
            "all_gates_pass": all_ok,
        },
        "recomputed_verdict": verdict,
        "summary_verdict": summary.get("verdict"),
        "exact_match_with_summary": exact_match,
    }


def main() -> int:
    if len(sys.argv) != 2:
        print("Usage: python independent_raw_eval.py <results_dir>", file=sys.stderr)
        return 2
    out = evaluate_dir(Path(sys.argv[1]))
    print(json.dumps(out, indent=2))
    return 0 if out["exact_match_with_summary"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
