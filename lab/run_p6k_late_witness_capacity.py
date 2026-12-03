"""Audit the finite same-cost bank of second witness geometries."""

import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
import json
import multiprocessing
from pathlib import Path
from statistics import median

import numpy as np
import torch

import run_p6i_guarded_witness_repair as guard
import run_p6j_live_recurrent_upkeep as recurrent
from tools.provenance import record
from trackc_swap.monitor_forecast import SEEDS, sha

live, paired = recurrent.live, recurrent.paired
OUT = Path("p6k_late_witness_capacity/audit")
SOURCE = recurrent.OUT / "raw.json"
SOURCES = ("../docs/P6K_LATE_WITNESS_CAPACITY_PROTOCOL.md", "run_p6k_late_witness_capacity.py",
           "test_p6k_late_witness_capacity.py", str(SOURCE), *recurrent.SOURCES, *guard.SOURCES)
ARMS = ("FROZEN", "CUE", "LEGACY", "PCA", "RANDOM")


def frontier(error):
    """Minimum legacy error for each attainable world-query error count."""
    q = error[:, :, 0]
    legacy = error[:, :, 1:].sum(axis=2)
    best = np.column_stack([np.where(q == t, legacy, 3).min(axis=1) for t in (0, 1)])
    fixed_one = best[:, 0] == 3
    optional = ~fixed_one & (best[:, 1] < 3)
    low = int(best[~fixed_one, 0].sum() + best[fixed_one, 1].sum())
    moves = np.sort(best[optional, 1] - best[optional, 0])
    return [(int(fixed_one.sum() + c), int(value)) for c, value in enumerate(low + np.r_[0, moves.cumsum()])]


def capacity(errors):
    e = np.stack([errors[k] for k in ARMS], axis=1)
    n = len(e)
    base = errors["FROZEN"].sum(axis=0)
    floor = e.min(axis=1).mean(axis=0)
    points = frontier(e)
    best_joint = min(a + b for a, b in points)
    good = [p for p in points if (base[0] - p[0]) / n >= .005
            and (base[1:].sum() - p[1]) / (2 * n) >= .005 and (base.sum() - sum(p)) / (3 * n) >= .005]
    return {"room": bool(good), "frontier": [list(p) for p in points], "swings": (e.max(axis=1) - e.min(axis=1)).mean(axis=0).tolist(),
            "base": (base / n).tolist(), "floor": floor.tolist(), "joint_gain": float((base.sum() - best_joint) / (3 * n)),
            "arms": {k: a.mean(axis=0).tolist() for k, a in errors.items()}}


def bases(seed, development, args):
    _, model, basis, p, _, _ = args
    g, r = guard.fit(seed, development["STAY"], (*args[:4], args[-1]))
    random, _ = torch.linalg.qr(r)
    cue, _ = torch.linalg.qr(basis.T @ model.directions)
    v = development["HEALTHY"]["nominal"]
    pca = paired.previous.witness.projection(v)
    return dict(zip(ARMS, (p, cue, g, torch.from_numpy(pca), random)))


@torch.no_grad()
def evaluate(seed, args, archived, basis_bank):
    inputs, model, basis, _, _, _ = args
    t, archive_paid = (archived[k] for k in ("OWN_STAY", "OWN_PAID"))
    group, y, clear = t["batch"], t["target"], t["clear"]
    event = paired.previous.events_for(seed, group, 20_000)
    nominal, current = (torch.from_numpy(t[k]) for k in ("nominal", "current"))
    noise = torch.from_numpy(event["witness_noise"])
    clean = nominal + torch.from_numpy(event["jitter"])
    query = torch.from_numpy(t["query"])
    target = guard.legacy(clean, t, model, basis, inputs).numpy()
    err, logs = {}, {}
    valid = all(torch.allclose(p.T @ p, torch.eye(2), atol=2e-5, rtol=0.) for p in basis_bank.values())
    for name, p in basis_bank.items():
        pred = nominal @ p + noise
        corrected = current + (pred - current @ p) @ p.T
        valid &= bool(torch.allclose(corrected @ p, pred, atol=2e-6, rtol=0.))
        answers = model(corrected, (pred - corrected @ p).abs())[0][torch.arange(len(query)), query]
        h = guard.legacy(corrected, t, model, basis, inputs).numpy()
        response = answers.numpy() > 0.
        if name == "FROZEN":
            valid &= np.array_equal(response, archive_paid["answer"] > .5)
            valid &= np.array_equal(h[:, 0] > 0., archive_paid["choice"])
        legacy = paired.previous.repair.losses(target, h, clear)
        err[name] = np.column_stack((response != y, legacy)).astype(np.int8)
        logs[f"{name}_head"] = h
        logs[f"{name}_world"] = answers.numpy()
        logs[f"{name}_error"] = err[name]
    return capacity(err) | {"valid": bool(valid)}, logs


def source_rows():
    rows = json.loads(SOURCE.read_text(encoding="utf-8"))["runs"]
    if tuple(r["seed"] for r in rows) != SEEDS or not all(r["valid"] for r in rows):
        raise ValueError("P6j archive incomplete")
    return list(zip(rows, guard.joint.source_rows(), strict=True))


def job(row, directory=None):
    torch.set_num_threads(1)
    world, (development, source) = row
    seed = world["seed"]
    args, lineage = recurrent.references(seed, source)
    if lineage != world["lineage"] or lineage != development["lineage"]:
        raise ValueError("Carrier lineage mismatch")
    read = live.continued.read_file
    mother = {k: read(development["traces"][k]) for k in ("STAY", "HEALTHY")}
    projections = bases(seed, mother, args)
    archive = {k: read(world["traces"][k]) for k in ("OWN_STAY", "OWN_PAID")}
    result, logs = evaluate(seed, args, archive, projections)
    logs.update({f"{k}_basis": v.numpy() for k, v in projections.items()})
    record = {"seed": seed, "valid": result["valid"], "result": result}
    if directory is not None:
        record["archive"] = live.continued.save_file(directory, seed, "witness_routes", logs)
        print(f"{seed}: paired {result['valid']}, room {result['room']}", flush=True)
    return record, logs


def report(runs):
    n = len(runs)
    rows = [r["result"] for r in runs]
    valid = tuple(r["seed"] for r in runs) == SEEDS and all(r["valid"] for r in runs)
    lines = ["# P6k late witness capacity", "", f"Complete and valid {valid}. Joint room {sum(r['room'] for r in rows)}/{n}.",
             "", "| Basis | Query error | Legacy repair error | Legacy report error |",
             "| --- | ---: | ---: | ---: |"]
    for a in ARMS:
        m = " | ".join(f"{median(r['arms'][a][j] for r in rows):.3%}" for j in (0, 1, 2))
        lines.append(f"| {a} | {m} |")
    for a in ("swings", "floor"):
        m = " | ".join(f"{median(r[a][j] for r in rows):.3%}" for j in (0, 1, 2))
        lines.append(f"| {a.capitalize()} | {m} |")
    lines.extend(("", f"Median external joint gain {median(r['joint_gain'] for r in rows):+.3%}."))
    return "\n".join(lines) + "\n"


def verify():
    raw = json.loads((OUT / "raw.json").read_text(encoding="utf-8"))
    if any(sha(p) != h for p, h in (raw["sources"] | raw["provenance"]["modules_sha256"]).items()):
        raise ValueError("Source hash mismatch")
    for row, r in zip(source_rows(), raw["runs"], strict=True):
        replay, logs = job(row)
        saved = live.continued.read_file(r["archive"])
        if replay != {k: v for k, v in r.items() if k != "archive"} or any(
                not np.array_equal(v, saved[k]) for k, v in logs.items()):
            raise ValueError("Witness alternatives differ")
    if (OUT / "REPORT.md").read_text(encoding="utf-8") != report(raw["runs"]):
        raise ValueError("Report differs")
    print("Replayed the late witness bank and exact joint frontiers")


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument("--verify", action="store_true")
    if parser.parse_args().verify:
        verify()
        return
    provenance = record("run_p6k_late_witness_capacity")
    if not provenance["tracked_tree_clean"]:
        raise SystemExit("Commit design before computing witness capacity")
    directory = OUT / "artifacts"
    directory.mkdir(parents=True, exist_ok=False)
    raw = {"provenance": provenance, "sources": {p: sha(p) for p in SOURCES}, "runs": []}
    with ProcessPoolExecutor(max_workers=4, mp_context=multiprocessing.get_context("spawn")) as pool:
        for f in as_completed(pool.submit(job, row, str(directory)) for row in source_rows()):
            raw["runs"].append(f.result()[0])
    raw["runs"].sort(key=lambda r: r["seed"])
    (OUT / "raw.json").write_bytes((json.dumps(raw, indent=2) + "\n").encode())
    (OUT / "REPORT.md").write_bytes(report(raw["runs"]).encode())
    print(report(raw["runs"]))


if __name__ == "__main__":
    main()
