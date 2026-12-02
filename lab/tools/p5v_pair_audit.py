"""Measure whether fixed-route rollouts can replay individual mixed-arm outcomes."""

import json
from pathlib import Path
from statistics import median
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from run_p5v_allocation import COSTS, COUNTS, OUT, ROUTES, read_file


def summarize(run):
    traces = [read_file(run["outputs"][arm]) for arm in ROUTES]
    keep = traces[0]["keep"]
    if any(not np.array_equal(keep, trace["keep"]) for trace in traces[1:]):
        raise ValueError("Unpaired masks")
    net = np.column_stack([trace["payoff"].sum(axis=1) for trace in traces]) - COSTS
    count = (~keep).sum(axis=1)
    full_trace = read_file(run["outputs"]["FULL"])
    full = full_trace["payoff"].sum(axis=1) - COSTS[full_trace["action"]]
    index = (np.arange(len(net)), full_trace["action"])
    replay = net[index]
    outputs = np.stack([x["after"] for x in traces], axis=1)[index]
    repairs = np.column_stack([x["choice"] for x in traces])[index]
    summary = {"seed": run["seed"], "lives": len(net),
               "max_restore_difference": float(np.abs(outputs - full_trace["after"]).max()),
               "repair_match": float((repairs == full_trace["choice"]).mean()),
               "payoff_match": float((full == replay).mean()), "strata": []}
    for c in COUNTS:
        use = count == c
        scores = net[use]
        means = scores.mean(axis=0)
        summary["strata"].append({
            "erased": c, "n": len(scores), "net_by_route": means.tolist(),
            "payoff_match": float((full[use] == replay[use]).mean()),
        })
    return summary


def main():
    raw = json.loads((OUT / "raw.json").read_text(encoding="utf-8"))
    rows = [summarize(run) for run in raw["runs"]]
    summary = {key: median(r[key] for r in rows) for key in ("repair_match", "payoff_match")}
    item = {"status": "EXPLORATORY_SAME_ROUTE_REPLAY", "routes": ROUTES, "summary": summary, "runs": rows}
    (OUT / "paired_outcome_audit.json").write_text(json.dumps(item, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
