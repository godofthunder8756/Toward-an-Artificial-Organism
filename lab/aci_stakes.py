"""Engineering only: cost-sensitive decisions from the same local-revision forecasts."""
from __future__ import annotations

import gzip
import hashlib
import json
import math
import platform
from collections import defaultdict
from pathlib import Path
from statistics import mean

from lab import aci_local_revision as parent

HERE = Path(__file__).parent
SOURCE = HERE / "aci_local_revision_results.json.gz"
COSTS = (1, 2, 4, 8)
ARMS = ("reserve", "fixed", "raw", "known", "learned", "one_bit", "pooled",
        "direct", "erased", "swapped", "linear")


def band(value):
    if not math.isfinite(value) or abs(value) > 1:
        raise ValueError("Expected a bounded forecast")
    return int(4 * abs(value))


def payoff(value, truth, cost):
    """Score committing to the forecast instead of reserving the write."""
    if truth not in (-1, 1) or cost not in COSTS:
        raise ValueError("Invalid route or penalty")
    return 0 if value == 0 else (1 if value * truth > 0 else -cost)


def cases(rows):
    for row in rows:
        for panel in row["panels"]:
            for frame, record in panel["frames"].items():
                if "skipped" not in record:
                    yield row["seed"], panel["shape"], frame, record


def records():
    archive = json.loads(gzip.decompress(SOURCE.read_bytes()))
    if (archive["status"] != "engineering_only" or archive["governance"] != parent.base.FLAGS
            or [r["seed"] for r in archive["rows"]] != list(parent.base.SEEDS)):
        raise ValueError("Unexpected local revision archive")
    if archive["sha256"]["aci_local_revision.py"] != hashlib.sha256(Path(parent.__file__).read_bytes()).hexdigest():
        raise ValueError("Local revision source mismatch")
    return archive["rows"]


def feedback(events):
    """Learn only from (confidence band, context ID, realized payoff) events."""
    rewards = defaultdict(list)
    for b, context, reward in events:
        rewards[b, context].append(reward)
    by_band = [[v for (k, _), values in rewards.items() if k == b for v in values] for b in range(5)]
    by_context = [[v for (_, k), values in rewards.items() if k == j for v in values] for j in range(4)]
    if not all(by_band) or not all(any(v < 0 for v in values) for values in by_context):
        raise ValueError("Insufficient calibration support")
    reliability = [mean(v > 0 for v in values) for values in by_band]
    # A conventional affine critic fits average return against the five band IDs.
    lines = []
    for j in range(4):
        points = [(b, mean(values)) for (b, k), values in rewards.items() if k == j]
        x = mean(b for b, _ in points)
        y = mean(r for _, r in points)
        slope = sum((b-x) * (r-y) for b, r in points) / sum((b-x)**2 for b, _ in points)
        lines.append([y + slope * (b-x) for b in range(5)])
    return dict(
        reliability=reliability,
        coarse=[mean(v > 0 for values in by_band[:4] for v in values), reliability[4]],
        pooled=mean(v > 0 for values in by_band for v in values),
        losses=[mean(-v for v in values if v < 0) for values in by_context],
        context=[mean(values) for values in by_context],
        direct=[[mean(rewards[b, j]) if (b, j) in rewards else None for b in range(5)] for j in range(4)],
        linear=lines,
        counts=[[len(rewards.get((b, j), ())) for b in range(5)] for j in range(4)],
    )


def calibrate(rows, costs):
    """One forced commitment per nonzero calibration site; omit one context per band."""
    events = []
    cursor = [0] * 5
    for _, _, _, record in cases(rows):
        for value, truth in zip(record["outcomes"]["graded"]["prediction"], record["truth"], strict=True):
            if not value:
                continue
            b = band(value)
            context = (b + 1 + cursor[b] % 3) % 4
            cursor[b] += 1
            events.append((b, context, payoff(value, truth, costs[context])))
    return feedback(events)


def commit(arm, value, context, fit, *, stated_cost=None):
    if arm not in ARMS:
        raise ValueError(f"Unknown controller: {arm}")
    b = band(value)
    if value == 0 or arm == "reserve":
        return False
    if arm == "fixed":
        return True
    if arm == "linear":
        return fit["linear"][context][b] > 0
    if arm == "direct":
        estimated = fit["direct"][context][b]
        return (fit["context"][context] if estimated is None else estimated) > 0
    probability = fit["reliability"][b]
    if arm == "raw":
        probability = (1 + abs(value)) / 2
    elif arm == "pooled":
        probability = fit["pooled"]
    elif arm == "one_bit":
        probability = fit["coarse"][int(b == 4)]
    if arm in ("known", "raw"):
        if stated_cost not in COSTS:
            raise ValueError("This controller needs an explicit cost")
        loss = stated_cost
    elif arm == "erased":
        loss = mean(fit["losses"])
    else:
        loss = fit["losses"][3-context if arm == "swapped" else context]
    return probability > loss / (1 + loss)


def decisions(values, fit, context, cost):
    return {arm: [commit(arm, v, context, fit, stated_cost=cost if arm in ("raw", "known") else None)
                  for v in values] for arm in ARMS}


def score(rows, costs):
    fit = calibrate(rows[:8], costs)
    trials = []
    for seed, shape, frame, record in cases(rows[8:]):
        values = record["outcomes"]["graded"]["prediction"]
        for context, cost in enumerate(costs):
            choices = decisions(values, fit, context, cost)
            returns = [payoff(v, t, cost) for v, t in zip(values, record["truth"], strict=True)]
            trials.append(dict(seed=seed, shape=shape, frame=frame, context=context,
                               decisions={k: "".join("1" if x else "0" for x in a) for k, a in choices.items()},
                               gains={k: sum(y for y, use in zip(returns, a) if use) for k, a in choices.items()}))
    return dict(costs=costs, fit=fit, trials=trials)


if __name__ == "__main__":
    rows = records()
    hashes = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in (SOURCE, Path(__file__))}
    print(json.dumps(dict(status="engineering_only", governance=parent.base.FLAGS,
                          python=platform.python_version(), sha256=hashes,
                          panels=[score(rows, costs) for costs in (COSTS, COSTS[::-1])]),
                     allow_nan=False, separators=(",", ":")))
