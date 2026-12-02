"""Test whether a maintenance map can retain causal influence through GRU updates."""

import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
import json
import multiprocessing
from pathlib import Path
from statistics import median
import time

import numpy as np
import torch

import run_p5q_shared as shared
import run_p5z_maintainer as prior
from run_p5za_recurring import advance, criteria
from run_p5zb_expanded import BANK, expanded_wear
from run_p5zc_decision import OUT as REFERENCE, decision_quality, fidelity
from tools.provenance import record
from trackc_swap.learned_control import normalize
from trackc_swap.monitor_forecast import SEEDS, sha

OUT = Path("p5zd_updates/discovery")
OFFSETS = range(1600, 1608)
DYNAMICS = ("BURST", "DISTRIBUTED", "GATED")
ARMS = ("FULL", "YOKE", "RESCUE", "FIXED")
WEAR_TIMES = {"BURST": (16, 0, 0, 0), "DISTRIBUTED": (4, 4, 4, 4), "GATED": (4, 4, 4, 4)}
SOURCES = ("../docs/P5ZD_WIRING_THROUGH_UPDATES_PROTOCOL.md", "run_p5zd_updates.py",
           "test_p5zd_updates.py", str(REFERENCE / "raw.json"), *prior.SOURCES)


def powered(h, mask, ticks):
    """Counteract decay on powered contacts without reading a clean copy."""
    rows, contacts = mask
    for _ in range(ticks):
        h *= prior.DECAY
        h[rows, contacts] /= prior.DECAY
    return ticks * prior.CONNECTIONS


def recurrent_write(h, candidate, mask, dynamics):
    if dynamics == "GATED":
        rows, contacts = mask
        held, update = h[rows, contacts], candidate[rows, contacts]
        candidate[rows, contacts] = held + .25 * (update - held)
    return candidate


def middle(initial, slots, contacts, dynamics, controller):
    h = initial.copy()
    indexing = np.arange(len(h))[:, None], BANK[contacts]
    ticks = WEAR_TIMES[dynamics]
    work = 0
    for t in range(slots.shape[1]):
        work += powered(h, indexing, ticks[t])
        h = recurrent_write(h, advance(h, slots[:, t:t + 1], controller), indexing, dynamics)
    work += powered(h, indexing, ticks[-1])
    return h, work


def encoded(raw, controller, stats):
    x = normalize(shared.original_slots(raw), *stats)
    empty = np.zeros((len(raw), prior.WIDTH), dtype=np.float32)
    return advance(empty, x[:, :3], controller), x[:, 3:6]


def late_values(h, maps, raw, controller, stats, params):
    late, _, work = expanded_wear(h, maps, maps, "FULL")
    return prior.head_values(late, raw, controller, stats, params), work


def read_reference(seed):
    d = json.loads((REFERENCE / "raw.json").read_text(encoding="utf-8"))
    item = next(r["rules"] for r in d["runs"] if r["seed"] == seed)
    return prior.read_file(item)


def development(seed, controller, stats, params):
    runs = json.loads(prior.streaming.P5R.read_text(encoding="utf-8"))["runs"]
    item = next(r["train"] for r in runs if r["seed"] == seed)
    with np.load(item["path"], allow_pickle=False) as data:
        raw = data["trace"]
    initial, slots = encoded(raw, controller, stats)
    intact = prior.head_values(advance(initial, slots, controller), raw, controller, stats, params)
    scale = intact.std(axis=0).clip(min=.1)
    ref = read_reference(seed)
    options = [np.full(len(raw), i, dtype=np.int8) for i in range(len(BANK))]
    targets = np.zeros((len(raw), len(BANK)))

    def losses(h, maps):
        head, _ = late_values(h, maps, raw, controller, stats, params)
        return decision_quality(head, intact, scale).mean(axis=1)

    for m in DYNAMICS:
        for i, first in enumerate(options):
            h, _ = middle(initial, slots, first, m, controller)
            targets[:, i] += losses(h, prior.route(h, ref)) / len(DYNAMICS)
    early = prior.fit(initial, targets)
    proposal = prior.route(initial, early)
    fitted, loss_sets, fixed_late = [], [], []
    for m in DYNAMICS:
        fixed, _ = middle(initial, slots, options[int(early["fixed"])], m, controller)
        fixed_late.append(np.argmin([losses(fixed, i).mean() for i in options]))
        for first in (proposal, proposal[prior.donors(seed, OFFSETS.start, len(initial))]):
            h, _ = middle(initial, slots, first, m, controller)
            fitted.append(h)
            loss_sets.append(np.column_stack([losses(h, i) for i in options]))
    return early, prior.fit(np.concatenate(fitted), np.concatenate(loss_sets)), np.array(fixed_late, dtype=np.int8)


def fitted_arrays(rules):
    early, late, fixed = rules
    return ({"early_" + k: v for k, v in early.items()} | {"late_" + k: v for k, v in late.items()}
            | {"fixed_late": fixed})


def replay(seed, inputs, rules, trace):
    _, _, controller, stats, params = inputs
    early, late, fixed = rules
    raw = trace["history_audit"]
    h0, slots = encoded(raw, controller, stats)
    n = len(h0)
    proposal = prior.route(h0, early)
    yoke = np.empty(n, dtype=np.int64)
    for b in OFFSETS:
        ids = np.flatnonzero(trace["batch"] == b)
        yoke[ids] = ids[prior.donors(seed, b, len(ids))]
    results = {}
    for index, dynamics in enumerate(DYNAMICS):
        for arm in ARMS:
            first = proposal
            if arm in ("YOKE", "RESCUE"):
                first = proposal[yoke]
            if arm == "FIXED":
                first = np.full(n, early["fixed"], dtype=np.int8)
            h, work = middle(h0, slots, first, dynamics, controller)
            second = prior.route(h, late)
            installed = second
            if arm == "RESCUE":
                installed = results[(dynamics, "FULL")]["installed"]
            if arm == "FIXED":
                installed = np.full(n, fixed[index], dtype=np.int8)
            head, late_work = late_values(h, installed, raw, controller, stats, params)
            results[(dynamics, arm)] = {"early": first, "h": h, "proposal": second, "installed": installed,
                                         "head": head, "work": np.array(work + late_work)}
    return results


def audit(results):
    stable = results[("BURST", "FULL")]["early"]
    held = results[("BURST", "YOKE")]["early"]
    checks = {}
    for m in DYNAMICS:
        full, yoke, rescue, fixed = (results[(m, a)] for a in ARMS)
        checks[m] = bool(np.array_equal(stable, full["early"]) and np.array_equal(held, yoke["early"])
                         and np.array_equal(yoke["h"], rescue["h"])
                         and np.array_equal(yoke["proposal"], rescue["proposal"])
                         and np.array_equal(full["proposal"], rescue["installed"])
                         and all(np.all(a["work"] == 2 * prior.TICKS * prior.CONNECTIONS)
                                 and np.isfinite(a["head"]).all() for a in (full, yoke, rescue, fixed)))
    return checks


def summarize(results, trace):
    clear = trace["clear"]
    row = np.arange(len(clear))
    column = (trace["head"][:, 0] > 0).astype(np.int8) + 1
    boundary = np.log(.2 / .8)
    outcomes = {}
    for mode in DYNAMICS:
        full, yoke, rescue, fixed = (results[(mode, a)] for a in ARMS)
        repair = [(v["head"][:, 0] > 0) for v in (yoke, rescue)]
        report = [v["head"][row, column][clear] < boundary for v in (yoke, rescue)]
        outcomes[mode] = {
            "first_map_flip": float((full["early"] != yoke["early"]).mean()),
            "intermediate_mse": float(np.square(full["h"] - yoke["h"]).mean()),
            "second_map_flip": float((full["proposal"] != yoke["proposal"]).mean()),
            "repair_flip": float((repair[0] != repair[1]).mean()), "report_flip": float((report[0] != report[1]).mean()),
            "agreement": {arm: fidelity(trace, t) for arm, t in (("FULL", full), ("FIXED", fixed))},
        }
    return outcomes


def collect(seed, inputs):
    rows, valid = [], []
    for b in OFFSETS:
        data, check = prior.batch(seed, b, inputs, {"fixed": np.array(0)}, "INTACT")
        rows.append(data)
        valid.append(check)
    return {k: np.concatenate([q[k] for q in rows]) for k in rows[0]}, all(x[0] for x in valid)


def job(seed, directory):
    torch.set_num_threads(1)
    *inputs, source = prior.streaming.load(seed)
    rules = development(seed, *inputs[2:])
    trace, valid = collect(seed, inputs)
    results = replay(seed, inputs, rules, trace)
    checks = audit(results)
    file = prior.save_file(directory, seed, "replay", {f"{m}_{a}_{k}": v for (m, a), t in results.items()
                                                      for k, v in t.items()})
    print(f"{seed}: {sum(checks.values())}/{len(checks)} dynamics checks", flush=True)
    return {"seed": seed, "source": source, "fitted": prior.save_file(directory, seed, "routers", fitted_arrays(rules)),
            "world": prior.save_file(directory, seed, "world", trace), "replay": file, "audit": checks,
            "valid": valid and all(checks.values()), "outcomes": summarize(results, trace)}


def score(runs):
    rows = [{"seed": v["seed"], **v["outcomes"]} for v in runs]
    valid = tuple(v["seed"] for v in runs) == SEEDS and all(v["valid"] for v in runs)
    cycle = {m: sum(criteria(r[m]) for r in rows) for m in DYNAMICS}
    propagation = {}
    for m, rivals in (("DISTRIBUTED", ("BURST",)), ("GATED", ("BURST", "DISTRIBUTED"))):
        propagation[m] = sum(min(r[m]["second_map_flip"] - r[a]["second_map_flip"] for a in rivals) >= .05
                             for r in rows)
    return {"valid": valid, "cycle": cycle, "propagation": propagation, "rows": rows}


def report(sc):
    lines = ["# P5zd wiring through recurrent updates", "", f"Complete and valid {sc['valid']}.", "",
             "| Dynamics | Joint gate | Propagation gate | Median intermediate MSE | Median second map change | Median repair flip | Median report flip |",
             "| --- | ---: | ---: | ---: | ---: | ---: | ---: |"]
    n = len(sc["rows"])
    if n:
        for m in DYNAMICS:
            r = [v[m] for v in sc["rows"]]
            prop = f"{sc['propagation'][m]}/{n}" if m in sc["propagation"] else "Reference"
            measures = " | ".join(f"{median(v[k] for v in r):.4f}" for k in
                                  ("intermediate_mse", "second_map_flip", "repair_flip", "report_flip"))
            lines.append(f"| {m} | {sc['cycle'][m]}/{n} | {prop} | {measures} |")
    return "\n".join(lines) + "\n"


def verify():
    torch.set_num_threads(1)
    raw = json.loads((OUT / "raw.json").read_text(encoding="utf-8"))
    if any(sha(p) != h for p, h in (raw["sources"] | raw["provenance"]["modules_sha256"]).items()):
        raise ValueError("Source hash mismatch")
    for run in raw["runs"]:
        *inputs, source = prior.streaming.load(run["seed"])
        rules = development(run["seed"], *inputs[2:])
        fitted = prior.read_file(run["fitted"])
        if source != run["source"] or any(not np.array_equal(v, fitted[k]) for k, v in fitted_arrays(rules).items()):
            raise ValueError("Source or fit replay mismatch")
        world = prior.read_file(run["world"])
        replayed = replay(run["seed"], inputs, rules, world)
        archived = prior.read_file(run["replay"])
        for (m, a), t in replayed.items():
            if any(not np.array_equal(v, archived[f"{m}_{a}_{k}"]) for k, v in t.items()):
                raise ValueError("Intervention replay mismatch")
        if audit(replayed) != run["audit"] or summarize(replayed, world) != run["outcomes"]:
            raise ValueError("Audit or measurement replay mismatch")
    sc = score(raw["runs"])
    if json.loads((OUT / "scores.json").read_text(encoding="utf-8")) != sc:
        raise ValueError("Score replay mismatch")
    if (OUT / "REPORT.md").read_bytes() != report(sc).encode():
        raise ValueError("Report replay mismatch")
    print("Replayed all routers, recurrent updates, interventions, and reports exactly")


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument("--verify", action="store_true")
    if parser.parse_args().verify:
        verify()
        return
    provenance = record("run_p5zd_updates")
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
            sc = score(raw["runs"])
            for name, value in (("raw.json", json.dumps(raw, indent=2) + "\n"),
                                ("scores.json", json.dumps(sc, indent=2) + "\n"), ("REPORT.md", report(sc))):
                dest = OUT / name
                tmp = dest.with_suffix(".tmp")
                tmp.write_bytes(value.encode())
                tmp.replace(dest)
    print(report(score(raw["runs"])))


if __name__ == "__main__":
    main()
