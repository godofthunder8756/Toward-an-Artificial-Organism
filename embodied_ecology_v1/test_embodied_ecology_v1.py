"""Unit tests for Phase 11A (`embodied_ecology_v1`, CG-3 admission-first ecology)."""
from __future__ import annotations

import ast
import json
from pathlib import Path

import torch

from embodied_ecology_v1 import ecology as eco
from embodied_ecology_v1 import independent_raw_eval as raw_eval
from embodied_ecology_v1.runner import run_numpy_parity

REPO_ROOT = Path(__file__).resolve().parent.parent


def test_numpy_reference_has_zero_torch_import() -> None:
    src = (REPO_ROOT / "embodied_ecology_v1" / "reference_solver_numpy.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            assert all(alias.name != "torch" for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            assert node.module != "torch" and not str(node.module or "").startswith("torch.")


def test_independent_raw_eval_has_zero_package_or_torch_import() -> None:
    src = (REPO_ROOT / "embodied_ecology_v1" / "independent_raw_eval.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                assert not alias.name.startswith(("torch", "numpy", "embodied_ecology_v1"))
        elif isinstance(node, ast.ImportFrom):
            mod = str(node.module or "")
            assert not mod.startswith(("torch", "numpy", "embodied_ecology_v1"))


def test_eight_quadrant_symmetry_balance() -> None:
    eng = [eco.seed_scenario(s) for s in range(23000, 23008)]
    quads_eng = {(r["safe_dir"], r["safe_is_A"], r["corrupt_ch"]) for r in eng}
    assert len(quads_eng) == 8
    conf = [eco.seed_scenario(s) for s in range(23100, 23132)]
    counts: dict[tuple, int] = {}
    for r in conf:
        key = (r["safe_dir"], r["safe_is_A"], r["corrupt_ch"])
        counts[key] = counts.get(key, 0) + 1
    assert len(counts) == 8
    assert all(v == 4 for v in counts.values())


def test_oracle_exact_north_south_and_cue_symmetry() -> None:
    """Verify exact spatial/channel reflection invariance of the PDE without jitter."""
    k_rim = eco.make_gaussian_kernel()
    k_disk = eco.make_disk_kernel(2.2, 1.0)
    xs, ys, _ = eco.grid_xy(eco.GRID_N, eco.L_PHYS)
    st_pos = eco.make_initial_state(11.0, 20.0)
    st_neg = eco.make_initial_state(11.0, 20.0)
    sc_pos = {"seed": 0, "safe_dir": +1, "safe_is_A": True, "corrupt_ch": "1", "j_drift": 0.0, "t_fork": 420}
    sc_neg = {"seed": 1, "safe_dir": -1, "safe_is_A": False, "corrupt_ch": "2", "j_drift": 0.0, "t_fork": 420}
    for t in range(1, 121):
        st_pos = eco.step_ecology(st_pos, env=eco.ecology_schedule_at(sc_pos, t), mode="oracle", t=t, k_rim=k_rim, k_disk=k_disk, xs=xs, ys=ys)
        st_neg = eco.step_ecology(st_neg, env=eco.ecology_schedule_at(sc_neg, t), mode="oracle", t=t, k_rim=k_rim, k_disk=k_disk, xs=xs, ys=ys)
    c_pos = (st_pos["intra"][0] + st_pos["intra"][1]).sum().item()
    c_neg = (st_neg["intra"][0] + st_neg["intra"][1]).sum().item()
    assert abs(c_pos - c_neg) < 1e-11
    assert float(torch.max(torch.abs(st_pos["T"] - torch.flip(st_neg["T"], dims=[0]))).item()) < 1e-11


def test_clean_room_numpy_parity_past_fork_and_corruption() -> None:
    res = run_numpy_parity(seed=23000, n_steps=460)
    assert res["all_within_1e_10"], f"NumPy parity failed: {res}"
    assert res["max_abs_diff_overall"] < 1e-10


def test_pure_lateral_walls_no_bulk_toxin_cheat() -> None:
    src = (REPO_ROOT / "embodied_ecology_v1" / "ecology.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    names = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)}
    attrs = {n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute)}
    for forbidden in ("bath_open", "c_scav", "c_scav_k", "Module", "backward"):
        assert forbidden not in names and forbidden not in attrs


def test_independent_raw_eval_roundtrip(tmp_path: Path) -> None:
    trials = []
    for mode in eco.ADMISSION_MODES:
        for s in range(23000, 23008):
            good = mode == "oracle"
            trials.append({
                "mode": mode,
                "seed": s,
                "n_steps": 100,
                "C_final": 15.0 if good else 0.0,
                "M_final": 30.0 if good else 2.0,
                "M_init_frac": 0.002 if good else 0.001,
                "final_encl_30": 0.78 if good else 0.0,
                "final_T_in": 0.02 if good else 0.60,
                "checkpoints": [{"t": 50, "encl_25": 0.65 if good else 0.0}, {"t": 100, "encl_25": 0.70 if good else 0.0}],
            })
    summary = {
        "verdict": "ADMITTED_PHASE11A_EMBODIED_ECOLOGY_V1",
        "oracle_binom_p": raw_eval.binom_upper_tail(8, 8, 0.5),
        "modes": {m: {"n_pass": 8 if m == "oracle" else 0} for m in eco.ADMISSION_MODES},
    }
    (tmp_path / "raw_trials.json").write_text(json.dumps({"trials": trials}), encoding="utf-8")
    (tmp_path / "summary.json").write_text(json.dumps(summary), encoding="utf-8")
    (tmp_path / "replay_verification.json").write_text(json.dumps({"all_exact_zero_diff": True}), encoding="utf-8")
    (tmp_path / "numpy_reference_parity.json").write_text(json.dumps({"all_within_1e_10": True}), encoding="utf-8")
    ev = raw_eval.evaluate_dir(tmp_path)
    assert ev["exact_match_with_summary"]
    assert ev["recomputed_verdict"] == "ADMITTED_PHASE11A_EMBODIED_ECOLOGY_V1"
