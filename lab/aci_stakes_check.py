"""Four-site map challenges: test uncertainty, confident predictions or spatial coverage."""
from __future__ import annotations

import torch

from lab import aci_stakes_transfer as transfer

study = transfer.study


def select(values, coords):
    eligible = [i for i, v in enumerate(values) if v]
    if len(eligible) < 4:
        raise ValueError("Not enough testable forecasts")
    # Identical tie breaking for high and low. A flat forecast cannot rank sites.
    high = sorted(eligible, key=lambda i: -abs(values[i]))[:4]
    low = sorted(eligible, key=lambda i: abs(values[i]))[:4]
    spread = high[:1]
    while len(spread) < 4:
        def distance(i):
            x, y = coords[i]
            return min((x - coords[j][0])**2 + (y - coords[j][1])**2 for j in spread)
        spread.append(max(eligible, key=distance))
    return dict(high=high, low=low, spread=spread)


def inspect(state, record, order):
    coords = record["unmeasured"]
    values = record["outcomes"]["graded"]["prediction"]
    indices = select(values, coords)
    union = sorted({i for points in indices.values() for i in points})
    remaining = [i for i in range(len(values)) if i not in union]
    # Run all meters once, then mask the evidence by arm. Unused readings
    # act as paid shams, so even the locations of the debits are identical.
    locations = tuple(torch.tensor([coords[i] for i in union]).T)
    access = torch.zeros_like(state["S"])
    access[locations] = torch.tensor([record["truth"][i] for i in union], dtype=access.dtype)
    paid, signs, cost = study.parent.observe(state, access, access != 0, order)
    reports = {}
    for name, points in indices.items():
        responses = [int(signs[tuple(coords[i])]) for i in points]
        misses = sum(answer * values[i] < 0 for answer, i in zip(responses, points, strict=True))
        reports[name] = dict(points=points, responses=responses, misses=misses,
                             veto=misses >= 2 or 0 in responses)
    return paid, cost, reports, remaining


def measure(state, record, trials, fit, step, order):
    state, cost, reports, remaining = inspect(state, record, order)
    values = [record["outcomes"]["graded"]["prediction"][i] for i in remaining]
    reduced = dict(unmeasured=[record["unmeasured"][i] for i in remaining],
                   truth=[record["truth"][i] for i in remaining],
                   outcomes={"graded": {"prediction": values}})
    filtered = []
    for trial in trials:
        decisions = {name: "".join(bits[i] for i in remaining)
                     for name, bits in trial["decisions"].items()}
        filtered.append(dict(context=trial["context"], decisions=decisions))
    outcomes = transfer.transfer(state, reduced, filtered, fit, step, subset=("learned", "reserve"))
    return dict(probe_paid=cost, reports=reports, remaining=remaining, **outcomes)


if __name__ == "__main__":
    transfer.main(measure, __file__)
