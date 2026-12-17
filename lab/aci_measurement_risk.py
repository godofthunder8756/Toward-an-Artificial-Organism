"""Post hoc v5 analysis: average decisions over the noise law, not new native trials."""
from collections import defaultdict
import gzip
import hashlib
import json
import math
from pathlib import Path
from statistics import mean

from active_self_perception_v5.study import FLAGS

ARCHIVE = Path(__file__).resolve().parents[1] / "active_self_perception_results_v5" / "confirmatory" / "raw.json.gz"


def probability(signal, threshold, radius):
    if radius <= 0:
        raise ValueError("Positive uniform noise radius required")
    return min(1., max(0., (radius + signal - threshold) / (2*radius)))


def expected(rows, divisor, threshold, radius):
    risks = defaultdict(float)
    baseline, errors, helpful, harmful = [], [], [], []
    for row in rows:
        for c in row["trials"]:
            if c["frame"] not in ("aliased", "matched", "continuous"):
                continue
            p = c["passive"]
            h = 1. if divisor is None else math.sqrt(p) / divisor
            signal = c["bypass"] * (h * c["s"] - p)
            prob = probability(signal, threshold, radius)
            out = row["outcomes"][c["frame"] + ":" + c["kind"]]
            motor = out["sensor"]["motor"] / out["abstain"]["motor"]
            sensor = out["sensor"]["resource"] / out["abstain"]["resource"]
            world = out["world"]["resource"] / out["abstain"]["resource"]
            baseline.append((motor + sensor)/2)
            errors.append((motor + sensor + prob*(world - sensor))/2)
            if world > sensor:
                harmful.append(prob)
                # Each seed/index uses one draw. Switch events are nested upper tails.
                key = row["seed"], c["index"]
                risks[key] = max(risks[key], prob)
            elif world < sensor:
                helpful.append(prob)
    return dict(expected_harmful=sum(harmful), expected_helpful=sum(helpful),
                no_harm_probability=math.prod(1-v for v in risks.values()),
                error=mean(errors), improvement=1-mean(errors)/mean(baseline))


def analyze():
    raw = ARCHIVE.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    if digest != "f7133d048596213ee4a2fd585864d908edfe7a97cf329cb3b81011b39ecf5211":
        raise ValueError("Expected original v5 confirmation")
    rows = json.loads(gzip.decompress(raw))["rows"]
    return dict(status="retrospective_conditional_expectation", governance=FLAGS, archive=digest,
                panels=[dict(radius=r, rule=rule, **expected(rows, d, t, r))
                        for r in (.055, .066)
                        for rule, d, t in (("selected", .75, .055), ("full", None, .075),
                                           ("conservative", .79, .055))])


if __name__ == "__main__":
    print(json.dumps(analyze(), indent=2, allow_nan=False))
