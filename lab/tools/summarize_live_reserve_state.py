"""Measure held-fixed late carrier and logit changes in the P5zr archive."""

import json
from pathlib import Path
from statistics import median
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import run_p5z_maintainer as prior
import run_p5zr_live_reserve as reserve


def measure(run):
    arms = {a: prior.read_file(run["arms"][a]) for a in ("YOKE", "RESTORE_RESERVE", "RESTORE_SIGNAL")}
    intact = prior.read_file(run["intact"])
    owner = prior.read_file(run["arms"]["STATE"])
    metric = {}
    scale = intact["head"].std(axis=0).clip(min=.1)
    actual = arms["YOKE"]
    for name in ("RESTORE_RESERVE", "RESTORE_SIGNAL"):
        restored = arms[name]
        if not np.array_equal(actual["middle"], restored["middle"]):
            raise ValueError("Late carrier intervention altered intermediate history")
        carrier = np.square(actual["late"] - restored["late"]).mean(axis=1)
        head = prior.quality(restored["head"], actual["head"], scale)
        relative = prior.quality(restored["head"], intact["head"], scale) - prior.quality(
            actual["head"], intact["head"], scale)
        metric[name] = {"carrier_mse": float(carrier.mean()), "repair_logit_mse": float(head[:, 0].mean()),
                        "report_logit_mse": float(head[:, 1].mean()),
                        "joint_error_change": float(relative.mean())}
    return {"seed": run["seed"],
            "feasible_diff": float((owner["effective"] != actual["effective"]).any(axis=1).mean()),
            "effects": metric}


def main():
    path = reserve.OUT / "raw.json"
    raw = json.loads(path.read_text(encoding="utf-8"))
    if tuple(r["seed"] for r in raw["runs"]) != reserve.SEEDS or not all(r["valid"] for r in raw["runs"]):
        raise ValueError("Complete valid live reserve archive required")
    rows = list(map(measure, raw["runs"]))
    metrics = {name: {k: median(r["effects"][name][k] for r in rows) for k in rows[0]["effects"][name]}
               for name in ("RESTORE_RESERVE", "RESTORE_SIGNAL")}
    data = {"status": "EXPLORATORY_MATCHED_ARCHIVE_AUDIT", "source_sha256": prior.sha(path),
            "median_feasible_change": median(r["feasible_diff"] for r in rows), "medians": metrics, "rows": rows}
    print(json.dumps(data, indent=2))


if __name__ == "__main__":
    main()
