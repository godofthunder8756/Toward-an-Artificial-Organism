"""Deploy matched-budget witness-guided correction in the live reserve."""

import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
import json
import multiprocessing
from pathlib import Path
from statistics import median
import time
from unittest.mock import patch

import numpy as np
import torch

import run_p5s_streaming as streaming
import run_p5z_maintainer as prior
import run_p5zl_joint_carrier as acquired
import run_p5zo_live_moving as moving_live
import run_p5zr_live_reserve as live
import run_p5zs_internal_witness as witness
import run_p5zt_witness_repair as repair
from tools.provenance import record
from trackc_swap.monitor_forecast import SEEDS, sha

OUT = Path("p5zu_live_witness/discovery")
OFFSETS = range(2900, 2906)
ARMS = ("HEALTHY", "DISTANCE", "YOKE", "STATE_ONLY", "STAY", "SIX_DATA")
SOURCES = ("../docs/P5ZU_LIVE_WITNESS_REPAIR_PROTOCOL.md", "run_p5zu_live_witness.py",
           "test_p5zu_live_witness.py", str(repair.OUT / "raw.json"), *repair.SOURCES)


def trained(seed, inputs, model, basis, projection):
    d = json.loads((repair.OUT / "raw.json").read_text(encoding="utf-8"))
    item = next(r["fit"] for r in d["runs"] if r["seed"] == seed)
    arrays = prior.read_file(item)
    fit = {k.removeprefix("STATE_ONLY_"): v for k, v in arrays.items() if k.startswith("STATE_ONLY_")}
    reports = json.loads(streaming.P5R.read_text(encoding="utf-8"))["runs"]
    train = next(a["train"] for a in reports if a["seed"] == seed)
    with np.load(train["path"], allow_pickle=False) as z:
        tape = {"history_audit": z["trace"], "batch": z["batch"], "clear": z["clear"]}
    data = repair.cases(seed, tape, inputs, model, basis, projection, training=True)
    return fit, float(np.quantile(data["error"].sum(axis=1), .80)), item["sha256"]


def faults(seed, offset, n):
    rng = np.random.default_rng(np.random.SeedSequence([seed, 832, offset]))
    return {"jitter": rng.normal(0., witness.NOISE, (n, prior.WIDTH)).astype(np.float32),
            "witness_noise": rng.normal(0., witness.NOISE, (n, 2)).astype(np.float32),
            "coord": rng.random((n, prior.WIDTH)).argsort(axis=1)[:, :6],
            "type": rng.choice(3, size=n, p=[.50, .25, .25]),
            "partner": prior.donors(seed, offset + 832, n)}


def read_projection(h, p):
    return np.einsum("ij,jk->ik", h, p)


def circuit(h, installed, basis, projector, events, rows, arm, healthy):
    m = installed if arm == "SIX_DATA" else witness.payload(installed)
    latent = read_projection(h, basis)
    nominal = acquired.wear(torch.from_numpy(latent), torch.from_numpy(m), 16).numpy()
    if arm == "SIX_DATA":
        expected = np.zeros((len(rows), 2), dtype=np.float32)
    else:
        w = torch.from_numpy(read_projection(nominal, projector))
        expected = acquired.wear(w, torch.ones_like(w), 16).numpy() + events["witness_noise"][rows]
    observed = nominal + events["jitter"][rows]
    if arm != "HEALTHY":
        coords = events["coord"][rows]
        typ = events["type"][rows]
        overwrite, erase = np.flatnonzero(typ == 1), np.flatnonzero(typ == 2)
        cols = coords[overwrite]
        observed[overwrite[:, None], cols] = healthy["current"][events["partner"][rows[overwrite], None], cols]
        observed[erase[:, None], coords[erase]] = 0
    residual = expected - read_projection(observed, projector)
    return m, observed, expected, residual


def batch(seed, offset, inputs, model, basis, projector, policy, arm, healthy, adaptive):
    n = streaming.CFG.n_envs
    events = faults(seed, offset, n)
    archives = {"current": np.empty((n, prior.WIDTH), dtype=np.float32),
                "prediction": np.empty((n, 2), dtype=np.float32), "payload": np.empty((n, prior.WIDTH), dtype=np.float32),
                "spent": np.zeros(n, dtype=bool)}
    ranking, cutoff = policy
    forced = None
    if arm == "YOKE":
        forced = adaptive["spent"][events["partner"]]
    if arm == "STATE_ONLY":
        c = adaptive["current"]
        r = repair.predict(repair.features(c, np.zeros((len(c), 2))), ranking)
        forced = repair.matched_spending(adaptive["batch"], adaptive["spent"], r)
    original = live.late_inputs
    active_rows = None

    def capture(a, h, first, permission, owner, rows):
        nonlocal active_rows
        active_rows = rows
        return original(a, h, first, permission, owner, rows)

    def restore(h, selected, b):
        rows = active_rows
        m, z, w, residual = circuit(h, selected, b, projector, events, rows, arm, healthy)
        spend = (np.abs(residual).sum(axis=1) > cutoff if arm == "DISTANCE"
                 else forced[rows] if forced is not None else np.zeros(len(rows), dtype=bool))
        archives["current"][rows], archives["prediction"][rows] = z, w
        archives["payload"][rows], archives["spent"][rows] = m, spend
        z = z + np.einsum("ij,kj->ik", residual * spend[:, None], projector)
        return np.einsum("ij,kj->ik", z, b)

    with patch.object(live, "late_inputs", capture), patch.object(moving_live, "terminal_wear", restore):
        t, valid = live.batch(seed, offset, inputs, model, basis, "STATE", None)
    return t | archives | {"fault": events["type"] if arm != "HEALTHY" else np.zeros(n, dtype=np.int8)}, valid


def audit(seed, traces, inputs, model, basis, projector, policy):
    _, _, _, stats, params = inputs
    base = traces["HEALTHY"]
    for t in traces.values():
        if any(not np.array_equal(t[k], base[k]) for k in
               ("middle", "installed", "history_audit", "clear", "batch", "permission", "early", "power")):
            return False
    for off in OFFSETS:
        ids = base["batch"] == off
        n = int(ids.sum())
        order = np.arange(n)
        events = faults(seed, off, n)
        ctx = {k: v[ids] for k, v in base.items()}
        adaptive = traces["DISTANCE"]
        quota = adaptive["spent"][ids]
        raw = adaptive["current"][ids]
        ranking, cutoff = policy
        state_score = repair.predict(repair.features(raw, np.zeros((len(raw), 2))), ranking)
        allocations = {"YOKE": quota[events["partner"]],
                       "STATE_ONLY": repair.matched_spending(base["batch"][ids], quota, state_score)}
        for a, t in traces.items():
            m, z, w, residual = circuit(t["middle"][ids], t["installed"][ids], basis.numpy(),
                                        projector, events, order, a, ctx)
            spend = (np.abs(residual).sum(axis=1) > cutoff if a == "DISTANCE"
                     else allocations.get(a, np.zeros(n, dtype=bool)))
            after = z + np.einsum("ij,kj->ik", residual * spend[:, None], projector)
            later = np.einsum("ij,kj->ik", after, basis.numpy())
            heads = prior.head_values(later, base["history_audit"][ids], model.controller, stats, params)
            actual = (m, z, w, spend, later, heads)
            if any(not np.array_equal(v, t[k][ids]) for v, k in zip(
                    actual, ("payload", "current", "prediction", "spent", "late", "head"))):
                return False
            feasible = t["effective"][ids]
            if np.any(t["installed"][ids][~feasible]) or not np.all(m.sum(axis=1) == (6 if a == "SIX_DATA" else 4)):
                return False
            expected_fault = np.zeros(n, dtype=np.int8) if a == "HEALTHY" else events["type"]
            if not np.array_equal(t["fault"][ids], expected_fault):
                return False
            if a in allocations and np.count_nonzero(spend) != quota.sum():
                return False
            if a not in ("HEALTHY", "SIX_DATA") and not np.array_equal(z, raw):
                return False
    return True


def summary(traces):
    t = traces["HEALTHY"]
    by_arm = {}
    for a, q in traces.items():
        error = repair.losses(t["head"], q["head"], t["clear"])
        by_arm[a] = {"error": float(error.mean()), "tokens": int(q["spent"].sum()),
                     "live": streaming.measure(q)}
    both = ("YOKE", "STATE_ONLY")
    error_gate = min(by_arm[a]["error"] - by_arm["DISTANCE"]["error"] for a in both) >= .003
    payoff_gate = min(by_arm["DISTANCE"]["live"]["total"] - by_arm[a]["live"]["total"] for a in both) >= .01
    return {"arms": by_arm, "error_gate": error_gate, "payoff_gate": payoff_gate,
            "spend_flip": float((traces["DISTANCE"]["spent"] != traces["YOKE"]["spent"]).mean())}


def references(seed):
    *inputs, source = streaming.load(seed)
    models, reserve_hash = live.fits(seed, inputs[2])
    basis, basis_hash = acquired.get_basis(seed)
    projector, projection_hash = repair.projection_for(seed)
    rank, cutoff, gain_hash = trained(seed, inputs, models["STATE"], basis, projector)
    return inputs, models["STATE"], basis, projector, (rank, cutoff), [source, reserve_hash, basis_hash, projection_hash, gain_hash]


def job(seed, directory):
    torch.set_num_threads(1)
    inputs, model, basis, projector, policy, lineage = references(seed)
    parts, checked = [], []
    for b in OFFSETS:
        one = {}
        for a in ARMS:
            one[a], valid = batch(seed, b, inputs, model, basis, projector, policy, a, one.get("HEALTHY"), one.get("DISTANCE"))
            checked.append(valid)
        parts.append(one)
    traces = {a: prior.join(parts, a) for a in ARMS}
    valid = all(c[0] for c in checked) and audit(seed, traces, inputs, model, basis, projector, policy)
    print(f"{seed}: matched correction audit {valid}", flush=True)
    return {"seed": seed, "lineage": lineage, "cutoff": policy[1], "valid": valid, "results": summary(traces),
            "arms": {a: prior.save_file(directory, seed, a, v) for a, v in traces.items()}}


def report(runs):
    rows = [r["results"] for r in runs]
    n = len(rows)
    valid = tuple(r["seed"] for r in runs) == SEEDS and all(r["valid"] for r in runs)
    lines = ["# P5zu live witness-guided correction", "", f"Complete and valid {valid}.",
             f"Relative error gate {sum(r['error_gate'] for r in rows)}/{n}. "
             f"Live payoff gate {sum(r['payoff_gate'] for r in rows)}/{n}.", ""]
    if n:
        lines.extend(("| Arm | Median matched decision error | Median live payoff | Median spend |", "| --- | ---: | ---: | ---: |"))
        for a in ARMS:
            t = [r["arms"][a] for r in rows]
            lines.append(f"| {a} | {median(v['error'] for v in t):.2%} | "
                         f"{median(v['live']['total'] for v in t):.5f} | {median(v['tokens'] for v in t):g} |")
        lines.extend(("", f"Median correction-assignment changes under yoke {median(r['spend_flip'] for r in rows):.2%}."))
    return "\n".join(lines) + "\n"


def verify():
    torch.set_num_threads(1)
    raw = json.loads((OUT / "raw.json").read_text(encoding="utf-8"))
    if any(sha(p) != h for p, h in (raw["sources"] | raw["provenance"]["modules_sha256"]).items()):
        raise ValueError("Source hash mismatch")
    for r in raw["runs"]:
        inputs, model, basis, projector, policy, lineage = references(r["seed"])
        traces = {a: prior.read_file(t) for a, t in r["arms"].items()}
        if lineage != r["lineage"] or policy[1] != r["cutoff"] or not audit(r["seed"], traces, inputs, model, basis, projector, policy):
            raise ValueError("Witness or matched allocation replay differs")
        if summary(traces) != r["results"]:
            raise ValueError("Live outcome scores differ")
    if (OUT / "REPORT.md").read_bytes() != report(raw["runs"]).encode():
        raise ValueError("Report differs")
    print("Replayed live witness states, legal spend, heads, and payoff exactly")


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument("--verify", action="store_true")
    if parser.parse_args().verify:
        verify()
        return
    provenance = record("run_p5zu_live_witness")
    if not provenance["tracked_tree_clean"]:
        raise SystemExit("Commit design before collecting the test")
    directory = OUT / "artifacts"
    directory.mkdir(parents=True, exist_ok=False)
    raw = {"provenance": provenance, "sources": {p: sha(p) for p in SOURCES}, "runs": []}
    start = time.perf_counter()
    with ProcessPoolExecutor(max_workers=4, mp_context=multiprocessing.get_context("spawn")) as pool:
        for future in as_completed(pool.submit(job, seed, str(directory)) for seed in SEEDS):
            raw["runs"].append(future.result())
            raw["runs"].sort(key=lambda r: r["seed"])
            raw["wall_seconds"] = time.perf_counter() - start
    (OUT / "raw.json").write_bytes((json.dumps(raw, indent=2) + "\n").encode())
    (OUT / "REPORT.md").write_bytes(report(raw["runs"]).encode())
    print(report(raw["runs"]))


if __name__ == "__main__":
    main()
