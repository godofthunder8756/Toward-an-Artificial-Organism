"""Post hoc scalar bridge, using the archived v2 scan but a new diagnostic action."""
from __future__ import annotations

from collections import Counter
from fractions import Fraction
import gzip
import hashlib
import json
from math import sqrt
from pathlib import Path
import random

from active_self_perception_v2.study import FLAGS

PARENT = Path(__file__).resolve().parents[1] / "active_self_perception_results_v2" / "confirmatory"
ARCHIVE = PARENT / "raw.json.gz"
TOL = .055


def setting(passive, rule):
    if not 0 < passive <= 1:
        raise ValueError("Expected attenuation in (0,1]")
    if rule == "balanced":
        return 2 * passive / (1 + passive)
    if rule == "dominant":
        return sqrt(passive)
    raise ValueError("Unknown bridge")


def decision(passive, amount, measured, passive_radius=0.):
    residual = measured - amount * passive
    if abs(residual) <= TOL + amount * passive_radius + 1e-12:
        return "abstain"
    return "sensor" if residual < 0 else "world"


def response(sensor, world, bypass, h, amount, error):
    return amount * sensor * ((1 - bypass) * world + bypass * h) + error


def classify(sensor, world):
    if sensor == world:
        return "abstain"
    return "sensor" if sensor < world else "world"


def frontier():
    # Interior point where both endpoint separations have equal magnitude.
    p = Fraction(3, 5)
    h = 2 * p / (1 + p)
    return dict(balance=str(h), margin=str(min(p - h*p, h - p)),
                guaranteed_above=str(2 * Fraction(55, 1000) / (h-p)))


def grid(rule, bias=0., radius=0.):
    counts = Counter(correct=0, wrong=0, abstain=0)
    witness = None
    for i in range(10, 21):
        for j in range(10, 21):
            s, w = i/20, j/20
            passive = min(1., s*w + bias)
            h = setting(passive, rule)
            for k in range(21):
                for noise in (-TOL, 0., TOL):
                    y = response(s, w, k/20, h, 1., noise)
                    choice = decision(passive, 1., y, radius)
                    if choice == "abstain":
                        counts["abstain"] += 1
                    elif choice == classify(s, w):
                        counts["correct"] += 1
                    else:
                        counts["wrong"] += 1
                        if witness is None and i != j:
                            witness = dict(sensor=s, world=w, bypass=k/20, noise=noise, decision=choice)
    return dict(counts=counts, first_strict_counterexample=witness)


def replay(row, trial, rule):
    """Preserve the negative scan. Spend its remainder on one simultaneous mixed reading."""
    family = trial["family"]
    probe = trial["pulses"]
    scans = []
    for pulse in probe:
        if pulse[1:3] != [-1, .125]:
            break
        scans.append(pulse)
        if pulse[3] < 0:
            break
    if not scans or scans[-1][3] >= 0:
        return "abstain"
    # Infer neither routing nor gain from the answer. The chamber below
    # reconstructs the hidden path and the next source of measurement noise.
    rng = random.Random(row["seed"] * 9137)
    nominal = rng.randrange(4)
    remote = rng.choice((2, 3))
    errors = [rng.uniform(-TOL, TOL) for _ in range(6)]
    offset = {"direct": 0, "rotated": 1, "switch": -1, "interleaved": 0,
              "distant": remote, "leak": remote}[family]
    bypass = float(scans[-1][0] == (nominal - offset) % 4)
    if family == "interleaved":
        bypass = 0.
    elif family == "leak":
        bypass *= .75
    s, w = (.6, 1.) if trial["fault"] == "sensor" else (1., .6)
    amount = 1 - len(scans)/8
    measured = response(s, w, bypass, setting(.6, rule), amount, errors[len(scans)])
    return decision(.6, amount, measured)


def analyze():
    source = ARCHIVE.read_bytes()
    digest = hashlib.sha256(source).hexdigest()
    if digest != "97ae5814351cad5ef6098d6f29af169ef8968d3481bfe9a9faa753a1c2cbbb94":
        raise ValueError("Expected the frozen v2 archive")
    rows = json.loads(gzip.decompress(source))["rows"]
    results = {}
    for rule in ("balanced", "dominant"):
        counts = {}
        for row in rows:
            for trial in row["trials"]:
                if trial["arm"] != "paired":
                    continue
                result = replay(row, trial, rule)
                bucket = counts.setdefault(trial["family"], Counter(correct=0, wrong=0, abstain=0))
                key = "abstain" if result == "abstain" else "correct" if result == trial["fault"] else "wrong"
                bucket[key] += 1
        results[rule] = dict(archived_scan=counts, simultaneous=grid(rule))
    biases = [dict(bias=b, radius=r, **grid("dominant", b, r))
              for b in (-.02, .02) for r in (0., .02)]
    return dict(status="post_hoc_scalar_only", governance=FLAGS, frontier=frontier(),
                source_sha256=digest, results=results, biases=biases)


if __name__ == "__main__":
    print(json.dumps(analyze(), allow_nan=False, indent=2))
