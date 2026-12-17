"""Independent rational checks for the scalar-only bridge."""
from collections import Counter
from fractions import Fraction
import json
from pathlib import Path

from lab import aci_null_bridge as bridge


def test_dominant_grid_without_floating_point_roots():
    counts = Counter()
    bound = Fraction(55, 1000)
    for i in range(10, 21):
        for j in range(10, 21):
            s, w = Fraction(i, 20), Fraction(j, 20)
            p = s*w
            for k in range(21):
                r = Fraction(k, 20)
                squared = r*r*p*s*s
                for noise in (-bound, 0, bound):
                    center = r*p - noise
                    high = center + bound < 0 or squared > (center + bound)**2
                    low = center > bound and squared < (center - bound)**2
                    answer = "world" if high else "sensor" if low else "abstain"
                    observed = bridge.response(float(s), float(w), float(r),
                                               bridge.setting(float(p), "dominant"), 1., float(noise))
                    assert bridge.decision(float(p), 1., observed) == answer
                    if answer == "abstain":
                        counts["abstain"] += 1
                    else:
                        assert (answer == "world" and i > j) or (answer == "sensor" and i < j)
                        counts["correct"] += 1
    assert counts == {"correct": 2860, "abstain": 4763}


def test_recorded_results_and_bias_tradeoff():
    data = json.loads(Path(__file__).with_name("aci_null_bridge_results.json").read_bytes())
    assert data == bridge.analyze()
    for result in data["biases"]:
        assert (result["counts"]["wrong"] == 0) == (result["radius"] > 0)
    for family, counts in data["results"]["balanced"]["archived_scan"].items():
        assert sum(counts.values()) == 64 and counts["wrong"] == 0
        if family in ("blocked", "switch", "interleaved"):
            assert counts["abstain"] == 64
