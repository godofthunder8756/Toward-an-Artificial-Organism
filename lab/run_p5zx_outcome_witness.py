"""Learn correction gains from exactly paired live payoff."""

import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
import json
import multiprocessing
from pathlib import Path
from statistics import median

import numpy as np
import torch

import run_p5z_maintainer as prior
import run_p5zt_witness_repair as repair
import run_p5zu_live_witness as live
from tools.provenance import record
from trackc_swap.monitor_forecast import SEEDS, sha

OUT = Path("p5zx_outcome_witness/discovery")
OFFSETS = range(3200, 3206)
SOURCE = live.OUT / "raw.json"
SOURCES = ("../docs/P5ZX_OUTCOME_TRAINED_WITNESS_PROTOCOL.md", "run_p5zx_outcome_witness.py",
           "test_p5zx_outcome_witness.py", str(SOURCE), *live.SOURCES)
ARMS = ("GAIN", "DISTANCE", "STATE_ONLY", "YOKE", "HINDSIGHT", "STAY")
LOCKED = ("middle", "payload", "current", "prediction", "installed", "history_audit", "clear", "batch", "fault")
REPLAYS = ("payoff", "head", "choice", "risk", "late")


def columns(trace):
    h = trace["current"]
    error = np.abs(trace["prediction"] - live.read_projection(h, trace["projection"]))
    return repair.features(h, error), repair.features(h, np.zeros_like(error))


def payoff_selector(unpaid, paid, choice):
    shape = (len(choice),) + (1,) * (unpaid.ndim - 1)
    return np.where(choice.reshape(shape), paid, unpaid)


def coherent(stay, paid, check):
    return (not stay["spent"].any() and paid["spent"].all()
            and all(np.array_equal(stay[k], paid[k]) and np.array_equal(stay[k], check[k]) for k in LOCKED)
            and all(np.array_equal(payoff_selector(stay[k], paid[k], check["spent"]), check[k]) for k in REPLAYS))


def fit_models(stay, paid, projector):
    a, b = columns(stay | {"projection": projector})
    value = paid["payoff"].sum(axis=1) - stay["payoff"].sum(axis=1)
    fits = {k: prior.fit(x, value[:, None]) for k, x in (("GAIN", a), ("STATE_ONLY", b))}
    return fits, value


def allocations(stay, paid, distance, fits, projector, partner):
    state, blind = columns(stay | {"projection": projector})
    quota, groups = distance["spent"], distance["batch"]
    effect = paid["payoff"].sum(axis=1) - stay["payoff"].sum(axis=1)
    return {"GAIN": repair.matched_spending(groups, quota, repair.predict(state, fits["GAIN"])),
            "DISTANCE": quota,
            "STATE_ONLY": repair.matched_spending(groups, quota, repair.predict(blind, fits["STATE_ONLY"])),
            "YOKE": quota[partner],
            "HINDSIGHT": repair.matched_spending(groups, quota, effect),
            "STAY": np.zeros_like(quota)}


def score(stay, paid, masks, groups):
    y0, y1 = stay["payoff"].sum(axis=1), paid["payoff"].sum(axis=1)
    value = {a: float(payoff_selector(y0, y1, v).mean()) for a, v in masks.items()}
    quota = np.bincount(groups, weights=masks["DISTANCE"])
    valid = all(np.array_equal(np.bincount(groups, weights=v), quota) for a, v in masks.items() if a != "STAY")
    gate = lambda arm: min(value[arm] - value[a] for a in ("DISTANCE", "YOKE", "STATE_ONLY")) >= .01
    return {"values": value, "valid": bool(valid), "gate": bool(gate("GAIN")), "room": bool(gate("HINDSIGHT")),
            "helps": float((y1 > y0).mean()), "harms": float((y1 < y0).mean()),
            "allocate": float((masks["GAIN"] != masks["YOKE"]).mean()),
            "tokens": int(masks["DISTANCE"].sum())}


def slice_trace(t, use):
    return {k: v[use] for k, v in t.items()}


def merge(parts):
    return {k: np.concatenate([v[k] for v in parts]) for k in parts[0]}


def training(seed, inputs, model, basis, projector, policy, record):
    archived = {a: prior.read_file(record["arms"][a]) for a in ("HEALTHY", "STAY", "DISTANCE", "YOKE", "STATE_ONLY")}
    healthy, stay = archived["HEALTHY"], archived["STAY"]
    parts, validity = [], []
    for b in np.unique(stay["batch"]):
        use = stay["batch"] == b
        trace, valid = live.batch(seed, int(b), inputs, model, basis, projector, (policy[0], -np.inf),
                                  "DISTANCE", slice_trace(healthy, use), None)
        validity.append(valid[0])
        parts.append(trace)
    paid = merge(parts)
    valid = all(validity) and all(coherent(stay, paid, archived[a]) for a in ("DISTANCE", "YOKE", "STATE_ONLY"))
    return paid, fit_models(stay, paid, projector), valid


def job(seed, directory):
    torch.set_num_threads(1)
    inputs, model, basis, projector, policy, lineage = live.references(seed)
    old = json.loads(SOURCE.read_text(encoding="utf-8"))["runs"]
    row = next(r for r in old if r["seed"] == seed)
    if not row["valid"] or row["lineage"] != lineage:
        raise ValueError("The original trace is incomplete or changed")
    train, (fits, effect), valid = training(seed, inputs, model, basis, projector, policy, row)
    traces, assignments, checked = {k: [] for k in ("HEALTHY", "STAY", "PAID", "DISTANCE", "GAIN")}, [], []
    for b in OFFSETS:
        h, ok = live.batch(seed, b, inputs, model, basis, projector, policy, "HEALTHY", None, None)
        checked.append(ok[0])
        p, ok = live.batch(seed, b, inputs, model, basis, projector, (policy[0], -np.inf), "DISTANCE", h, None)
        checked.append(ok[0])
        s, ok = live.batch(seed, b, inputs, model, basis, projector, policy, "STAY", h, None)
        checked.append(ok[0])
        d, ok = live.batch(seed, b, inputs, model, basis, projector, policy, "DISTANCE", h, None)
        checked.append(ok[0])
        partner = live.faults(seed, b, len(s["spent"]))["partner"]
        choose = allocations(s, p, d, fits, projector, partner)
        forced = np.empty_like(choose["GAIN"])
        forced[partner] = choose["GAIN"]
        g, ok = live.batch(seed, b, inputs, model, basis, projector, policy, "YOKE", h, {"spent": forced})
        checked.append(ok[0])
        valid = valid and np.array_equal(choose["GAIN"], g["spent"]) and coherent(s, p, d) and coherent(s, p, g)
        assignments.append(choose)
        for key, tape in zip(traces, (h, s, p, d, g)):
            traces[key].append(tape)
    actual = {a: merge(episodes) for a, episodes in traces.items()}
    masks = merge(assignments)
    scores = score(actual["STAY"], actual["PAID"], masks, actual["STAY"]["batch"])
    print(f"{seed}: exact payoff pairing {valid}, value gate {scores['gate']}, hindsight room {scores['room']}", flush=True)
    fitted = {f"{a}_{k}": x for a, z in fits.items() for k, x in z.items()}
    return {"seed": seed, "lineage": lineage, "valid": valid and all(checked) and scores["valid"], "results": scores,
            "trained": prior.save_file(directory, seed, "trained", fitted | {"effect": effect}),
            "train_paid": prior.save_file(directory, seed, "training_paid", train),
            "allocation": prior.save_file(directory, seed, "allocation", masks),
            "arms": {a: prior.save_file(directory, seed, a, v) for a, v in actual.items()}}


def report(runs):
    rows = [r["results"] for r in runs]
    n = len(rows)
    valid = tuple(r["seed"] for r in runs) == SEEDS and all(r["valid"] for r in runs)
    lines = ["# P5zx witness repair trained from payoff", "", f"Complete and valid {valid}. "
             f"Joint payoff gate {sum(r['gate'] for r in rows)}/{n}. "
             f"Equal-spend hindsight room {sum(r['room'] for r in rows)}/{n}.", "",
             "| Control | Median paired gain of outcome-trained allocation |",
             "| --- | ---: |"]
    for a in ARMS[1:]:
        d = median(r["values"]["GAIN"] - r["values"][a] for r in rows)
        lines.append(f"| {a} | {d:+.5f} |")
    lines.extend(("", f"Median payoffs improve on {median(r['helps'] for r in rows):.2%} "
                  f"and worsen on {median(r['harms'] for r in rows):.2%} of lives with the same correction."))
    return "\n".join(lines) + "\n"


def verify():
    torch.set_num_threads(1)
    raw = json.loads((OUT / "raw.json").read_text(encoding="utf-8"))
    if any(sha(p) != h for p, h in (raw["sources"] | raw["provenance"]["modules_sha256"]).items()):
        raise ValueError("Source hash mismatch")
    past = json.loads(SOURCE.read_text(encoding="utf-8"))["runs"]
    for r in raw["runs"]:
        seed = r["seed"]
        _, _, _, projector, _, lineage = live.references(seed)
        if lineage != r["lineage"]:
            raise ValueError("Lineage mismatch")
        old = next(z for z in past if z["seed"] == seed)
        paid = prior.read_file(r["train_paid"])
        stay = prior.read_file(old["arms"]["STAY"])
        for a in ("DISTANCE", "YOKE", "STATE_ONLY"):
            if not coherent(stay, paid, prior.read_file(old["arms"][a])):
                raise ValueError("Development outcomes differ")
        fitted, effect = fit_models(stay, paid, projector)
        archived = prior.read_file(r["trained"])
        if not np.array_equal(effect, archived["effect"]) or any(
                not np.array_equal(v, archived[f"{a}_{k}"]) for a, z in fitted.items() for k, v in z.items()):
            raise ValueError("Paired payoff fit differs")
        tapes = {a: prior.read_file(v) for a, v in r["arms"].items()}
        masks = []
        for b in OFFSETS:
            use = tapes["STAY"]["batch"] == b
            s, p, d, g = (slice_trace(tapes[a], use) for a in ("STAY", "PAID", "DISTANCE", "GAIN"))
            candidate = allocations(s, p, d, fitted, projector, live.faults(seed, b, len(s["spent"]))["partner"])
            if not coherent(s, p, d) or not coherent(s, p, g) or not np.array_equal(g["spent"], candidate["GAIN"]):
                raise ValueError("Deployment payoff differs")
            masks.append(candidate)
        combined = merge(masks)
        stored = prior.read_file(r["allocation"])
        if any(not np.array_equal(v, stored[k]) for k, v in combined.items()) or score(
                tapes["STAY"], tapes["PAID"], combined, tapes["STAY"]["batch"]) != r["results"]:
            raise ValueError("Allocation or report input differs")
    if (OUT / "REPORT.md").read_bytes() != report(raw["runs"]).encode():
        raise ValueError("Report differs")
    print("Replayed actual payoff tables, fitted allocators, and deployed outcomes exactly")


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument("--verify", action="store_true")
    if parser.parse_args().verify:
        verify()
        return
    provenance = record("run_p5zx_outcome_witness")
    if not provenance["tracked_tree_clean"]:
        raise SystemExit("Commit design before collecting the test")
    directory = OUT / "artifacts"
    directory.mkdir(parents=True, exist_ok=False)
    raw = {"provenance": provenance, "sources": {p: sha(p) for p in SOURCES}, "runs": []}
    with ProcessPoolExecutor(max_workers=4, mp_context=multiprocessing.get_context("spawn")) as pool:
        for future in as_completed(pool.submit(job, seed, str(directory)) for seed in SEEDS):
            raw["runs"].append(future.result())
            raw["runs"].sort(key=lambda r: r["seed"])
    (OUT / "raw.json").write_bytes((json.dumps(raw, indent=2) + "\n").encode())
    (OUT / "REPORT.md").write_bytes(report(raw["runs"]).encode())
    print(report(raw["runs"]))


if __name__ == "__main__":
    main()
