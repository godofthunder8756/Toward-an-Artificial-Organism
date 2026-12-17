"""Constructed counterexample to the sufficiency of the v3 observation for repair."""
from fractions import Fraction as F
import json
from unittest.mock import patch

from active_self_perception_v3 import study


def twins():
    # Exact equality in rational arithmetic; do not treat rounding as evidence.
    pairs = (("wide", F(54, 100), F(96, 100), F(7, 18)),
             ("near", F(65, 100), F(5184, 6500), F(1)))
    for label, s, w, r in pairs:
        q = s*w
        mixed = (1-r)*q + r*s*F(72, 100) - F(3, 100)
        if q != F(324, 625) or mixed != F(219, 500):
            raise ValueError("Inputs are distinguishable")
        yield dict(label=label, side="low_sensor", frame="constructed",
                   s=float(s), w=float(w), passive=float(q), bypass=float(r), error=-.03)


def fixture(seed, phase):
    if phase != "engineering" or seed not in study.PHASES["engineering"]:
        raise ValueError("Engineering seeds only")
    return twins()


def run():
    rows = []
    with patch.object(study, "challenges", fixture):
        for seed in study.PHASES["engineering"]:
            data = study.run_seed(seed, "engineering")
            for t in data["trials"]:
                root = t["arms"]["root"]
                if root["decoded"] != "sensor" or abs(root["reading"] - .438) > 1e-12:
                    raise ValueError("Matched observation failed")
                outcomes = data["outcomes"][t["label"] + ":low_sensor"]
                rows.append(dict(seed=seed, label=t["label"], debit=data["debit"],
                                 root=root, outcomes=outcomes,
                                 best={k: min(study.ACTIONS, key=lambda a: outcomes[a][k])
                                       for k in ("motor", "resource")}))
    # A hypothetical second, blank-bypass reading. No second pulse in the native branch.
    intervals = {}
    for t in twins():
        center = (1-t["bypass"])*t["passive"]
        intervals[t["label"]] = [center-.055, center+.055]
    return dict(status="constructed_engineering_only", governance=study.FLAGS, inputs=list(twins()),
                blank_intervals=intervals, rows=rows)


if __name__ == "__main__":
    print(json.dumps(run(), allow_nan=False, separators=(",", ":")))
