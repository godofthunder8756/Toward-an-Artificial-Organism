"""Learn maintenance action contrasts from paired, row-local rollouts."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import json
import multiprocessing
from pathlib import Path
import time
from unittest.mock import patch

import numpy as np
import torch

import run_p5s_streaming as streaming
import run_p5v_allocation as allocation
import run_p5w_independent as independent
import run_p5x_row_local as row_local
from run_p5u_functional import load_reference
from tools.provenance import record
from trackc_swap.monitor_forecast import SEEDS, sha

OUT = Path("p5y_paired/discovery")
TRAIN, CAL, TEST = range(600, 612), range(650, 656), range(700, 712)
SOURCES = ("../docs/P5Y_PAIRED_MAINTENANCE_PROTOCOL.md", "run_p5y_paired.py",
           "test_p5y_paired.py", str(row_local.OUT / "raw.json"), *row_local.SOURCES)


def fit(traces):
    passive = traces["ERASE"]
    keep = passive["keep"]
    x = allocation.previous.encode(passive["before"] * keep, keep).astype(np.float64)
    count = (~keep).sum(axis=1)
    outcomes = np.column_stack([traces[a]["payoff"].sum(axis=1) for a in allocation.ROUTES])
    y = outcomes - outcomes[:, :1] - allocation.COSTS
    loc = np.empty((4, 3, 48))
    scale = np.empty_like(loc)
    weights = np.empty_like(loc)
    mean = np.empty((4, 3))
    penalty = .1 * np.eye(48)
    for i, c in enumerate(allocation.COUNTS):
        k = count == c
        loc[i], scale[i] = x[k].mean(axis=0), x[k].std(axis=0).clip(min=.1)
        mean[i] = y[k].mean(axis=0)
        z = (x[k] - loc[i, 0]) / scale[i, 0]
        weights[i] = np.linalg.solve(z.T @ z / len(z) + penalty, z.T @ (y[k] - mean[i]) / len(z)).T
    return {"loc": loc, "scale": scale, "weights": weights, "mean": mean}


def pair_audit(traces, comparison):
    return independent.outcomes({**{a: traces[a] for a in allocation.ROUTES}, "RANDOM": traces[comparison]})


def job(seed, directory):
    torch.set_num_threads(1)
    *inputs, source = streaming.load(seed)
    neural, ridge, digest = load_reference(seed)
    inputs.extend((neural, ridge))
    result = {"seed": seed, "source": source, "reference": digest, "outputs": {},
              "training": {}, "pairing": {}}

    def collect(arm, offsets, rules, key, items):
        trace, valid, rate = allocation.collect(seed, inputs, arm, rules, offsets)
        file = allocation.save_file(directory, seed, key, trace)
        items[arm] = file | {"valid": valid, "damage_application": rate, "metrics": allocation.measure(trace)}
        return trace

    with (patch.object(streaming.live, "ConsumerWorld", row_local.RowLocalWorld),
          patch.object(streaming, "make_runner", independent.independent_runner),
          patch.object(torch, "multinomial", independent.categorical)):
        training = {a: collect(a, TRAIN, None, f"train_{a}", result["training"])
                    for a in (*allocation.ROUTES, "RANDOM")}
        result["pairing"]["training"] = pair_audit(training, "RANDOM")
        rules = fit(training)
        calibration_items = {}
        calibration = collect("FULL", CAL, rules, "calibration", calibration_items)
        rules["freq"] = allocation.frequency(calibration)
        result["calibration"] = calibration_items["FULL"]
        result["fitted"] = allocation.save_file(directory, seed, "fitted", rules)
        testing = {a: collect(a, TEST, rules, a, result["outputs"]) for a in allocation.ARMS}
    for a in allocation.ARMS[:3]:
        result["pairing"][a] = pair_audit(testing, a)
    result["disagreement"] = allocation.disagreement(testing["FULL"], rules)
    print(f"{seed}: replay {sum(v['replay'] for v in result['pairing'].values())}/4", flush=True)
    return result


def report(raw):
    runs = raw["runs"]
    label, _, _ = allocation.score(runs)
    reference = allocation.report(runs).replace("P5v learned maintenance allocation", "P5y paired maintenance contrasts")
    valid = all(all(p["replay"] for p in r["pairing"].values())
                and all(a["valid"] for a in r["training"].values()) and r["calibration"]["valid"] for r in runs)
    if runs and not valid:
        return reference.replace(label, "OUTCOME_PAIRING_UNRESOLVED")
    return reference


def verify():
    torch.set_num_threads(1)
    raw = json.loads((OUT / "raw.json").read_text(encoding="utf-8"))
    if any(sha(k) != h for k, h in (raw["sources"] | raw["provenance"]["modules_sha256"]).items()):
        raise ValueError("Source hash mismatch")
    for run in raw["runs"]:
        seed = run["seed"]
        *_, source = streaming.load(seed)
        neural, ridge, digest = load_reference(seed)
        if source != run["source"] or digest != run["reference"]:
            raise ValueError("Checkpoint mismatch")
        training = {k: allocation.read_file(v) for k, v in run["training"].items()}
        testing = {k: allocation.read_file(v) for k, v in run["outputs"].items()}
        calibration = allocation.read_file(run["calibration"])
        rules = allocation.read_file(run["fitted"])
        fit_again = fit(training) | {"freq": allocation.frequency(calibration)}
        if any(not np.array_equal(x, rules[k]) for k, x in fit_again.items()):
            raise ValueError("Fit replay mismatch")
        for traces, offsets, items in ((training, TRAIN, run["training"]), (testing, TEST, run["outputs"])):
            for arm, tr in traces.items():
                allocation.replay(seed, arm, rules, offsets, neural, ridge, tr)
                if allocation.measure(tr) != items[arm]["metrics"]:
                    raise ValueError("Metric replay mismatch")
        allocation.replay(seed, "FULL", rules, CAL, neural, ridge, calibration)
        if allocation.measure(calibration) != run["calibration"]["metrics"]:
            raise ValueError("Calibration metric replay mismatch")
        replay = {"training": pair_audit(training, "RANDOM")} | {
            a: pair_audit(testing, a) for a in allocation.ARMS[:3]}
        if replay != run["pairing"] or allocation.disagreement(testing["FULL"], rules) != run["disagreement"]:
            raise ValueError("Pairing or disagreement replay mismatch")
    if (OUT / "REPORT.md").read_bytes() != report(raw).encode():
        raise ValueError("Report mismatch")
    print(f"Replayed {len(raw['runs'])} fits, all routes and the report")


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument("--verify", action="store_true")
    if parser.parse_args().verify:
        verify()
        return
    provenance = record("run_p5y_paired")
    if not provenance["tracked_tree_clean"]:
        raise SystemExit("Commit design before collection")
    directory = OUT / "artifacts"
    directory.mkdir(parents=True, exist_ok=False)
    start = time.perf_counter()
    with ProcessPoolExecutor(max_workers=4, mp_context=multiprocessing.get_context("spawn")) as pool:
        runs = list(pool.map(job, SEEDS, [str(directory)] * len(SEEDS)))
    raw = {"provenance": provenance, "sources": {p: sha(p) for p in SOURCES}, "runs": runs,
           "wall_seconds": time.perf_counter() - start}
    (OUT / "raw.json").write_bytes((json.dumps(raw, indent=2) + "\n").encode())
    (OUT / "REPORT.md").write_bytes(report(raw).encode())
    print(report(raw))


if __name__ == "__main__":
    main()
