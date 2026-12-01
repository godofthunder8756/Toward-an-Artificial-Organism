"""P5i discovery only; python run_p5i_immediate.py [--score]."""
import argparse
from dataclasses import asdict
import hashlib
import json
import math
from pathlib import Path
import torch

from tools.provenance import record as provenance
from trackc_swap.accumulate import Config, run_seed

SEEDS = tuple(range(6900, 6908))
OUT = Path("p5i_immediate/discovery")
SOURCES = ("trackc_swap/accumulate.py", "run_p5i_immediate.py", "test_p5i_immediate.py",
           "../docs/P5I_IMMEDIATE_PROTOCOL.md", "../docs/P5H_ACCUMULATE_PROTOCOL.md",
           "run_p5h_accumulate.py", "test_p5h_accumulate.py")


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def score(raw):
    rows = []
    for run in raw["runs"]:
        m = run["metrics"]
        gain = m["CARRY"]["late"] - m["RESET"]["late"]
        lesion = m["CARRY"]["late"] - m["CARRY_RESET_EVAL"]["late"]
        room = m["BAYES"]["late"] - m["RESET"]["late"]
        rows.append({"seed": run["seed"], "carry": m["CARRY"]["late"],
                     "reset": m["RESET"]["late"], "gain": gain, "lesion": lesion,
                     "carry_early": m["CARRY"]["early"], "reset_early": m["RESET"]["early"],
                     "bayes": m["BAYES"]["late"], "window10": m["WINDOW10"]["late"],
                     "bayes_regret": m["BAYES"]["late"] - m["CARRY"]["late"],
                     "bayes_advantage_recovered": gain / room if room > 0 else None,
                     "window10_gap": m["CARRY"]["late"] - m["WINDOW10"]["late"],
                     "qualifies": bool(gain >= .10 and lesion >= .10)})
    passed = sum(row["qualifies"] for row in rows)
    complete = [r["seed"] for r in rows] == list(SEEDS)
    def finite(value):
        if isinstance(value, dict):
            return all(finite(v) for v in value.values())
        if isinstance(value, list):
            return all(finite(v) for v in value)
        return isinstance(value, (int, float)) and math.isfinite(value)
    validity = {"finite_metrics": all(finite(r["metrics"]) for r in raw["runs"]),
                "reset_near_ceiling": sum(abs(r["reset"] - .6) <= .03 for r in rows) >= 6,
                "bayes_above_85": all(r["bayes"] > .85 for r in rows)}
    valid = all(validity.values())
    status = ("DISCOVERY_QUALIFIES" if passed >= 6 else "NOT_DEMONSTRATED_AT_THIS_BUDGET")
    return {"status": (status if valid else "UNDETERMINED") if complete else "INCOMPLETE",
            "validity": validity, "n": len(rows), "qualifying_seeds": passed, "rows": rows}


def report(scores):
    lines = ["# P5i accumulation diagnostic — discovery", "", f"Status: **{scores['status']}**", "",
             "Engineering evidence only; no Layer 4/5 or consciousness claim.", "",
             f"Validity: {scores['validity']}", "",
             "| Seed | Carry early | Reset early | Carry late | Reset late | Gain | History lesion | Bayes | Window10 | Qualifies |",
             "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for r in scores["rows"]:
        lines.append(f"| {r['seed']} | {r['carry_early']:.6f} | {r['reset_early']:.6f} | "
                     f"{r['carry']:.6f} | {r['reset']:.6f} | {r['gain']:.6f} | "
                     f"{r['lesion']:.6f} | {r['bayes']:.6f} | {r['window10']:.6f} | {r['qualifies']} |")
    lines += ["", "| Seed | Bayes regret | Bayes advantage recovered | Window10 gap |",
              "| --- | --- | --- | --- |"]
    for r in scores["rows"]:
        fraction = r["bayes_advantage_recovered"]
        fraction = "undefined" if fraction is None else f"{fraction:.6f}"
        lines.append(f"| {r['seed']} | {r['bayes_regret']:.6f} | {fraction} | {r['window10_gap']:.6f} |")
    lines += ["", f"Qualifying seeds: {scores['qualifying_seeds']}/{scores['n']}.", "",
              "Frozen discovery gate: gain and history-lesion loss both at least 0.10 in at least 6/8 seeds.",
              "Bayes references are supplied analytic comparators, not learned mechanisms.", ""]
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
    OUT.mkdir(parents=True, exist_ok=True)
    if (OUT / "raw.json").exists():
        raise SystemExit("Existing raw.json: use --score; do not overwrite discovery")
    source_sha = {p: sha(p) for p in SOURCES}
    prov = provenance("run_p5i_immediate")
    if not prov["tracked_tree_clean"]:
        raise SystemExit("Commit design and tests before discovery (tracked tree is dirty)")
    cfg = Config(gamma=0.)
    raw = {"kind": "engineering_discovery", "seeds": list(SEEDS), "config": asdict(cfg),
           "source_sha256": source_sha, "provenance": prov, "runs": [], "weights_sha256": {}}
    weight_dir = OUT / "weights"
    weight_dir.mkdir(exist_ok=True)
    for seed in SEEDS:
        print(f"Training discovery seed {seed}", flush=True)
        run, weights = run_seed(seed, cfg)
        for arm, state in weights.items():
            path = weight_dir / f"seed{seed}_{arm}.pt"
            torch.save(state, path)
            raw["weights_sha256"][str(path)] = sha(path)
        raw["runs"].append(run)
        (OUT / "raw.json").write_text(json.dumps(raw, indent=2) + "\n", encoding="utf-8")
        write_scores(raw)
        print(f"Completed seed {seed}: carry={run['metrics']['CARRY']['late']:.4f}, "
              f"reset={run['metrics']['RESET']['late']:.4f}", flush=True)
    if {p: sha(p) for p in SOURCES} != source_sha:
        raise RuntimeError("Sources changed during discovery")


if __name__ == "__main__":
    main()
