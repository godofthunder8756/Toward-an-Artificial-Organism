"""Learn two observed directions for function-preserving local correction."""

import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
import json
import multiprocessing
from pathlib import Path
from statistics import median
from unittest.mock import patch

import numpy as np
import torch
from torch.nn import functional as f

import run_p5z_maintainer as prior
import run_p5zh_specialists as worlds
import run_p5zl_joint_carrier as acquired
import run_p5zr_live_reserve as reference
import run_p5zs_internal_witness as witness
import run_p5zt_witness_repair as repair
from run_p5u_functional import output_values
from tools.provenance import record
from trackc_swap.monitor_forecast import SEEDS, sha

OUT = Path("p5zw_task_aligned_witness/discovery")
OFFSETS = range(3100, 3108)
MODES = ("PCA", "RANDOM", "LEARNED")
SOURCES = ("../docs/P5ZW_TASK_ALIGNED_WITNESS_PROTOCOL.md", "run_p5zw_task_aligned_witness.py",
           "test_p5zw_task_aligned_witness.py", *repair.SOURCES)


def orthogonal(weights):
    q, _ = torch.linalg.qr(weights)
    column = torch.arange(q.shape[1])
    row = q.abs().argmax(dim=0)
    return q * q[row, column].sign()


def replace(data, nominal, noise, directions):
    expected = nominal @ directions + noise
    delta = expected - data @ directions
    return data + delta @ directions.T, delta


def dataset(seed, t, inputs, model, basis, training):
    nominal, _, _, suffix = witness.circuit(seed, t, inputs, model, basis)
    empty = np.zeros((prior.WIDTH, 2), dtype=np.float32)
    c = repair.cases(seed, t, inputs, model, basis, empty, training=training)
    return {**c, "nominal": nominal, "suffix": suffix, "noise": c["expected"]}


def estimate(seed, inputs, model, basis, pca):
    model.requires_grad_(False)
    records = json.loads(prior.streaming.P5R.read_text(encoding="utf-8"))["runs"]
    item = next(r["train"] for r in records if r["seed"] == seed)
    with np.load(item["path"], allow_pickle=False) as z:
        tape = {"history_audit": z["trace"], "batch": z["batch"], "clear": z["clear"]}
    data = dataset(seed, tape, inputs, model, basis, training=True)
    u, h, e, target = (torch.from_numpy(data[a]) for a in ("state", "nominal", "noise", "healthy_logits"))
    x, local, p = data["suffix"]
    threshold = u.new_tensor([0., np.log(.2 / .8), np.log(.2 / .8)])
    scale = target.std(dim=0, unbiased=False).clamp_min(.1)
    y = (target - threshold) / scale
    weights = u.new_tensor([.5, .25, .25])
    direct = torch.nn.Parameter(torch.from_numpy(pca.copy()))
    opt = torch.optim.AdamW([direct], lr=.005)
    rng = torch.Generator().manual_seed(seed + 83400)
    for _ in range(20):
        for ids in torch.randperm(len(u), generator=rng).split(256):
            est, _ = replace(u[ids], h[ids], e[ids], orthogonal(direct))
            actual = output_values(est @ basis.T, x[ids], local[ids], model.controller, p)
            z = (actual - threshold) / scale
            error = f.smooth_l1_loss(z, y[ids], reduction="none")
            error += f.binary_cross_entropy_with_logits(z, y[ids].sigmoid(), reduction="none")
            loss = (error * weights).sum(dim=1).mean()
            opt.zero_grad()
            loss.backward()
            torch.nn.utils.clip_grad_norm_([direct], 1.)
            opt.step()
    rng = np.random.default_rng(np.random.SeedSequence([seed, 834]))
    untrained = orthogonal(torch.from_numpy(rng.normal(size=(24, 2)).astype(np.float32)))
    with torch.no_grad():
        learned = orthogonal(direct).numpy()
    cutoff = float(np.quantile(np.abs(h.numpy() @ pca + e.numpy() - u.numpy() @ pca).sum(axis=1), .80))
    return {"PCA": pca, "RANDOM": untrained.numpy(), "LEARNED": learned}, cutoff


def evaluate(seed, t, inputs, model, basis, bases, cutoff):
    data = dataset(seed, t, inputs, model, basis, training=False)
    store, score = {}, {}
    local_error = np.abs(data["nominal"] @ bases["PCA"] + data["noise"] - data["state"] @ bases["PCA"])
    quota = local_error.sum(axis=1) > cutoff
    states = tuple(torch.from_numpy(data[k]) for k in ("state", "nominal", "noise"))
    valid = True
    for a in MODES:
        v = bases[a]
        z, delta = replace(*states, torch.from_numpy(v))
        use = quota if a == "PCA" else repair.matched_spending(t["batch"], quota, delta.abs().sum(dim=1).numpy())
        always = witness.read(z.numpy(), data["suffix"], model, basis)
        head = np.where(use[:, None], always, data["before_logits"])
        loss = repair.losses(data["healthy_logits"], head, t["clear"])
        raw = repair.losses(data["healthy_logits"], always, t["clear"])
        score[a] = {"error": float(loss.mean()), "all_paid": float(raw.mean()), "tokens": int(use.sum()),
                    "fault": [float(loss[data["types"] == k].mean()) for k in range(3)]}
        valid = (valid and np.allclose(v.T @ v, np.eye(2), atol=3e-6)
                 and np.array_equal(np.bincount(t["batch"], weights=use), np.bincount(t["batch"], weights=quota)))
        store[f"{a}_paid"], store[f"{a}_head"] = use, head
    gate = min(score[a]["error"] - score["LEARNED"]["error"] for a in ("PCA", "RANDOM")) >= .003
    return {"valid": valid, "pass": gate, "err_stay": float(data["before"].mean()), "arms": score}, store


def lineage(seed):
    *inputs, source = prior.streaming.load(seed)
    model, ref_hash = reference.fits(seed, inputs[2])
    basis, basis_hash = acquired.get_basis(seed)
    projection, projection_hash = repair.projection_for(seed)
    return inputs, model["STATE"], basis, projection, [source, ref_hash, basis_hash, projection_hash]


def job(seed, directory):
    torch.set_num_threads(1)
    inputs, model, basis, projection, source = lineage(seed)
    dirs, cutoff = estimate(seed, inputs, model, basis, projection)
    with patch.object(worlds, "OFFSETS", OFFSETS):
        t, valid = worlds.collect(seed, inputs)
    result, stored = evaluate(seed, t, inputs, model, basis, dirs, cutoff)
    print(f"{seed}: learned directions comparison {result['pass']}", flush=True)
    return {"seed": seed, "lineage": source, "valid": valid and result["valid"], "results": result,
            "world": prior.save_file(directory, seed, "world", t),
            "fit": prior.save_file(directory, seed, "fit", dirs | {"cutoff": np.array(cutoff)}),
            "intervention": prior.save_file(directory, seed, "decisions", stored)}


def report(runs):
    rows = [r["results"] for r in runs]
    valid = tuple(r["seed"] for r in runs) == SEEDS and all(r["valid"] for r in runs)
    lines = ["# P5zw task-aligned witness directions", "", f"Complete and valid {valid}.",
             f"Trained-vs-both gate {sum(r['pass'] for r in rows)}/{len(rows)}.", "",
             "| Mode | Median matched-budget error | Median always-correct error | Median spend |",
             "| --- | ---: | ---: | ---: |"]
    for a in MODES:
        data = [r["arms"][a] for r in rows]
        lines.append(f"| {a} | {median(v['error'] for v in data):.2%} | "
                     f"{median(v['all_paid'] for v in data):.2%} | {median(v['tokens'] for v in data):g} |")
    lines.append(f"| STAY | {median(r['err_stay'] for r in rows):.2%} | Reference | 0 |")
    return "\n".join(lines) + "\n"


def verify():
    torch.set_num_threads(1)
    raw = json.loads((OUT / "raw.json").read_text(encoding="utf-8"))
    if any(sha(p) != h for p, h in (raw["sources"] | raw["provenance"]["modules_sha256"]).items()):
        raise ValueError("Source hash mismatch")
    for r in raw["runs"]:
        inputs, model, basis, p, source = lineage(r["seed"])
        dirs, cutoff = estimate(r["seed"], inputs, model, basis, p)
        fit = prior.read_file(r["fit"])
        if (source != r["lineage"] or cutoff != fit["cutoff"]
                or any(not np.array_equal(v, fit[k]) for k, v in dirs.items())):
            raise ValueError("Projection replay differs")
        t = prior.read_file(r["world"])
        results, actual = evaluate(r["seed"], t, inputs, model, basis, dirs, cutoff)
        expected = prior.read_file(r["intervention"])
        if results != r["results"] or any(not np.array_equal(v, expected[k]) for k, v in actual.items()):
            raise ValueError("Budget or output replay differs")
    if (OUT / "REPORT.md").read_bytes() != report(raw["runs"]).encode():
        raise ValueError("Report differs")
    print("Replayed fitted directions, budgets, repaired decisions, and report exactly")


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument("--verify", action="store_true")
    if parser.parse_args().verify:
        verify()
        return
    provenance = record("run_p5zw_task_aligned_witness")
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
