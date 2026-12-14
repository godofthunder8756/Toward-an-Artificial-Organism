"""Unit, symmetry, clean-room parity, and adversarial raw-evaluator tests for `embodied_predictive_field_v1`."""
from __future__ import annotations

import ast
import json
from pathlib import Path

import torch

from embodied_predictive_field_v1 import ecologies as eco
from embodied_predictive_field_v1 import independent_raw_eval as raw_eval
from embodied_predictive_field_v1 import organism as org
from embodied_predictive_field_v1.runner import run_numpy_parity_post_fork

REPO_ROOT = Path(__file__).resolve().parent.parent


def test_zero_backprop_zero_nn_module_zero_bath_cheat() -> None:
    src = (REPO_ROOT / "embodied_predictive_field_v1" / "organism.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    names = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)}
    attrs = {n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute)}
    for forbidden in ("bath_open", "c_scav", "c_scav_k", "Module", "backward", "Adam", "SGD", "vtgt"):
        assert forbidden not in names and forbidden not in attrs


def test_numpy_reference_has_zero_torch_import() -> None:
    src = (REPO_ROOT / "embodied_predictive_field_v1" / "reference_solver_numpy.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            assert all(alias.name != "torch" for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            assert node.module != "torch" and not str(node.module or "").startswith("torch.")


def test_independent_raw_eval_has_zero_package_or_torch_import() -> None:
    src = (REPO_ROOT / "embodied_predictive_field_v1" / "independent_raw_eval.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                assert not alias.name.startswith(("torch", "numpy", "embodied_predictive_field_v1"))
        elif isinstance(node, ast.ImportFrom):
            mod = str(node.module or "")
            assert not mod.startswith(("torch", "numpy", "embodied_predictive_field_v1"))


def test_explicit_precursor_debit_for_predictive_updates() -> None:
    k_rim = org.make_gaussian_kernel(1.0)
    k_disk = org.make_disk_kernel(2.2, 1.0)
    xs, ys, _ = org.grid_xy(org.GRID_N, org.L_PHYS)
    meta = eco.family_metadata("F1_bait_trap_corrupt", 26000)
    st = org.make_initial_state(11.0, 20.0)
    tot_paid = 0.0
    for t in range(1, 61):
        st, dg = org.step_organism(st, env=eco.ecology_env(meta, t), mode="full_predictive", t=t, k_rim=k_rim, k_disk=k_disk, xs=xs, ys=ys, return_diag=True)
        tot_paid += float(dg["cog_S_paid"])
    assert tot_paid > 0.30


def test_exact_reflection_polarity_and_modality_permutation_symmetry() -> None:
    """Verify exact sign-flip symmetry (W_p <-> W_n) and modality permutation symmetry (q0 <-> q1) of the 6D basis."""
    k_rim = org.make_gaussian_kernel(1.0)
    k_disk = org.make_disk_kernel(2.2, 1.0)
    xs, ys, _ = org.grid_xy(org.GRID_N, org.L_PHYS)

    st_a = org.make_initial_state(11.0, 20.0)
    st_b = org.make_initial_state(11.0, 20.0)
    for t in range(1, 121):
        env_a = {
            "q_specs": None, "q_uniform": (+1.0, -0.5, 0.0), "s_pos": (11.0 + 0.01 * t, 20.0),
            "d_pos": (11.0 + 0.01 * t, 14.5), "s_amp": 1.10, "d_amp": 0.0, "corrupt": None,
            "tw": (eco.T_AMB, eco.T_AMB, eco.T_AMB, eco.T_AMB), "t_fork": 420, "oracle_w": [0.0] * 6, "t_end": 1450,
        }
        # Flip polarity of q0 (+1 -> -1) and swap q0 <-> q1: W_p[0] must match W_n[1] and W_p[3] must match W_n[3]!
        env_b = {
            "q_specs": None, "q_uniform": (-0.5, -1.0, 0.0), "s_pos": (11.0 + 0.01 * t, 20.0),
            "d_pos": (11.0 + 0.01 * t, 14.5), "s_amp": 1.10, "d_amp": 0.0, "corrupt": None,
            "tw": (eco.T_AMB, eco.T_AMB, eco.T_AMB, eco.T_AMB), "t_fork": 420, "oracle_w": [0.0] * 6, "t_end": 1450,
        }
        st_a = org.step_organism(st_a, env=env_a, mode="full_predictive", t=t, k_rim=k_rim, k_disk=k_disk, xs=xs, ys=ys)
        st_b = org.step_organism(st_b, env=env_b, mode="full_predictive", t=t, k_rim=k_rim, k_disk=k_disk, xs=xs, ys=ys)

    assert float(torch.max(torch.abs(st_a["intra"][3] - st_b["intra"][10])).item()) < 1e-12  # W_p[0] == W_n[1]
    assert float(torch.max(torch.abs(st_a["intra"][9] - st_b["intra"][4])).item()) < 1e-12   # W_n[0] == W_p[1]
    assert float(torch.max(torch.abs(st_a["intra"][6] - st_b["intra"][12])).item()) < 1e-12  # W_p[3] == W_n[3] (q0*q1 flipped!)


def test_numpy_every_step_post_fork_parity_all_9_modes() -> None:
    res = run_numpy_parity_post_fork("F1_bait_trap_corrupt", seed=26000, n_post_fork=60, workers=4)
    assert res["all_within_1e_10"], f"Every-step post-fork NumPy parity failed: {res}"
    assert res["max_abs_diff_overall"] < 1e-10


def test_raw_eval_rejects_incomplete_duplicate_and_flag_spoofed_inputs(tmp_path: Path) -> None:
    sha_ok = {k: "0" * 64 for k in raw_eval.EXPECTED_STATE_KEYS}
    trials = []
    # Deliberately omit F3 and duplicate modes with spoofed top-level True flags!
    for f in ("F1_bait_trap_corrupt", "F2_context_xor"):
        cps_ok = [{"t": t, "C": 20.0, "encl_25": 0.70} for t in raw_eval.expected_cp_times(f)]
        for m in raw_eval.ALL_MODES:
            trials.append({
                "family": f, "mode": m, "seed": 26000,
                "C_final": 20.0, "M_final": 35.0, "M_init_retention": 0.001, "M_new_share_of_final": 0.998,
                "cog_update_S_paid_total": 30.0, "final_encl_30": 0.78, "final_T_in": 0.02, "final_W_eff": 2.61,
                "fork_target_w_signed": 0.60, "final_target_w_signed": 0.65,
                "final_Pi_bad": 0.02, "final_Pi_good": 0.99, "final_state_sha256": sha_ok, "checkpoints": cps_ok,
            })
    (tmp_path / "raw_trials.json").write_text(json.dumps({"phase": "engineering", "trials": trials}), encoding="utf-8")
    (tmp_path / "summary.json").write_text(json.dumps({"phase": "engineering", "verdict": "CERTIFIED_PHASE12A_EMBODIED_PREDICTIVE_FIELD_V1", "families": {}}), encoding="utf-8")
    (tmp_path / "replay_verification.json").write_text(json.dumps({"all_exact_zero_diff": True, "checks": []}), encoding="utf-8")
    (tmp_path / "numpy_reference_parity.json").write_text(json.dumps({"all_within_1e_10": True, "arms": {}}), encoding="utf-8")

    ev = raw_eval.evaluate_dir(tmp_path)
    assert not ev["grid_complete"]
    assert not ev["all_9_modes_distinct"]
    assert ev["recomputed_verdict"] == "NEGATIVE_OR_INCOMPLETE"
    assert not ev["exact_match_with_summary"]
    assert not ev["gates"]["G1_calibration_families_primary"]
    assert not ev["gates"]["G6_full_array_replay_exact"]
    assert not ev["gates"]["G7_numpy_500_post_fork_every_step"]
