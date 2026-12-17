import copy

import pytest

from . import evaluate, study


def test_twins_share_passive_input_and_budget():
    trials = list(study.challenges(29000, "engineering"))
    for frame in ("clear", "blocked", "biased"):
        a, b = [x for x in trials if x["label"] == "wide" and x["frame"] == frame]
        assert (a["s"], a["w"]) == (b["w"], b["s"])
        assert a["passive"] == b["passive"] and a["error"] == b["error"]
        if frame == "blocked":
            assert study.observe(a, "root") == study.observe(b, "root")
            assert study.observe(a, "root")["estimate"] == "abstain"
        else:
            assert study.observe(a, "root")["estimate"] == "sensor"
            assert study.observe(b, "root")["estimate"] == "world"


def test_commitment_uses_only_late_goal_and_decoded_symbol():
    table = {g: dict(all="world", sensor="sensor", world="world", abstain="world",
                     yes="sensor", no="abstain") for g in evaluate.GOALS}
    table["motor"]["sensor"] = "world"
    choices = study.commit_actions(table, "sensor", "world")
    assert choices["motor"]["task_receipt"] != choices["resource"]["task_receipt"]
    assert choices["motor"]["task_only"] == choices["resource"]["task_only"]
    assert choices["resource"]["inverted"] == "world"
    with pytest.raises(ValueError, match="sealed"):
        study.run_seed(29000, "engineering", table)


def test_independent_record_reconstruction_and_tampering():
    row = study.run_seed(29000, "engineering")
    evaluate.validate(row, "engineering")
    table = evaluate.fit([row])
    assert set(table) == set(evaluate.GOALS)
    damaged = copy.deepcopy(row)
    damaged["trials"][0]["arms"]["root"]["reading"] += .03
    with pytest.raises(ValueError, match="instrument"):
        evaluate.validate(damaged, "engineering")
    damaged = copy.deepcopy(row)
    damaged["outcomes"]["wide:low_sensor"]["world"]["product"] += .01
    with pytest.raises(ValueError, match="product"):
        evaluate.validate(damaged, "engineering")
    damaged = copy.deepcopy(row)
    damaged["trials"][-1] = damaged["trials"][0]
    with pytest.raises(ValueError, match="duplicate"):
        evaluate.validate(damaged, "engineering")
