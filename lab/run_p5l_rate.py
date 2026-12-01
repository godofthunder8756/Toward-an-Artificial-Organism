"""P5l discovery: direct Brier prediction across repair, not A2C. Run from lab/."""
import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
from dataclasses import asdict
import hashlib
import json
import math
import multiprocessing
from pathlib import Path
import time

import numpy as np
import torch

from tools.provenance import record as provenance
from trackc_swap.rate_learn import Config, baselines, evaluation_table, run_seed

SEEDS = tuple(range(7100, 7108))
OUT = Path("p5l_rate/discovery")
SOURCES = ("run_p5l_rate.py", "test_p5l_rate.py", "trackc_swap/rate_learn.py",
           "trackc_swap/rate_room.py", "../docs/P5L_RATE_PROTOCOL.md")


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def finite(value):
    if isinstance(value, dict):
        return all(finite(v) for v in value.values())
    if isinstance(value, list):
        return all(finite(v) for v in value)
    return isinstance(value, (float, int)) and math.isfinite(value)


def score(raw):
    ref = raw["baselines"]
    rows = []
    for run in sorted(raw["runs"], key=lambda r: r["seed"]):
        m = run["metrics"]
        carry, reset, erased = (m[a]["brier"] for a in ("CARRY", "RESET_REPAIR", "CARRY_ERASED"))
        gain, lesion = ref["suffix"] - carry, erased - carry
        rows.append({"seed": run["seed"], "carry": carry, "reset": reset, "erased": erased,
                     "gain_over_optimal_suffix": gain, "history_lesion": lesion,
                     "bayes_regret": carry - ref["full"], "reset_regret": reset - ref["suffix"],
                     "prefix_permutation_loss": m["CARRY"]["permuted_prefix_brier"] - carry,
                     "room_recovered": gain / ref["room"] if ref["room"] > 0 else None,
                     "qualifies": gain >= .0001 and lesion >= .0001})
    complete = [r["seed"] for r in rows] == list(SEEDS)
    validity = {"finite_metrics": all(finite(r["metrics"]) for r in raw["runs"]),
                "frozen_config": raw.get("config") == asdict(Config())
                    and all(r.get("config") == asdict(Config()) for r in raw["runs"]),
                "evaluation_table_checks": all(ref.get("table_checks", {}).values())
                    and bool(ref.get("table_checks")),
                "models_not_below_bayes": all(m["brier"] >= ref["full"] - 1e-12
                                               for run in raw["runs"] for m in run["metrics"].values()),
                "model_risk_decomposition": all(abs(m["risk_decomposition_residual"]) <= 1e-12
                                                for run in raw["runs"] for m in run["metrics"].values()),
                "reset_near_optimal_suffix": sum(-1e-12 <= r["reset_regret"] <= .001 for r in rows) >= 6,
                "baseline_consistency": (ref["histories"] == 6561 and abs(ref["total_mass"] - 1) <= 1e-12
                    and abs(ref["full"] - .11128855557334144) <= 1e-12
                    and abs(ref["suffix"] - .11228892718021961) <= 1e-12)}
    passed = sum(r["qualifies"] for r in rows)
    status = "DISCOVERY_QUALIFIES" if passed >= 6 else "NOT_DEMONSTRATED_AT_THIS_BUDGET"
    return {"status": (status if all(validity.values()) else "UNDETERMINED") if complete else "INCOMPLETE",
            "n": len(rows), "qualifying_seeds": passed, "validity": validity,
            "baselines": ref, "rows": rows}


def report(scores):
    ref = scores["baselines"]
    lines = ["# P5l learned prediction across repair — discovery", "", f"Status: **{scores['status']}**", "",
             "Direct Brier learning, not A2C. Supplied reduced machine; no Layer 5 or consciousness claim.", "",
             f"Validity: {scores['validity']}", "",
             f"Full-history Bayes Brier: {ref['full']:.12g}; optimal suffix Brier: {ref['suffix']:.12g}; room: {ref['room']:.12g}.", "",
             "| Seed | Carry Brier | Reset Brier | Erased carry | Gain over optimal suffix | History lesion | Bayes regret | Reset regret | Room recovered | Prefix permutation loss (descriptive) | Pass |",
             "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for r in scores["rows"]:
        fraction = "undefined" if r["room_recovered"] is None else f"{r['room_recovered']:.6f}"
        lines.append(f"| {r['seed']} | {r['carry']:.9f} | {r['reset']:.9f} | {r['erased']:.9f} | "
                     f"{r['gain_over_optimal_suffix']:.9f} | {r['history_lesion']:.9f} | "
                     f"{r['bayes_regret']:.9f} | {r['reset_regret']:.9f} | {fraction} | "
                     f"{r['prefix_permutation_loss']:.9f} | {r['qualifies']} |")
    lines += ["", f"Joint qualifying seeds: {scores['qualifying_seeds']}/{scores['n']}.",
              "Gate: gain over optimal suffix and history-erasure loss both >=0.0001 in >=6/8 seeds.",
              "All 6,561 histories are scored with their generating probabilities; no sampled evaluation outcomes.", ""]
    return "\n".join(lines)


def write_scores(raw):
    scores = score(raw)
    (OUT / "scores.json").write_text(json.dumps(scores, indent=2) + "\n", encoding="utf-8")
    (OUT / "REPORT.md").write_text(report(scores), encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument("--score", action="store_true")
    args = parser.parse_args()
    if args.score:
        write_scores(json.loads((OUT / "raw.json").read_text(encoding="utf-8")))
        return
    if (OUT / "raw.json").exists():
        raise SystemExit("Existing raw.json: use --score; discovery cannot be overwritten")
    sources = {p: sha(p) for p in SOURCES}
    prov = provenance("run_p5l_rate")
    if not prov["tracked_tree_clean"]:
        raise SystemExit("Commit protocol, implementation and tests before data")
    started = time.perf_counter()
    cfg = Config()
    OUT.mkdir(parents=True, exist_ok=True)
    table_path = OUT / "evaluation.npz"
    table = evaluation_table()
    np.savez(table_path, **table)
    ref = baselines(table)
    raw = {"kind": "engineering_discovery", "learning_rule": "direct_binary_outcome_brier",
           "seeds": list(SEEDS), "config": asdict(cfg), "workers": 4,
           "source_sha256": sources, "provenance": prov, "baselines": ref,
           "evaluation_sha256": sha(table_path), "runs": [], "weights_sha256": {}, "wall_seconds": 0.}
    raw_path = OUT / "raw.json"
    raw_path.write_text(json.dumps(raw, indent=2) + "\n", encoding="utf-8")
    if not all(ref["table_checks"].values()) or not score(raw)["validity"]["baseline_consistency"]:
        raise ArithmeticError("Invalid exhaustive evaluation table; no training launched")
    weight_dir = OUT / "weights"
    weight_dir.mkdir(exist_ok=True)
    with (OUT / "run.log").open("x", encoding="utf-8") as log:
        def logline(message):
            print(message, flush=True); log.write(message + "\n"); log.flush()
        logline("Starting frozen P5l discovery: eight seeds, four spawn workers, direct Brier rule")
        with ProcessPoolExecutor(max_workers=4, mp_context=multiprocessing.get_context("spawn")) as pool:
            futures = {pool.submit(run_seed, seed, cfg, str(table_path)): seed for seed in SEEDS}
            for future in as_completed(futures):
                seed = futures[future]
                try:
                    run, weights = future.result()
                except BaseException as error:
                    logline(f"ERROR seed {seed}: {type(error).__name__}: {error}")
                    raise
                for arm, state in weights.items():
                    path = weight_dir / f"seed{seed}_{arm}.pt"
                    torch.save(state, path); raw["weights_sha256"][str(path)] = sha(path)
                raw["runs"].append(run); raw["runs"].sort(key=lambda r: r["seed"])
                raw["wall_seconds"] = time.perf_counter() - started
                raw_path.write_text(json.dumps(raw, indent=2) + "\n", encoding="utf-8")
                write_scores(raw)
                logline(f"Completed seed {seed} ({len(raw['runs'])}/8): "
                        f"carry={run['metrics']['CARRY']['brier']:.9f} reset={run['metrics']['RESET_REPAIR']['brier']:.9f}")
        if {p: sha(p) for p in SOURCES} != sources or sha(table_path) != raw["evaluation_sha256"]:
            raise RuntimeError("Sources or evaluation table changed during discovery")
        raw["wall_seconds"] = time.perf_counter() - started
        raw_path.write_text(json.dumps(raw, indent=2) + "\n", encoding="utf-8")
        logline(f"Completed discovery: {score(raw)['status']}")


if __name__ == "__main__":
    main()
