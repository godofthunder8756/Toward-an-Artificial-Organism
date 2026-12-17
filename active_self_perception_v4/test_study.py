import copy

import pytest

from . import evaluate, study


def test_one_reading_cannot_identify_both_assignments():
    for seed in study.PHASES["engineering"]:
        a, b, c, d = study.chamber(seed, "engineering")
        assert a["first"] == b["first"] and c["first"] == d["first"]
        assert b["blank"] == c["blank"]
        assert a["blank"] > b["blank"] and c["blank"] > d["blank"]


def test_missing_measurement_never_enters_an_unpaid_choice():
    cell = dict(skip="world", blind="world", buy=False,
                read={"low": "sensor", "middle": "world", "high": "world"})
    table = {"low": {g: {"0": cell, "1": cell, "all": cell} for g in study.GOALS}}
    left = study.commit(table, "low", "1", .5)
    right = study.commit(table, "low", "1", .1)
    for goal in study.GOALS:
        for arm, (buy, _) in left[goal].items():
            if not buy:
                assert left[goal][arm] == right[goal][arm]
    assert left["resource"]["always"] != right["resource"]["always"]
    cell["buy"] = True
    assert study.commit(table, "low", "1", .5)["resource"]["sham"] == [True, "world"]


def test_native_payment_common_state_and_anti_tamper():
    row = study.run_seed(29200, "engineering")
    evaluate.reconstruct(row, "engineering")
    assert row["extra"]["high"] == pytest.approx(4*row["extra"]["low"])
    for outcomes in row["outcomes"].values():
        assert outcomes["skip"]["sensor"]["hashes"] != outcomes["low"]["sensor"]["hashes"]
    damaged = copy.deepcopy(row)
    damaged["trials"][0]["first"] += .01
    with pytest.raises(ValueError, match="chamber"):
        evaluate.reconstruct(damaged, "engineering")
    damaged = copy.deepcopy(row)
    damaged["outcomes"]["wide"].pop("skip")
    with pytest.raises(ValueError, match="branch"):
        evaluate.reconstruct(damaged, "engineering")
    with pytest.raises(ValueError, match="engineering only"):
        evaluate.fit([row])
