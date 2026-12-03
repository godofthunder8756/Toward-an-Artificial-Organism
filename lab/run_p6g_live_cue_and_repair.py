"""Run the shared cue and integrity readers inside the row-local simulator."""

import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
import json
import multiprocessing
from pathlib import Path
from statistics import median
from unittest.mock import patch

import numpy as np
import torch

import run_p6f_dual_cue_protection as dual
from tools.provenance import record
from trackc_swap.calibdisc import auc
from trackc_swap.monitor_forecast import SEEDS, sha

paired, continued = dual.paired, dual.continued
prior = paired.previous.prior
streaming = prior.streaming
OUT = Path("p6g_live_cue_and_repair/discovery")
SOURCE = dual.OUT / "raw.json"
OFFSETS = range(3900, 3906)
ARMS = ("HEALTHY", "STAY", "PAID", "LOCAL")
CONTROLS = ("YOKE", "DISTANCE", "QUERY_ORACLE", "PAYOFF_ORACLE")
SOURCES = ("../docs/P6G_LIVE_CUE_AND_REPAIR_PROTOCOL.md", "run_p6g_live_cue_and_repair.py",
           "test_p6g_live_cue_and_repair.py", str(SOURCE), *dual.SOURCES)


@torch.no_grad()
def references(seed, row):
    original = next(r for r in dual.hold.source_rows() if r["seed"] == seed)
    inputs, basis, inherited, train, _, candidates, lineage = dual.design(seed, original)
    if lineage != row["lineage"]:
        raise ValueError("P6f lineage differs")
    model = candidates["PAIR_ADAPT"].eval()
    arrays = continued.read_file(row["weights"])
    state = {k.removeprefix("PAIR_ADAPT::"): torch.from_numpy(v) for k, v in arrays.items()
             if k.startswith("PAIR_ADAPT::")}
    if not torch.equal(state["directions"], model.directions):
        raise ValueError("P6f protected axes differ")
    model.load_state_dict(model.state_dict() | state)
    p = torch.from_numpy(arrays["witness"])
    slots, _, _, permit, events, _ = paired.prep(seed, train, inputs, True)
    _, nominal, *_ = model.carry(slots, permit, basis)
    z, e = paired.fault(nominal, events | {"type": torch.zeros_like(events["type"])}, p)
    cutoff = float(np.quantile(model(z, e)[1].sigmoid().numpy(), .80))
    return inputs, model, basis, p, cutoff, lineage


def batch(seed, offset, args, arm, healthy=None):
    inputs, model, basis, p, cutoff = args
    state, direction, _, stats, params = inputs
    n = streaming.CFG.n_envs
    group = np.full(n, offset)
    permission = paired.previous.reserve.tape_permissions(seed, {"batch": group})
    axes = model.directions
    events = paired.previous.events_for(seed, group, 20_000)
    query = np.random.default_rng(np.random.SeedSequence([seed, offset, 85107])).integers(0, 2, n)
    trace = {k: np.full((n, w), np.nan, dtype=np.float32) for k, w in
             (("nominal", 24), ("current", 24), ("prediction", 2), ("residual", 2),
              ("first", 24), ("map", 24))}
    trace |= {"seen": np.zeros(n, dtype=np.int8), "work": np.zeros((n, 2), dtype=np.int16),
              "spent": np.zeros(n, dtype=bool), "score": np.full(n, np.nan), "answer": np.full(n, np.nan),
              "query": query, "fault": events["type"] if arm != "HEALTHY" else np.zeros(n, dtype=np.int8)}
    base = streaming.Carrier
    physical = model.carrier
    wear = paired.previous.acquired.wear

    class LiveCarrier(base):
        @torch.no_grad()
        def observe(self, ids, slot, samples):
            changed = ids[(slot == 5) | (slot == 6)]
            for k in (4, 5, 6, 8):
                j = ids[slot == k]
                if not len(j):
                    continue
                h = self.h[j]
                early = permission[j, 0]
                if k == 4:
                    first = paired.contacts.contacts(physical.logits(physical.first, h, early, torch.zeros_like(early)), early)
                    trace["first"][j] = first.numpy()
                    h = wear(h, first, 4)
                else:
                    first = torch.from_numpy(trace["first"][j])
                    h = dual.pair_wear(h, first, axes, 4)
                trace["work"][j, 0] += first.sum(dim=1).numpy().astype(np.int16) * 4
                if k == 8:
                    available = permission[j, 1] & ~first.bool()
                    late = paired.contacts.contacts(physical.logits(physical.second, h, available, early), available)
                    payload = late * (late.cumsum(dim=1) <= 4)
                    nominal = dual.pair_wear(h @ basis, payload, basis.T @ axes, 16)
                    prediction = nominal @ p + torch.from_numpy(events["witness_noise"][j])
                    current = nominal + torch.from_numpy(events["jitter"][j])
                    if healthy is not None:
                        kinds, coord = events["type"][j], events["coord"][j]
                        swapped, erased = np.flatnonzero(kinds == 1), np.flatnonzero(kinds == 2)
                        donor = events["partner"][j[swapped]]
                        current[swapped[:, None], coord[swapped]] = torch.from_numpy(healthy["current"][donor[:, None], coord[swapped]])
                        current[erased[:, None], coord[erased]] = 0.
                    residual = prediction - current @ p
                    score = model(current, residual.abs())[1].sigmoid()
                    use = torch.ones(len(j), dtype=torch.bool) if arm == "PAID" else (
                        score > cutoff if arm == "LOCAL" else torch.zeros(len(j), dtype=torch.bool))
                    restored = current + (residual * use[:, None]) @ p.T
                    answers = model(restored, (prediction - restored @ p).abs())[0]
                    # This channel emits a binary answer before later task observations.
                    trace["answer"][j] = answers[torch.arange(len(j)), query[j]].sigmoid().numpy()
                    trace["score"][j], trace["spent"][j] = score.numpy(), use.numpy()
                    trace["seen"][j] += 1
                    trace["work"][j, 1] += late.sum(dim=1).numpy().astype(np.int16) * 16
                    for key, val in (("nominal", nominal), ("current", current), ("prediction", prediction),
                                     ("residual", residual), ("map", late)):
                        trace[key][j] = val.numpy()
                    h = restored @ basis.T
                self.h[j] = h
            worn = self.h[changed].clone()
            super().observe(ids, slot, samples)
            self.h[changed] = dual.retain_pair(worn, self.h[changed], axes)

    with (patch.object(streaming, "Carrier", LiveCarrier),
          patch.object(streaming, "make_runner", prior.independent_runner),
          patch.object(streaming.live, "ConsumerWorld", prior.RowLocalWorld),
          patch.object(torch, "multinomial", prior.categorical)):
        t, valid = streaming.batch_trace(seed, state, direction, physical.controller, stats, params, "CARRY", offset)
    target = t["history_audit"][np.arange(n), np.asarray(paired.QUERIES)[query], 3].astype(bool)
    work_and_maps = (np.all(trace["work"] == 96) and np.all(trace["seen"] == 1)
                     and not trace["first"][~permission[:, 0].numpy()].any()
                     and not trace["map"][(~permission[:, 1].numpy()) | trace["first"].astype(bool)].any())
    return t | trace | {"target": target}, valid[0] and bool(work_and_maps)


def choose(unpaid, paid, mask):
    return np.where(mask.reshape((-1,) + (1,) * (unpaid.ndim - 1)), paid, unpaid)


def coherent(stay, paid, local):
    locked = ("batch", "target", "query", "current", "nominal", "first", "map", "prediction", "score", "fault",
              "residual", "history_audit", "when", "work")
    replay = ("payoff", "live_state", "choice", "risk", "answer", "clear")
    return (not stay["spent"].any() and paid["spent"].all()
            and all(np.array_equal(stay[k], paid[k]) and np.array_equal(stay[k], local[k]) for k in locked)
            and all(np.array_equal(choose(stay[k], paid[k], local["spent"]), local[k]) for k in replay))


def score(seed, arms):
    healthy, stay, paid, local = (arms[a] for a in ARMS)
    group, y, q, f = stay["batch"], stay["target"], stay["query"], stay["fault"]
    y0, y1 = ((a["answer"] > .5) != y for a in (stay, paid))
    p0, p1 = (a["payoff"].sum(axis=1) for a in (stay, paid))
    query_gain = y0.astype(np.float64) - y1
    payoff_gain = p1 - p0
    quota = local["spent"]
    masks = {a: np.zeros_like(quota) for a in CONTROLS}
    for offset in np.unique(group):
        ids = np.flatnonzero(group == offset)
        use = quota[ids].sum()
        yoke = prior.donors(seed, int(offset) + 85107, len(ids))
        masks["YOKE"][ids] = quota[ids[yoke]]
        for a, value in (("DISTANCE", np.abs(stay["residual"]).sum(axis=1)),
                         ("QUERY_ORACLE", query_gain), ("PAYOFF_ORACLE", payoff_gain)):
            order = np.argsort(-value[ids], kind="stable")[:use]
            masks[a][ids[order]] = True
    values = {}
    for a, mask in (masks | {"LOCAL": quota, "STAY": stay["spent"], "PAID": paid["spent"]}).items():
        values[a] = {"query_error": float(choose(y0, y1, mask).mean()), "payoff": float(choose(p0, p1, mask).mean())}
    acc = [float(np.mean([1. - y0[(q == j) & (y == t)].mean() for t in (0, 1)])) for j in (0, 1)]
    integrity = [auc(stay["score"][f == t], stay["score"][f == 0]) for t in (1, 2)]
    rivals = ("YOKE", "DISTANCE")
    qgap = min(values[a]["query_error"] - values["LOCAL"]["query_error"] for a in rivals)
    pgap = min(values["LOCAL"]["payoff"] - values[a]["payoff"] for a in rivals)
    valid = (coherent(stay, paid, local)
             and all(np.array_equal(np.bincount(group, weights=quota), np.bincount(group, weights=w)) for w in masks.values())
             and np.array_equal(y, healthy["target"]) and np.array_equal(q, healthy["query"]))
    return {"valid": bool(valid), "values": values, "balanced_query_accuracy": acc, "integrity_auc": integrity,
            "live_gate": bool(min(acc) > .90 and min(integrity) >= .80),
            "value_gate": bool(qgap >= .005 and pgap >= .01),
            "query_room": min(values[a]["query_error"] - values["QUERY_ORACLE"]["query_error"] for a in rivals) >= .005,
            "payoff_room": min(values["PAYOFF_ORACLE"]["payoff"] - values[a]["payoff"] for a in rivals) >= .01,
            "spend": float(quota.mean()),
            "correction_helps": [float((query_gain > 0).mean()), float((payoff_gain > 0).mean())],
            "correction_harms": [float((query_gain < 0).mean()), float((payoff_gain < 0).mean())]}


def source_rows():
    rows = json.loads(SOURCE.read_text(encoding="utf-8"))["runs"]
    if tuple(r["seed"] for r in rows) != SEEDS or not all(r["valid"] for r in rows):
        raise ValueError("P6f archive incomplete or invalid")
    return rows


def job(row, directory):
    torch.set_num_threads(1)
    seed = row["seed"]
    *args, lineage = references(seed, row)
    parts = {a: [] for a in ARMS}
    valid = True
    for offset in OFFSETS:
        original = None
        for a in ARMS:
            t, ok = batch(seed, offset, args, a, original)
            parts[a].append(t)
            valid &= ok
            if a == "HEALTHY":
                original = t
    trace = {a: {k: np.concatenate([b[k] for b in batches]) for k in batches[0]}
             for a, batches in parts.items()}
    result = score(seed, trace)
    print(f"{seed}: pairing {result['valid']}, live {result['live_gate']}, value {result['value_gate']}", flush=True)
    return {"seed": seed, "lineage": lineage, "valid": valid and result["valid"], "result": result,
            "cutoff": args[-1],
            "traces": {a: continued.save_file(directory, seed, a, t) for a, t in trace.items()}}


def report(runs):
    rows = [r["result"] for r in runs]
    n = len(rows)
    valid = tuple(r["seed"] for r in runs) == SEEDS and all(r["valid"] for r in runs)
    lines = ["# P6g live cue and repair", "", f"Complete and valid {valid}.", ""]
    for k in ("live_gate", "value_gate", "query_room", "payoff_room"):
        lines.append(f"{k.replace('_', ' ').capitalize()} {sum(r[k] for r in rows)}/{n}.")
    lines.extend(("", "| Allocation | Query error | Original payoff |", "| --- | ---: | ---: |"))
    for a in ("LOCAL", "STAY", "PAID", *CONTROLS):
        lines.append(f"| {a} | {median(r['values'][a]['query_error'] for r in rows):.2%} | "
                     f"{median(r['values'][a]['payoff'] for r in rows):.5f} |")
    for k in ("balanced_query_accuracy", "integrity_auc", "correction_helps", "correction_harms"):
        v = " / ".join(f"{median(r[k][i] for r in rows):.4f}" for i in (0, 1))
        lines.append(f"{k.replace('_', ' ').capitalize()} {v}.")
    return "\n".join(lines) + "\n"


def verify():
    torch.set_num_threads(1)
    raw = json.loads((OUT / "raw.json").read_text(encoding="utf-8"))
    if any(sha(p) != h for p, h in (raw["sources"] | raw["provenance"]["modules_sha256"]).items()):
        raise ValueError("Source hash mismatch")
    for r, row in zip(raw["runs"], source_rows(), strict=True):
        _, _, _, _, cutoff, lineage = references(r["seed"], row)
        traces = {a: continued.read_file(k) for a, k in r["traces"].items()}
        if cutoff != r["cutoff"] or lineage != r["lineage"] or score(r["seed"], traces) != r["result"]:
            raise ValueError("Live outcome pairing differs")
    if (OUT / "REPORT.md").read_text(encoding="utf-8") != report(raw["runs"]):
        raise ValueError("Report differs")
    print("Replayed cutoff, exact live paired outcome scores, controls and report")


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument("--verify", action="store_true")
    if parser.parse_args().verify:
        verify()
        return
    prov = record("run_p6g_live_cue_and_repair")
    if not prov["tracked_tree_clean"]:
        raise SystemExit("Commit design before collecting trials")
    directory = OUT / "artifacts"
    directory.mkdir(parents=True, exist_ok=False)
    raw = {"provenance": prov, "sources": {p: sha(p) for p in SOURCES}, "runs": []}
    with ProcessPoolExecutor(max_workers=4, mp_context=multiprocessing.get_context("spawn")) as pool:
        for f in as_completed(pool.submit(job, row, str(directory)) for row in source_rows()):
            raw["runs"].append(f.result())
    raw["runs"].sort(key=lambda r: r["seed"])
    (OUT / "raw.json").write_bytes((json.dumps(raw, indent=2) + "\n").encode())
    (OUT / "REPORT.md").write_bytes(report(raw["runs"]).encode())
    print(report(raw["runs"]))


if __name__ == "__main__":
    main()
