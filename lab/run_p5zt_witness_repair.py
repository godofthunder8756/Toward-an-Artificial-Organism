"""Use an internal witness to budget a rank-two correction."""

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
from tools.provenance import record
from trackc_swap.monitor_forecast import SEEDS, sha

OUT = Path("p5zt_witness_repair/discovery")
OFFSETS = range(2800, 2808)
SOURCES = ("../docs/P5ZT_WITNESS_GUIDED_REPAIR_PROTOCOL.md", "run_p5zt_witness_repair.py",
           "test_p5zt_witness_repair.py", str(witness.OUT / "raw.json"), *witness.SOURCES)
CONDITIONS = ("GAIN", "SHAM", "STATE_ONLY", "DISTANCE", "YOKE", "HINDSIGHT", "STAY")


def projection_for(seed):
    records = json.loads((witness.OUT / "raw.json").read_text(encoding="utf-8"))["runs"]
    item = next(r["observer"] for r in records if r["seed"] == seed)
    return prior.read_file(item)["projection"], item["sha256"]


def correct(current, expected, projection):
    error = expected - current @ projection
    return current + error @ projection.T


def losses(healthy, candidate, clear):
    repair = healthy[:, 0] > 0
    row = np.arange(len(healthy))
    col = repair.astype(np.int8) + 1
    r = repair != (candidate[:, 0] > 0)
    q = (healthy[row, col] < np.log(.2 / .8)) != (candidate[row, col] < np.log(.2 / .8))
    return np.column_stack((r, q & clear)).astype(np.float64)


def cases(seed, t, inputs, model, basis, projection, training):
    nominal, _, _, suffix = witness.circuit(seed, t, inputs, model, basis)
    arms, _, donor = witness.observations(seed, t, nominal, projection)
    h, expected = arms["HEALTHY"]
    rng = np.random.default_rng(np.random.SeedSequence([seed, 831, int(t["batch"].min())]))
    if training:
        types = np.zeros(len(h), dtype=np.int8)
        types[rng.permutation(len(h))[:len(h) // 2]] = 1
    else:
        types = rng.choice(3, size=len(h), p=[.5, .25, .25])
    input_state = h.copy()
    for i, fault in enumerate(("OVERWRITE", "ERASE"), 1):
        input_state[types == i] = arms[fault][0][types == i]
    new_state = correct(input_state, expected, projection)
    target, original, repaired = (witness.read(z, suffix, model, basis) for z in (h, input_state, new_state))
    before = losses(target, original, t["clear"])
    after = losses(target, repaired, t["clear"])
    return {"types": types, "state": input_state, "repaired": new_state, "expected": expected, "donor": donor,
            "healthy_logits": target, "before_logits": original, "after_logits": repaired,
            "before": before, "after": after, "gain": (before - after).mean(axis=1),
            "error": np.abs(expected - input_state @ projection)}


def features(state, witness_error):
    return np.column_stack((state, witness_error))


def predict(x, fit):
    return (((prior.features(x) - fit["center"]) / fit["scale"]) @ fit["weights"] + fit["mean"]).ravel()


def train(seed, inputs, model, basis, projection):
    all_entries = json.loads(prior.streaming.P5R.read_text(encoding="utf-8"))["runs"]
    item = next(v["train"] for v in all_entries if v["seed"] == seed)
    with np.load(item["path"], allow_pickle=False) as z:
        tape = {"history_audit": z["trace"], "batch": z["batch"], "clear": z["clear"]}
    t = cases(seed, tape, inputs, model, basis, projection, training=True)
    state, error, target = t["state"], t["error"], t["gain"][:, None]
    paired = prior.fit(features(state, error), target)
    state_only = prior.fit(features(state, np.zeros_like(error)), target)
    cutoff = float(np.quantile(predict(features(state, error), paired), .80))
    return paired, state_only, cutoff


def matched_spending(batch, local, rank):
    chosen = np.zeros(len(local), dtype=bool)
    for b in np.unique(batch):
        ids = np.flatnonzero(batch == b)
        order = np.argsort(-rank[ids], kind="stable")
        chosen[ids[order[:local[ids].sum()]]] = True
    return chosen


def score(t, cases, fit, projection):
    p, q, cutoff = fit
    state, error, donor = (cases[k] for k in ("state", "error", "donor"))
    batch, clear = t["batch"], t["clear"]
    main = predict(features(state, error), p) > cutoff
    masks = {"GAIN": main, "SHAM": main[donor],
             "STATE_ONLY": matched_spending(batch, main, predict(features(state, np.zeros_like(error)), q)),
             "DISTANCE": matched_spending(batch, main, error.sum(axis=1)),
             "YOKE": matched_spending(batch, main, predict(features(state, error[donor]), p)),
             "HINDSIGHT": matched_spending(batch, main, cases["gain"]),
             "STAY": np.zeros_like(main)}
    curves = {}
    for mode, use in masks.items():
        error = np.where(use[:, None], cases["after"], cases["before"])
        curves[mode] = {"error": float(error.mean()), "repair_error": float(error[:, 0].mean()),
                        "report_error": float(error[clear, 1].mean()), "spend": int(use.sum()),
                        "helps": int((use & (cases["gain"] > 0)).sum()),
                        "harms": int((use & (cases["gain"] < 0)).sum())}
    valid = all(np.array_equal(np.bincount(batch, weights=use), np.bincount(batch, weights=main))
                for a, use in masks.items() if a != "STAY")
    valid = valid and np.abs(cases["repaired"] @ projection - cases["expected"]).max() < 3e-6
    spent = cases["repaired"] - state
    valid = valid and np.abs(spent - (spent @ projection) @ projection.T).max() < 3e-6
    gain = min(curves[a]["error"] - curves["GAIN"]["error"] for a in ("SHAM", "STATE_ONLY", "DISTANCE"))
    return {"valid": bool(valid), "arms": curves, "pass": bool(gain >= .003),
            "yoke_flip": float((masks["YOKE"] != main).mean()),
            "help_room": float((cases["gain"] > 0).mean()),
            "harm_room": float((cases["gain"] < 0).mean())}, masks


def flatten(fit):
    paired, state_only, cutoff = fit
    return {"cutoff": np.array(cutoff)} | {
        f"{a}_{k}": v for a, params in (("GAIN", paired), ("STATE_ONLY", state_only)) for k, v in params.items()}


def job(seed, directory):
    torch.set_num_threads(1)
    *inputs, source = prior.streaming.load(seed)
    models, ref_hash = reference.fits(seed, inputs[2])
    model = models["STATE"]
    basis, basis_hash = acquired.get_basis(seed)
    projection, witness_hash = projection_for(seed)
    fit = train(seed, inputs, model, basis, projection)
    with patch.object(worlds, "OFFSETS", OFFSETS):
        tape, valid = worlds.collect(seed, inputs)
    data = cases(seed, tape, inputs, model, basis, projection, training=False)
    results, gates = score(tape, data, fit, projection)
    print(f"{seed}: resource audit {results['valid']}, relative correction {results['pass']}", flush=True)
    return {"seed": seed, "source": source, "fit_sha256": ref_hash, "basis_sha256": basis_hash,
            "witness_sha256": witness_hash, "valid": valid and results["valid"], "results": results,
            "world": prior.save_file(directory, seed, "world", tape),
            "fit": prior.save_file(directory, seed, "gain", flatten(fit)),
            "payload": prior.save_file(directory, seed, "repair", data | gates)}


def report(runs):
    rows = [r["results"] for r in runs]
    n = len(rows)
    valid = tuple(r["seed"] for r in runs) == SEEDS and all(r["valid"] for r in runs)
    lines = ["# P5zt witness-guided correction", "", f"Complete and valid {valid}.",
             f"Relative accuracy gate {sum(r['pass'] for r in rows)}/{n}.", ""]
    if n:
        lines.extend(("| Allocator | Median error | Gain over no repair | Median tokens |", "| --- | ---: | ---: | ---: |"))
        for a in CONDITIONS:
            e = median(r["arms"][a]["error"] for r in rows)
            d = median(r["arms"]["STAY"]["error"] - r["arms"][a]["error"] for r in rows)
            cost = median(r["arms"][a]["spend"] for r in rows)
            lines.append(f"| {a} | {e:.2%} | {d:+.2%} | {cost:g} |")
        vals = [median(r[k] for r in rows) for k in ("yoke_flip", "help_room", "harm_room")]
        lines.extend(("", f"Median spending changes under a monitor-input yoke {vals[0]:.2%}. "
                      f"Correction improves {vals[1]:.2%} of lives and harms {vals[2]:.2%}."))
    return "\n".join(lines) + "\n"


def verify():
    torch.set_num_threads(1)
    raw = json.loads((OUT / "raw.json").read_text(encoding="utf-8"))
    if any(sha(p) != h for p, h in (raw["sources"] | raw["provenance"]["modules_sha256"]).items()):
        raise ValueError("Source hash mismatch")
    for r in raw["runs"]:
        *inputs, source = prior.streaming.load(r["seed"])
        models, ref_hash = reference.fits(r["seed"], inputs[2])
        model = models["STATE"]
        basis, basis_hash = acquired.get_basis(r["seed"])
        projection, monitor_hash = projection_for(r["seed"])
        if (source, ref_hash, basis_hash, monitor_hash) != (r["source"], r["fit_sha256"], r["basis_sha256"], r["witness_sha256"]):
            raise ValueError("Witness-guided circuit lineage differs")
        fit = train(r["seed"], inputs, model, basis, projection)
        fitted = prior.read_file(r["fit"])
        if any(not np.array_equal(v, fitted[k]) for k, v in flatten(fit).items()):
            raise ValueError("Allocation fit differs")
        tape = prior.read_file(r["world"])
        data = cases(r["seed"], tape, inputs, model, basis, projection, training=False)
        results, masks = score(tape, data, fit, projection)
        archived = prior.read_file(r["payload"])
        if results != r["results"] or any(not np.array_equal(v, archived[k]) for k, v in (data | masks).items()):
            raise ValueError("Paired repair effects or spend differ")
    if (OUT / "REPORT.md").read_bytes() != report(raw["runs"]).encode():
        raise ValueError("Report differs")
    print("Replayed gate fits, rank-two corrections, equal-work comparisons, and report exactly")


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument("--verify", action="store_true")
    if parser.parse_args().verify:
        verify()
        return
    provenance = record("run_p5zt_witness_repair")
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
