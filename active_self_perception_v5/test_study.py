import copy

import pytest

from . import evaluate, study


def test_opposing_shortcuts_have_identical_readings():
    for seed in study.PHASES["engineering"]:
        cases = list(study.chamber(seed, "engineering"))
        for left, right in zip(cases[::2], cases[1::2], strict=True):
            assert left["passive"] == right["passive"] and left["error"] == right["error"]
            setting = "root" if left["frame"] == "aliased" else "blank"
            assert study.transmit(left, setting) == study.transmit(right, setting)
            assert study.transmit(left, "wide_null") < study.transmit(right, "wide_null")


def test_readout_cannot_access_a_second_observation():
    actions = {"motor": ["sensor", "sensor"], "resource": ["world", "sensor"]}
    table = {"selected": {"actions": actions}, "goal_only": {"motor": "sensor", "resource": "world"}}
    assert study.choose("selected", table, 1) == study.choose("inverted", table, 0)
    assert study.choose("constant_bit", table, 1) == study.choose("selected", table, 0)
    assert study.choose("goal_only", table, 0) == study.choose("goal_only", table, 1)


def test_native_engineering_record_and_corruption():
    row = study.run_seed(29400, "engineering")
    evaluate.reconstruct(row, "engineering")
    assert row["signals"][0] == row["signals"][1][::-1]
    with pytest.raises(ValueError, match="engineering seeds"):
        evaluate.fit([row])
    damaged = copy.deepcopy(row)
    damaged["trials"][0]["calibration"]["root"] += .01
    with pytest.raises(ValueError, match="calibration signal"):
        evaluate.reconstruct(damaged, "engineering")
    damaged = copy.deepcopy(row)
    damaged["trials"].pop()
    with pytest.raises(ValueError, match="grid"):
        evaluate.reconstruct(damaged, "engineering")
