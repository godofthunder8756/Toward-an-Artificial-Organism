"""Audit the downstream decision opportunity of each legal late map."""

import argparse
import json
from pathlib import Path
from statistics import median

import numpy as np
import torch

import run_p5z_maintainer as prior
import run_p5zd_updates as diagnostic
import run_p5ze_live as live
from run_p5zb_expanded import BANK, expanded_wear
from tools.provenance import record
from trackc_swap.monitor_forecast import sha

OUT = Path("p5zf_capacity/audit")
SOURCE = live.OUT / "raw.json"
SOURCES = ("../docs/P5ZF_LATE_MAP_CAPACITY_PROTOCOL.md", "run_p5zf_capacity.py",
           "test_p5zf_capacity.py", str(SOURCE))


def ceiling(repair, report, clear):
    rp = repair.mean(axis=1)
    rr = report.mean(axis=1)
    codes = repair[clear].astype(np.int8) * 2 + report
    available = np.stack([(codes == b).any(axis=1) for b in range(4)], axis=1)
    joint = (available[:, 0] & available[:, 3]) | (available[:, 1] & available[:, 2])
    return {"capacity_repair": float(((rp > 0) & (rp < 1)).mean()),
            "capacity_report": float(((rr > 0) & (rr < 1)).mean()),
            "capacity_joint": float(joint.mean()),
            "uniform_repair": float((2 * rp * (1 - rp)).mean()),
            "uniform_report": float((2 * rr * (1 - rr)).mean())}


def measure(run):
    _, _, model, stats, params, _ = prior.streaming.load(run["seed"])
    intact = prior.read_file(run["intact"])
    n = len(intact["clear"])
    rows = np.arange(n)
    clear = intact["clear"]
    col = (intact["head"][:, 0] > 0).astype(np.int8) + 1
    cutoff = np.log(.2 / .8)
    matrix = {}
    for m in diagnostic.DYNAMICS:
        yoked, rescued = (prior.read_file(run["arms"][f"{m}_{arm}"]) for arm in ("YOKE", "RESCUE"))
        values = np.empty((n, len(BANK), 3), dtype=np.float32)
        for i in range(len(BANK)):
            selected = np.full(n, i, dtype=np.int8)
            h, _, _ = expanded_wear(yoked["h"], selected, selected, "FULL")
            for b in live.OFFSETS:
                include = yoked["batch"] == b
                values[include, i] = prior.head_values(h[include], yoked["history_audit"][include], model, stats, params)
        if not np.array_equal(yoked["h"], rescued["h"]):
            raise ValueError("Second-map reference is not paired")
        if any(not np.array_equal(values[rows, arm["installed"]], arm["head"]) for arm in (yoked, rescued)):
            raise ValueError("Selected late topology does not replay its live head")
        repair = values[:, :, 0] > 0
        report = values[rows, :, col][clear] < cutoff
        matrix[m] = ceiling(repair, report, clear) | {
            "actual_repair": run["outcomes"][m]["repair_flip"],
            "actual_report": run["outcomes"][m]["report_flip"],
        }
    return {"seed": run["seed"], "dynamics": matrix}


def report(rows):
    lines = ["# P5zf second-map choice capacity", "",
             "| Dynamics | Both separate margins have room | Repair ceiling | Report ceiling | Both flip on same life | Uniform repair | Uniform report |",
             "| --- | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for m in diagnostic.DYNAMICS:
        series = [r["dynamics"][m] for r in rows]
        room = sum(r["capacity_repair"] >= .05 and r["capacity_report"] >= .025 for r in series)
        metrics = " | ".join(f"{median(r[key] for r in series):.2%}" for key in
                             ("capacity_repair", "capacity_report", "capacity_joint", "uniform_repair", "uniform_report"))
        lines.append(f"| {m} | {room}/{len(rows)} | {metrics} |")
    return "\n".join(lines) + "\n"


def compute():
    raw = json.loads(SOURCE.read_text(encoding="utf-8"))
    if not diagnostic.score(raw["runs"])["valid"]:
        raise ValueError("The live source must be complete and valid")
    return [measure(run) for run in raw["runs"]]


def main():
    torch.set_num_threads(1)
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument("--verify", action="store_true")
    if parser.parse_args().verify:
        archived = json.loads((OUT / "raw.json").read_text(encoding="utf-8"))
        if any(sha(k) != v for k, v in (archived["sources"] | archived["provenance"]["modules_sha256"]).items()):
            raise ValueError("Source hash mismatch")
        rows = compute()
        if rows != archived["rows"] or (OUT / "REPORT.md").read_bytes() != report(rows).encode():
            raise ValueError("Ceiling replay mismatch")
        print("Replayed every valid late topology and report exactly")
        return
    provenance = record("run_p5zf_capacity")
    if not provenance["tracked_tree_clean"]:
        raise SystemExit("Commit design before collection")
    rows = compute()
    raw = {"provenance": provenance, "sources": {p: sha(p) for p in SOURCES}, "rows": rows,
           "status": "EXTERNAL_MATCHED_CONTEXT_CEILINGS"}
    OUT.mkdir(parents=True, exist_ok=False)
    (OUT / "raw.json").write_bytes((json.dumps(raw, indent=2) + "\n").encode())
    (OUT / "REPORT.md").write_bytes(report(rows).encode())
    print(report(rows))


if __name__ == "__main__":
    main()
