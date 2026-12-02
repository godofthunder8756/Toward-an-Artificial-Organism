"""Compare intermediate maintenance schedules at the same write budget."""

import argparse
import json
from pathlib import Path
from statistics import median
from unittest.mock import patch

import numpy as np
import torch

import run_p5z_maintainer as prior
import run_p5zd_updates as diagnostic
import run_p5ze_live as live
from run_p5za_recurring import criteria
from run_p5zb_expanded import BANK
from run_p5zf_capacity import ceiling
from tools.provenance import record
from trackc_swap.monitor_forecast import sha

OUT = Path("p5zg_timing/audit")
SCHEDULES = {"BURST": (16, 0, 0, 0), "DISTRIBUTED": (4, 4, 4, 4),
             "FRONT": (10, 2, 2, 2), "FLANKS": (8, 0, 0, 8)}
SOURCE = live.OUT / "raw.json"
SOURCES = ("../docs/P5ZG_UPKEEP_TIMING_PROTOCOL.md", "run_p5zg_timing.py",
           "test_p5zg_timing.py", str(SOURCE))


def readouts(heads, row, col, clear):
    cutoff = np.log(.2 / .8)
    return heads[:, :, 0] > 0, (heads[row, :, col] < cutoff)[clear]


def measure(run):
    seed = run["seed"]
    _, _, controller, stats, params, _ = prior.streaming.load(seed)
    rules, digest = live.load_rules(seed)
    if digest != run["router_sha256"]:
        raise ValueError("Router reference differs")
    early, late, _ = rules
    t = prior.read_file(run["intact"])
    raw, clear = t["history_audit"], t["clear"]
    h0, slots = diagnostic.encoded(raw, controller, stats)
    n = len(h0)
    row = np.arange(n)
    col = (t["head"][:, 0] > 0).astype(np.int8) + 1
    first = prior.route(h0, early)
    yoke = np.empty(n, dtype=np.int64)
    for b in live.OFFSETS:
        ids = np.flatnonzero(t["batch"] == b)
        yoke[ids] = ids[prior.donors(seed, b, len(ids))]
    result = {}
    with patch.object(diagnostic, "WEAR_TIMES", SCHEDULES):
        for name in SCHEDULES:
            owned, cost = diagnostic.middle(h0, slots, first, name, controller)
            altered, other_cost = diagnostic.middle(h0, slots, first[yoke], name, controller)
            if cost != other_cost or cost != 96:
                raise ValueError("Schedules must use identical work")
            normal, chosen = prior.route(owned, late), prior.route(altered, late)
            values = np.empty((n, len(BANK), 3), dtype=np.float32)
            for i in range(len(BANK)):
                v = np.full(n, i, dtype=np.int8)
                values[:, i], spent = diagnostic.late_values(altered, v, raw, controller, stats, params)
                if not np.all(spent == 96):
                    raise ValueError("Late map costs differ")
            repair, report = readouts(values, row, col, clear)
            for maps in (normal, chosen):
                replay, _ = diagnostic.late_values(altered, maps, raw, controller, stats, params)
                if not np.array_equal(replay, values[row, maps]):
                    raise ValueError("Mixed late maps fail exact replay")
            y = row[clear]
            yy = np.arange(len(y))
            outcome = {"first_map_flip": float((first != first[yoke]).mean()),
                       "intermediate_mse": float(np.square(owned - altered).mean()),
                       "second_map_flip": float((normal != chosen).mean()),
                       "repair_flip": float((repair[row, normal] != repair[row, chosen]).mean()),
                       "report_flip": float((report[yy, normal[y]] != report[yy, chosen[y]]).mean())}
            result[name] = outcome | ceiling(repair, report, clear)
    return {"seed": seed, "timing": result}


def eligible(rows, mode):
    baseline = [r["timing"]["BURST"]["second_map_flip"] for r in rows]
    series = [r["timing"][mode] for r in rows]
    prop = sum(r["second_map_flip"] - base >= .05 for r, base in zip(series, baseline))
    cap = sum(r["capacity_repair"] >= .05 and r["capacity_report"] >= .025 for r in series)
    joint = sum(criteria(r) for r in series)
    return {"propagation": prop, "capacity": cap, "joint": joint, "eligible": prop >= 6 and cap >= 6}


def report(rows):
    lines = ["# P5zg equal-work timing contrasts", "",
             "| Schedule | Propagation vs burst | Both separate margins have room | Realized joint gate | Median second map change | Median capacity for both flips on a clear life |",
             "| --- | ---: | ---: | ---: | ---: | ---: |"]
    for mode in SCHEDULES:
        sc = eligible(rows, mode)
        rs = [r["timing"][mode] for r in rows]
        values = " | ".join(f"{median(r[k] for r in rs):.2%}" for k in ("second_map_flip", "capacity_joint"))
        n = len(rs)
        lines.append(f"| {mode} | {sc['propagation']}/{n} | {sc['capacity']}/{n} | {sc['joint']}/{n} | {values} |")
    candidates = [m for m in ("FRONT", "FLANKS") if eligible(rows, m)["eligible"]]
    selected = max(candidates, key=lambda m: eligible(rows, m)["joint"]) if candidates else "NONE"
    lines.extend(("", f"Selected for live follow-up **{selected}**."))
    return "\n".join(lines) + "\n"


def compute():
    raw = json.loads(SOURCE.read_text(encoding="utf-8"))
    if not diagnostic.score(raw["runs"])["valid"]:
        raise ValueError("Incomplete live reference")
    return [measure(run) for run in raw["runs"]]


def main():
    torch.set_num_threads(1)
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument("--verify", action="store_true")
    if parser.parse_args().verify:
        record_data = json.loads((OUT / "raw.json").read_text(encoding="utf-8"))
        if any(sha(p) != h for p, h in (record_data["sources"] | record_data["provenance"]["modules_sha256"]).items()):
            raise ValueError("Source hash mismatch")
        rows = compute()
        if rows != record_data["rows"] or (OUT / "REPORT.md").read_bytes() != report(rows).encode():
            raise ValueError("Timing replay differs")
        print("Replayed matched timing interventions and all late map ceilings exactly")
        return
    provenance = record("run_p5zg_timing")
    if not provenance["tracked_tree_clean"]:
        raise SystemExit("Commit design before collection")
    rows = compute()
    raw = {"provenance": provenance, "sources": {p: sha(p) for p in SOURCES}, "rows": rows}
    OUT.mkdir(parents=True, exist_ok=False)
    (OUT / "raw.json").write_bytes((json.dumps(raw, indent=2) + "\n").encode())
    (OUT / "REPORT.md").write_bytes(report(rows).encode())
    print(report(rows))


if __name__ == "__main__":
    main()
