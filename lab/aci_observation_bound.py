"""Retrospective lower bounds on forced route errors given the recorded observations."""
from __future__ import annotations

import hashlib
import json
from collections import defaultdict
from pathlib import Path
from statistics import mean

from lab.aci_stakes import SOURCE, parent, records


def observation(record):
    """Give the decoder even the old controllers' predictions, but not their outcomes."""
    return json.dumps([
        record["anchors"], record["third"], record["signals"], record["unmeasured"],
        record["first_cost"], record["third_cost"], record["repair_paid"],
        record["ties"], record["opposed"],
        {k: o["prediction"] for k, o in record["outcomes"].items()},
    ], sort_keys=True, allow_nan=False)


def errors(truths):
    """Best possible hard labels on this multiset, allowing hindsight at every site."""
    return sum(min(site.count(1), site.count(-1)) for site in zip(*truths, strict=True))


def extra_read(truths, index):
    partitions = defaultdict(list)
    for truth in truths:
        partitions[truth[index]].append(truth)
    return sum(errors(group) for group in partitions.values())


def analyze(rows):
    groups = defaultdict(list)
    for row in rows:
        for panel in row["panels"]:
            for frame, record in panel["frames"].items():
                if "skipped" in record:
                    continue
                key = (row["seed"], panel["shape"], observation(record))
                groups[key].append((frame, record))
    conflicts = []
    total = 0
    for (seed, shape, _), group in groups.items():
        truths = [record["truth"] for _, record in group]
        record = group[0][1]
        coords = record["unmeasured"]
        if any(len(y) != len(coords) or not set(y) <= {-1, 1} for y in truths):
            raise ValueError("Invalid route grid")
        total += len(coords) * len(group)
        before = errors(truths)
        if not before:
            continue
        after = [extra_read(truths, i) for i in range(len(coords))]
        predictions = record["outcomes"]
        graded = predictions["graded"]["prediction"]
        interpolated = predictions["interpolate"]["prediction"]
        gaps = [abs(a-b) for a, b in zip(graded, interpolated, strict=True)]
        anchors = record["anchors"] + record["third"]
        distances = [min((x-a)**2 + (y-b)**2 for a, b in anchors) for x, y in coords]

        def tied(values, best):
            target = best(values)
            return mean(loss for loss, value in zip(after, values, strict=True) if value == target)

        conflicts.append(dict(
            seed=seed, shape=shape, frames=[frame for frame, _ in group],
            sites=len(coords), before=before,
            remaining=dict(random=mean(after), uncertain=tied(list(map(abs, graded)), min),
                           spread=tied(distances, max), disagreement=tied(gaps, max),
                           oracle=min(after))))
    return dict(groups=len(groups), cases=sum(map(len, groups.values())), sites=total,
                conflicts=conflicts, minimum_errors=sum(c["before"] for c in conflicts),
                after={k: sum(c["remaining"][k] for c in conflicts)
                       for k in ("random", "uncertain", "spread", "disagreement", "oracle")})


if __name__ == "__main__":
    rows = records()
    report = dict(status="retrospective_observation_bound", governance=parent.base.FLAGS,
                  sha256={p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in (Path(__file__), SOURCE)},
                  all_cases=analyze(rows), evaluation=analyze(rows[8:]))
    print(json.dumps(report, allow_nan=False))
