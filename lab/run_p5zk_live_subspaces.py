"""Deploy P5zj maintenance bases in the live original carrier."""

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

import run_p5z_maintainer as prior
import run_p5zd_updates as timing
import run_p5ze_live as foundation
import run_p5zi_live_specialists as live
import run_p5zj_subspaces as bases
from run_p5za_recurring import criteria
from run_p5zc_decision import fidelity
from tools.provenance import record
from trackc_swap.monitor_forecast import SEEDS, sha

OUT = Path("p5zk_live_subspaces/discovery")
OFFSETS = range(2100, 2106)
FUNCTIONAL_ARMS = ("SPLIT", "REPAIR_SWAP", "REPORT_SWAP", "YOKE_EARLY", "RESCUE", "FIXED")
CONDITIONS = (("AXIS", "SPLIT"), ("RANDOM", "SPLIT"),
              *(("FUNCTIONAL", a) for a in FUNCTIONAL_ARMS), ("AXIS", "CATALOG"), ("AXIS", "HALT_LATE"))
SOURCES = ("../docs/P5ZK_LIVE_SUBSPACE_PROTOCOL.md", "run_p5zk_live_subspaces.py",
           "test_p5zk_live_subspaces.py", str(bases.OUT / "raw.json"), *bases.SOURCES)
BASE_STEP = live.late_step


def name(mode, arm):
    return f"{mode}_{arm}"


def fits(seed):
    raw = json.loads((bases.OUT / "raw.json").read_text(encoding="utf-8"))
    item = next(r["fitted"] for r in raw["runs"] if r["seed"] == seed)
    arrays = prior.read_file(item)
    rules = {m: {k.removeprefix(f"{m}_fit_"): v for k, v in arrays.items() if k.startswith(f"{m}_fit_")}
             for m in bases.MODES}
    return rules, {m: arrays[f"{m}_basis"] for m in bases.MODES}, item["sha256"]


def work_in(mode, basis, h, contacts, arm):
    if mode == "AXIS" or arm in ("HALT_LATE", "CATALOG"):
        return BASE_STEP(h, contacts, arm)
    # Reduce each row consistently whether its live event runs alone or
    # in a group. The basis and the physical wear circuit are unchanged.
    latent = np.einsum("ij,jk->ik", h, basis)
    kept, spent = bases.study_maintain(latent, contacts)
    return np.einsum("ij,kj->ik", kept, basis), spent


def audit(seed, intact, traces, inputs, main, rules, basis):
    _, _, model, stats, params = inputs
    initial, slots = timing.encoded(intact["history_audit"], model, stats)
    ref_start = traces[("AXIS", "SPLIT")]["initial"]
    checks = {"paired": True, "addresses": True, "state": True, "writes": True, "donors": True}
    error = 0.
    for (mode, arm), trace in traces.items():
        ref = traces[(mode, "SPLIT")]
        yoke = trace["yoke"]
        h = trace["middle"]
        rows = np.arange(len(h))
        signal = ref["initial"][yoke] if arm in live.YOKED_EARLY else trace["initial"]
        first = prior.route(signal, main[0])
        target = live.assigned(arm, h, rules[mode], main, ref, rows, yoke)
        z, spent = work_in(mode, basis[mode], h, target, arm)
        replayed, _ = timing.middle(initial, slots, first, "DISTRIBUTED", model)
        basis_error = np.abs(h - (h @ basis[mode]) @ basis[mode].T).max()
        error = max(error, float(np.abs(trace["initial"] - initial).max()),
                    float(np.abs(h - replayed).max()), float(basis_error))
        checks["paired"] &= np.array_equal(ref_start, trace["initial"])
        checks["paired"] &= all(np.array_equal(trace[k], intact[k]) for k in ("history_audit", "clear", "batch"))
        checks["addresses"] &= bool(np.all(np.diff(np.sort(target, axis=1), axis=1) > 0))
        checks["addresses"] &= np.array_equal(trace["early"], first) and np.array_equal(trace["contacts"], target)
        checks["state"] &= np.array_equal(trace["late"], z)
        checks["writes"] &= bool(np.all(trace["writes"] == [96, spent]))
        for i, b in enumerate(OFFSETS):
            use = trace["batch"] == b
            got = prior.head_values(z[use], trace["history_audit"][use], model, stats, params)
            checks["state"] &= np.array_equal(got, trace["head"][use])
            expected = prior.donors(seed, b, use.sum()) + i * use.sum()
            checks["donors"] &= np.array_equal(expected, yoke[use])
    f = traces[("FUNCTIONAL", "SPLIT")]["contacts"]
    repair, report = (traces[("FUNCTIONAL", a)]["contacts"] for a in ("REPAIR_SWAP", "REPORT_SWAP"))
    early, rescue = (traces[("FUNCTIONAL", a)] for a in ("YOKE_EARLY", "RESCUE"))
    checks["selective_interventions"] = np.array_equal(f[:, :3], report[:, :3]) and np.array_equal(f[:, 3:], repair[:, 3:])
    checks["recurrence_intervention"] = (np.array_equal(early["early"], rescue["early"])
                                         and np.array_equal(early["middle"], rescue["middle"])
                                         and np.array_equal(f, rescue["contacts"]))
    checks["reconstruction"] = error <= 3e-6
    return checks, error


def measurement(t, traces):
    live_values = {name(m, a): prior.streaming.measure(v) for (m, a), v in traces.items()}
    live_values["INTACT"] = prior.streaming.measure(t)
    agree = {name(m, a): fidelity(t, v) for (m, a), v in traces.items()}
    outcome = agree["FUNCTIONAL_SPLIT"][2]
    retention = all(outcome - agree[name(m, "SPLIT")][2] >= .01 for m in ("AXIS", "RANDOM"))
    payoff = live_values["FUNCTIONAL_SPLIT"]["total"]
    utility = all(payoff - live_values[a]["total"] >= .01 for a in
                  ("AXIS_SPLIT", "RANDOM_SPLIT", "FUNCTIONAL_FIXED", "AXIS_CATALOG"))
    clear = t["clear"]
    rows = np.arange(len(clear))
    col = (t["head"][:, 0] > 0).astype(np.int8) + 1
    threshold = np.log(.2 / .8)

    def flips(a, b):
        x, y = (traces[("FUNCTIONAL", k)]["head"] for k in (a, b))
        return [float(((x[:, 0] > 0) != (y[:, 0] > 0)).mean()),
                float(((x[rows, col] < threshold) != (y[rows, col] < threshold))[clear].mean())]

    repair, report = (flips("SPLIT", a) for a in ("REPAIR_SWAP", "REPORT_SWAP"))
    selectivity = repair[0] >= .03 and report[1] >= .02 and repair[0] - report[0] >= .01 and report[1] - repair[1] >= .01
    full, yoke = (traces[("FUNCTIONAL", a)] for a in ("SPLIT", "YOKE_EARLY"))
    x, y = flips("YOKE_EARLY", "RESCUE")
    chain = {"first_map_flip": float((full["early"] != yoke["early"]).mean()),
             "intermediate_mse": float(np.square(full["middle"] - yoke["middle"]).mean()),
             "second_map_flip": float((full["contacts"] != yoke["contacts"]).any(axis=1).mean()),
             "repair_flip": x, "report_flip": y}
    return {"agreement": agree, "live": live_values, "retention": retention, "utility": utility,
            "repair_swap": repair, "report_swap": report, "selectivity": selectivity, "chain": chain}


def job(seed, directory):
    torch.set_num_threads(1)
    *inputs, source = prior.streaming.load(seed)
    main, main_hash = foundation.load_rules(seed)
    rules, basis, digest = fits(seed)
    parts, baselines, valid = [], [], []
    for b in OFFSETS:
        intact, check = prior.batch(seed, b, inputs, {"fixed": np.array(0)}, "INTACT")
        baselines.append(intact)
        valid.append(check)
        one = {}
        for mode, arm in CONDITIONS:
            def powered(h, contacts, a):
                return work_in(mode, basis[mode], h, contacts, a)

            with patch.object(live, "late_step", powered):
                t, check = live.batch(seed, b, inputs, main, rules[mode], arm, one.get((mode, "SPLIT")))
            one[(mode, arm)] = t
            valid.append(check)
        parts.append(one)
    intact = {k: np.concatenate([v[k] for v in baselines]) for k in baselines[0]}
    traces = {k: prior.join(parts, k) for k in CONDITIONS}
    for v in traces.values():
        v["yoke"] += np.repeat(np.arange(len(parts)) * prior.streaming.CFG.n_envs, prior.streaming.CFG.n_envs)
    checks, error = audit(seed, intact, traces, inputs, main, rules, basis)
    ratio = sum(c[2] for c in valid) / max(1, sum(c[1] for c in valid))
    passed = ratio >= .99 and all(c[0] for c in valid) and all(checks.values())
    print(f"{seed}: deployment reconstruction error {error:.2g}, audit {passed}", flush=True)
    return {"seed": seed, "source": source, "main_sha256": main_hash, "basis_sha256": digest, "valid": passed,
            "audit": checks, "reconstruction_error": error, "outcomes": measurement(intact, traces),
            "intact": prior.save_file(directory, seed, "INTACT", intact),
            "arms": {name(m, a): prior.save_file(directory, seed, name(m, a), v) for (m, a), v in traces.items()}}


def report(runs):
    n = len(runs)
    valid = tuple(r["seed"] for r in runs) == SEEDS and all(r["valid"] for r in runs)
    rows = [r["outcomes"] for r in runs]
    lines = ["# P5zk live maintained subspaces", "", f"Complete and valid {valid}.", "",
             f"Retention gate {sum(r['retention'] for r in rows)}/{n}. Live payoff gate {sum(r['utility'] for r in rows)}/{n}.",
             f"Functional specialist gate {sum(r['selectivity'] for r in rows)}/{n}. Recurrence {sum(criteria(r['chain']) for r in rows)}/{n}.",
             "", "| Rival | Median functional minus rival agreement | Median functional minus rival payoff | Positive payoff seeds |",
             "| --- | ---: | ---: | ---: |"]
    if rows:
        for a in ("AXIS_SPLIT", "RANDOM_SPLIT", "FUNCTIONAL_FIXED", "AXIS_CATALOG", "AXIS_HALT_LATE", "INTACT"):
            f = "FUNCTIONAL_SPLIT"
            payoff = [r["live"][f]["total"] - r["live"][a]["total"] for r in rows]
            agree = [r["agreement"][f][2] - r["agreement"][a][2] for r in rows] if a != "INTACT" else None
            agreement = f"{median(agree):+.2%}" if agree is not None else "Reference"
            lines.append(f"| {a} | {agreement} | {median(payoff):+.5f} | {sum(x > 0 for x in payoff)}/{n} |")
    return "\n".join(lines) + "\n"


def verify():
    torch.set_num_threads(1)
    raw = json.loads((OUT / "raw.json").read_text(encoding="utf-8"))
    if any(sha(p) != h for p, h in (raw["sources"] | raw["provenance"]["modules_sha256"]).items()):
        raise ValueError("Source hash mismatch")
    for r in raw["runs"]:
        *inputs, source = prior.streaming.load(r["seed"])
        main, main_hash = foundation.load_rules(r["seed"])
        rules, basis, digest = fits(r["seed"])
        if (source, main_hash, digest) != (r["source"], r["main_sha256"], r["basis_sha256"]):
            raise ValueError("Basis lineage mismatch")
        intact = prior.read_file(r["intact"])
        traces = {(m, a): prior.read_file(r["arms"][name(m, a)]) for m, a in CONDITIONS}
        checks, error = audit(r["seed"], intact, traces, inputs, main, rules, basis)
        if (checks, error, measurement(intact, traces)) != (r["audit"], r["reconstruction_error"], r["outcomes"]):
            raise ValueError("Live intervention replay differs")
    if (OUT / "REPORT.md").read_bytes() != report(raw["runs"]).encode():
        raise ValueError("Report differs")
    print("Replayed live basis arithmetic, contact effects, payoffs, and report exactly")


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument("--verify", action="store_true")
    if parser.parse_args().verify:
        verify()
        return
    provenance = record("run_p5zk_live_subspaces")
    if not provenance["tracked_tree_clean"]:
        raise SystemExit("Commit design before collection")
    directory = OUT / "artifacts"
    directory.mkdir(parents=True, exist_ok=False)
    raw = {"provenance": provenance, "sources": {p: sha(p) for p in SOURCES}, "runs": []}
    start = time.perf_counter()
    with ProcessPoolExecutor(max_workers=4, mp_context=multiprocessing.get_context("spawn")) as pool:
        for future in as_completed([pool.submit(job, s, str(directory)) for s in SEEDS]):
            raw["runs"].append(future.result())
            raw["runs"].sort(key=lambda r: r["seed"])
            raw["wall_seconds"] = time.perf_counter() - start
            for name, value in (("raw.json", json.dumps(raw, indent=2) + "\n"), ("REPORT.md", report(raw["runs"]))):
                dest = OUT / name
                tmp = dest.with_suffix(".tmp")
                tmp.write_bytes(value.encode())
                tmp.replace(dest)
    print(report(raw["runs"]))


if __name__ == "__main__":
    main()
