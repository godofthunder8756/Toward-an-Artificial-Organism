"""Brute force the v4 conditional policy bound independently of its cell formula."""
import gzip
from itertools import product
import json

import pytest

from lab import aci_second_read_bound as audit


def test_hindsight_floor_and_gate():
    data = json.loads(gzip.decompress(audit.SOURCE.read_bytes()))
    samples = [(c, r["outcomes"][c["kind"]]) for r in data["rows"] for c in r["trials"]
               if c["family"] != "exchanged"]
    assert len(samples) == 256
    total = 0.
    for bit, price, goal in product((0, 1), ("low", "high"), ("motor", "resource")):
        cell = [(c, o) for c, o in samples if int(c["receipt"][1] > 0) == bit]
        skip = min(sum(o["skip"][a][goal] / o["skip"]["abstain"][goal] for _, o in cell)
                   for a in audit.OPTIONS)
        buy = min(sum(o[price][actions[0 if c["blank"] < .15 else 1 if c["blank"] < .37 else 2]][goal]
                      / o["skip"]["abstain"][goal] for c, o in cell)
                  for actions in product(audit.OPTIONS, repeat=3))
        total += min(skip, buy)
    result = audit.analyze()["unrestricted"]
    assert result["observed"]["error"] == pytest.approx(total / 1024)
    target = json.loads((audit.SOURCE.parent / "summary.json").read_bytes())["pooled"]["never"]["error"] * .99
    assert result["oracle_contrast"]["error"] < target < result["best_threshold"]["error"]
