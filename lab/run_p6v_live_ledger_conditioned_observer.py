"""Read the current actuator record to interpret the observer's raw evidence."""

import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
import json
import multiprocessing
from pathlib import Path
from statistics import median

import numpy as np
import torch

import live_calibration_carrier as carrier
import run_p6u_observer_uncertainty as uncertainty
from tools.provenance import record
from trackc_swap.calibdisc import auc
from trackc_swap.monitor_forecast import SEEDS, sha

online, paired, prior = uncertainty.online, uncertainty.paired, uncertainty.prior
recurrent = carrier.recurrent
OUT = Path("p6v_live_ledger_conditioned_observer/discovery")
SOURCE = uncertainty.OUT / "raw.json"
OFFSETS = range(4600, 4606)
SOURCES = ("../docs/P6V_LIVE_LEDGER_CONDITIONED_OBSERVER_PROTOCOL.md", "run_p6v_live_ledger_conditioned_observer.py",
           "test_p6v_live_ledger_conditioned_observer.py", "live_calibration_carrier.py", str(SOURCE), *uncertainty.SOURCES)
ARMS = ("HEALTHY", "STAY", "PAID", "STRATIFIED")
ALLOCATIONS = ("STRATIFIED", "RAW", "SWAPPED_GROUP", "YOKE", "STAY", "QUERY_ORACLE", "PAYOFF_ORACLE")


def references(source):
    cfg, origin = online.references(source)
    read = online.scheduled.live.live.continued.read_file
    world = read(source[1][0]["traces"]["HEALTHY"])
    seed = source[0]["seed"]
    training = [uncertainty.sample(seed, world, cfg, 32_100 + 5 * k) for k in range(8)]
    risk, groups = uncertainty.fit_risk(training[:4])
    fits, thresholds = uncertainty.train_readers(training[4:], risk, groups)
    return cfg, groups, {k: fits[k] for k in ("RAW", "STRATIFIED")}, thresholds["STRATIFIED"], origin


def probabilities(residual, group, fits, grouped):
    reader = paired.previous.witness
    x = uncertainty.scaled_input(residual, grouped[group].clip(.001, .6))
    return reader.predict(x, fits["STRATIFIED"]), reader.predict(residual, fits["RAW"])


def execute(seed, cfg, grouped, learned, threshold, shifted, offsets=OFFSETS):
    v = {k: [] for k in ARMS}
    valid = True
    stream = 32_500 if shifted else 32_400

    def reader(residual, status):
        chosen, _ = probabilities(residual, status, learned, grouped)
        return chosen, chosen > threshold

    for b in offsets:
        donors = None
        for arm, rule in zip(ARMS, ("NEVER", "NEVER", "ALWAYS", "LOCAL"), strict=True):
            tape, ok = carrier.run(seed, b, cfg, stream, shifted, reader, rule, donors)
            valid &= ok
            v[arm].append(tape)
            if arm == "HEALTHY":
                donors = tape["current"]
    return {a: {k: np.concatenate([t[k] for t in c]) for k in c[0]} for a, c in v.items()}, valid


def choose(first, second, mask):
    return np.where(mask.reshape((-1,) + (1,) * (first.ndim - 1)), second, first)


def matched_actions(batch, native, rank, partner):
    masks = {k: np.zeros_like(native) for k in rank}
    for b in np.unique(batch):
        idx = np.flatnonzero(batch == b)
        quota = native[idx].sum()
        for k, value in rank.items():
            selected = np.argsort(-value[idx], kind="stable")[:quota]
            masks[k][idx[selected]] = True
    return masks | {"STRATIFIED": native, "YOKE": native[partner], "STAY": np.zeros_like(native)}


def score(seed, arms, groups, fits, threshold):
    healthy, stay, paid, local = (arms[k] for k in ARMS)
    batch, f = stay["batch"], stay["fault"]
    labels, new = stay["target"], f != 0
    group = 2 * stay["action"] + stay["remeasured"]
    partner = uncertainty.swap(seed, batch)
    tracked, raw = probabilities(stay["residual"], group, fits, groups)
    crossed, _ = probabilities(stay["residual"], group[partner], fits, groups)
    valid = np.array_equal(healthy["target"], labels) and np.array_equal(batch, batch[partner])
    keys = ("batch", "current", "raw", "calibration", "residual", "score", "alarm", "action", "opened", "remeasured",
            "target", "query", "fault", "history_audit", "work")
    valid &= recurrent.same(stay, paid, keys) and recurrent.same(stay, local, keys)
    valid &= np.all(stay["work"] == [96, 96, 6, 1])
    # This fit is applied in several live event groups. Compare probabilities
    # within rounding tolerance and demand exact agreement of the actual actions.
    valid &= (np.allclose(tracked, stay["score"], atol=1e-12, rtol=0.)
              and np.array_equal(tracked > threshold, local["late_spent"])
              and np.array_equal(local["alarm"], local["late_spent"])
              and not stay["late_spent"].any() and paid["late_spent"].all())
    for k in ("payoff", "answer", "choice", "risk", "clear", "live_state"):
        valid &= np.array_equal(choose(stay[k], paid[k], local["late_spent"]), local[k])
    e0, e1 = ((t["answer"] > .5) != labels for t in (stay, paid))
    p0, p1 = (t["payoff"].sum(axis=1) for t in (stay, paid))
    ranking = {"RAW": raw, "SWAPPED_GROUP": crossed, "QUERY_ORACLE": e0.astype(float) - e1,
               "PAYOFF_ORACLE": p1 - p0}
    masks = matched_actions(batch, local["late_spent"], ranking, partner)
    quota = np.bincount(batch, weights=local["late_spent"])
    values = {}
    for k, m in masks.items():
        if k != "STAY":
            valid &= np.array_equal(quota, np.bincount(batch, weights=m))
        values[k] = {"query": float(choose(e0, e1, m).mean()), "payoff": float(choose(p0, p1, m).mean())}
    brier, au = {}, {}
    for k, v in (("RAW", raw), ("STRATIFIED", tracked), ("SWAPPED_GROUP", crossed)):
        brier[k] = float(np.square(v - new).mean())
        au[k] = [auc(v[f == t], v[~new]) for t in (1, 2)]
    switch = float(np.mean((tracked > threshold) != (crossed > threshold)))
    advantage = min(brier[k] - brier["STRATIFIED"] for k in ("RAW", "SWAPPED_GROUP"))
    qgap = min(values[k]["query"] - values["STRATIFIED"]["query"] for k in ("RAW", "SWAPPED_GROUP"))
    pgap = min(values["STRATIFIED"]["payoff"] - values[k]["payoff"] for k in ("RAW", "SWAPPED_GROUP"))
    return {"valid": bool(valid), "observer": bool(advantage >= .005 and switch >= .03),
            "joint": bool(qgap >= .005 and pgap >= .01), "values": values, "brier": brier, "auc": au,
            "alarm_flip": switch, "token_flip": float((masks["SWAPPED_GROUP"] != masks["STRATIFIED"]).mean()),
            "brier_gain": float(advantage), "query_gain": float(qgap), "payoff_gain": float(pgap),
            "spend": float(local["late_spent"].mean())}


def source_rows():
    p = json.loads(SOURCE.read_text(encoding="utf-8"))["runs"]
    if tuple(x["seed"] for x in p) != SEEDS:
        raise ValueError("P6u archive incomplete")
    return online.source_rows()


def job(row, directory):
    torch.set_num_threads(1)
    seed = row[0]["seed"]
    cfg, group, fits, threshold, lineage = references(row)
    result, archive, valid = {}, {}, True
    for mode, shifted in (("MATCHED", False), ("SHIFTED", True)):
        tapes, ok = execute(seed, cfg, group, fits, threshold, shifted)
        result[mode] = score(seed, tapes, group, fits, threshold)
        valid &= ok and result[mode]["valid"]
        archive.update({f"{mode}_{k}": online.scheduled.live.live.continued.save_file(directory, seed, f"{mode}_{k}", v)
                        for k, v in tapes.items()})
    print(f"{seed}: exact {valid}, shifted observer {result['SHIFTED']['observer']}, payoff {result['SHIFTED']['joint']}",
          flush=True)
    return {"seed": seed, "lineage": lineage, "valid": bool(valid), "result": result, "traces": archive}


def report(runs):
    n = len(runs)
    valid = tuple(r["seed"] for r in runs) == SEEDS and all(r["valid"] for r in runs)
    lines = ["# P6v live maintenance-record observer", "", f"Complete and valid {valid}.", ""]
    for c in ("MATCHED", "SHIFTED"):
        r = [x["result"][c] for x in runs]
        lines += [f"## {c}", "", f"Observer gate {sum(v['observer'] for v in r)}/{n}. Joint live value {sum(v['joint'] for v in r)}/{n}.",
                  "", "| Allocation | Query error | Original payoff |", "| --- | ---: | ---: |"]
        for k in ALLOCATIONS:
            y = [x["values"][k] for x in r]
            lines.append(f"| {k} | {median(v['query'] for v in y):.3%} | {median(v['payoff'] for v in y):.5f} |")
        for k in ("STRATIFIED", "RAW", "SWAPPED_GROUP"):
            lines.append(f"{k} Brier {median(v['brier'][k] for v in r):.5f}.")
        for k in ("alarm_flip", "token_flip", "brier_gain", "query_gain", "payoff_gain", "spend"):
            lines.append(f"{k.replace('_', ' ').capitalize()} {median(v[k] for v in r):+.5f}.")
        lines.append("")
    return "\n".join(lines)


def verify():
    torch.set_num_threads(1)
    raw = json.loads((OUT / "raw.json").read_text(encoding="utf-8"))
    if any(sha(p) != h for p, h in (raw["sources"] | raw["provenance"]["modules_sha256"]).items()):
        raise ValueError("Source hash mismatch")
    read = online.scheduled.live.live.continued.read_file
    for row, r in zip(source_rows(), raw["runs"], strict=True):
        _, grouped, fits, threshold, lineage = references(row)
        if lineage != r["lineage"]:
            raise ValueError("Observer lineage differs")
        for c in ("MATCHED", "SHIFTED"):
            tapes = {k: read(r["traces"][f"{c}_{k}"]) for k in ARMS}
            if score(r["seed"], tapes, grouped, fits, threshold) != r["result"][c]:
                raise ValueError("Live group interventions or matched spending differ")
    if (OUT / "REPORT.md").read_text(encoding="utf-8") != report(raw["runs"]):
        raise ValueError("Report differs")
    print("Replayed conditional readouts, exact paired live outcomes and same-spend controls")


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument("--verify", action="store_true")
    if parser.parse_args().verify:
        verify()
        return
    provenance = record("run_p6v_live_ledger_conditioned_observer")
    if not provenance["tracked_tree_clean"]:
        raise SystemExit("Commit the protocol before collecting test worlds")
    directory = OUT / "artifacts"
    directory.mkdir(parents=True, exist_ok=False)
    raw = {"provenance": provenance, "sources": {p: sha(p) for p in SOURCES}, "runs": []}
    with ProcessPoolExecutor(max_workers=4, mp_context=multiprocessing.get_context("spawn")) as pool:
        for f in as_completed(pool.submit(job, r, str(directory)) for r in source_rows()):
            raw["runs"].append(f.result())
    raw["runs"].sort(key=lambda r: r["seed"])
    (OUT / "raw.json").write_bytes((json.dumps(raw, indent=2) + "\n").encode())
    (OUT / "REPORT.md").write_bytes(report(raw["runs"]).encode())
    print(report(raw["runs"]))


if __name__ == "__main__":
    main()
