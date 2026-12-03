"""Interrupt upkeep of the integrity witness while holding the carrier fixed."""

import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
import json
import multiprocessing
from pathlib import Path
from statistics import median
from unittest.mock import patch

import numpy as np
import torch

import run_p5z_maintainer as prior
import run_p5zh_specialists as worlds
import run_p5zl_joint_carrier as acquired
import run_p5zr_live_reserve as reference
import run_p5zs_internal_witness as witness
import run_p5zt_witness_repair as repair
from tools.provenance import record
from trackc_swap.monitor_forecast import SEEDS, sha

OUT = Path("p5zv_witness_power/discovery")
OFFSETS = range(3000, 3008)
MODES = ("POWER", "HALF", "HALF_COMP", "HALT", "HALT_COMP", "HALT_PREDICTED", "RESCUE")
UNPOWERED = dict(zip(MODES, (0, 8, 8, 16, 16, 16, 0)))
SOURCES = ("../docs/P5ZV_WITNESS_POWER_PROTOCOL.md", "run_p5zv_witness_power.py",
           "test_p5zv_witness_power.py", *repair.SOURCES)


def fade(nominal, measured, ticks, compensated=False):
    retain = float(prior.DECAY) ** ticks
    faded = nominal * retain + (measured - nominal)
    return faded / retain if compensated else faded


def least_squares(x, y):
    t = np.column_stack((x, np.ones(len(x))))
    return np.linalg.solve(t.T @ t / len(t) + np.diag([.0001, .0001, 0.]), t.T @ y / len(t))


def variants(nominal, observed, coefficients):
    halted = fade(nominal, observed, 16)
    return {"POWER": observed, "HALF": fade(nominal, observed, 8),
            "HALF_COMP": fade(nominal, observed, 8, True), "HALT": halted,
            "HALT_COMP": fade(nominal, observed, 16, True),
            "HALT_PREDICTED": (np.column_stack((halted, np.ones(len(halted)))) @ coefficients).astype(np.float32),
            "RESCUE": observed.copy()}


def setup(seed, tape, inputs, model, basis, projection):
    ideal, _, payload, suffix = witness.circuit(seed, tape, inputs, model, basis)
    arms, _, _ = witness.observations(seed, tape, ideal, projection)
    return ideal @ projection, arms, suffix, payload


def train(seed, inputs, model, basis, projection):
    d = json.loads(prior.streaming.P5R.read_text(encoding="utf-8"))["runs"]
    entry = next(v["train"] for v in d if v["seed"] == seed)
    with np.load(entry["path"], allow_pickle=False) as z:
        t = {"history_audit": z["trace"], "batch": z["batch"], "clear": z["clear"]}
    ideal, arms, _, _ = setup(seed, t, inputs, model, basis, projection)
    observed = arms["HEALTHY"][1]
    coeff = least_squares(fade(ideal, observed, 16), ideal)
    targets = np.repeat([0, 1], len(ideal))
    fitted, thresholds = {}, {}
    no = arms["HEALTHY"][0] @ projection
    bad = arms["OVERWRITE"][0] @ projection
    for a, w in variants(ideal, observed, coeff).items():
        no_err = np.abs(w - no)
        fit = witness.fit_logistic(np.concatenate((no_err, np.abs(w - bad))), targets)
        fitted[a] = fit
        thresholds[a] = float(np.quantile(witness.predict(no_err, fit), .90))
    mixture = repair.cases(seed, t, inputs, model, basis, projection, training=True)
    spend = float(np.quantile(mixture["error"].sum(axis=1), .80))
    return fitted, thresholds, coeff, spend


def evaluate(seed, t, inputs, model, basis, projection, params):
    fitted, thresholds, coeff, spend = params
    ideal, arms, suffix, payload = setup(seed, t, inputs, model, basis, projection)
    observer = variants(ideal, arms["HEALTHY"][1], coeff)
    auc, alarm = {}, {}
    for a, expected in observer.items():
        no = witness.predict(np.abs(expected - arms["HEALTHY"][0] @ projection), fitted[a])
        auc[a] = {kind: witness.auc(witness.predict(np.abs(expected - arms[kind][0] @ projection), fitted[a]), no)
                  for kind in ("OVERWRITE", "ERASE")}
        alarm[a] = float((no > thresholds[a]).mean())
    mixed = repair.cases(seed, t, inputs, model, basis, projection, training=False)
    actual_projection = mixed["state"] @ projection
    power = np.abs(observer["POWER"] - actual_projection).sum(axis=1) > spend
    data = {}
    valid = np.all(payload.sum(axis=1) == 4) and np.array_equal(observer["RESCUE"], observer["POWER"])
    valid = valid and auc["POWER"] == auc["RESCUE"] and alarm["POWER"] == alarm["RESCUE"]
    for a, values in observer.items():
        ranks = witness.predict(np.abs(values - actual_projection), fitted[a])
        use = power if a in ("POWER", "RESCUE") else repair.matched_spending(t["batch"], power, ranks)
        z = mixed["state"].copy()
        z[use] = repair.correct(z[use], values[use], projection)
        head = witness.read(z, suffix, model, basis)
        loss = repair.losses(mixed["healthy_logits"], head, t["clear"])
        data[a] = {"error": float(loss.mean()), "token": int(use.sum())}
        valid = valid and np.array_equal(np.bincount(t["batch"], weights=use), np.bincount(t["batch"], weights=power))
    data["STAY"] = {"error": float(mixed["before"].mean()), "token": 0}
    gate = min(auc["POWER"][f] - auc[a][f] for f in ("OVERWRITE", "ERASE")
               for a in ("HALT", "HALT_COMP", "HALT_PREDICTED")) >= .05
    power_ledger = {a: {"payload": 64, "witness": 2 * (16 - ticks), "dummy": 2 * ticks}
                    for a, ticks in UNPOWERED.items()}
    valid = valid and all(sum(v.values()) == 96 for v in power_ledger.values())
    return {"valid": bool(valid), "pass": bool(gate), "auc": auc, "alarms": alarm, "correction": data,
            "power": power_ledger}


def job(seed, directory):
    torch.set_num_threads(1)
    *inputs, source = prior.streaming.load(seed)
    models, ref_hash = reference.fits(seed, inputs[2])
    basis, basis_hash = acquired.get_basis(seed)
    projection, projection_hash = repair.projection_for(seed)
    params = train(seed, inputs, models["STATE"], basis, projection)
    with patch.object(worlds, "OFFSETS", OFFSETS):
        t, valid = worlds.collect(seed, inputs)
    results = evaluate(seed, t, inputs, models["STATE"], basis, projection, params)
    return {"seed": seed, "lineage": [source, ref_hash, basis_hash, projection_hash], "valid": valid and results["valid"],
            "results": results, "world": prior.save_file(directory, seed, "world", t)}


def report(runs):
    n = len(runs)
    valid = tuple(r["seed"] for r in runs) == SEEDS and all(r["valid"] for r in runs)
    rows = [r["results"] for r in runs]
    lines = ["# P5zv active persistence of internal evaluation", "", f"Complete and valid {valid}. "
             f"Active evaluator gate {sum(r['pass'] for r in rows)}/{n}.", "",
             "| Mode | Overwrite AUROC | Erase AUROC | Median weighted decision error after repair |",
             "| --- | ---: | ---: | ---: |"]
    for a in MODES:
        aucs = " | ".join(f"{median(r['auc'][a][f] for r in rows):.4f}" for f in ("OVERWRITE", "ERASE"))
        lines.append(f"| {a} | {aucs} | {median(r['correction'][a]['error'] for r in rows):.2%} |")
    lines.append(f"| STAY | Reference | Reference | {median(r['correction']['STAY']['error'] for r in rows):.2%} |")
    return "\n".join(lines) + "\n"


def verify():
    torch.set_num_threads(1)
    raw = json.loads((OUT / "raw.json").read_text(encoding="utf-8"))
    if any(sha(p) != h for p, h in (raw["sources"] | raw["provenance"]["modules_sha256"]).items()):
        raise ValueError("Source hash mismatch")
    for r in raw["runs"]:
        seed = r["seed"]
        *inputs, source = prior.streaming.load(seed)
        models, ref_hash = reference.fits(seed, inputs[2])
        basis, basis_hash = acquired.get_basis(seed)
        projection, projection_hash = repair.projection_for(seed)
        params = train(seed, inputs, models["STATE"], basis, projection)
        tape = prior.read_file(r["world"])
        if [source, ref_hash, basis_hash, projection_hash] != r["lineage"] or evaluate(
                seed, tape, inputs, models["STATE"], basis, projection, params) != r["results"]:
            raise ValueError("Power intervention did not replay")
    if (OUT / "REPORT.md").read_bytes() != report(raw["runs"]).encode():
        raise ValueError("Report differs")
    print("Replayed the calibrated witness power intervention and matched corrections exactly")


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument("--verify", action="store_true")
    if parser.parse_args().verify:
        verify()
        return
    provenance = record("run_p5zv_witness_power")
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
