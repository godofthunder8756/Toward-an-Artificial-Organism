"""Only engineering seeds and analytic fixtures, never the confirmation panel."""
import copy

import pytest
import torch

from . import evaluate, study


def test_matched_passive_twins_and_budgeted_choice():
    taps = [0., 1., 0., 0.]
    alternatives = study.predict(.6, taps)
    assert set(alternatives) == {"sensor", "world"}
    assert study.select(alternatives, .010, "active") is None
    assert study.select(alternatives, .012, "active") == 1
    for name in alternatives:
        sensor, world = study.gains(name)
        assert sensor * world == .6
        assert study.transduce(sensor, world, 0, taps, [0.]*4) == .6
        for noise in (-.055, .055):
            observed = study.transduce(sensor, world, 1, taps, [noise]*4)
            assert study.infer(alternatives, 1, observed, "active", taps, .6) == name


def test_inconclusive_probe_and_noninformative_path():
    taps = [0.]*4
    alternatives = study.predict(.6, taps)
    assert study.select(alternatives, 1., "active") is None
    assert study.infer(alternatives, None, None, "active", taps, .6) == "abstain"
    alternatives = study.predict(.6, [1.]*4)
    assert study.infer(alternatives, 0, .8, "active", [1.]*4, .6) == "abstain"


def test_real_charge_and_readout_cut():
    state = study.body.make_initial_state()
    out = study.charge(state, (20, 11), .019)
    assert float((state["S"] - out["S"]).sum()) == pytest.approx(.019)
    torch.testing.assert_close(state["S"] + state["W"], out["S"] + out["W"])
    with pytest.raises(ValueError, match="Insufficient"):
        study.charge(state, (20, 11), 2.)
    assert study.decode(1, "active") == "sensor"
    assert study.decode(2, "active") == "world"


@pytest.fixture(scope="module")
def engineering():
    return [study.run_seed(s, "engineering") for s in study.PHASES["engineering"]]


def test_transport_and_reference(engineering):
    result = evaluate.evaluate(engineering, engineering[::3], "engineering")
    assert all(result["gates"].values())
    for row in engineering:
        single = [t for t in row["trials"] if t["family"] == "direct" and t["fault"] == "sensor"]
        trials = {t["arm"]: t for t in single}
        assert trials["active"]["receipt"][1] > 0
        assert trials["erased"]["outcome"] == trials["active"]["baseline"]
        assert trials["inverted"]["action"] == "world"
        assert trials["one_bit"]["outcome"] == trials["active"]["outcome"]


def test_evaluator_rejects_incomplete_or_impossible_records(engineering):
    with pytest.raises(ValueError, match="replay grid"):
        evaluate.evaluate(engineering, [], "engineering")
    damaged = copy.deepcopy(engineering)
    damaged[-1]["trials"].pop()
    with pytest.raises(ValueError, match="trial grid"):
        evaluate.evaluate(damaged, engineering[::3], "engineering")
    damaged = copy.deepcopy(engineering)
    damaged[1]["trials"][0]["receipt"] = [0.] * 5
    with pytest.raises(ValueError, match="receipt"):
        evaluate.evaluate(damaged, engineering[::3], "engineering")
    damaged = copy.deepcopy(engineering)
    damaged[2]["trials"][0]["outcome"]["motor"] = float("nan")
    with pytest.raises(ValueError, match="norm"):
        evaluate.evaluate(damaged, engineering[::3], "engineering")
