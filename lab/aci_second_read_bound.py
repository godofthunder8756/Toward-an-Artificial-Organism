"""Retrospective v4 finite-sample bounds. No controller is trained for deployment."""
from __future__ import annotations

from collections import defaultdict
import gzip
import hashlib
import json
from pathlib import Path

from active_self_perception_v4.study import FLAGS

SOURCE = Path(__file__).resolve().parents[1] / "active_self_perception_results_v4" / "confirmatory" / "raw.json.gz"
OPTIONS = ("sensor", "world", "abstain")


def minimum(samples, key, price, goal):
    """Each observation cell must share one action. Minimize the sum in each cell."""
    losses = defaultdict(lambda: [0., 0., 0.])
    for c, outcome in samples:
        row = losses[key(c)]
        for j, action in enumerate(OPTIONS):
            row[j] += outcome[price][action][goal] / outcome["skip"]["abstain"][goal]
    return sum(min(row) for row in losses.values())


def bound(samples, memory, low_resource_only):
    cells = defaultdict(list)
    for case, outcome in samples:
        cells[memory(case)].append((case, outcome))
    purchases = 0
    total = 0.
    for price in ("low", "high"):
        for goal in ("motor", "resource"):
            for cell in cells.values():
                skip = minimum(cell, lambda _: 0, "skip", goal)
                buy = minimum(cell, lambda c: int(c["blank"] >= .15) + int(c["blank"] >= .37), price, goal)
                if buy < skip and (not low_resource_only or (price, goal) == ("low", "resource")):
                    purchases += len(cell)
                    total += buy
                else:
                    total += skip
    return dict(error=total / (4*len(samples)), purchases=purchases)


def analyze():
    raw = SOURCE.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    if digest != "9a3a32e4b683f29bd3e763508e1b3539707c09f7c453517db04c62059e11a545":
        raise ValueError("Expected the original v4 confirmation archive")
    data = json.loads(gzip.decompress(raw))
    samples = [(c, r["outcomes"][c["kind"]]) for r in data["rows"] for c in r["trials"]
               if c["family"] in ("stable", "intermediate")]
    memories = {
        "none": lambda _: 0,
        "observed": lambda c: int(c["receipt"][1] > 0),
        "oracle_contrast": lambda c: c["contrast"],
    }
    result = dict(status="post_hoc_bound", source_sha256=digest, governance=FLAGS)
    for restriction in (False, True):
        scores = {key: bound(samples, get_bit, restriction) for key, get_bit in memories.items()}
        residuals = sorted({(c["passive"]-c["first"])/c["passive"] for c, _ in samples})
        # Search all ordered splits, including constant labels, on the test records themselves.
        scores["best_threshold"] = min(
            (dict(bound(samples, lambda c: (c["passive"]-c["first"])/c["passive"] > cut,
                        restriction), cut=cut) for cut in residuals),
            key=lambda item: item["error"])
        result["low_resource_only" if restriction else "unrestricted"] = scores
    return result


if __name__ == "__main__":
    print(json.dumps(analyze(), allow_nan=False, indent=2))
