"""Maintain a later observer's calibration in an actually streaming carrier."""

import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
import json
import multiprocessing
from pathlib import Path
from statistics import median
from unittest.mock import patch

import numpy as np
import torch

import run_p6n_repairable_monitor_calibration as calibration
from tools.provenance import record
from trackc_swap.calibdisc import auc
from trackc_swap.monitor_forecast import SEEDS, sha

live, recurrent, paired, routing = calibration.live, calibration.recurrent, calibration.paired, calibration.routing
prior, streaming = live.prior, live.streaming
SOURCE = calibration.OUT / "raw.json"
OUT = Path("p6o_live_observer_upkeep/discovery")
OFFSETS = range(4300, 4306)
ARMS = ("HEALTHY", "OWN", "YOKE", "OWN_CROSS", "YOKE_CROSS", "FRESH")
SOURCES = ("../docs/P6O_LIVE_OBSERVER_UPKEEP_PROTOCOL.md", "run_p6o_live_observer_upkeep.py",
           "test_p6o_live_observer_upkeep.py", str(SOURCE), *calibration.SOURCES)


def references(row):
    test, (world, (_, source)) = row
    seed = test["seed"]
    args, lineage = recurrent.references(seed, source)
    if lineage != test["lineage"] or lineage != world["lineage"]:
        raise ValueError("Model lineage differs")
    axes, p = calibration.axes_and_sensor(seed, args)
    train = live.continued.read_file(world["traces"]["HEALTHY"])
    learned = calibration.fit(seed, train, args, axes, p)
    trials, *_context, f, valid = calibration.assemble(seed, train, args, axes, p, learned[0], learned[1], 27_100)
    if not valid:
        raise ValueError("Development power ledger differs")
    scores = paired.previous.witness.predict(calibration.discrepancy(trials["OWN"], p), learned[2])
    return (args, axes, p, learned, float(np.quantile(scores[f == 0], .8))), lineage


def batch(seed, off, config, arm, previous):
    args, axes, p, fits, late_cutoff = config
    inputs, model, basis, _, _, _ = args
    state, direction, _, stats, params = inputs
    c, w, bias = fits[0]
    early_cutoff, detector = fits[1:3]
    n = streaming.CFG.n_envs
    group = np.full(n, off)
    permits = paired.previous.reserve.tape_permissions(seed, {"batch": group})
    beta, pulse, noise, lesion = calibration.sensor(seed, group, 27_200)
    event = paired.previous.events_for(seed, group, 27_201)
    query = np.random.default_rng(np.random.SeedSequence([seed, off, 85107])).integers(0, 2, n)
    g = axes[:, 2]
    aged_axes = basis.T @ axes
    g_late = aged_axes[:, 2]
    base = streaming.Carrier
    physical = model.carrier
    healthy = arm == "HEALTHY"
    own_first = arm in ("OWN", "OWN_CROSS")
    normal = previous.get("OWN")
    external = None if healthy else previous["HEALTHY"]["current"]
    result = {"early_spent": np.zeros(n, bool), "late_spent": np.zeros(n, bool), "alarm": np.zeros(n, bool),
              "score": np.full(n, np.nan), "calibration": np.full(n, np.nan), "answer": np.full(n, np.nan),
              "work": np.zeros((n, 2), dtype=np.int16), "pulses": np.zeros(n, dtype=np.int8), "query": query,
              "seen": np.zeros((n, 2), dtype=np.int8), "bias": beta.numpy(),
              "fault": np.zeros(n, dtype=np.int8) if healthy else event["type"]}
    result.update({k: np.full((n, d), np.nan, dtype=np.float32) for k, d in
                  (("current", 24), ("raw", 2), ("first", 24), ("map", 24))})
    if arm in ("YOKE", "YOKE_CROSS"):
        swap = prior.donors(seed, off + 85268, n)
        first_spend = normal["early_spent"][swap]
    elif arm == "FRESH":
        first_spend = normal["early_spent"]
    else:
        first_spend = None

    class CalibrationCarrier(base):
        @torch.no_grad()
        def observe(self, ids, slot, samples):
            change = ids[(slot == 5) | (slot == 6)]
            for k in (4, 5, 6, 8):
                rows = ids[slot == k]
                if not len(rows):
                    continue
                early = permits[rows, 0]
                h = self.h[rows]
                if k == 4:
                    first = paired.contacts.contacts(physical.logits(physical.first, h, early, torch.zeros_like(early)), early)
                    result["first"][rows] = first.numpy()
                    h = paired.previous.acquired.wear(h, first, 4)
                else:
                    first = torch.from_numpy(result["first"][rows])
                    if k == 5 and arm != "FRESH":
                        learned = (pulse[rows] - c) @ w + bias
                        h = calibration.remove(h, g) + learned[:, None] * g
                        result["pulses"][rows] += 3
                    if k == 5 and arm == "FRESH":
                        h = calibration.remove(h, g)
                    h = calibration.route_wear(h, recurrent.payload(first) if k == 5 else first, axes, 4)
                result["work"][rows, 0] += first.sum(dim=1).numpy().astype(np.int16) * 4
                if k == 5:
                    c0 = h @ g
                    estimate = c0 + noise[rows, 0]
                    alive = torch.ones(len(rows), dtype=torch.bool) if healthy else ~lesion[rows]
                    measured = c0 * alive + noise[rows, 1]
                    if own_first:
                        spend = (estimate - measured).abs() > early_cutoff
                    elif first_spend is not None:
                        spend = torch.from_numpy(first_spend[rows])
                    else:
                        spend = torch.zeros(len(rows), dtype=torch.bool)
                    if arm != "FRESH":
                        h = calibration.remove(h, g) + torch.where(spend, estimate, measured)[:, None] * g
                    else:
                        h = calibration.remove(h, g)
                    result["early_spent"][rows] = spend.numpy()
                    result["seen"][rows, 0] += 1
                if k == 8:
                    possible = permits[rows, 1] & ~first.bool()
                    signal = physical.logits(physical.second, calibration.remove(h, g), possible, early)
                    late = paired.contacts.contacts(signal, possible)
                    stored = calibration.route_wear(h @ basis, recurrent.payload(late), aged_axes, 16)
                    cal = stored @ g_late
                    nominal = calibration.remove(stored, g_late)
                    if arm in ("OWN_CROSS", "YOKE_CROSS"):
                        source = previous["YOKE" if arm == "OWN_CROSS" else "OWN"]
                        cal = torch.from_numpy(source["calibration"][rows].astype(np.float32))
                    if arm == "FRESH":
                        cal = (pulse[rows] - c) @ w + bias
                        result["pulses"][rows] += 3
                    raw = nominal @ p + beta[rows, None] * nominal.new_tensor([1., -1.])
                    raw = raw + torch.from_numpy(event["witness_noise"][rows])
                    current = recurrent.fault(nominal, event, rows, external)
                    expected = calibration.replay_calibration(raw, cal)
                    residual = expected - current @ p
                    evidence = paired.previous.witness.predict(residual.abs().numpy(), detector)
                    alarm = evidence > late_cutoff
                    pay = np.zeros(len(rows), dtype=bool) if healthy else (alarm if arm == "OWN" else normal["late_spent"][rows])
                    after = current + (residual * torch.from_numpy(pay)[:, None]) @ p.T
                    y = model(after, (expected - after @ p).abs())[0].sigmoid()
                    result["answer"][rows] = y[torch.arange(len(rows)), query[rows]].numpy()
                    result["score"][rows], result["alarm"][rows], result["late_spent"][rows] = evidence, alarm, pay
                    result["calibration"][rows] = cal.numpy()
                    result["current"][rows], result["raw"][rows], result["map"][rows] = current.numpy(), raw.numpy(), late.numpy()
                    result["seen"][rows, 1] += 1
                    result["work"][rows, 1] += late.sum(dim=1).numpy().astype(np.int16) * 16
                    h = after @ basis.T
                self.h[rows] = h
            before = self.h[change].clone()
            self.h[change] = calibration.remove(before, g)
            super().observe(ids, slot, samples)
            self.h[change] = live.dual.retain_pair(before, self.h[change], axes)

    with (patch.object(streaming, "Carrier", CalibrationCarrier),
          patch.object(streaming, "make_runner", prior.independent_runner),
          patch.object(streaming.live, "ConsumerWorld", prior.RowLocalWorld),
          patch.object(torch, "multinomial", prior.categorical)):
        tape, valid = streaming.batch_trace(seed, state, direction, physical.controller, stats, params, "CARRY", off)
    target = tape["history_audit"][np.arange(n), np.asarray(paired.QUERIES)[query], 3].astype(bool)
    parity = (np.all(result["work"] == 96) and np.all(result["seen"] == 1) and np.all(result["pulses"] == 3)
              and np.isfinite(result["answer"]).all() and not result["first"][~permits[:, 0].numpy()].any()
              and not result["map"][(~permits[:, 1].numpy()) | result["first"].astype(bool)].any())
    return tape | result | {"target": target}, bool(valid[0] and parity)


def gate(values, alarm_motion):
    own, yoke = (values[k] for k in ("OWN", "YOKE"))
    score = np.subtract(own["auc"], yoke["auc"])
    cross = (np.subtract(own["auc"], values["OWN_CROSS"]["auc"])
             + np.subtract(values["YOKE_CROSS"]["auc"], yoke["auc"])) / 2
    q, p = yoke["query"] - own["query"], own["payoff"] - yoke["payoff"]
    operational = (alarm_motion >= .03 and yoke["cal_mse"] - own["cal_mse"] >= .02 and np.mean(score) >= .03
                   and min(score) > 0. and np.mean(cross) >= .025)
    return {"observer": bool(operational), "joint": bool(q >= .005 and p >= .01), "acuity_gain": score.tolist(),
            "crossed_gain": cross.tolist(), "query_advantage": float(q), "payoff_advantage": float(p)}


def score(traces):
    ref = traces["OWN"]
    group, kind = ref["batch"], ref["fault"]
    valid = np.array_equal(ref["late_spent"], ref["alarm"])
    for k, t in traces.items():
        shared = ("first", "target", "query", "bias", "history_audit", "pulses", "work")
        valid &= recurrent.same(t, ref, shared)
        if k != "HEALTHY":
            valid &= np.array_equal(np.bincount(group, weights=ref["early_spent"]),
                                    np.bincount(group, weights=t["early_spent"]))
            valid &= recurrent.same(t, ref, ("late_spent", "fault"))
    a = []
    for receiver, donor in (("OWN", "YOKE"), ("YOKE", "OWN")):
        x, y = traces[receiver + "_CROSS"], traces[receiver]
        valid &= recurrent.same(x, y, ("current", "raw", "map", "early_spent"))
        valid &= np.array_equal(x["calibration"], traces[donor]["calibration"])
        a.append(float((x["alarm"] != y["alarm"]).mean()))
    alarm_motion = float(np.mean(a))
    values = {}
    for k, t in traces.items():
        if k == "HEALTHY":
            continue
        r = t["score"]
        values[k] = {"auc": [auc(r[kind == j], r[kind == 0]) for j in (1, 2)],
                     "cal_mse": float(np.square(t["calibration"] - t["bias"]).mean()),
                     "query": float(((t["answer"] > .5) != t["target"]).mean()),
                     "payoff": float(t["payoff"].sum(axis=1).mean())}
    return {"valid": bool(valid), "values": values, "alarm_motion": alarm_motion,
            "early_spend": float(ref["early_spent"].mean()), "late_spend": float(ref["late_spent"].mean()),
            **gate(values, alarm_motion)}


def execute(seed, config, offsets=OFFSETS):
    v = {k: [] for k in ARMS}
    valid = True
    for b in offsets:
        previous = {}
        for k in ARMS:
            previous[k], ok = batch(seed, b, config, k, previous)
            valid &= ok
            v[k].append(previous[k])
    return {k: {f: np.concatenate([u[f] for u in t]) for f in t[0]} for k, t in v.items()}, valid


def source_rows():
    rows = json.loads(SOURCE.read_text(encoding="utf-8"))["runs"]
    if tuple(r["seed"] for r in rows) != SEEDS or not all(r["valid"] for r in rows):
        raise ValueError("P6n archive incomplete")
    return calibration.source_rows()


def job(row, directory):
    torch.set_num_threads(1)
    seed = row[0]["seed"]
    args, lineage = references(row)
    traces, valid = execute(seed, args)
    values = score(traces)
    save = live.continued.save_file
    print(f"{seed}: matched {values['valid']}, observer {values['observer']}, joint payoff {values['joint']}", flush=True)
    return {"seed": seed, "lineage": lineage, "valid": bool(valid and values["valid"]), "cutoff": args[-1], "result": values,
            "traces": {k: save(directory, seed, k, t) for k, t in traces.items()}}


def report(runs):
    r = [t["result"] for t in runs]
    n = len(r)
    valid = tuple(x["seed"] for x in runs) == SEEDS and all(x["valid"] for x in runs)
    lines = ["# P6o live upkeep of observer calibration", "", f"Complete and valid {valid}.",
             f"Operational observer gate {sum(x['observer'] for x in r)}/{n}. "
             f"Joint live benefit {sum(x['joint'] for x in r)}/{n}.", "",
             "| Arm | Calibration MSE | Overwrite / erasure AUROC | Query error | Original payoff |",
             "| --- | ---: | ---: | ---: | ---: |"]
    for k in ARMS[1:]:
        rows = [a["values"][k] for a in r]
        au = " / ".join(f"{median(x['auc'][i] for x in rows):.4f}" for i in (0, 1))
        lines.append(f"| {k} | {median(x['cal_mse'] for x in rows):.5f} | {au} | "
                     f"{median(x['query'] for x in rows):.3%} | {median(x['payoff'] for x in rows):.5f} |")
    for k in ("alarm_motion", "query_advantage", "payoff_advantage", "early_spend", "late_spend"):
        lines.append(f"{k.replace('_', ' ').capitalize()} {median(x[k] for x in r):+.5f}.")
    for k in ("acuity_gain", "crossed_gain"):
        d = " / ".join(f"{median(x[k][i] for x in r):+.5f}" for i in (0, 1))
        lines.append(f"{k.replace('_', ' ').capitalize()} {d}.")
    return "\n".join(lines) + "\n"


def verify():
    torch.set_num_threads(1)
    raw = json.loads((OUT / "raw.json").read_text(encoding="utf-8"))
    if any(sha(p) != h for p, h in (raw["sources"] | raw["provenance"]["modules_sha256"]).items()):
        raise ValueError("Source hash mismatch")
    for r, source in zip(raw["runs"], source_rows(), strict=True):
        args, lineage = references(source)
        traces = {k: live.continued.read_file(z) for k, z in r["traces"].items()}
        if lineage != r["lineage"] or args[-1] != r["cutoff"] or score(traces) != r["result"]:
            raise ValueError("Calibration lineage or matched live outcomes differ")
    if (OUT / "REPORT.md").read_text(encoding="utf-8") != report(raw["runs"]):
        raise ValueError("Report differs")
    print("Replayed live calibration-only interventions, equal spending and realized decisions")


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument("--verify", action="store_true")
    if parser.parse_args().verify:
        verify()
        return
    provenance = record("run_p6o_live_observer_upkeep")
    if not provenance["tracked_tree_clean"]:
        raise SystemExit("Commit design before collecting trials")
    directory = OUT / "artifacts"
    directory.mkdir(parents=True, exist_ok=False)
    raw = {"provenance": provenance, "sources": {p: sha(p) for p in SOURCES}, "runs": []}
    with ProcessPoolExecutor(max_workers=4, mp_context=multiprocessing.get_context("spawn")) as pool:
        for f in as_completed(pool.submit(job, source, str(directory)) for source in source_rows()):
            raw["runs"].append(f.result())
    raw["runs"].sort(key=lambda r: r["seed"])
    (OUT / "raw.json").write_bytes((json.dumps(raw, indent=2) + "\n").encode())
    (OUT / "REPORT.md").write_bytes(report(raw["runs"]).encode())
    print(report(raw["runs"]))


if __name__ == "__main__":
    main()
