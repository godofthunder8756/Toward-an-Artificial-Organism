"""Choose a same-budget probe from its predicted distinguishability, not a cause label."""
from __future__ import annotations

import gzip
import hashlib
import json
from pathlib import Path

from lab.aci_update_receipt import FLAGS, Write

ERRORS = (0.00005, 0.0005, 0.001, 0.005, 0.01)
SHARES = (0.5, 0.45, 0.4, 0.35, 0.3, 0.25, 0.2, 0.15, 0.1, 0.05)


def forecast(coefficients, share):
    return tuple(max(-1.2, min(1.2, b + g * slope))
                 for g in (share, 1 - share) for b, slope in coefficients)


def separations(values):
    return [min(abs(y - z) for j, z in enumerate(values) if i // 2 != j // 2)
            for i, y in enumerate(values)]


def choose(coefficients, epsilon):
    """Maximize the number of route-identifiable hypotheses; ties favor less imbalance."""
    return max(SHARES, key=lambda s: sum(d > 2 * epsilon + 1e-12
                                         for d in separations(forecast(coefficients, s))))


def identify(values, observation, epsilon):
    routes = {i // 2 for i, pred in enumerate(values) if abs(pred - observation) <= epsilon + 1e-12}
    return routes.pop() if len(routes) == 1 else None


def evaluate(rows):
    results = []
    for eps in ERRORS:
        for arm in ("balanced", "quarter", "strongest", "adaptive"):
            scores = []
            for row in rows:
                guaranteed = correct = wrong = total = 0
                shares = []
                for sample in row["samples"]:
                    w = Write(**sample["probe"])
                    coeff = w.coefficients()
                    share = choose(coeff, eps) if arm == "adaptive" else {
                        "balanced": 0.5, "quarter": 0.25, "strongest": 0.05,
                    }[arm]
                    values = forecast(coeff, share)
                    actual = [w.read(g, j) for g in (share, 1 - share) for j in (0, 1)]
                    if max(abs(x - y) for x, y in zip(values, actual, strict=True)) > 1e-12:
                        raise ValueError("Compact forecast fails for a clipped opponent write")
                    # Only the scorer knows whether a subsequent positive-cost write exists.
                    if not Write(**sample["next"]).price:
                        continue
                    shares.append(share)
                    guaranteed += sum(d > 2 * eps + 1e-12 for d in separations(actual))
                    for i, signal in enumerate(actual):
                        for error in (-eps, 0., eps):
                            prediction = identify(values, signal + error, eps)
                            correct += prediction == i // 2
                            wrong += prediction is not None and prediction != i // 2
                            total += 1
                scores.append(dict(seed=row["seed"], shares=shares, guaranteed=guaranteed,
                                   correct=correct, wrong=wrong, total=total))
            results.append(dict(epsilon=eps, arm=arm, scores=scores))
    return results


if __name__ == "__main__":
    source = Path(__file__).with_name("aci_update_receipt_results.json.gz")
    data = json.loads(gzip.decompress(source.read_bytes()))
    if data["governance"] != FLAGS or data["status"] != "engineering_only":
        raise ValueError("Expected the bounded engineering archive")
    print(json.dumps(dict(status="post_hoc_sensitivity", governance=FLAGS,
                          archive_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
                          results=evaluate(data["rows"])), allow_nan=False))
