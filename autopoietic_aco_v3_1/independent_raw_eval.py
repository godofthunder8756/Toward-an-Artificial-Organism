"""Zero-Import Independent 4-Gate Raw Evaluator (`P10-10`) for `autopoietic_aco_v3_1`.

Imports ZERO experimental packages (`autopoietic_aco_*`, `torch`, `numpy`).
Independently recomputes every per-seed check across all 36 checkpoints, pass count, exact binomial
p-value, medians, AND all 4 confirmatory certification gates (confirmatory >= 26/32, raw-eval exact
match, 28/28 0.00e+00 deterministic replays, and clean-room pure-NumPy agreement < 1e-10 across all
6 arms) directly from raw files.
"""
from __future__ import annotations

import json
import math
import statistics
from pathlib import Path


def _binom_ge(k: int, n: int, p0: float = 0.5) -> float:
    return sum(math.comb(n, i) * (p0**i) * ((1.0 - p0) ** (n - i)) for i in range(k, n + 1))


def evaluate_raw_directory(result_dir: Path) -> dict[str, object]:
    """Recompute all verdicts and 4-gate certification strictly from raw outputs."""
    jsonl_path = result_dir / "results.jsonl"
    summary_path = result_dir / "summary.json"
    recs = [json.loads(line) for line in jsonl_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    recorded = json.loads(summary_path.read_text(encoding="utf-8"))

    recomputed_rows = []
    for r in recs:
        arms = r["arms"]
        af = arms["intact_full"]
        cps = af["checkpoints"]
        all_cp_ok = (
            len(cps) == 36
            and all(
                cp["enclosed_C_frac_tau25"] >= 0.65
                and cp["exterior_C_frac_tau25"] <= 0.02
                and cp["n_interior_px_tau25"] >= 9
                and cp["largest_comp_frac_tau25"] >= 0.80
                for cp in cps
            )
            and af["enclosed_C_frac"] >= 0.80
            and af["exterior_C_frac"] <= 0.01
            and af["n_interior_px"] >= 9
            and af["largest_comp_frac"] >= 0.80
        )
        checks = {
            "c01_alive": (af["C_tot"] >= 15.0) and (af["M_tot"] >= 15.0),
            "c02_continuous_36cp_topological_enclosure": all_cp_ok,
            "c03_transmembrane_gradient": af["T_in"] < 0.25 * max(af["T_out"], 1e-6),
            "c04_near_complete_material_replacement": (af["C_init_frac"] < 0.01) and (af["M_init_frac"] < 0.01),
            "c05_precursor_paid_migration": (af["disp"] >= 7.0) and (af["mot_S_paid"] > 1.0),
            "c06_beats_no_membrane_synth": arms["no_membrane_synth"]["C_tot"] < 1.0,
            "c07_beats_permeable_membrane": arms["permeable_membrane"]["C_tot"] < 1.0,
            "c08_beats_no_catalyst_regen": (arms["no_catalyst_regen"]["C_tot"] < 1.0) and (arms["no_catalyst_regen"]["M_tot"] < 5.0),
            "c09_beats_starvation": (arms["starvation_control"]["C_tot"] < 1.0) and (arms["starvation_control"]["M_tot"] < 5.0),
            "c10_beats_non_motile_and_unbiased_rw": (
                arms["non_motile"]["C_tot"] < 1.0 and arms["blind_random_walk"]["C_tot"] < 1.0
            ),
        }
        recomputed_rows.append({"seed": r["seed"], "checks": checks, "pass_all": all(checks.values())})

    n = len(recomputed_rows)
    n_pass = sum(1 for x in recomputed_rows if x["pass_all"])
    ckeys = list(recomputed_rows[0]["checks"].keys())
    ccounts = {c: sum(1 for x in recomputed_rows if x["checks"][c]) for c in ckeys}
    suite = recorded["suite"]

    # Check Gates 3 & 4 from companion raw files when confirmatory
    replay_ok = False
    ref_ok = False
    if suite == "confirmatory":
        rp = result_dir / "audit_replay.json"
        ab = result_dir / "audit_battery.json"
        if rp.exists():
            rd = json.loads(rp.read_text(encoding="utf-8"))
            replay_ok = bool(rd.get("all_passed")) and float(rd.get("max_abs_err", 1.0)) == 0.0 and int(rd.get("n_replays", 0)) == 28
        else:
            replay_ok = False
        if ab.exists():
            ad = json.loads(ab.read_text(encoding="utf-8"))
            ref = ad.get("p10_10_reference_solver") or {}
            ref_ok = bool(ref.get("agrees_within_1e_10")) and float(ref.get("max_abs_diff", 1.0)) < 1e-10
        else:
            ref_ok = False

    med_c_intact = round(statistics.median(r["arms"]["intact_full"]["C_tot"] for r in recs), 4)
    med_encl = round(statistics.median(r["arms"]["intact_full"]["enclosed_C_frac"] for r in recs), 4)
    med_min_encl25 = round(
        statistics.median(min(cp["enclosed_C_frac_tau25"] for cp in r["arms"]["intact_full"]["checkpoints"]) for r in recs), 4
    )
    med_max_ext25 = round(
        statistics.median(max(cp["exterior_C_frac_tau25"] for cp in r["arms"]["intact_full"]["checkpoints"]) for r in recs), 6
    )
    med_c_init = round(statistics.median(r["arms"]["intact_full"]["C_init_frac"] for r in recs), 6)
    med_m_init = round(statistics.median(r["arms"]["intact_full"]["M_init_frac"] for r in recs), 6)
    p_binom = _binom_ge(n_pass, n, 0.5)

    mismatches = []
    if n_pass != recorded["n_pass_all"]:
        mismatches.append(f"n_pass_all: {n_pass} != {recorded['n_pass_all']}")
    if ccounts != recorded["criterion_pass_counts"]:
        mismatches.append("criterion_pass_counts mismatch")
    if abs(med_c_intact - recorded["median_C"]["intact_full"]) > 1e-6:
        mismatches.append("median_C intact_full mismatch")
    if abs(med_encl - recorded["median_enclosed_C_frac"]) > 1e-6:
        mismatches.append("median_enclosed_C_frac mismatch")
    if abs(med_min_encl25 - recorded["median_min_checkpoint_encl_tau25"]) > 1e-6:
        mismatches.append("median_min_checkpoint_encl_tau25 mismatch")
    if abs(med_max_ext25 - recorded["median_max_checkpoint_ext_tau25"]) > 1e-6:
        mismatches.append("median_max_checkpoint_ext_tau25 mismatch")
    if abs(med_c_init - recorded["median_C_init_retained_frac"]) > 1e-6:
        mismatches.append("median_C_init_retained_frac mismatch")
    if abs(med_m_init - recorded["median_M_init_retained_frac"]) > 1e-6:
        mismatches.append("median_M_init_retained_frac mismatch")
    for orig_r, rec_r in zip(recs, recomputed_rows):
        if orig_r["checks"] != rec_r["checks"] or orig_r["pass_all"] != rec_r["pass_all"]:
            mismatches.append(f"seed {orig_r['seed']} check mismatch")

    gates = {
        "gate1_confirmatory_ge_26_of_32": (suite == "confirmatory" and n == 32 and n_pass >= 26),
        "gate2_raw_eval_exact_match": len(mismatches) == 0,
        "gate3_replays_28_of_28_exact": replay_ok,
        "gate4_numpy_ref_lt_1e_10_all_6_arms": ref_ok,
    }
    if suite == "confirmatory":
        verdict = (
            "POSITIVE_PHASE10_V3_1_CONSTITUTIVE_ADAPTIVE_AUTOPOIESIS_CERTIFIED"
            if all(gates.values())
            else "NEGATIVE_OR_INCOMPLETE"
        )
    else:
        verdict = "ENGINEERING_PASS" if (n_pass >= max(1, int(0.75 * n))) else "NEGATIVE_OR_INCOMPLETE"

    if verdict != recorded["verdict"]:
        mismatches.append(f"verdict: {verdict} != {recorded['verdict']}")

    return {
        "result_dir": str(result_dir),
        "n_seeds": n,
        "recomputed_n_pass_all": n_pass,
        "recomputed_binomial_p_vs_50pct": p_binom,
        "recomputed_gates": gates,
        "recomputed_verdict": verdict,
        "recomputed_criterion_pass_counts": ccounts,
        "recomputed_median_C_intact": med_c_intact,
        "recomputed_median_enclosed_C_frac": med_encl,
        "recomputed_median_min_checkpoint_encl_tau25": med_min_encl25,
        "recomputed_median_max_checkpoint_ext_tau25": med_max_ext25,
        "recomputed_median_C_init_retained_frac": med_c_init,
        "recomputed_median_M_init_retained_frac": med_m_init,
        "exact_match_with_summary": len(mismatches) == 0,
        "mismatches": mismatches,
    }


if __name__ == "__main__":
    import sys

    target = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("autopoietic_aco_results_v3_1/confirmatory")
    res = evaluate_raw_directory(target)
    print(json.dumps(res, indent=2))
    if not res["exact_match_with_summary"]:
        raise SystemExit(1)
