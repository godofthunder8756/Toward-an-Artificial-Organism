"""Zero-Import Separately Written Raw-JSONL Confirmatory Evaluator (`P10-10`).

Imports ONLY Python standard library modules (`json`, `math`, `statistics`, `pathlib`)
to independently recompute all Phase 10 v2 pass counts, medians, and exact binomial p-values
directly from `results.jsonl`.
"""
from __future__ import annotations

import json
import math
import statistics
from pathlib import Path


def _binom_ge(k: int, n: int, p0: float = 0.5) -> float:
    return sum(math.comb(n, i) * (p0**i) * ((1.0 - p0) ** (n - i)) for i in range(k, n + 1))


def evaluate_raw_jsonl(jsonl_path: Path, summary_path: Path) -> dict[str, object]:
    rows = [json.loads(line) for line in jsonl_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    summ = json.loads(summary_path.read_text(encoding="utf-8"))
    n = len(rows)
    check_keys = list(summ["check_counts"].keys())
    re_counts = {k: sum(1 for r in rows if bool(r["checks"][k])) for k in check_keys}
    re_pass_all = sum(1 for r in rows if all(bool(r["checks"][k]) for k in check_keys))

    mismatches = {}
    for k in check_keys:
        if re_counts[k] != summ["check_counts"][k]:
            mismatches[k] = {"recorded": summ["check_counts"][k], "recomputed": re_counts[k]}
    if re_pass_all != summ["n_pass_all"]:
        mismatches["n_pass_all"] = {"recorded": summ["n_pass_all"], "recomputed": re_pass_all}

    arm_med_mismatches = {}
    for arm, rec_val in summ["median_C_tot"].items():
        re_med = round(statistics.median(float(r["arms"][arm]["C_tot"]) for r in rows), 4)
        if abs(re_med - float(rec_val)) > 1e-4:
            arm_med_mismatches[arm] = {"recorded": rec_val, "recomputed": re_med}

    return {
        "n_seeds": n,
        "recomputed_pass_all": re_pass_all,
        "recorded_pass_all": summ["n_pass_all"],
        "exact_binomial_p_vs_half": _binom_ge(re_pass_all, n, 0.5),
        "check_counts_recomputed": re_counts,
        "count_mismatches": mismatches,
        "arm_median_mismatches": arm_med_mismatches,
        "exact_match": (len(mismatches) == 0 and len(arm_med_mismatches) == 0),
    }


if __name__ == "__main__":
    root = Path(__file__).resolve().parent.parent
    out = evaluate_raw_jsonl(
        root / "autopoietic_aco_results_v2" / "confirmatory" / "results.jsonl",
        root / "autopoietic_aco_results_v2" / "confirmatory" / "summary.json",
    )
    print(json.dumps(out, indent=2))
