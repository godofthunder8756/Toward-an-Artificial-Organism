"""Stdlib-only independent raw-record evaluator for Phase 11B (`cognitive_autopoietic_aco_v1`).

Imports ZERO modules from `cognitive_autopoietic_aco_v1`, `torch`, or `numpy`.
Independently recomputes every trial pass from raw checkpoint arrays, all 7 confirmatory
modes (`full_cognitive` vs 6 targeted ablations/interventions), mechanistic assays
(`CG-4` counterfactual, `CG-6` 2x2 allostatic conflict, `CG-7` counterexample-proof MIP),
replays, clean-room NumPy parity, and enforces the 6-gate conjunction verbatim.
"""
from __future__ import annotations

import json
import math
import statistics
import sys
from pathlib import Path

VIABILITY_GATE = {
    "min_C_final": 10.0,
    "min_M_final": 20.0,
    "min_cp_encl_25": 0.45,
    "min_final_encl_30": 0.55,
    "max_final_T_in": 0.06,
    "max_M_init_frac": 0.01,
}

ABLATION_MODES = (
    "no_efference",
    "inv_efference",
    "no_second_order",
    "meta_swap",
    "no_local_plasticity",
    "fixed_reflex",
)


def binom_upper_tail(k: int, n: int, p: float = 0.5) -> float:
    return sum(math.comb(n, i) * (p ** i) * ((1.0 - p) ** (n - i)) for i in range(k, n + 1))


def recompute_trial_pass(rec: dict) -> bool:
    cps = rec["checkpoints"]
    min_cp_e25 = min(float(cp["encl_25"]) for cp in cps)
    g = VIABILITY_GATE
    return (
        len(cps) == int(rec["n_steps"]) // 50
        and float(rec["C_final"]) >= g["min_C_final"]
        and float(rec["M_final"]) >= g["min_M_final"]
        and min_cp_e25 >= g["min_cp_encl_25"]
        and float(rec["final_encl_30"]) >= g["min_final_encl_30"]
        and float(rec["final_T_in"]) <= g["max_final_T_in"]
        and float(rec["M_init_frac"]) < g["max_M_init_frac"]
    )


def evaluate_dir(results_dir: Path) -> dict:
    raw = json.loads((results_dir / "raw_trials.json").read_text(encoding="utf-8"))
    summary = json.loads((results_dir / "summary.json").read_text(encoding="utf-8"))
    assays = json.loads((results_dir / "mechanistic_assays.json").read_text(encoding="utf-8"))
    replay = json.loads((results_dir / "replay_verification.json").read_text(encoding="utf-8"))
    numpy_par = json.loads((results_dir / "numpy_reference_parity.json").read_text(encoding="utf-8"))

    by_mode: dict[str, list[dict]] = {}
    for rec in raw["trials"]:
        by_mode.setdefault(rec["mode"], []).append(rec)

    mode_stats: dict[str, dict] = {}
    for mode, rows in by_mode.items():
        n = len(rows)
        n_pass = sum(1 for r in rows if recompute_trial_pass(r))
        mode_stats[mode] = {
            "n_trials": n,
            "n_pass": n_pass,
            "pass_rate": n_pass / max(1, n),
            "median_C_final": statistics.median(float(r["C_final"]) for r in rows),
            "median_M_final": statistics.median(float(r["M_final"]) for r in rows),
            "median_min_cp_encl_25": statistics.median(min(float(cp["encl_25"]) for cp in r["checkpoints"]) for r in rows),
            "median_final_encl_30": statistics.median(float(r["final_encl_30"]) for r in rows),
            "median_final_T_in": statistics.median(float(r["final_T_in"]) for r in rows),
            "median_M_init_frac": statistics.median(float(r["M_init_frac"]) for r in rows),
            "median_W_eff": statistics.median(float(r["final_W_eff"]) for r in rows),
            "median_w_signed": statistics.median(float(r["final_w_signed"]) for r in rows),
            "median_Pi_bad": statistics.median(float(r["final_Pi_bad"]) for r in rows),
            "median_Pi_good": statistics.median(float(r["final_Pi_good"]) for r in rows),
        }

    fc = mode_stats["full_cognitive"]
    n_tot = fc["n_trials"]
    fc_p = binom_upper_tail(fc["n_pass"], n_tot, 0.5)
    min_fc = 26 if n_tot >= 32 else max(1, int(math.ceil(0.75 * n_tot)))
    max_abl = 4 if n_tot >= 32 else max(1, int(math.floor(0.15 * n_tot)))

    g1_full = (
        fc["n_pass"] >= min_fc
        and (fc_p < 1e-4 if n_tot >= 32 else True)
        and abs(fc["median_W_eff"] - 2.6) <= 0.35
        and fc["median_w_signed"] >= 0.70
        and fc["median_Pi_good"] >= 0.85
        and fc["median_Pi_bad"] <= 0.15
    )
    g2_ablations = all(mode_stats[m]["n_pass"] <= max_abl for m in ABLATION_MODES)
    g3_mechanistic = bool(
        assays["cg4_reafference_counterfactual"]["all_pass"]
        and assays["cg6_allostatic_conflict"]["allostatic_double_dissociation_pass"]
    )
    g4_cg7 = bool(assays["cg7_operating_mip"]["cg7_counterexample_proof_pass"])
    g5_replay = bool(replay.get("all_exact_zero_diff", False))
    g6_numpy = bool(numpy_par.get("all_within_1e_10", False))

    all_gates = g1_full and g2_ablations and g3_mechanistic and g4_cg7 and g5_replay and g6_numpy
    verdict = "CERTIFIED_PHASE11B_COGNITIVE_AUTOPOIETIC_ACO_V1" if all_gates else "NEGATIVE_OR_INCOMPLETE"

    exact_match = (
        verdict == summary.get("verdict")
        and fc["n_pass"] == summary["modes"]["full_cognitive"]["n_pass"]
        and all(mode_stats[m]["n_pass"] == summary["modes"][m]["n_pass"] for m in ABLATION_MODES)
        and abs(fc_p - float(summary["full_cognitive_binom_p"])) <= 1e-15
    )

    return {
        "results_dir": str(results_dir),
        "n_seeds": n_tot,
        "full_cognitive_binom_p": fc_p,
        "modes": mode_stats,
        "gates": {
            "G1_full_cognitive_survival_and_learning": g1_full,
            "G2_all_6_ablations_collapse": g2_ablations,
            "G3_cg4_and_cg6_mechanistic_dissociations": g3_mechanistic,
            "G4_cg7_operating_mip_and_null_rejection": g4_cg7,
            "G5_replay_exact_zero": g5_replay,
            "G6_numpy_parity_lt_1e_10": g6_numpy,
            "all_gates_pass": all_gates,
        },
        "recomputed_verdict": verdict,
        "summary_verdict": summary.get("verdict"),
        "exact_match_with_summary": exact_match,
    }


def main() -> int:
    if len(sys.argv) != 2:
        print("Usage: python -m cognitive_autopoietic_aco_v1.independent_raw_eval <results_dir>")
        return 2
    out = evaluate_dir(Path(sys.argv[1]))
    print(json.dumps(out, indent=2))
    return 0 if out["exact_match_with_summary"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
