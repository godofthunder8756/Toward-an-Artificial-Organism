"""Find joint repair capacity and learn matched-spend gains from paired live outcomes."""

import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
import json
import multiprocessing
from pathlib import Path
from statistics import median

import numpy as np
import torch

import run_p6g_live_cue_and_repair as live
from tools.provenance import record
from trackc_swap.monitor_forecast import SEEDS, sha

OUT = Path("p6h_joint_repair_allocation/discovery")
SOURCE = live.OUT / "raw.json"
OFFSETS = range(4000, 4006)
POLICIES = ("BALANCED", "PAYOFF", "QUERY", "STATE_ONLY", "LOCAL", "DISTANCE", "YOKE", "STAY")
SOURCES = ("../docs/P6H_JOINT_REPAIR_ALLOCATION_PROTOCOL.md", "run_p6h_joint_repair_allocation.py",
           "test_p6h_joint_repair_allocation.py", str(SOURCE), *live.SOURCES)


@torch.no_grad()
def features(tape, model, basis, p, blind=False):
    current = torch.from_numpy(tape["current"])
    residual = torch.from_numpy(tape["residual"])
    e = torch.zeros_like(residual) if blind else residual
    corrected = current if blind else current + e @ p.T
    before, after = model(current, e.abs()), model(corrected, torch.zeros_like(e))
    row, q = np.arange(len(current)), tape["query"]

    def body(z):
        h = live.streaming.repair_advance(model.carrier.controller.cell, z @ basis.T, "CARRY")
        logits = model.carrier.controller.head(h).numpy()
        return logits[:, 1] - logits[:, 0]

    pre_body, post_body = body(current), body(corrected)
    pre_world = before[0].sigmoid().numpy()[row, q]
    post_world = after[0].sigmoid().numpy()[row, q]
    return np.column_stack((current.numpy(), q, e.abs().numpy(), before[1].sigmoid().numpy(),
                            pre_world, post_world - pre_world, pre_body, post_body - pre_body))


def paired_gains(stay, paid):
    target = stay["target"]
    query = ((stay["answer"] > .5) != target).astype(np.int8) - ((paid["answer"] > .5) != target)
    payoff = paid["payoff"].sum(axis=1) - stay["payoff"].sum(axis=1)
    return np.column_stack((query, payoff))


def batch_frontier(query, payoff, quota):
    """Best payoff at each feasible integer query gain with exact spend."""
    sums = {}
    for k in (-1, 0, 1):
        descending = np.sort(payoff[query == k])[::-1]
        sums[k] = np.r_[0., np.cumsum(descending)]
    points = {}
    for plus in range(min(len(sums[1]) - 1, quota) + 1):
        for minus in range(min(len(sums[-1]) - 1, quota - plus) + 1):
            zero = quota - plus - minus
            if zero >= len(sums[0]):
                continue
            value = float(sums[1][plus] + sums[-1][minus] + sums[0][zero])
            distance = plus - minus
            points[distance] = max(points.get(distance, -np.inf), value)
    return points


def exact_frontier(gains, group, fixed):
    result = {0: 0.}
    for b in np.unique(group):
        ids = group == b
        points = batch_frontier(gains[ids, 0], gains[ids, 1], int(fixed[ids].sum()))
        merged = {}
        for q, p in result.items():
            for q2, p2 in points.items():
                merged[q + q2] = max(merged.get(q + q2, -np.inf), p + p2)
        result = merged
    return result


def ordered_allocations(seed, t, spent, model_features, rules):
    pred = {}
    for k, x in model_features.items():
        fit = rules[k]
        pred[k] = ((live.prior.features(x) - fit["center"]) / fit["scale"]) @ fit["weights"] + fit["mean"]
    rank = {"PAYOFF": pred["FULL"][:, 1], "QUERY": pred["FULL"][:, 0],
            "BALANCED": pred["FULL"].sum(axis=1), "STATE_ONLY": pred["BLIND"].sum(axis=1),
            "DISTANCE": np.abs(t["residual"]).sum(axis=1)}
    masks = {k: np.zeros_like(spent) for k in (*rank, "YOKE")}
    for b in np.unique(t["batch"]):
        j = np.flatnonzero(t["batch"] == b)
        count = spent[j].sum()
        for k, values in rank.items():
            top = np.argsort(-values[j], kind="stable")[:count]
            masks[k][j[top]] = True
        masks["YOKE"][j] = spent[j[live.prior.donors(seed, int(b) + 85107, len(j))]]
    return masks | {"LOCAL": spent, "STAY": np.zeros_like(spent)}


def summarize(arms, masks):
    stay, paid, local = (arms[a] for a in ("STAY", "PAID", "LOCAL"))
    n = len(stay["spent"])
    gains = paired_gains(stay, paid)
    group = stay["batch"]
    q = ((stay["answer"] > .5) != stay["target"]).mean()
    p = stay["payoff"].sum(axis=1).mean()
    valid = live.coherent(stay, paid, local)
    values = {}
    for k, choice in masks.items():
        actual = gains[choice].sum(axis=0) / n
        values[k] = {"query_error": float(q - actual[0]), "payoff": float(p + actual[1])}
        if k != "STAY":
            valid &= np.array_equal(np.bincount(group, weights=choice), np.bincount(group, weights=local["spent"]))
    frontier = exact_frontier(gains, group, local["spent"])
    rivals = ("DISTANCE", "YOKE")
    best_query = min(values[k]["query_error"] for k in rivals)
    best_payoff = max(values[k]["payoff"] for k in rivals)
    attainable = [p + value / n for query, value in frontier.items()
                  if best_query - (q - query / n) >= .005 - 1e-12]
    high = max(attainable, default=None)
    a, b = values["BALANCED"], values["STATE_ONLY"]
    result = {"valid": bool(valid), "values": values, "frontier": sorted([int(x), float(y)] for x, y in frontier.items()),
              "conditional_best_payoff_gain": None if high is None else float(high - best_payoff),
              "room": bool(high is not None and high - best_payoff >= .01 - 1e-12),
              "gain_gate": bool(best_query - a["query_error"] >= .005 and a["payoff"] - best_payoff >= .01
                                and a["payoff"] - a["query_error"] > b["payoff"] - b["query_error"])}
    return result


def source_rows():
    rows = json.loads(SOURCE.read_text(encoding="utf-8"))["runs"]
    other = live.source_rows()
    if tuple(r["seed"] for r in rows) != SEEDS or not all(r["valid"] for r in rows):
        raise ValueError("P6g archive incomplete or invalid")
    return list(zip(rows, other, strict=True))


def feature_pair(t, args):
    _, model, basis, p, _ = args
    return {k: features(t, model, basis, p, k == "BLIND") for k in ("FULL", "BLIND")}


def train(sources):
    x, y = [], []
    for row, reference in sources:
        seed = row["seed"]
        read = live.continued.read_file
        arms = {k: read(row["traces"][k]) for k in ("STAY", "PAID", "LOCAL")}
        if not live.coherent(arms["STAY"], arms["PAID"], arms["LOCAL"]):
            raise ValueError("Archived development outcomes do not replay")
        *args, lineage = live.references(seed, reference)
        if lineage != row["lineage"] or args[-1] != row["cutoff"]:
            raise ValueError("Development circuit lineage differs")
        x.append(feature_pair(arms["STAY"], args))
        y.append(paired_gains(arms["STAY"], arms["PAID"]))
    return {k: live.prior.fit(np.concatenate([v[k] for v in x]), np.concatenate(y)) for k in ("FULL", "BLIND")}


def job(source, rules, directory):
    torch.set_num_threads(1)
    seed = source["seed"]
    *args, lineage = live.references(seed, source)
    parts = {a: [] for a in live.ARMS}
    valid = True
    for offset in OFFSETS:
        healthy = None
        for k in live.ARMS:
            trace, ok = live.batch(seed, offset, args, k, healthy)
            valid &= ok
            if k == "HEALTHY":
                healthy = trace
            parts[k].append(trace)
    arms = {k: {f: np.concatenate([t[f] for t in z]) for f in z[0]} for k, z in parts.items()}
    stay = arms["STAY"]
    masks = ordered_allocations(seed, stay, arms["LOCAL"]["spent"], feature_pair(stay, args), rules)
    result = summarize(arms, masks)
    print(f"{seed}: paired {result['valid']}, exact joint room {result['room']}, learned gain {result['gain_gate']}",
          flush=True)
    save = live.continued.save_file
    return {"seed": seed, "lineage": lineage, "valid": valid and result["valid"], "result": result,
            "assignments": save(directory, seed, "assignments", masks),
            "traces": {k: save(directory, seed, k, t) for k, t in arms.items()}}


def report(runs):
    rows = [r["result"] for r in runs]
    n = len(rows)
    valid = tuple(r["seed"] for r in runs) == SEEDS and all(r["valid"] for r in runs)
    lines = ["# P6h exact joint repair allocation", "", f"Complete and valid {valid}.",
             f"Joint hindsight room {sum(r['room'] for r in rows)}/{n}. "
             f"Learned joint gain {sum(r['gain_gate'] for r in rows)}/{n}.", "",
             "| Allocation | Query error | Original payoff |", "| --- | ---: | ---: |"]
    for k in POLICIES:
        lines.append(f"| {k} | {median(r['values'][k]['query_error'] for r in rows):.2%} | "
                     f"{median(r['values'][k]['payoff'] for r in rows):.5f} |")
    values = [r["conditional_best_payoff_gain"] for r in rows if r["conditional_best_payoff_gain"] is not None]
    if values:
        lines.extend(("", f"Query margin feasible in {len(values)}/{n}; conditional median best payoff gain {median(values):+.5f}."))
    return "\n".join(lines) + "\n"


def flat(rules):
    return {f"{k}_{name}": v for k, fit in rules.items() for name, v in fit.items()}


def verify():
    torch.set_num_threads(1)
    raw = json.loads((OUT / "raw.json").read_text(encoding="utf-8"))
    if any(sha(p) != h for p, h in (raw["sources"] | raw["provenance"]["modules_sha256"]).items()):
        raise ValueError("Source hash mismatch")
    read = live.continued.read_file
    sources = source_rows()
    rules = train(sources)
    stored = read(raw["fitted"])
    if any(not np.array_equal(v, stored[k]) for k, v in flat(rules).items()):
        raise ValueError("Pooled gain fit differs")
    for r, (_, reference) in zip(raw["runs"], sources, strict=True):
        seed = r["seed"]
        *args, lineage = live.references(seed, reference)
        arms = {k: read(v) for k, v in r["traces"].items()}
        masks = ordered_allocations(seed, arms["STAY"], arms["LOCAL"]["spent"], feature_pair(arms["STAY"], args), rules)
        saved = read(r["assignments"])
        if (lineage != r["lineage"] or any(not np.array_equal(v, saved[k]) for k, v in masks.items())
                or summarize(arms, masks) != r["result"]):
            raise ValueError("Outcome table or frontier differs")
    if (OUT / "REPORT.md").read_text(encoding="utf-8") != report(raw["runs"]):
        raise ValueError("Report differs")
    print("Replayed pooled gain fits, exact spending, paired outcomes and joint frontiers")


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument("--verify", action="store_true")
    if parser.parse_args().verify:
        verify()
        return
    prov = record("run_p6h_joint_repair_allocation")
    if not prov["tracked_tree_clean"]:
        raise SystemExit("Commit design before collecting test worlds")
    torch.set_num_threads(1)
    directory = OUT / "artifacts"
    directory.mkdir(parents=True, exist_ok=False)
    sources = source_rows()
    rules = train(sources)
    raw = {"provenance": prov, "sources": {p: sha(p) for p in SOURCES}, "runs": [],
           "fitted": live.continued.save_file(directory, 0, "fitted", flat(rules))}
    with ProcessPoolExecutor(max_workers=4, mp_context=multiprocessing.get_context("spawn")) as pool:
        for f in as_completed(pool.submit(job, s, rules, str(directory)) for _, s in sources):
            raw["runs"].append(f.result())
    raw["runs"].sort(key=lambda r: r["seed"])
    (OUT / "raw.json").write_bytes((json.dumps(raw, indent=2) + "\n").encode())
    (OUT / "REPORT.md").write_bytes(report(raw["runs"]).encode())
    print(report(raw["runs"]))


if __name__ == "__main__":
    main()
