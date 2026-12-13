"""Stdlib-only independent raw-record evaluator for Phase 11A (`embodied_ecology_v1`).

Imports ZERO modules from `embodied_ecology_v1` or `torch`. Independently recomputes:
  - Per-trial viability pass directly from raw checkpoint arrays and final metrics,
  - Exact one-sided binomial p-value for `oracle` solvability vs 0.50 null,
  - All 4 prospectively frozen admission gates (`G1_oracle_solvability`, `G2_rival_non_reducibility`,
    `G3_replay_exact`, `G4_numpy_parity`),
  - Exact parity against `summary.json`.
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

RIVAL_MODES = ("fixed_reflex", "scalar_only", "symbolic_4bit", "no_local_plasticity")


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
    replay_path = results_dir / "replay_verification.json"
    numpy_path = results_dir / "numpy_reference_parity.json"
    replay = json.loads(replay_path.read_text(encoding="utf-8")) if replay_path.exists() else None
    numpy_par = json.loads(numpy_path.read_text(encoding="utf-8")) if numpy_path.exists() else None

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
        }

    oracle = mode_stats["oracle"]
    n_tot = oracle["n_trials"]
    oracle_p = binom_upper_tail(oracle["n_pass"], n_tot, 0.5)
    min_oracle = 26 if n_tot >= 32 else max(1, int(math.ceil(0.75 * n_tot)))
    max_rival = 4 if n_tot >= 32 else max(1, int(math.floor(0.15 * n_tot)))

    g1 = (oracle["n_pass"] >= min_oracle) and (oracle_p < 1e-4 if n_tot >= 32 else True)
    g2 = all(mode_stats[m]["n_pass"] <= max_rival for m in RIVAL_MODES)
    g3 = bool(replay is not None and replay.get("all_exact_zero_diff", False))
    g4 = bool(numpy_par is not None and numpy_par.get("all_within_1e_10", False))
    all_gates = g1 and g2 and g3 and g4
    verdict = "ADMITTED_PHASE11A_EMBODIED_ECOLOGY_V1" if all_gates else "NOT_ADMITTED_OR_INCOMPLETE"

    exact_match = (
        verdict == summary.get("verdict")
        and oracle["n_pass"] == summary["modes"]["oracle"]["n_pass"]
        and all(mode_stats[m]["n_pass"] == summary["modes"][m]["n_pass"] for m in RIVAL_MODES)
        and abs(oracle_p - float(summary["oracle_binom_p"])) <= 1e-15
    )

    return {
        "results_dir": str(results_dir),
        "n_seeds": n_tot,
        "oracle_binom_p": oracle_p,
        "modes": mode_stats,
        "gates": {
            "G1_oracle_solvability": g1,
            "G2_rival_non_reducibility": g2,
            "G3_replay_exact": g3,
            "G4_numpy_parity": g4,
            "all_gates_pass": all_gates,
        },
        "recomputed_verdict": verdict,
        "summary_verdict": summary.get("verdict"),
        "exact_match_with_summary": exact_match,
    }


def main() -> int:
    if len(sys.argv) != 2:
        print("Usage: python -m embodied_ecology_v1.independent_raw_eval <results_dir>")
        return 2
    out = evaluate_dir(Path(sys.argv[1]))
    print(json.dumps(out, indent=2))
    return 0 if out["exact_match_with_summary"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
