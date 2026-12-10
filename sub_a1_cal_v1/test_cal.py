"""Unit and governance tests for the DRAFT A1-cal calibration harness."""
from __future__ import annotations

from pathlib import Path

import pytest

from sub_a1_cal_v1 import calibrate

ROOT = Path(__file__).resolve().parents[1]


def test_a1_cal_seed_sets_are_disjoint_from_all_a0_and_fixture_sets() -> None:
    prior = (
        set(range(0, 8))
        | set(range(1000, 1032))
        | set(range(2000, 2016))
        | set(range(2100, 2116))
        | set(range(3000, 3008))
        | set(range(9001, 9017))
    )
    cal = set(calibrate.CAL_SEEDS)
    hold = set(calibrate.HOLDOUT_SEEDS)
    assert len(cal) == 16 and len(hold) == 16
    assert not (cal & hold)
    assert not (cal & prior)
    assert not (hold & prior)


def test_runner_refuses_without_human_approved_freeze(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(calibrate, "FREEZE", "NONEXISTENT_A1_CAL_FREEZE_TEST.json")
    with pytest.raises(RuntimeError, match="not authorized"):
        calibrate.require_freeze()
    monkeypatch.undo()
    if (ROOT / calibrate.FREEZE).exists():
        record = calibrate.require_freeze()
        assert record["human_approved"] is True


def test_harness_contains_no_candidate_training_code() -> None:
    forbidden = ("optim.", "Adam", "backward(", "training_step", "meta_", "ste=True")
    for path in list((ROOT / "sub_a1_cal_v1").glob("*.py")) + [ROOT / "sub_a1_v1" / "witness.py"]:
        if path.name.startswith("test_"):
            continue
        src = path.read_text(encoding="utf-8")
        for token in forbidden:
            assert token not in src, (path.name, token)


def _mock_suite_row(
    seed: int, *, nm: float = 0.66, imm: float = 1.0, ext: float = 1.0,
    wp: float = 0.98, dp_v: float = 0.92, dp_e: float = 0.99, fx: float = 0.95,
    ir_lq: float = 0.72, siy_lq: float = 0.88, ity_lq: float = 0.90,
    a_wp: float = 0.20, a_dp_v: float = 0.0, a_sh: float = 0.0,
    imm_attempts: int = 0, horizon: int = 1448,
) -> dict[str, object]:
    h = str(horizon)
    mk = lambda at, lq=None: {
        "checkpoints": {h: {"at_horizon": at, "whole_horizon": at, "last_quarter": at if lq is None else lq}},
        "allocation": {"A": 0.0, "attempts_r": 0, "attempts_t": 0, "writes_r": 0, "writes_t": 0},
    }
    arms = {
        "no_write": mk(nm),
        "immortal": mk(imm),
        "ext_bistable": mk(ext),
        "witness_priority": mk(wp),
        "witness_disagree_prop_vuln": mk(dp_v),
        "witness_disagree_prop_ext": mk(dp_e),
        "witness_fixed": mk(fx),
        "witness_intercept_r": mk(ir_lq, ir_lq),
        "witness_sham_int_yoked": mk(siy_lq, siy_lq),
        "witness_t_int_yoked": mk(ity_lq, ity_lq),
        "sham": mk(1.0),
    }
    arms["immortal"]["allocation"]["attempts_t"] = imm_attempts
    arms["witness_priority"]["allocation"]["A"] = a_wp
    arms["witness_disagree_prop_vuln"]["allocation"]["A"] = a_dp_v
    arms["sham"]["allocation"]["A"] = a_sh
    return {"seed": seed, "arms": arms}


def test_regime_budget_criteria_and_selection() -> None:
    good = [_mock_suite_row(s) for s in range(16)]
    st_good = calibrate.regime_budget_stats(good, "s2_d4_e1", 1448, 112)
    assert st_good["admissible"]

    # Fails G5 if FIXED and DP trivially saturate at 1.000
    trivial = [_mock_suite_row(s, wp=1.0, dp_v=1.0, fx=1.0, horizon=2048) for s in range(16)]
    st_triv = calibrate.regime_budget_stats(trivial, "s2_d1_e1", 2048, 128)
    assert not st_triv["criteria"]["G5_scarcity_non_trivial"]
    assert not st_triv["admissible"]

    # Fails G4 if yoked cascade is too small
    no_casc = [_mock_suite_row(s, ir_lq=0.86, siy_lq=0.88) for s in range(16)]
    assert not calibrate.regime_budget_stats(no_casc, "s2_d4_e1", 1448, 112)["admissible"]

    # Fails G3 if IMMORTAL records any attempt
    bad_imm = [_mock_suite_row(s, imm_attempts=1) for s in range(16)]
    assert not calibrate.regime_budget_stats(bad_imm, "s2_d4_e1", 1448, 112)["criteria"]["G3_immortal_ceiling"]

    # Lexicographic preference: smaller departure beats larger departure
    st_closer = calibrate.regime_budget_stats(good, "s2_d2_e1", 1448, 112)
    assert calibrate.choose_regime([st_good, st_closer]) is st_closer
    assert calibrate.choose_regime([st_triv]) is None


def test_predecessor_validation_rejects_mismatched_hashes(tmp_path: Path) -> None:
    freeze = {"source_hashes": {"a": "1"}}
    (tmp_path / "manifest.json").write_text(
        '{"kind": "A1_CAL_CONTROL_AND_WITNESS_ONLY", "stage": "stage1a", "source_hashes": {"a": "2"}}',
        encoding="utf-8",
    )
    (tmp_path / "summary.json").write_text('{"status": "ADMISSIBLE_PRESSURE_FOUND"}', encoding="utf-8")
    with pytest.raises(RuntimeError):
        calibrate.load_predecessor(tmp_path, "stage1a", freeze, "ADMISSIBLE_PRESSURE_FOUND")


def test_source_hashes_and_grid_constants_match_protocol() -> None:
    hashes = calibrate.source_hashes()
    for required in (
        calibrate.BOUNDARY,
        calibrate.PROTOCOL,
        calibrate.VALIDITY_GATE,
        "sub_a1_v1/model.py",
        "sub_a1_v1/law.py",
        "sub_a1_v1/witness.py",
        "sub_a1_cal_v1/calibrate.py",
    ):
        assert required in hashes and len(hashes[required]) == 64
    assert len(calibrate.all_cells()) == 12
    assert calibrate.HORIZONS == (1024, 1448, 2048, 2896, 4096)
    assert calibrate.BUDGETS == (80, 96, 112, 128)

