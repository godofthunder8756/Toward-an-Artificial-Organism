"""Test a small, maintained internal prediction of carrier integrity."""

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
import run_p5zq_contact_reserve as reserve
import run_p5zr_live_reserve as reference
from run_p5u_functional import output_values
from run_p5zc_decision import fidelity
from tools.provenance import record
from trackc_swap.calibdisc import auc
from trackc_swap.monitor_forecast import SEEDS, sha

OUT = Path("p5zs_internal_witness/discovery")
OFFSETS = range(2700, 2708)
SOURCES = ("../docs/P5ZS_INTERNAL_WITNESS_PROTOCOL.md", "run_p5zs_internal_witness.py",
           "test_p5zs_internal_witness.py", str(reserve.OUT / "raw.json"), *reserve.SOURCES)
NOISE = .015
ARMS = ("HEALTHY", "OVERWRITE", "ERASE", "WITNESS_SWAP", "CARRIER_SWAP", "BOTH_SWAP")
FEATURES = ("WITNESS", "CARRIER", "CONFIDENCE")


def payload(mask):
    """Allocate two of the six paid slots to a separate compressed witness."""
    return mask * (mask.cumsum(axis=1) <= 4)


def projection(z):
    centered = z.astype(np.float64) - z.mean(axis=0, dtype=np.float64)
    _, dirs = np.linalg.eigh(centered.T @ centered)
    dirs = dirs[:, [-1, -2]]
    sign = np.sign(dirs[np.abs(dirs).argmax(axis=0), np.arange(2)])
    return (dirs * sign).astype(np.float32)


def sigmoid(x):
    return 1. / (1. + np.exp(-np.clip(x, -80., 80.)))


def fit_logistic(x, targets):
    x = x.astype(np.float64)
    loc, scale = x.mean(axis=0), x.std(axis=0).clip(min=.01)
    u = np.column_stack(((x - loc) / scale, np.ones(len(x))))
    w = np.zeros(u.shape[1])
    penalty = np.diag(np.r_[np.full(x.shape[1], .01), .0001])
    for _ in range(18):
        p = sigmoid(u @ w)
        slope = p * (1. - p)
        step = np.linalg.solve((u.T * slope) @ u / len(u) + penalty,
                               u.T @ (p - targets) / len(u) + penalty @ w)
        w -= step
    return {"center": loc, "scale": scale, "weights": w[:-1], "bias": np.array(w[-1])}


def predict(x, fit):
    return sigmoid((x - fit["center"]) / fit["scale"] @ fit["weights"] + fit["bias"])


@torch.no_grad()
def circuit(seed, t, inputs, model, basis):
    _, _, _, stats, params = inputs
    x, local, p = acquired.data(t["history_audit"], stats, params)
    allowed = reserve.tape_permissions(seed, t)
    state = model(x, local, p, basis, allowed)
    midpoint = state["middle"] @ basis
    four = torch.from_numpy(payload(state["installed"].numpy()))
    ideal = acquired.wear(midpoint, four, 16)
    six = acquired.wear(midpoint, state["installed"], 16)
    return ideal.numpy(), six.numpy(), four.numpy(), (x[:, 6:9], local, p)


def observations(seed, tape, ideal, projection_matrix):
    rng = np.random.default_rng(np.random.SeedSequence([seed, 830, int(tape["batch"].min())]))
    # Retain only the two-dimensional expected projection.
    check = torch.from_numpy((ideal @ projection_matrix).astype(np.float32))
    predicted = acquired.wear(check, torch.ones_like(check), 16).numpy()
    predicted += rng.normal(0., NOISE, size=predicted.shape).astype(np.float32)
    jitter = rng.normal(0., NOISE, size=ideal.shape).astype(np.float32)
    own = ideal + jitter
    donor = np.empty(len(own), dtype=np.int64)
    for b in np.unique(tape["batch"]):
        ids = np.flatnonzero(tape["batch"] == b)
        donor[ids] = ids[prior.donors(seed, int(b) + 830, len(ids))]
    indices = rng.random(ideal.shape).argsort(axis=1)[:, :6]
    rows = np.arange(len(own))[:, None]
    overwrite, erased = own.copy(), own.copy()
    overwrite[rows, indices] = own[donor[:, None], indices]
    erased[rows, indices] = 0.
    arms = dict(zip(ARMS, ((own, predicted), (overwrite, predicted), (erased, predicted),
                           (own, predicted[donor]), (own[donor], predicted), (own[donor], predicted[donor]))))
    return arms, jitter, donor


@torch.no_grad()
def read(z, suffix, model, basis):
    x, local, params = suffix
    return output_values(torch.from_numpy(z) @ basis.T, x, local, model.controller, params).numpy()


def observe(state, expected, head, projector):
    return {"WITNESS": np.abs(state @ projector - expected), "CARRIER": state,
            "CONFIDENCE": np.abs(head - [0., np.log(.2 / .8), np.log(.2 / .8)])}


def flip(healthy, actual, clear):
    repair = healthy[:, 0] > 0
    rows, col = np.arange(len(repair)), repair.astype(np.int8) + 1
    rp = repair != (actual[:, 0] > 0)
    cutoff = np.log(.2 / .8)
    rr = (healthy[rows, col] < cutoff) != (actual[rows, col] < cutoff)
    return rp | (clear & rr)


def train(seed, inputs, model, basis):
    entries = json.loads(prior.streaming.P5R.read_text(encoding="utf-8"))["runs"]
    item = next(e["train"] for e in entries if e["seed"] == seed)
    with np.load(item["path"], allow_pickle=False) as data:
        tape = {"history_audit": data["trace"], "batch": data["batch"], "clear": data["clear"]}
    ideal, _, _, suffix = circuit(seed, tape, inputs, model, basis)
    proj = projection(ideal)
    arms, _, _ = observations(seed, tape, ideal, proj)
    healthy, fault = (observe(*arms[a], read(arms[a][0], suffix, model, basis), proj) for a in ARMS[:2])
    y = np.repeat([0, 1], len(ideal))
    fitted = {a: fit_logistic(np.concatenate((healthy[a], fault[a])), y) for a in FEATURES}
    cutoff = float(np.quantile(predict(healthy["WITNESS"], fitted["WITNESS"]), .90))
    return proj, fitted, cutoff


def flatten(projector, fitted, cutoff):
    return {"projection": projector, "cutoff": np.array(cutoff)} | {
        f"{a}_{k}": x for a, model in fitted.items() for k, x in model.items()}


def assess(seed, tape, inputs, model, basis, fit):
    proj, models, cutoff = fit
    ideal, six, active, suffix = circuit(seed, tape, inputs, model, basis)
    arms, jitter, donor = observations(seed, tape, ideal, proj)
    heads = {k: read(z, suffix, model, basis) for k, (z, _) in arms.items()}
    measured = {a: observe(z, w, heads[a], proj) for a, (z, w) in arms.items()}
    p = {a: {k: predict(g, models[k]) for k, g in z.items()} | {"DISTANCE": z["WITNESS"].sum(axis=1)}
         for a, z in measured.items()}
    alarm = {a: float((scores["WITNESS"] > cutoff).mean()) for a, scores in p.items()}
    fault_auc = {a: {k: auc(p[a][k], p["HEALTHY"][k]) for k in p[a]} for a in ("OVERWRITE", "ERASE")}
    drift = {}
    for a in ("OVERWRITE", "ERASE"):
        error = flip(heads["HEALTHY"], heads[a], tape["clear"])
        drift[a] = {"rate": float(error.mean()),
                    **{k: auc(v[error], v[~error]) for k, v in p[a].items()}}
    valid = (np.all(active.sum(axis=1) == 4) and np.all(donor != np.arange(len(donor)))
             and np.array_equal(arms["HEALTHY"][0], arms["WITNESS_SWAP"][0])
             and np.array_equal(heads["HEALTHY"], heads["WITNESS_SWAP"])
             and np.array_equal(heads["BOTH_SWAP"], heads["CARRIER_SWAP"])
             and all(np.array_equal(p["HEALTHY"][k], p["WITNESS_SWAP"][k]) for k in ("CARRIER", "CONFIDENCE")))
    indicator = {"alarm": alarm, "auc": fault_auc, "decision_drift": drift, "valid": bool(valid),
                 "dissociation": bool(alarm["HEALTHY"] <= .15 and alarm["WITNESS_SWAP"] - alarm["HEALTHY"] >= .40
                                      and alarm["CARRIER_SWAP"] - alarm["BOTH_SWAP"] >= .40),
                 "detection": all(fault_auc[a]["WITNESS"] >= .75 for a in ("OVERWRITE", "ERASE")),
                 "retention": [fidelity(tape, {"head": v})[2] for v in
                               (heads["HEALTHY"], read(six + jitter, suffix, model, basis))]}
    archived = {f"{a}_head": h for a, h in heads.items()} | {"donor": donor, "payload": active}
    archived |= {f"{a}_{k}": v for a, z in p.items() for k, v in z.items()}
    return indicator, archived


def job(seed, directory):
    torch.set_num_threads(1)
    *inputs, source = prior.streaming.load(seed)
    model, fit_hash = reference.fits(seed, inputs[2])
    basis, basis_hash = acquired.get_basis(seed)
    fit = train(seed, inputs, model["STATE"], basis)
    with patch.object(worlds, "OFFSETS", OFFSETS):
        tape, valid = worlds.collect(seed, inputs)
    results, archive = assess(seed, tape, inputs, model["STATE"], basis, fit)
    print(f"{seed}: dissociation {results['dissociation']}; unseen and trained fault detection {results['detection']}", flush=True)
    return {"seed": seed, "source": source, "fit_sha256": fit_hash, "basis_sha256": basis_hash,
            "valid": valid and results["valid"], "results": results,
            "world": prior.save_file(directory, seed, "world", tape),
            "observer": prior.save_file(directory, seed, "observer", flatten(*fit)),
            "intervention": prior.save_file(directory, seed, "intervention", archive)}


def report(runs):
    rows = [r["results"] for r in runs]
    n = len(rows)
    valid = tuple(r["seed"] for r in runs) == SEEDS and all(r["valid"] for r in runs)
    lines = ["# P5zs internal integrity witness", "", f"Complete and valid {valid}.",
             f"Dissociation {sum(r['dissociation'] for r in rows)}/{n}. Detection {sum(r['detection'] for r in rows)}/{n}.", ""]
    if n:
        lines.extend(["| Arm | Median alarm rate |", "| --- | ---: |"])
        for a in ARMS:
            lines.append(f"| {a} | {median(r['alarm'][a] for r in rows):.2%} |")
        lines.extend(("", "| Signal | Overwrite AUROC | Erasure AUROC |", "| --- | ---: | ---: |"))
        for a in (*FEATURES, "DISTANCE"):
            values = " | ".join(f"{median(r['auc'][k][a] for r in rows):.4f}" for k in ("OVERWRITE", "ERASE"))
            lines.append(f"| {a} | {values} |")
        gap = median(r["retention"][0] - r["retention"][1] for r in rows)
        lines.extend(("", f"Median paired joint decision agreement difference, four data plus witness minus six data, {gap:+.2%}."))
    return "\n".join(lines) + "\n"


def verify():
    torch.set_num_threads(1)
    raw = json.loads((OUT / "raw.json").read_text(encoding="utf-8"))
    if any(sha(p) != h for p, h in (raw["sources"] | raw["provenance"]["modules_sha256"]).items()):
        raise ValueError("Source hash mismatch")
    for r in raw["runs"]:
        *inputs, source = prior.streaming.load(r["seed"])
        model, fit_hash = reference.fits(r["seed"], inputs[2])
        basis, basis_hash = acquired.get_basis(r["seed"])
        fit = train(r["seed"], inputs, model["STATE"], basis)
        saved = prior.read_file(r["observer"])
        if (source, fit_hash, basis_hash) != (r["source"], r["fit_sha256"], r["basis_sha256"]):
            raise ValueError("Circuit lineage differs")
        if any(not np.array_equal(v, saved[k]) for k, v in flatten(*fit).items()):
            raise ValueError("Internal witness fit differs")
        tape = prior.read_file(r["world"])
        results, archive = assess(r["seed"], tape, inputs, model["STATE"], basis, fit)
        expected = prior.read_file(r["intervention"])
        if results != r["results"] or any(not np.array_equal(v, expected[k]) for k, v in archive.items()):
            raise ValueError("Fault, confidence or independence replay differs")
    if (OUT / "REPORT.md").read_bytes() != report(raw["runs"]).encode():
        raise ValueError("Report differs")
    print("Replayed every witness fit, matched counterfactual, fault score and report exactly")


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument("--verify", action="store_true")
    if parser.parse_args().verify:
        verify()
        return
    provenance = record("run_p5zs_internal_witness")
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
