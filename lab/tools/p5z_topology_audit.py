"""Explore the four-map decision limits in the archived P5z evaluation."""

import json
from pathlib import Path
from statistics import median
import sys

import numpy as np
import torch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import run_p5z_maintainer as study


def measure(run):
    _, _, controller, stats, params, _ = study.streaming.load(run["seed"])
    t = study.read_file(run["arms"]["INTACT"])
    full = study.read_file(run["arms"]["FULL"])
    rows = np.arange(len(t["prior"]))
    clear = t["clear"]
    repair = t["head"][:, 0] > 0
    column = repair.astype(np.int8) + 1
    cutoff = np.log(.2 / .8)
    report = t["head"][rows, column] < cutoff
    maps = []
    for topology in range(study.MAPS):
        m = np.full(len(rows), topology, dtype=np.int8)
        after, _, _ = study.wear(t["prior"], m, m, "FIXED")
        head = np.empty_like(t["head"])
        for b in np.unique(t["batch"]):
            use = t["batch"] == b
            head[use] = study.head_values(after[use], t["history_audit"][use], controller, stats, params)
        maps.append(head)
    values = np.stack(maps, axis=1)
    if not np.array_equal(values[rows, full["installed"]], full["head"]):
        raise ValueError("Fixed-map heads must replay full-policy heads")
    repair_by_map = values[:, :, 0] > 0
    report_by_map = values[rows, :, column] < cutoff
    variable = lambda choices: float((choices.any(axis=1) != choices.all(axis=1)).mean())
    agreement = ((repair_by_map == repair[:, None]) & (report_by_map == report[:, None]))[clear]
    return {"seed": run["seed"], "repair_ceiling": variable(repair_by_map),
            "report_ceiling": variable(report_by_map[clear]),
            "joint_agreement_best_fixed": float(agreement.mean(axis=0).max()),
            "joint_agreement_hindsight": float(agreement.any(axis=1).mean()),
            "joint_agreement_full": float(agreement[np.arange(clear.sum()), full["installed"][clear]].mean())}


def main():
    torch.set_num_threads(1)
    raw = json.loads((study.OUT / "raw.json").read_text(encoding="utf-8"))
    rows = [measure(run) for run in raw["runs"]]
    summary = {k: median(r[k] for r in rows) for k in rows[0] if k != "seed"}
    results = {"status": "EXPLORATORY_FIXED_TOPOLOGY_CEILINGS", "summary": summary, "runs": rows}
    path = study.OUT / "topology_audit.json"
    path.write_bytes((json.dumps(results, indent=2) + "\n").encode())
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
