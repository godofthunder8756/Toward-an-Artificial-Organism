import copy

import pytest

from . import evaluate, study


def test_online_coupling_follows_realized_change_not_larger_signal():
    for linked in (0, 1):
        memory = study.Accumulator()
        with pytest.raises(ValueError, match="Unobserved"):
            memory.select()
        for t in (-1, 1, 1, -1):
            for j in (0, 1):
                memory.update(j, t + 10*j, -t if j == linked else 1)
        assert memory.select() == linked


def test_schedule_samples_each_port_under_both_combinations():
    schedule = list(study.schedule(29600))
    for start in range(0, len(schedule), 8):
        block = schedule[start:start+8]
        for port in (0, 1):
            observed = {ratios for j, ratios, _, _, _ in block if j == port}
            assert len(observed) == 4


def test_matched_inputs_transfer_and_tamper_checks():
    row = study.run_seed(29600, "engineering")
    a, b = row["twins"]
    assert [x["reading"] for x in a["history"]] == [x["reading"] for x in b["history"]]
    assert [x["change"] for x in a["history"]] != [x["change"] for x in b["history"]]
    for t, other in ((a, b), (b, a)):
        evaluate.validate_history(row["seed"], t)
        evaluate.validate_transfer(row["seed"], t, other, ("stable",))
    corrupt = copy.deepcopy(a)
    corrupt["addresses"]["acquired"] ^= 1
    with pytest.raises(ValueError, match="calibration mismatch"):
        evaluate.validate_history(row["seed"], corrupt)
    corrupt = copy.deepcopy(a)
    corrupt["trials"][0]["arms"]["acquired"]["measurement"] += .1
    with pytest.raises(ValueError, match="invalid choice"):
        evaluate.validate_transfer(row["seed"], corrupt, b, ("stable",))
    with pytest.raises(ValueError, match="invalid seeds"):
        evaluate.evaluate([row], [row], "engineering")
