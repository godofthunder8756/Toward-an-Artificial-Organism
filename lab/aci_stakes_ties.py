"""Exact, retrospective four-site veto probabilities, leaving each scored site out."""
from __future__ import annotations

import gzip
import hashlib
import json
from math import comb
from pathlib import Path

from lab import aci_stakes as study

SOURCE = study.HERE / "aci_stakes_results.json.gz"


def veto_probability(sample, strategy):
    """All equally ranked subsets have equal probability; veto on at least two misses."""
    if strategy not in ("high", "low", "random") or len(sample) < 4:
        raise ValueError("Expected a valid four-reading policy")
    rank = {"high": 1, "low": -1, "random": 0}[strategy]
    ranked = [(rank * abs(value), miss) for value, miss in sample]
    boundary = sorted((score for score, _ in ranked), reverse=True)[3]
    fixed = [miss for score, miss in ranked if score > boundary]
    tied = [miss for score, miss in ranked if score == boundary]
    draws = 4 - len(fixed)
    misses = sum(tied)
    favorable = sum(comb(misses, k) * comb(len(tied) - misses, draws - k)
                    for k in range(draws + 1) if k + sum(fixed) >= 2)
    return favorable / comb(len(tied), draws)


def estimate(record, trials):
    values = record["outcomes"]["graded"]["prediction"]
    observed = [(v, v * y < 0) for v, y in zip(values, record["truth"], strict=True)]
    eligible = [(i, pair) for i, pair in enumerate(observed) if pair[0]]
    totals = {k: [0.] * 4 for k in ("unchecked", "high", "low", "random")}
    for i, (v, _) in eligible:
        candidates = [pair for j, pair in eligible if j != i]
        veto = {k: veto_probability(candidates, k) for k in ("high", "low", "random")}
        for trial in trials:
            ctx = trial["context"]
            if trial["decisions"]["learned"][i] == "1":
                gain = study.payoff(v, record["truth"][i], study.COSTS[ctx])
                totals["unchecked"][ctx] += gain
                for strategy, prob in veto.items():
                    totals[strategy][ctx] += gain * (1 - prob)
    return totals


def run():
    rows = study.records()
    panel = json.loads(gzip.decompress(SOURCE.read_bytes()))["panels"][0]
    if panel != study.score(rows, list(study.COSTS)):
        raise ValueError("Original decisions do not reproduce")
    results = []
    for seed, shape, frame, record in study.cases(rows[8:]):
        trials = [t for t in panel["trials"] if (t["seed"], t["shape"], t["frame"]) == (seed, shape, frame)]
        results.append(dict(seed=seed, shape=shape, frame=frame, gains=estimate(record, trials)))
    return results


if __name__ == "__main__":
    print(json.dumps(dict(status="retrospective_exact_expectation", governance=study.parent.base.FLAGS,
                          sha256={p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                                  for p in (Path(__file__), SOURCE)}, cases=run()), allow_nan=False))
