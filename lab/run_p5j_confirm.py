"""P5j frozen competence confirmation; run from lab/ [--score]."""
import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
from dataclasses import asdict
import hashlib
import json
import math
import multiprocessing
from pathlib import Path
import time

import torch

from tools.provenance import record as provenance
from trackc_swap.accumulate import Config, run_seed

SEEDS = tuple(range(7000, 7028))
OUT = Path("p5j_confirm/confirm")
SOURCES = ("run_p5j_confirm.py", "test_p5j_confirm.py", "trackc_swap/accumulate.py",
           "run_p5i_immediate.py", "../docs/P5I_IMMEDIATE_PROTOCOL.md",
           "../docs/P5J_CONFIRM_PROTOCOL.md", "../docs/P5J_FREEZE.md")


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def sign_p(successes, n=28):
    """Exact one-sided P(Binomial(n,.5)>=successes); ties count as failures."""
    if not 0 <= successes <= n:
        raise ValueError("Invalid sign count")
    return sum(math.comb(n, k) for k in range(successes, n + 1)) / 2 ** n


def holm(pvalues):
    order = sorted(range(len(pvalues)), key=lambda i: pvalues[i])
    adjusted = [0.] * len(pvalues)
    previous = 0.
    for rank, idx in enumerate(order):
        previous = max(previous, min(1., (len(pvalues) - rank) * pvalues[idx]))
        adjusted[idx] = previous
    return adjusted


def finite(value):
    if isinstance(value, dict):
        return all(finite(v) for v in value.values())
    if isinstance(value, list):
        return all(finite(v) for v in value)
    return isinstance(value, (float, int)) and math.isfinite(value)


def score(raw):
    rows = []
    for run in sorted(raw["runs"], key=lambda r: r["seed"]):
        m = run["metrics"]
        carry, reset, erased = (m[a]["late"] for a in ("CARRY", "RESET", "CARRY_RESET_EVAL"))
        bayes, window = m["BAYES"]["late"], m["WINDOW10"]["late"]
        room = bayes - reset
        rows.append({"seed": run["seed"], "carry": carry, "reset": reset, "erased": erased,
                     "carry_early": m["CARRY"]["early"], "reset_early": m["RESET"]["early"],
                     "gain": carry - reset, "lesion": carry - erased,
                     "gain_excess": carry - reset - .10, "lesion_excess": carry - erased - .10,
                     "bayes": bayes, "window10": window, "bayes_regret": bayes - carry,
                     "window10_gap": carry - window,
                     "bayes_advantage_recovered": (carry-reset)/room if room > 0 else None})
    complete = [r["seed"] for r in rows] == list(SEEDS)
    validity = {"finite_metrics": all(finite(r["metrics"]) for r in raw["runs"]),
                "reset_near_ceiling": sum(abs(r["reset"] - .6) <= .03 for r in rows) >= 21,
                "bayes_above_85": all(r["bayes"] > .85 for r in rows)}
    primaries = []
    if complete:
        for name in ("gain", "lesion"):
            successes = sum(r[name + "_excess"] > 0 for r in rows)
            primaries.append({"name": name, "successes": successes, "n": 28,
                              "p_one_sided": sign_p(successes)})
        for primary, adjusted in zip(primaries, holm([p["p_one_sided"] for p in primaries])):
            primary["p_holm"] = adjusted
    supported = complete and all(p["p_holm"] <= .05 for p in primaries)
    status = "SUPPORTED_BOUNDED_COMPETENCE" if supported else "NOT_ESTABLISHED"
    return {"status": (status if all(validity.values()) else "UNDETERMINED") if complete else "INCOMPLETE",
            "n": len(rows), "validity": validity, "primaries": primaries, "rows": rows}


def report(scores):
    lines = ["# P5j accumulation competence confirmation", "", f"Status: **{scores['status']}**", "",
             "Bounded accumulation competence only; no Layer 4/5 or consciousness claim.", "",
             f"Validity: {scores['validity']}", "",
             "Primaries: one-sided exact sign tests of excess over 0.10; ties count as failures.", "",
             "| Primary | Positive seeds | n | Exact p | Holm-adjusted p |",
             "| --- | --- | --- | --- | --- |"]
    for p in scores["primaries"]:
        lines.append(f"| {p['name']} | {p['successes']} | {p['n']} | {p['p_one_sided']:.12g} | {p['p_holm']:.12g} |")
    lines += ["", "Both adjusted p values must be <= 0.05, with all validity checks satisfied.", "",
              "| Seed | Carry early | Reset early | Carry late | Reset late | Erased carry | Gain | History lesion |",
              "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    for r in scores["rows"]:
        lines.append(f"| {r['seed']} | {r['carry_early']:.6f} | {r['reset_early']:.6f} | {r['carry']:.6f} | "
                     f"{r['reset']:.6f} | {r['erased']:.6f} | {r['gain']:.6f} | {r['lesion']:.6f} |")
    lines += ["", "Descriptive references (not additional primaries):", "",
              "| Seed | Bayes | Window10 | Bayes regret | Bayes advantage recovered | Window10 gap |",
              "| --- | --- | --- | --- | --- | --- |"]
    for r in scores["rows"]:
        fraction = r["bayes_advantage_recovered"]
        fraction = "undefined" if fraction is None else f"{fraction:.6f}"
        lines.append(f"| {r['seed']} | {r['bayes']:.6f} | {r['window10']:.6f} | {r['bayes_regret']:.6f} | "
                     f"{fraction} | {r['window10_gap']:.6f} |")
    return "\n".join(lines) + "\n"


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
        raise SystemExit("Existing raw.json: use --score; confirmation cannot be overwritten")
    sources = {p: sha(p) for p in SOURCES}
    prov = provenance("run_p5j_confirm")
    if not prov["tracked_tree_clean"]:
        raise SystemExit("Commit frozen protocol, implementation and tests before training")
    cfg = Config(gamma=0.)
    started = time.perf_counter()
    raw = {"kind": "confirmatory", "seeds": list(SEEDS), "config": asdict(cfg),
           "workers": 4, "source_sha256": sources, "provenance": prov, "runs": [], "weights_sha256": {},
           "wall_seconds": 0.}
    raw_path = OUT / "raw.json"
    raw_path.write_text(json.dumps(raw, indent=2) + "\n", encoding="utf-8")
    weights_dir = OUT / "weights"
    weights_dir.mkdir(exist_ok=True)
    with (OUT / "run.log").open("x", encoding="utf-8") as log:
        def logline(message):
            print(message, flush=True)
            log.write(message + "\n"); log.flush()
        logline("Starting 28 frozen confirmation seeds with four spawn workers")
        with ProcessPoolExecutor(max_workers=4, mp_context=multiprocessing.get_context("spawn")) as pool:
            futures = {pool.submit(run_seed, seed, cfg): seed for seed in SEEDS}
            for future in as_completed(futures):
                seed = futures[future]
                try:
                    run, weights = future.result()
                except BaseException as error:
                    logline(f"ERROR seed {seed}: {type(error).__name__}: {error}")
                    raise
                for arm, state in weights.items():
                    path = weights_dir / f"seed{seed}_{arm}.pt"
                    torch.save(state, path)
                    raw["weights_sha256"][str(path)] = sha(path)
                raw["runs"].append(run)
                raw["runs"].sort(key=lambda r: r["seed"])
                raw["wall_seconds"] = time.perf_counter() - started
                raw_path.write_text(json.dumps(raw, indent=2) + "\n", encoding="utf-8")
                write_scores(raw)
                logline(f"Completed seed {seed} ({len(raw['runs'])}/28): "
                        f"carry={run['metrics']['CARRY']['late']:.6f} reset={run['metrics']['RESET']['late']:.6f}")
        if {p: sha(p) for p in SOURCES} != sources:
            raise RuntimeError("Sources changed during confirmation")
        raw["wall_seconds"] = time.perf_counter() - started
        raw_path.write_text(json.dumps(raw, indent=2) + "\n", encoding="utf-8")
        logline(f"Completed confirmation: {score(raw)['status']}")


if __name__ == "__main__":
    main()
