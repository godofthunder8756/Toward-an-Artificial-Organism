"""P5n discovery and checkpoint replay. Run from lab/."""

import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
import json
import multiprocessing
from pathlib import Path
from statistics import median
import subprocess
import time

import numpy as np
import torch

from tools.provenance import record
from trackc_swap.monitor_forecast import CONDITIONS, SEEDS, measure, predictions, run_seed, sha

OUT = Path("p5n_forecast/discovery")
SOURCES = ("../docs/P5N_FORECAST_PROTOCOL.md", "run_p5n_forecast.py", "test_p5n_forecast.py",
           "trackc_swap/monitor_forecast.py", "trackc_swap/monitor_bridge.py",
           "p5m_bridge/discovery/raw.json", "bridge_inputs/p0d/historical_provenance.json")


def score(runs):
    count = sum(all(run["conditions"]["MIXED_CARRY"]["metrics"][k] >= .00025
                    for k in ("history_gain", "transplant_loss")) for run in runs)
    complete = tuple(sorted(run["seed"] for run in runs)) == SEEDS
    valid = all(c["batch_checks"] and c["donor_application"] >= .99
                and c["metrics"]["finite_predictions"] and c["metrics"]["test_batches"] == 28
                and c["metrics"]["n"] >= 1000 and c["metrics"]["errors"] >= 50
                and c["metrics"]["n"] - c["metrics"]["errors"] >= 50
                for run in runs for c in run["conditions"].values())
    if not complete:
        status = "INCOMPLETE"
    elif not valid:
        status = "UNDETERMINED"
    elif count >= 6:
        status = "FORECAST_HISTORY_DISCOVERY"
    else:
        status = "NOT_DEMONSTRATED_AT_FIXED_BUDGET"
    return {"status": status, "qualifying": count, "runs": len(runs)}


def render(runs):
    result = score(runs)
    text = ["# P5n acquired monitor history forecasting", "",
            f"**{result['status']}**. Joint passes {result['qualifying']}/{result['runs']}.", ""]
    for condition in CONDITIONS:
        text += [f"## {condition}", "",
                 "| Substrate | Suffix rival | FULL Brier | History gain | Batch SE | Swap loss | vs confidence | vs full logistic | Clear targets |",
                 "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
        rows = [r["conditions"][condition]["metrics"] for r in runs]
        for run, m in zip(runs, rows):
            text.append(f"| {run['seed']} | {m['suffix_rival']} | {m['test']['full']:.6f} | "
                        f"{m['history_gain']:+.6f} | {m['batch_mean_gain_se']:.6f} | {m['transplant_loss']:+.6f} | "
                        f"{m['confidence_gain']:+.6f} | {m['statistical_gain']:+.6f} | {m['n']} |")
        if rows:
            text += ["", "Median " + ", ".join(f"{k} {median(m[k] for m in rows):+.6f}"
                                              for k in ("history_gain", "transplant_loss", "confidence_gain",
                                                        "statistical_gain")) + ".", ""]
    return "\n".join(text) + "\n"


def write_evidence(raw):
    for name, contents in (("raw.json", json.dumps(raw, indent=2) + "\n"),
                           ("REPORT.md", render(raw["runs"]))):
        path = OUT / name
        temporary = path.with_suffix(".tmp")
        temporary.write_bytes(contents.encode("utf-8"))
        temporary.replace(path)


def verify(raw):
    torch.set_num_threads(1)
    root = Path.cwd().parent
    provenance = raw["provenance"]
    for filename, expected in (provenance["modules_sha256"] | raw["sources"]).items():
        path = Path(filename)
        relative = path.resolve().relative_to(root).as_posix()
        frozen = subprocess.check_output(["git", "show", provenance["git_head"] + ":" + relative])
        if sha(path) != expected or path.read_bytes().replace(b"\r\n", b"\n") != frozen.replace(b"\r\n", b"\n"):
            raise ValueError(f"Source verification failed: {filename}")
    checks = 0
    for run in raw["runs"]:
        for condition, item in run["conditions"].items():
            files = [Path(k) for k, v in item["artifacts"].items()]
            for path in files:
                if sha(path) != item["artifacts"][str(path)]:
                    raise ValueError(f"Artifact hash mismatch: {path}")
            prefix = OUT / "artifacts" / f"{run['seed']}_{condition}"
            with np.load(prefix.with_suffix(".npz"), allow_pickle=False) as data:
                weights = torch.load(prefix.with_suffix(".pt"), map_location="cpu", weights_only=True)
                recomputed = predictions(data, weights, run["seed"])
            with np.load(prefix.with_suffix(".pred.npz"), allow_pickle=False) as saved:
                if set(saved.files) != set(recomputed) or not all(np.array_equal(saved[k], v) for k, v in recomputed.items()):
                    raise ValueError(f"Prediction replay differs: {prefix}")
            if measure(recomputed) != item["metrics"]:
                raise ValueError(f"Metric replay differs: {prefix}")
            checks += 1
    if (OUT / "REPORT.md").read_bytes() != render(raw["runs"]).encode("utf-8"):
        raise ValueError("Report bytes differ")
    print(json.dumps({"condition_replays": checks, "exact_predictions": True, "report_bytes": True,
                      "sources_and_artifacts_verified": True, "design_commit": provenance["git_head"]}, indent=2))


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args()
    if args.verify:
        verify(json.loads((OUT / "raw.json").read_text(encoding="utf-8")))
        return
    provenance = record("run_p5n_forecast")
    if not provenance["tracked_tree_clean"]:
        raise SystemExit("Commit study sources before collecting data")
    OUT.mkdir(parents=True, exist_ok=False)
    (OUT / "artifacts").mkdir()
    start = time.perf_counter()
    raw = {"provenance": provenance, "sources": {p: sha(p) for p in SOURCES}, "runs": []}
    write_evidence(raw)
    with ProcessPoolExecutor(max_workers=4, mp_context=multiprocessing.get_context("spawn")) as pool:
        pending = {pool.submit(run_seed, seed, str(OUT / "artifacts")): seed for seed in SEEDS}
        for future in as_completed(pending):
            raw["runs"].append(future.result())
            raw["runs"].sort(key=lambda row: row["seed"])
            raw["wall_seconds"] = time.perf_counter() - start
            write_evidence(raw)
    print(score(raw["runs"]), flush=True)


if __name__ == "__main__":
    main()
