import pytest

from lab.aci_measurement_risk import analyze, expected


def test_shared_noise_is_not_independent_across_twins():
    outcome = {"sensor": {"motor": 1., "resource": 1.},
               "world": {"resource": 2.}, "abstain": {"motor": 1., "resource": 1.}}
    cases = [dict(frame="matched", passive=.5, s=s, bypass=1., kind=str(s), index=0)
             for s in (.5, .75)]
    record = dict(seed=1, trials=cases, outcomes={"matched:0.5": outcome, "matched:0.75": outcome})
    result = expected([record], None, 0., .5)
    assert result["expected_harmful"] == 1.25
    assert result["no_harm_probability"] == .25
    assert result["error"] == pytest.approx(1.3125)


def test_recorded_ordering_depends_on_noise_envelope():
    selected, fixed, guard, noisy, noisy_fixed, _ = analyze()["panels"]
    assert selected["error"] < fixed["error"] < guard["error"]
    assert guard["expected_harmful"] == 0
    assert noisy_fixed["error"] < noisy["error"]
