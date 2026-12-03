"""Estimate the reliability of the observer separately from the damage signal."""

import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
import json
import multiprocessing
from pathlib import Path
from statistics import median

import numpy as np
import torch

import run_p6t_live_two_channel_upkeep as online
from tools.provenance import record
from trackc_swap.calibdisc import auc
from trackc_swap.monitor_forecast import SEEDS, sha

dual, paired, prior = online.dual, online.paired, online.prior
OUT = Path("p6u_observer_uncertainty/audit")
SOURCE = online.OUT / "raw.json"
SOURCES = ("../docs/P6U_OBSERVER_UNCERTAINTY_PROTOCOL.md", "run_p6u_observer_uncertainty.py",
           "test_p6u_observer_uncertainty.py", str(SOURCE), *online.SOURCES)
MODES = ("RAW", "STRATIFIED", "CONTEXT", "FORECAST", "SWAP", "WITHIN_GROUP_SWAP")


def context(sign, hint, early, opened, cal):
    fresh = (early == 2) & opened
    x = np.column_stack((sign, hint, np.eye(3)[early], fresh, cal))
    return x, 2 * early + fresh


def cleaned_mux(c):
    return np.column_stack((c["residual"], c["x"], c["x"] * c["residual"][:, :1], c["x"] * c["residual"][:, 1:]))


def fit_risk(cases):
    x, y, group = (np.concatenate([c[k] for c in cases]) for k in ("x", "error", "group"))
    pooled = y.mean(axis=0)
    by = np.array([(y[group == k].sum(axis=0) + 16 * pooled) / ((group == k).sum() + 16) for k in range(6)])
    return prior.fit(x, y), by


def forecast(x, fit):
    m = (prior.features(x) - fit["center"]) / fit["scale"]
    return (m @ fit["weights"] + fit["mean"]).clip(.001, .6)


def scaled_input(delta, variance):
    scale = np.sqrt(variance + .015 ** 2)
    return np.column_stack((delta, delta / scale, scale))


def observations(c, risk, grouped):
    p = forecast(c["x"], risk)
    q = grouped[c["group"]].clip(.001, .6)
    d = c["residual"]
    return {"RAW": d, "STRATIFIED": scaled_input(d, q), "FORECAST": scaled_input(d, p),
            "CONTEXT": cleaned_mux(c)}, p, q


def train_readers(cases, risk, grouped):
    values = [observations(c, risk, grouped)[0] for c in cases]
    bit = np.concatenate([c["fault"] != 0 for c in cases])
    reader = paired.previous.witness
    trained, threshold = {}, {}
    for k in values[0]:
        x = np.concatenate([d[k] for d in values])
        fit = reader.fit_logistic(x, bit.astype(float))
        trained[k] = fit
        threshold[k] = float(np.quantile(reader.predict(x[~bit], fit), .8))
    return trained, threshold


@torch.no_grad()
def sample(seed, tape, cfg, stream):
    args, axes, p, policy, _, _ = cfg
    state = dual.prepare(seed, tape, args, axes, stream, False)
    values, kind, action = dual.readouts(seed, tape, args, axes, p, state, policy, stream)
    route = action["CALIBRATED"]
    j = np.arange(len(route))
    cal = torch.stack([item[2] for item in state["physical"]], dim=1)[j, route]
    x, group = context(state["evidence"], state["hint"], route, state["open"], cal.numpy())
    return {"x": x, "group": group, "fault": kind, "error": (cal - state["true"]).square().numpy(),
            "residual": values["CALIBRATED"]["features"], "batch": tape["batch"]}


def actual(t, p):
    cal = t["calibration"]
    x, group = context(t["early_readings"], t["hint"], t["early"], t["opened"], cal)
    return {"x": x, "group": group, "fault": t["fault"], "error": np.square(cal - t["bias"]),
            "residual": np.abs(t["raw"] - cal - t["current"] @ p.numpy()), "batch": t["batch"]}


def swap(seed, batch, group=None):
    out = np.arange(len(batch))
    group = np.zeros_like(batch) if group is None else group
    for b in np.unique(batch):
        for k in np.unique(group[batch == b]):
            j = np.flatnonzero((batch == b) & (group == k))
            if len(j) > 1:
                out[j] = j[prior.donors(seed, int(b) * 6 + int(k) + 85320, len(j))]
    return out


def gates(v):
    point = v["FORECAST"]["brier"]
    broad = min(v[k]["brier"] - point for k in ("RAW", "STRATIFIED"))
    context = v["CONTEXT"]["brier"] - point
    after = v["WITHIN_GROUP_SWAP"]["brier"] - point
    return bool(broad >= .005 and context >= .002 and after >= .002), [float(broad), float(context), float(after)]


def score(seed, c, regression, groups, trained, thresholds):
    inputs, prediction, simple = observations(c, regression, groups)
    o = swap(seed, c["batch"])
    w = swap(seed, c["batch"], c["group"])
    if (not np.array_equal(c["batch"], c["batch"][o]) or not np.array_equal(c["batch"], c["batch"][w])
            or not np.array_equal(c["group"], c["group"][w])):
        raise ValueError("Uncertainty swap changed the matched context")
    d = c["residual"]
    inputs["SWAP"] = scaled_input(d, prediction[o])
    inputs["WITHIN_GROUP_SWAP"] = scaled_input(d, prediction[w])
    truth = c["fault"]
    active = truth != 0
    values, archive, flags = {}, {}, {}
    for name in MODES:
        k = "FORECAST" if name.endswith("SWAP") else name
        v = paired.previous.witness.predict(inputs[name], trained[k])
        values[name] = {"brier": float(np.square(v - active).mean()),
                        "auc": [auc(v[truth == j], v[~active]) for j in (1, 2)]}
        flags[name] = v > thresholds[k]
        archive[name] = v
    passes, effects = gates(values)
    sig = c["error"]
    out = {"arms": values, "pass": passes, "effects": effects,
           "risk_mse": [float(np.square(v - sig).mean()) for v in (prediction, simple)],
           "flip": {k: float((flags["FORECAST"] != flags[k]).mean()) for k in ("SWAP", "WITHIN_GROUP_SWAP")}}
    return out, archive | {"forecast_risk": prediction, "stratified_risk": simple}


def source_rows():
    rows = json.loads(SOURCE.read_text(encoding="utf-8"))["runs"]
    if tuple(r["seed"] for r in rows) != SEEDS or not all(r["valid"] for r in rows):
        raise ValueError("P6t archive incomplete")
    return list(zip(rows, online.source_rows(), strict=True))


def job(row, directory=None):
    torch.set_num_threads(1)
    world, source = row
    seed = world["seed"]
    cfg, lineage = online.references(source)
    if lineage != world["lineage"]:
        raise ValueError("Observer lineage differs")
    read = online.scheduled.live.live.continued.read_file
    development = read(source[1][0]["traces"]["HEALTHY"])
    training = [sample(seed, development, cfg, 32_100 + 5 * j) for j in range(8)]
    risk, grouped = fit_risk(training[:4])
    fitted, cut = train_readers(training[4:], risk, grouped)
    summary, log = {}, {}
    for name in ("MATCHED", "SHIFTED"):
        t = read(world["traces"][f"{name}_LEARNED"])
        summary[name], details = score(seed, actual(t, cfg[2]), risk, grouped, fitted, cut)
        log.update({f"{name}_{k}": v for k, v in details.items()})
    log |= {"group_risk": grouped}
    log.update({f"{a}::{k}": v for a, params in (fitted | {"RISK": risk}).items() for k, v in params.items()})
    out = {"seed": seed, "lineage": lineage, "result": summary}
    if directory is not None:
        out["archive"] = online.scheduled.live.live.continued.save_file(directory, seed, "risk", log)
        print(f"{seed}: full gate under shift {summary['SHIFTED']['pass']}", flush=True)
    return out, log


def report(runs):
    n = len(runs)
    lines = ["# P6u uncertainty about the observer", "", f"Audited {n} substrates.", ""]
    for c in ("MATCHED", "SHIFTED"):
        rows = [r["result"][c] for r in runs]
        lines += [f"## {c}", "", f"Full gate {sum(r['pass'] for r in rows)}/{n}.", "",
                  "| Mode | Fault Brier | Overwrite / erasure AUROC |", "| --- | ---: | ---: |"]
        for a in MODES:
            rs = [r["arms"][a] for r in rows]
            act = " / ".join(f"{median(r['auc'][i] for r in rs):.4f}" for i in (0, 1))
            lines.append(f"| {a} | {median(r['brier'] for r in rs):.5f} | {act} |")
        risk = " / ".join(f"{median(r['risk_mse'][i] for r in rows):.5f}" for i in (0, 1))
        sw = " / ".join(f"{median(r['flip'][a] for r in rows):.2%}" for a in ("SWAP", "WITHIN_GROUP_SWAP"))
        lines += ["", f"Risk MSE forecast / stratified {risk}.", f"Alarm switches overall / within groups {sw}.", ""]
    return "\n".join(lines)


def verify():
    raw = json.loads((OUT / "raw.json").read_text(encoding="utf-8"))
    if any(sha(p) != h for p, h in (raw["sources"] | raw["provenance"]["modules_sha256"]).items()):
        raise ValueError("Source hash mismatch")
    for source, r in zip(source_rows(), raw["runs"], strict=True):
        result, data = job(source)
        saved = online.scheduled.live.live.continued.read_file(r["archive"])
        if result != {k: v for k, v in r.items() if k != "archive"} or any(
                not np.array_equal(v, saved[k]) for k, v in data.items()):
            raise ValueError("Acquired uncertainty or matched interventions differ")
    if (OUT / "REPORT.md").read_text(encoding="utf-8") != report(raw["runs"]):
        raise ValueError("Report differs")
    print("Replayed learned risk, conditional damage detectors and residual-matched swaps")


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument("--verify", action="store_true")
    if parser.parse_args().verify:
        verify()
        return
    prov = record("run_p6u_observer_uncertainty")
    if not prov["tracked_tree_clean"]:
        raise SystemExit("Commit the study before running the audit")
    directory = OUT / "artifacts"
    directory.mkdir(parents=True, exist_ok=False)
    raw = {"provenance": prov, "sources": {p: sha(p) for p in SOURCES}, "runs": []}
    with ProcessPoolExecutor(max_workers=4, mp_context=multiprocessing.get_context("spawn")) as pool:
        for f in as_completed(pool.submit(job, z, str(directory)) for z in source_rows()):
            raw["runs"].append(f.result()[0])
    raw["runs"].sort(key=lambda r: r["seed"])
    (OUT / "raw.json").write_bytes((json.dumps(raw, indent=2) + "\n").encode())
    (OUT / "REPORT.md").write_bytes(report(raw["runs"]).encode())
    print(report(raw["runs"]))


if __name__ == "__main__":
    main()
