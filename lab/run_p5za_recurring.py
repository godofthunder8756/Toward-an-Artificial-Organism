"""Intervene on two successive maintenance maps in the same live carrier."""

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

import run_p5q_shared as shared
import run_p5s_streaming as streaming
import run_p5z_maintainer as prior
from tools.provenance import record
from trackc_swap.learned_control import normalize
from trackc_swap.monitor_forecast import SEEDS, sha

OUT = Path("p5za_recurring/discovery")
OFFSETS = range(1300, 1308)
ARMS = ("FULL", "INTACT", "HALT", "FIXED", "HOLD", "SWAP_FIRST", "RESCUE_SECOND")
SWAPS = ("SWAP_FIRST", "RESCUE_SECOND")
SOURCES = ("../docs/P5ZA_RECURRING_MAINTAINER_PROTOCOL.md", "run_p5za_recurring.py",
           "test_p5za_recurring.py", *prior.SOURCES)


@torch.no_grad()
def advance(h, slots, controller):
    x = torch.from_numpy(h)
    for t in range(slots.shape[1]):
        x = controller.cell(slots[:, t], x)
    return x.numpy()


def development(seed, controller, stats, params):
    runs = json.loads(streaming.P5R.read_text(encoding="utf-8"))["runs"]
    source = next(r["train"] for r in runs if r["seed"] == seed)
    with np.load(source["path"], allow_pickle=False) as z:
        raw = z["trace"]
    slots = normalize(shared.original_slots(raw), *stats)
    initial = advance(np.zeros((len(raw), prior.WIDTH), dtype=np.float32), slots[:, :3], controller)
    intact = prior.head_values(advance(initial, slots[:, 3:6], controller), raw, controller, stats, params)
    scale = intact.std(axis=0).clip(min=.1)
    mid = []
    all_losses = np.empty((len(raw), prior.MAPS, prior.MAPS), dtype=np.float32)
    choices = [np.full(len(raw), m, dtype=np.int8) for m in range(prior.MAPS)]
    for i, first in enumerate(choices):
        h, _, _ = prior.wear(initial, first, first, "FIXED")
        intermediate = advance(h, slots[:, 3:6], controller)
        mid.append(intermediate)
        for j, second in enumerate(choices):
            late, _, _ = prior.wear(intermediate, second, second, "FIXED")
            values = prior.head_values(late, raw, controller, stats, params)
            all_losses[:, i, j] = prior.quality(values, intact, scale).mean(axis=1)
    first = prior.fit(initial, all_losses.min(axis=2))
    second = prior.fit(np.concatenate(mid), all_losses.transpose(1, 0, 2).reshape(-1, prior.MAPS))
    fixed = np.array(np.unravel_index(all_losses.mean(axis=0).argmin(), (prior.MAPS, prior.MAPS)), dtype=np.int8)
    return first, second, fixed, scale


def maps(arm, stage, state, rules, first=None, donor=None, replacement=None):
    rule1, rule2, fixed, _ = rules
    if arm in ("INTACT", "HALT"):
        proposal = np.full(len(state), -1, dtype=np.int8)
    elif arm == "FIXED":
        proposal = np.full(len(state), fixed[stage], dtype=np.int8)
    elif stage == 0:
        proposal = prior.route(state if donor is None else donor, rule1)
    else:
        proposal = prior.route(state, rule2)
    if arm == "HOLD" and stage == 1:
        return proposal, first
    return proposal, proposal if replacement is None else replacement


def batch(seed, offset, inputs, rules, arm, reference=None):
    state, direction, controller, stats, params = inputs
    n = streaming.CFG.n_envs
    before = np.full((n, 2, prior.WIDTH), np.nan, dtype=np.float32)
    after = before.copy()
    proposed = np.full((n, 2), -2, dtype=np.int8)
    installed = proposed.copy()
    spent = np.full((n, 2), -1, dtype=np.int16)
    yoke = prior.donors(seed, offset, n)
    base = streaming.Carrier

    class RecurringCarrier(base):
        @torch.no_grad()
        def observe(self, ids, slot, samples):
            for stage, marker in enumerate((4, 8)):
                rows = ids[slot == marker]
                if not len(rows):
                    continue
                h = self.h[rows].numpy().copy()
                donor = reference["before"][yoke[rows], 0] if stage == 0 and arm in SWAPS else None
                replacement = reference["installed"][rows, 1] if stage == 1 and arm == "RESCUE_SECOND" else None
                proposal, chosen = maps(arm, stage, h, rules, installed[rows, 0], donor, replacement)
                mode = "FULL" if arm not in ("INTACT", "HALT") else arm
                restored, _, work = prior.wear(h, chosen, chosen, mode)
                before[rows, stage], after[rows, stage] = h, restored
                proposed[rows, stage], installed[rows, stage], spent[rows, stage] = proposal, chosen, work
                self.h[rows] = torch.from_numpy(restored)
            super().observe(ids, slot, samples)

    with (patch.object(streaming, "Carrier", RecurringCarrier),
          patch.object(streaming, "make_runner", prior.independent_runner),
          patch.object(streaming.live, "ConsumerWorld", prior.RowLocalWorld),
          patch.object(torch, "multinomial", prior.categorical)):
        trace, validity = streaming.batch_trace(seed, state, direction, controller, stats, params, "CARRY", offset)
    if not np.isfinite(before).all() or (spent < 0).any():
        raise ValueError("Maintenance interval missing")
    head = prior.head_values(after[:, 1].copy(), trace["history_audit"], controller, stats, params)
    return {**trace, "before": before, "after": after, "proposed": proposed, "installed": installed,
            "spent": spent, "head": head, "yoke": yoke}, validity


def audit(traces):
    full, swap, rescue = (traces[a] for a in ("FULL", *SWAPS))
    return {
        "initial_state_and_context": all(
            np.array_equal(t["before"][:, 0], full["before"][:, 0])
            and all(np.array_equal(t[k], full[k]) for k in ("history_audit", "clear", "yoke", "batch"))
            for t in traces.values()),
        "budget": all(np.all(t["spent"] == (0 if arm in ("INTACT", "HALT") else prior.TICKS * prior.CONNECTIONS))
                      for arm, t in traces.items()),
        "donor_maps": all(np.array_equal(traces[a]["installed"][:, 0], full["installed"][full["yoke"], 0]) for a in SWAPS),
        "rescue_parity": all(np.array_equal(swap[k], rescue[k]) for k in ("before", "proposed"))
        and np.array_equal(swap["after"][:, 0], rescue["after"][:, 0])
        and np.array_equal(full["installed"][:, 1], rescue["installed"][:, 1]),
    }


def outcomes(traces, scale):
    full, intact, swap, rescue = (traces[a] for a in ("FULL", "INTACT", *SWAPS))
    clear = intact["clear"]
    columns = (intact["head"][:, 0] > 0).astype(np.int8) + 1
    # Use the same intact repair action when evaluating each report logit.
    rows, threshold = np.arange(len(columns)), np.log(.2 / .8)
    report = [(t["head"][rows, columns] < threshold)[clear] for t in (swap, rescue)]
    return {
        "first_map_flip": float((full["installed"][:, 0] != swap["installed"][:, 0]).mean()),
        "intermediate_mse": float(np.square(full["before"][:, 1] - swap["before"][:, 1]).mean()),
        "second_map_flip": float((full["proposed"][:, 1] != swap["proposed"][:, 1]).mean()),
        "repair_flip": float(((swap["head"][:, 0] > 0) != (rescue["head"][:, 0] > 0)).mean()),
        "report_flip": float((report[0] != report[1]).mean()),
        "head_errors": {arm: prior.quality(t["head"], intact["head"], scale).mean(axis=0).tolist()
                        for arm, t in traces.items()},
        "live": {arm: streaming.measure(t) for arm, t in traces.items()},
    }


def criteria(result):
    return (result["first_map_flip"] >= .10 and result["intermediate_mse"] >= .002
            and result["second_map_flip"] >= .10 and result["repair_flip"] >= .05 and result["report_flip"] >= .025)


def pack(rules):
    first, second, fixed, scale = rules
    return ({"first_" + k: v for k, v in first.items()} | {"second_" + k: v for k, v in second.items()}
            | {"fixed_pair": fixed, "head_scale": scale})


def job(seed, directory):
    torch.set_num_threads(1)
    *inputs, source = streaming.load(seed)
    rules = development(seed, *inputs[2:])
    parts, checks = [], []
    for offset in OFFSETS:
        one = {}
        for arm in ARMS:
            one[arm], validity = batch(seed, offset, inputs, rules, arm, one.get("FULL"))
            checks.append(validity)
        parts.append(one)
    traces = {arm: prior.join(parts, arm) for arm in ARMS}
    for trace in traces.values():
        trace["yoke"] += np.repeat(np.arange(len(parts)) * streaming.CFG.n_envs, streaming.CFG.n_envs)
    passed = audit(traces)
    rate = sum(v[2] for v in checks) / max(1, sum(v[1] for v in checks))
    valid = all(v[0] for v in checks) and rate >= .99 and all(passed.values())
    print(f"{seed}: recurrence audits {sum(passed.values())}/{len(passed)}", flush=True)
    return {"seed": seed, "valid": valid, "audit": passed, "damage_application": rate, "source": source,
            "rules": prior.save_file(directory, seed, "routers", pack(rules)),
            "arms": {a: prior.save_file(directory, seed, a, t) for a, t in traces.items()},
            "outcomes": outcomes(traces, rules[-1])}


def score(runs):
    n = sum(criteria(r["outcomes"]) for r in runs)
    if tuple(r["seed"] for r in runs) != SEEDS:
        label = "INCOMPLETE"
    elif not all(r["valid"] for r in runs):
        label = "UNDETERMINED"
    else:
        label = "RECURRING_MAINTAINER_CYCLE_DISCOVERY" if n >= 6 else "RECURRING_CYCLE_GATE_NOT_MET"
    return {"label": label, "cycle": n, "rows": [{"seed": r["seed"], **r["outcomes"]} for r in runs]}


def report(sc):
    rows = sc["rows"]
    lines = ["# P5za recurrent maintenance reconfiguration", "", f"**{sc['label']}**.", "",
             f"Recurrent gate {sc['cycle']}/{len(rows)}.", "",
             "| Seed | First map changed | Intermediate MSE | Second proposal changed | Repair flip | Report flip |",
             "| --- | ---: | ---: | ---: | ---: | ---: |"]
    for r in rows:
        lines.append(f"| {r['seed']} | {r['first_map_flip']:.2%} | {r['intermediate_mse']:.5f} | "
                     f"{r['second_map_flip']:.2%} | {r['repair_flip']:.2%} | {r['report_flip']:.2%} |")
    if rows:
        for arm in ("HALT", "FIXED", "HOLD", "SWAP_FIRST", "RESCUE_SECOND"):
            gain = median(r["live"]["FULL"]["total"] - r["live"][arm]["total"] for r in rows)
            lines.append(f"\nMedian live payoff difference, FULL minus {arm}, {gain:+.5f}.")
    return "\n".join(lines) + "\n"


def verify():
    torch.set_num_threads(1)
    raw = json.loads((OUT / "raw.json").read_text(encoding="utf-8"))
    if any(sha(p) != h for p, h in (raw["sources"] | raw["provenance"]["modules_sha256"]).items()):
        raise ValueError("Source hash mismatch")
    for run in raw["runs"]:
        seed = run["seed"]
        _, _, controller, stats, params, source = streaming.load(seed)
        rules = development(seed, controller, stats, params)
        fitted = prior.read_file(run["rules"])
        if source != run["source"] or any(not np.array_equal(v, fitted[k]) for k, v in pack(rules).items()):
            raise ValueError("Router or checkpoint mismatch")
        traces = {a: prior.read_file(t) for a, t in run["arms"].items()}
        full = traces["FULL"]
        for arm, t in traces.items():
            for stage in range(2):
                donor = full["before"][t["yoke"], 0] if stage == 0 and arm in SWAPS else None
                replacement = full["installed"][:, 1] if stage == 1 and arm == "RESCUE_SECOND" else None
                expected = maps(arm, stage, t["before"][:, stage], rules, t["installed"][:, 0], donor, replacement)
                mode = "FULL" if arm not in ("INTACT", "HALT") else arm
                after, _, spent = prior.wear(t["before"][:, stage], expected[1], expected[1], mode)
                checks = zip(("proposed", "installed", "after", "spent"), (*expected, after, spent))
                if any(not np.array_equal(t[k][:, stage], v) for k, v in checks):
                    raise ValueError("Two-interval wear or route replay mismatch")
            for index, offset in enumerate(OFFSETS):
                selected = t["batch"] == offset
                v = prior.head_values(t["after"][selected, 1], t["history_audit"][selected], controller, stats, params)
                expected = prior.donors(seed, offset, selected.sum()) + index * selected.sum()
                if not np.array_equal(v, t["head"][selected]) or not np.array_equal(expected, t["yoke"][selected]):
                    raise ValueError("Head or donor index replay mismatch")
        if audit(traces) != run["audit"] or outcomes(traces, rules[-1]) != run["outcomes"]:
            raise ValueError("Audit or score mismatch")
    result = score(raw["runs"])
    if json.loads((OUT / "scores.json").read_text(encoding="utf-8")) != result:
        raise ValueError("Score replay mismatch")
    if (OUT / "REPORT.md").read_bytes() != report(result).encode():
        raise ValueError("Report replay mismatch")
    print(f"Replayed {len(raw['runs'])} two-interval fits, all wear steps and scores exactly")


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument("--verify", action="store_true")
    if parser.parse_args().verify:
        verify()
        return
    provenance = record("run_p5za_recurring")
    if not provenance["tracked_tree_clean"]:
        raise SystemExit("Commit design before collection")
    directory = OUT / "artifacts"
    directory.mkdir(parents=True, exist_ok=False)
    raw = {"provenance": provenance, "sources": {p: sha(p) for p in SOURCES}, "runs": []}
    start = time.perf_counter()
    with ProcessPoolExecutor(max_workers=4, mp_context=multiprocessing.get_context("spawn")) as pool:
        for future in as_completed([pool.submit(job, seed, str(directory)) for seed in SEEDS]):
            raw["runs"].append(future.result())
            raw["runs"].sort(key=lambda r: r["seed"])
            raw["wall_seconds"] = time.perf_counter() - start
            for name, content in (("raw.json", json.dumps(raw, indent=2) + "\n"),
                                  ("scores.json", json.dumps(score(raw["runs"]), indent=2) + "\n"),
                                  ("REPORT.md", report(score(raw["runs"])))):
                path = OUT / name
                tmp = path.with_suffix(".tmp")
                tmp.write_bytes(content.encode())
                tmp.replace(path)
    print(report(score(raw["runs"])))


if __name__ == "__main__":
    main()
