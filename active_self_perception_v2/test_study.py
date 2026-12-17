import copy
import itertools

import pytest

from . import evaluate, study


def test_bounded_noise_cannot_exclude_true_gain_on_a_shared_path():
    for gain, bypass, e1, e2 in itertools.product(
            (.6, 1.), (0., .2, .5, .75, 1.), (-.055, 0., .055), (-.055, 0., .055)):
        plus, minus = .5, .25
        p = plus * ((1-bypass)*.6 + bypass*gain) + e1
        n = minus * ((1-bypass)*.6 - bypass*gain) + e2
        expected = "world" if gain == 1 else "sensor"
        assert evaluate.intersects(p, n, plus, minus, gain)
        assert study.infer_pair(p, n, plus, minus) in ("abstain", expected)


def test_no_route_means_no_source_claim():
    for seed in study.PHASES["engineering"]:
        for cause in ("sensor", "world"):
            origin, tx, history = study.chamber(seed, "blocked", cause)
            assert study.diagnose("paired", origin, tx) == "abstain"
            assert len(history) == 4
            with pytest.raises(ValueError, match="budget"):
                tx(origin, 1, .6)


def test_measurement_is_not_an_oracle():
    # Independent alternatives coincide for zero bypass.
    assert study.infer_pair(.3, .15, .5, .25) == "abstain"
    assert study.infer_pair(.3, -.15, .5, .25) == "sensor"
    assert study.infer_pair(.5, -.25, .5, .25) == "world"
    assert study.infer_pair(2., -2., .5, .25) == "abstain"


def test_independent_engineering_evaluation_and_tamper_rejection():
    rows = [study.run_seed(s, "engineering") for s in study.PHASES["engineering"]]
    replays = [rows[0], rows[-1]]
    verdict = evaluate.evaluate(rows, replays, "engineering")
    assert all(verdict["gates"].values())
    damaged = copy.deepcopy(rows)
    damaged[1]["trials"][0]["pulses"][0][-1] += .1
    with pytest.raises(ValueError, match="response"):
        evaluate.evaluate(damaged, replays, "engineering")
    with pytest.raises(ValueError, match="replay grid"):
        evaluate.evaluate(rows, replays[:1], "engineering")
    damaged[1]["trials"].pop()
    with pytest.raises(ValueError, match="trial grid"):
        evaluate.evaluate(damaged, replays, "engineering")
