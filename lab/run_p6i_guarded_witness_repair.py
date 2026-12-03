"""Use the witness nullspace to reduce interference with old readouts."""

import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
import json
import multiprocessing
from pathlib import Path
from statistics import median

import numpy as np
import torch

import run_p6h_joint_repair_allocation as joint
from tools.provenance import record
from trackc_swap.monitor_forecast import SEEDS, sha

live, paired = joint.live, joint.live.paired
OUT = Path("p6i_guarded_witness_repair/audit")
SOURCE = joint.OUT / "raw.json"
SOURCES = ("../docs/P6I_GUARDED_WITNESS_REPAIR_PROTOCOL.md", "run_p6i_guarded_witness_repair.py",
           "test_p6i_guarded_witness_repair.py", str(SOURCE), *joint.SOURCES)
ARMS = ("STAY", "STANDARD", "RANDOM", "GUARDED")


def guard_update(residual, p, sensitivity):
    delta = residual @ p.T
    free = sensitivity - p @ (p.T @ sensitivity)
    gram = free.T @ free + .03 * torch.eye(free.shape[1], dtype=free.dtype)
    coefficients = torch.linalg.solve(gram, (delta @ sensitivity).T).T
    adjust = coefficients @ free.T
    max_scale = delta.norm(dim=1, keepdim=True) / adjust.norm(dim=1, keepdim=True).clamp_min(1e-8)
    return delta - max_scale.clamp_max(1.) * adjust


def legacy(state, tape, model, basis, inputs):
    _, _, _, stats, params = inputs
    x, local, reader = paired.previous.acquired.data(tape["history_audit"], stats, params)
    return paired.previous.output_values(state @ basis.T, x[:, 6:9], local, model.carrier.controller, reader)


def fit(seed, tape, args):
    inputs, model, basis, _, _ = args
    z = torch.from_numpy(tape["current"]).requires_grad_()
    head = legacy(z, tape, model, basis, inputs)
    scale = head.detach().std(dim=0, unbiased=False).clamp_min(.1)
    jacobian = [torch.autograd.grad(head[:, j].sum(), z, retain_graph=j < 2)[0] / scale[j] for j in range(3)]
    rows = torch.cat(jacobian).double()
    _, axes = torch.linalg.eigh(rows.T @ rows / len(rows))
    random = torch.Generator().manual_seed(seed + 85120)
    sham, _ = torch.linalg.qr(torch.randn((z.shape[1], 2), generator=random))
    return axes[:, -2:].float(), sham


@torch.no_grad()
def evaluate(arms, args, sensitivity, random):
    inputs, model, basis, p, _ = args
    healthy, stay, local = (arms[k] for k in ("HEALTHY", "STAY", "LOCAL"))
    z = torch.from_numpy(stay["current"])
    q = torch.from_numpy(stay["query"])
    y = stay["target"]
    clear = stay["clear"]
    frozen = torch.from_numpy(stay["prediction"])
    spent = torch.from_numpy(local["spent"])
    residual = torch.from_numpy(stay["residual"]) * spent[:, None]
    ref = legacy(torch.from_numpy(healthy["current"]), stay, model, basis, inputs).numpy()
    deltas = {"STAY": torch.zeros_like(z), "STANDARD": residual @ p.T,
              "RANDOM": guard_update(residual, p, random), "GUARDED": guard_update(residual, p, sensitivity)}
    valid = live.coherent(stay, arms["PAID"], local)
    scores, logs = {}, {}
    for k, delta in deltas.items():
        after = z + delta
        h = legacy(after, stay, model, basis, inputs)
        w = model(after, (frozen - after @ p).abs())[0].sigmoid()[torch.arange(len(z)), q]
        d = paired.previous.repair.losses(ref, h.numpy(), clear)
        a = w.numpy() > .5
        scores[k] = {"error": float((a != y).mean()), "legacy": d.mean(axis=0).tolist(),
                     "step": float(delta[spent].norm(dim=1).mean())}
        logs.update({f"{k}_answer": w.numpy(), f"{k}_head": h.numpy(), f"{k}_after": after.numpy()})
        if k != "STAY":
            valid &= bool(torch.allclose(after[spent] @ p, frozen[spent], atol=2e-6, rtol=0.))
        if k in ("STANDARD", "STAY"):
            other = local if k == "STANDARD" else stay
            valid &= np.array_equal(a, other["answer"] > .5) and np.array_equal(h[:, 0].numpy() > 0., other["choice"])
    vs = ("STANDARD", "RANDOM")
    g = scores["GUARDED"]
    better = min(np.mean(scores[a]["legacy"]) - np.mean(g["legacy"]) for a in vs)
    query_cost = max(g["error"] - scores[a]["error"] for a in vs)
    return {"valid": bool(valid), "scores": scores, "legacy_gain": float(better), "query_cost": float(query_cost),
            "pass": bool(better >= .003 and query_cost <= .002)}, logs


def source_rows():
    rows = json.loads(SOURCE.read_text(encoding="utf-8"))["runs"]
    parents = joint.source_rows()
    if tuple(r["seed"] for r in rows) != SEEDS or not all(r["valid"] for r in rows):
        raise ValueError("P6h archive incomplete or invalid")
    return list(zip(rows, parents, strict=True))


def job(rows, directory=None):
    torch.set_num_threads(1)
    world, (development, reference) = rows
    seed = world["seed"]
    read = live.continued.read_file
    *args, lineage = live.references(seed, reference)
    if lineage != world["lineage"] or lineage != development["lineage"]:
        raise ValueError("Model lineage differs")
    source = read(development["traces"]["STAY"])
    sensitivity, random = fit(seed, source, args)
    result, logs = evaluate({k: read(v) for k, v in world["traces"].items()}, args, sensitivity, random)
    logs |= {"sensitivity": sensitivity.numpy(), "random": random.numpy()}
    data = {"seed": seed, "valid": result["valid"], "result": result}
    if directory is not None:
        data["trial"] = live.continued.save_file(directory, seed, "guard", logs)
        print(f"{seed}: valid {result['valid']}, guard gate {result['pass']}", flush=True)
    return data, logs


def report(runs):
    n = len(runs)
    rows = [r["result"] for r in runs]
    valid = tuple(r["seed"] for r in runs) == SEEDS and all(r["valid"] for r in runs)
    lines = ["# P6i witness repair with a legacy guard", "", f"Complete and valid {valid}.",
             f"Joint guard gate {sum(r['pass'] for r in rows)}/{n}.", "",
             "| Arm | Query error | Legacy repair mismatch | Legacy report mismatch |",
             "| --- | ---: | ---: | ---: |"]
    for a in ARMS:
        s = [r["scores"][a] for r in rows]
        q = median(v["error"] for v in s)
        c, d = (median(v["legacy"][i] for v in s) for i in (0, 1))
        lines.append(f"| {a} | {q:.2%} | {c:.2%} | {d:.2%} |")
    lines.extend(("", f"Median paired gain over the stronger paid rival {median(r['legacy_gain'] for r in rows):+.3%}.",
                  f"Median paired cost on the new query {median(r['query_cost'] for r in rows):+.3%}."))
    return "\n".join(lines) + "\n"


def verify():
    raw = json.loads((OUT / "raw.json").read_text(encoding="utf-8"))
    if any(sha(p) != h for p, h in (raw["sources"] | raw["provenance"]["modules_sha256"]).items()):
        raise ValueError("Source hash mismatch")
    for row, r in zip(source_rows(), raw["runs"], strict=True):
        result, logs = job(row)
        saved = live.continued.read_file(r["trial"])
        if result != {k: v for k, v in r.items() if k != "trial"} or any(not np.array_equal(v, saved[k]) for k, v in logs.items()):
            raise ValueError("Sensitivity fit or repair result differs")
    if (OUT / "REPORT.md").read_text(encoding="utf-8") != report(raw["runs"]):
        raise ValueError("Report differs")
    print("Replayed fitted sensitivity axes, witness constraints, and held-fixed decisions")


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument("--verify", action="store_true")
    if parser.parse_args().verify:
        verify()
        return
    prov = record("run_p6i_guarded_witness_repair")
    if not prov["tracked_tree_clean"]:
        raise SystemExit("Commit design before running the audit")
    directory = OUT / "artifacts"
    directory.mkdir(parents=True, exist_ok=False)
    raw = {"provenance": prov, "sources": {p: sha(p) for p in SOURCES}, "runs": []}
    with ProcessPoolExecutor(max_workers=4, mp_context=multiprocessing.get_context("spawn")) as pool:
        for f in as_completed(pool.submit(job, row, str(directory)) for row in source_rows()):
            raw["runs"].append(f.result()[0])
    raw["runs"].sort(key=lambda r: r["seed"])
    (OUT / "raw.json").write_bytes((json.dumps(raw, indent=2) + "\n").encode())
    (OUT / "REPORT.md").write_bytes(report(raw["runs"]).encode())
    print(report(raw["runs"]))


if __name__ == "__main__":
    main()
