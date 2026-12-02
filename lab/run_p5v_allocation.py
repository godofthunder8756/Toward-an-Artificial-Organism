"""Learn costly carrier maintenance decisions from live randomized outcomes."""

import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
import json
import multiprocessing
from pathlib import Path
from statistics import median
import time
from unittest.mock import patch

import numpy as np
import torch

import run_p5s_streaming as streaming
import run_p5t_restore as previous
from run_p5u_functional import load_reference
from tools.provenance import record
from trackc_swap.monitor_forecast import SEEDS, sha

OUT = Path("p5v_allocation/discovery")
ROUTES = ("ERASE", "RIDGE", "ACTIVE")
COSTS = np.array([0., .01, .03])
COUNTS = (0, 6, 12, 18)
ARMS = ("FULL", "SEVERITY", "SHUFFLED", *ROUTES)
TRAIN, CAL, TEST = range(200, 224), range(300, 306), range(400, 412)
SOURCES = ("../docs/P5V_MAINTENANCE_ALLOCATION_PROTOCOL.md", "run_p5v_allocation.py",
           "test_p5v_allocation.py", str(previous.OUT / "raw.json"), *previous.SOURCES[3:])


def masks(rng, n):
    ranks = np.argsort(np.argsort(rng.random((n, 24)), axis=1), axis=1)
    return ranks >= rng.choice(COUNTS, size=n)[:, None]


def fit(trace):
    keep, action = trace["keep"], trace["action"]
    features = previous.encode(trace["before"] * keep, keep).astype(np.float64)
    count = (~keep).sum(axis=1)
    net = trace["payoff"].sum(axis=1) - COSTS[action]
    loc = np.empty((4, 3, 48))
    scale = np.empty_like(loc)
    weights = np.empty_like(loc)
    mean = np.empty((4, 3))
    penalty = .1 * np.eye(48)
    for i, c in enumerate(COUNTS):
        for a in range(3):
            use = (count == c) & (action == a)
            x, y = features[use], net[use]
            loc[i, a], scale[i, a] = x.mean(axis=0), x.std(axis=0).clip(min=.1)
            mean[i, a] = y.mean()
            xx = (x - loc[i, a]) / scale[i, a]
            weights[i, a] = np.linalg.solve(xx.T @ xx / len(x) + penalty, xx.T @ (y - mean[i, a]) / len(x))
    return {"loc": loc, "scale": scale, "weights": weights, "mean": mean}


def decisions(arm, damaged, keep, rules, rng):
    if arm in ROUTES:
        return np.full(len(keep), ROUTES.index(arm), dtype=np.int8)
    if arm == "RANDOM":
        return rng.integers(3, size=len(keep), dtype=np.int8)
    count = (~keep).sum(axis=1) // 6
    if arm == "SHUFFLED":
        cutoffs = rules["freq"].cumsum(axis=1)[count, :2]
        return (rng.random(len(keep))[:, None] >= cutoffs).sum(axis=1).astype(np.int8)
    values = rules["mean"][count]
    if arm == "FULL":
        features = previous.encode(damaged, keep).astype(np.float64)[:, None, :]
        x = (features - rules["loc"][count]) / rules["scale"][count]
        values = values + (x * rules["weights"][count]).sum(axis=2)
    return values.argmax(axis=1).astype(np.int8)


def random_stream(seed, offset):
    return np.random.default_rng(np.random.SeedSequence([seed, 80400 + offset, 806]))


def apply_routes(damaged, keep, actions, neural, ridge, restore):
    output = damaged.copy()
    for a, route in enumerate(ROUTES[1:], 1):
        use = actions == a
        if use.any():
            output[use] = restore(route, damaged[use], keep[use], neural, ridge)
    return output


def run_batch(seed, inputs, arm, rules, offset):
    rng = random_stream(seed, offset)
    used = []
    restore = previous.restore

    def choose(_arm, damaged, keep, neural, ridge):
        actions = decisions(arm, damaged, keep, rules, rng)
        used.append(actions)
        return apply_routes(damaged, keep, actions, neural, ridge, restore)

    with patch.object(previous, "masks", masks), patch.object(previous, "restore", choose):
        state, donors, controller, stats, params, neural, ridge = inputs
        trace, audit = previous.simulated_batch(seed, state, donors, controller, stats, params,
                                                "ALLOCATION", neural, ridge, offset)
    action = np.full(len(trace["keep"]), -1, dtype=np.int8)
    for i, actions in enumerate(used):
        action[trace["restore_group"] == i] = actions
    if (action < 0).any():
        raise ValueError("Maintenance opportunity absent")
    return {**trace, "action": action}, audit


def collect(seed, inputs, arm, rules, offsets):
    parts, audits = zip(*(run_batch(seed, inputs, arm, rules, b) for b in offsets))
    trace = {k: np.concatenate([part[k] for part in parts]) for k in parts[0]}
    donor_rate = sum(a[2] for a in audits) / max(1, sum(a[1] for a in audits))
    return trace, all(a[0] for a in audits) and donor_rate >= .99, donor_rate


def frequency(trace):
    count = (~trace["keep"]).sum(axis=1)
    return np.stack([np.bincount(trace["action"][count == c], minlength=3)
                     for c in COUNTS]) / np.array([(count == c).sum() for c in COUNTS])[:, None]


def measure(trace):
    action, keep = trace["action"], trace["keep"]
    payoff = trace["payoff"].sum(axis=1)
    net = payoff - COSTS[action]
    count = (~keep).sum(axis=1)
    return {"gross": float(payoff.mean()), "tariff": float(COSTS[action].mean()), "net": float(net.mean()),
            "frequency": frequency(trace).tolist(), "allocation": np.bincount(action, minlength=3).tolist(),
            "batch_net": [float(net[trace["batch"] == b].mean()) for b in np.unique(trace["batch"])],
            "net_by_count": [float(net[count == c].mean()) for c in COUNTS]}


def disagreement(trace, rules):
    keep = trace["keep"]
    severity = decisions("SEVERITY", trace["before"] * keep, keep, rules, None)
    return float((trace["action"] != severity).mean())


def save_file(directory, seed, name, arrays):
    file = Path(directory) / f"{seed}_{name}.npz"
    np.savez_compressed(file, **arrays)
    return {"path": str(file), "sha256": sha(file)}


def job(seed, directory):
    torch.set_num_threads(1)
    *inputs, source = streaming.load(seed)
    neural, ridge, digest = load_reference(seed)
    inputs.extend((neural, ridge))
    result = {"seed": seed, "source": source, "reference": digest, "outputs": {}}
    rules = None
    for key, policy, offsets in (("training", "RANDOM", TRAIN), ("calibration", "FULL", CAL),
                                 *((a, a, TEST) for a in ARMS)):
        trace, valid, rate = collect(seed, inputs, policy, rules, offsets)
        item = save_file(directory, seed, key, trace) | {"valid": valid, "donor_application": rate}
        result["outputs"][key] = item | {"metrics": measure(trace)}
        if key == "training":
            rules = fit(trace)
        elif key == "calibration":
            rules["freq"] = frequency(trace)
            result["fitted"] = save_file(directory, seed, "fitted", rules)
        elif key == "FULL":
            result["disagreement"] = disagreement(trace, rules)
    print(f"Completed maintenance allocation on seed {seed}", flush=True)
    return result


def score(runs):
    rows = []
    for run in runs:
        metrics = {key: run["outputs"][key]["metrics"] for key in ARMS}
        full = metrics["FULL"]["net"]
        differences = {key: full - metrics[key]["net"] for key in ARMS[1:]}
        rival = min(differences, key=differences.get)
        paired = np.array(metrics["FULL"]["batch_net"]) - metrics[rival]["batch_net"]
        rows.append({"seed": run["seed"], "difference": differences, "rival": rival,
                     "se": float(paired.std(ddof=1) / np.sqrt(len(paired))),
                     "disagreement": run["disagreement"], "net": full,
                     "tariff": metrics["FULL"]["tariff"], "allocation": metrics["FULL"]["allocation"]})
    passed = sum(min(row["difference"].values()) >= .01 and row["disagreement"] >= .05 for row in rows)
    if tuple(r["seed"] for r in runs) != SEEDS:
        label = "INCOMPLETE"
    elif not all(a["valid"] for r in runs for a in r["outputs"].values()):
        label = "UNDETERMINED"
    elif passed >= 6:
        label = "CONTEXTUAL_MAINTENANCE_DISCOVERY"
    else:
        label = "CONTEXTUAL_MAINTENANCE_NOT_DEMONSTRATED"
    return label, passed, rows


def report(runs):
    label, passed, rows = score(runs)
    lines = ["# P5v learned maintenance allocation", "", f"**{label}**.", "",
             f"Joint gate {passed}/{len(rows)}.", "",
             "| Seed | Full net | vs severity | vs shuffled | vs passive | vs ridge | vs neural | Paired SE | Different route |",
             "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for row in rows:
        changes = " | ".join(f"{x:+.5f}" for x in row["difference"].values())
        lines.append(f"| {row['seed']} | {row['net']:.5f} | {changes} | "
                     f"{row['se']:.5f} | {row['disagreement']:.2%} |")
    if rows:
        lines.extend(("", f"Median difference from severity {median(r['difference']['SEVERITY'] for r in rows):+.5f}."))
    return "\n".join(lines) + "\n"


def read_file(item):
    if sha(item["path"]) != item["sha256"]:
        raise ValueError("Artifact hash mismatch")
    with np.load(item["path"], allow_pickle=False) as z:
        return dict(z)


def replay(seed, arm, rules, offsets, neural, ridge, trace):
    base_batch = int(trace["batch"].min())
    keep = trace["keep"]
    damaged = trace["before"] * keep
    for index, offset in enumerate(offsets, base_batch):
        rng = random_stream(seed, offset)
        batch = trace["batch"] == index
        mask_rng = np.random.default_rng(np.random.SeedSequence([seed, 80400 + offset, 804]))
        if not np.array_equal(keep[batch], masks(mask_rng, batch.sum())):
            raise ValueError("Mask replay mismatch")
        for group in np.unique(trace["restore_group"][batch]):
            use = batch & (trace["restore_group"] == group)
            action = decisions(arm, damaged[use], keep[use], rules, rng)
            restored = apply_routes(damaged[use], keep[use], action, neural, ridge, previous.restore)
            if (not np.array_equal(action, trace["action"][use])
                    or not np.array_equal(restored, trace["after"][use])):
                raise ValueError("Maintenance replay mismatch")


def verify():
    torch.set_num_threads(1)
    raw = json.loads((OUT / "raw.json").read_text(encoding="utf-8"))
    if any(sha(k) != h for k, h in (raw["sources"] | raw["provenance"]["modules_sha256"]).items()):
        raise ValueError("Source hash mismatch")
    replayed = 0
    for run in raw["runs"]:
        seed = run["seed"]
        *_, source = streaming.load(seed)
        neural, ridge, digest = load_reference(seed)
        if source != run["source"] or digest != run["reference"]:
            raise ValueError("Source checkpoint mismatch")
        rules = read_file(run["fitted"])
        paired = None
        for key, item in run["outputs"].items():
            trace = read_file(item)
            arm, offsets = {"training": ("RANDOM", TRAIN), "calibration": ("FULL", CAL)}.get(key, (key, TEST))
            replay(seed, arm, rules, offsets, neural, ridge, trace)
            if key in ARMS:
                inputs = tuple(trace[k] for k in ("batch", "keep", "before", "restore_group"))
                if paired is None:
                    paired = inputs
                elif any(not np.array_equal(a, b) for a, b in zip(inputs, paired)):
                    raise ValueError("Pre-intervention states or masks differ between policies")
            if measure(trace) != item["metrics"]:
                raise ValueError("Metric replay mismatch")
            if key == "training" and any(not np.array_equal(x, rules[k]) for k, x in fit(trace).items()):
                raise ValueError("Fit replay mismatch")
            if key == "calibration" and not np.array_equal(frequency(trace), rules["freq"]):
                raise ValueError("Calibration replay mismatch")
            if key == "FULL" and disagreement(trace, rules) != run["disagreement"]:
                raise ValueError("Disagreement replay mismatch")
            replayed += 1
    if (OUT / "REPORT.md").read_bytes() != report(raw["runs"]).encode():
        raise ValueError("Report replay mismatch")
    print(f"{replayed} traces replayed with exact decisions, restoration, metrics and report")


def write(raw):
    for name, content in (("raw.json", json.dumps(raw, indent=2) + "\n"), ("REPORT.md", report(raw["runs"]))):
        path = OUT / name
        scratch = path.with_suffix(".tmp")
        scratch.write_bytes(content.encode())
        scratch.replace(path)


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument("--verify", action="store_true")
    if parser.parse_args().verify:
        verify()
        return
    provenance = record("run_p5v_allocation")
    if not provenance["tracked_tree_clean"]:
        raise SystemExit("Commit design before collection")
    OUT.mkdir(parents=True, exist_ok=False)
    (OUT / "artifacts").mkdir()
    raw = {"provenance": provenance, "sources": {p: sha(p) for p in SOURCES}, "runs": []}
    write(raw)
    start = time.perf_counter()
    with ProcessPoolExecutor(max_workers=4, mp_context=multiprocessing.get_context("spawn")) as pool:
        for future in as_completed([pool.submit(job, seed, str(OUT / "artifacts")) for seed in SEEDS]):
            raw["runs"].append(future.result())
            raw["runs"].sort(key=lambda r: r["seed"])
            raw["wall_seconds"] = time.perf_counter() - start
            write(raw)
    print(score(raw["runs"])[0], flush=True)


if __name__ == "__main__":
    main()
