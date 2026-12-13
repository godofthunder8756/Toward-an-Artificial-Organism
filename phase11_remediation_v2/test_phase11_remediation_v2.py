"""Unit & adversarial completeness tests for `phase11_remediation_v2`."""
from __future__ import annotations

import ast
import json
from pathlib import Path

import torch

from phase11_remediation_v2 import assays as mod_assays
from phase11_remediation_v2 import independent_raw_eval as raw_eval
from phase11_remediation_v2 import organism as org
from phase11_remediation_v2.runner import run_numpy_parity_post_fork

REPO_ROOT = Path(__file__).resolve().parent.parent


def test_zero_backprop_zero_nn_module_zero_bath_cheat() -> None:
    src = (REPO_ROOT / "phase11_remediation_v2" / "organism.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    names = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)}
    attrs = {n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute)}
    for forbidden in ("bath_open", "c_scav", "c_scav_k", "Module", "backward", "Adam", "SGD", "vtgt"):
        assert forbidden not in names and forbidden not in attrs


def test_numpy_reference_has_zero_torch_import() -> None:
    src = (REPO_ROOT / "phase11_remediation_v2" / "reference_solver_numpy.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            assert all(alias.name != "torch" for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            assert node.module != "torch" and not str(node.module or "").startswith("torch.")


def test_independent_raw_eval_has_zero_package_or_torch_import() -> None:
    src = (REPO_ROOT / "phase11_remediation_v2" / "independent_raw_eval.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                assert not alias.name.startswith(("torch", "numpy", "phase11_remediation_v2"))
        elif isinstance(node, ast.ImportFrom):
            mod = str(node.module or "")
            assert not mod.startswith(("torch", "numpy", "phase11_remediation_v2"))


def test_explicit_precursor_debit_for_cognitive_updates() -> None:
    """Verify cognitive updates explicitly transfer mass from S -> W when plasticity is active."""
    k_rim = org.make_gaussian_kernel(1.0)
    k_disk = org.make_disk_kernel(2.2, 1.0)
    xs, ys, _ = org.grid_xy(org.GRID_N, org.L_PHYS)
    sc = org.seed_scenario(25000)
    st = org.make_initial_state(11.0, 20.0)
    tot_paid = 0.0
    for t in range(1, 61):
        st, dg = org.step_v2(st, env=org.ecology_schedule_v2(sc, t), mode="full_cognitive", t=t, k_rim=k_rim, k_disk=k_disk, xs=xs, ys=ys, return_diag=True)
        tot_paid += float(dg["cog_S_paid"])
    assert tot_paid > 0.25


def test_exact_reflection_and_channel_symmetry() -> None:
    k_rim = org.make_gaussian_kernel(1.0)
    k_disk = org.make_disk_kernel(2.2, 1.0)
    xs, ys, _ = org.grid_xy(org.GRID_N, org.L_PHYS)
    st_a = org.make_initial_state(11.0, 20.0)
    st_b = org.make_initial_state(11.0, 20.0)
    sc_a = {"seed": 0, "safe_dir": +1, "safe_is_A": True, "corrupt_ch": "1", "j_drift": 0.0, "t_fork": 420}
    sc_b = {"seed": 1, "safe_dir": -1, "safe_is_A": False, "corrupt_ch": "2", "j_drift": 0.0, "t_fork": 420}
    for t in range(1, 321):
        st_a = org.step_v2(st_a, env=org.ecology_schedule_v2(sc_a, t), mode="full_cognitive", t=t, k_rim=k_rim, k_disk=k_disk, xs=xs, ys=ys)
        st_b = org.step_v2(st_b, env=org.ecology_schedule_v2(sc_b, t), mode="full_cognitive", t=t, k_rim=k_rim, k_disk=k_disk, xs=xs, ys=ys)
    assert abs(float((st_a["intra"][0] + st_a["intra"][1]).sum().item()) - float((st_b["intra"][0] + st_b["intra"][1]).sum().item())) < 1e-10
    assert float(torch.max(torch.abs(st_a["intra"][3] - torch.flip(st_b["intra"][4], dims=[0]))).item()) < 1e-10
    assert float(torch.max(torch.abs(st_a["intra"][5] - torch.flip(st_b["intra"][6], dims=[0]))).item()) < 1e-10


def test_cg7_all_5_nulls_including_auditor_forced_linear_rejected() -> None:
    nulls = mod_assays.run_5_null_counterexamples_arx()
    assert len(nulls) == 5
    aud = nulls["auditor_forced_passive_linear_c025"]
    assert aud["raw_bidir_traj4_mip"] > 0.05  # Confirms it really triggers raw trajectory MIP!
    assert aud["arx1_residual_ratio"] < 1e-20  # Confirms ARX(1) reduces residual to machine zero!
    assert aud["arx_gated_bidir_traj4_mip"] == 0.0
    for name, rec in nulls.items():
        assert rec["correctly_rejected_as_null"], f"Null not rejected: {name}: {rec}"


def test_numpy_every_step_post_fork_parity_all_11_modes() -> None:
    res = run_numpy_parity_post_fork(seed=25000, n_post_fork=60, workers=4)
    assert res["all_within_1e_10"], f"Every-step post-fork NumPy parity failed: {res}"
    assert res["max_abs_diff_overall"] < 1e-10


def test_raw_eval_rejects_incomplete_duplicate_and_flag_spoofed_inputs(tmp_path: Path) -> None:
    """Adversarial test directly addressing the v1 raw-evaluator completeness audit finding."""
    # Build deliberately incomplete archive (only 1 trial per rival) with spoofed top-level True flags!
    cps_ok = [{"t": t, "C": 15.0, "encl_25": 0.65} for t in raw_eval.EXPECTED_CP_TIMES]
    sha_ok = {k: "0" * 64 for k in raw_eval.EXPECTED_STATE_KEYS}
    trials = []
    for m in raw_eval.CONFIRMATORY_MODES:
        seeds_for_m = list(range(25000, 25008)) if m in ("full_cognitive", "oracle") else [25000]
        for s in seeds_for_m:
            trials.append({
                "mode": m,
                "seed": s,
                "C_final": 15.0 if m in ("full_cognitive", "oracle") else 1.0,
                "M_final": 30.0 if m in ("full_cognitive", "oracle") else 5.0,
                "M_init_retention": 0.001,
                "M_new_share_of_final": 0.998,
                "cog_update_S_paid_total": 18.0,
                "final_encl_30": 0.70 if m in ("full_cognitive", "oracle") else 0.0,
                "final_T_in": 0.02 if m in ("full_cognitive", "oracle") else 0.65,
                "final_W_eff": 2.62,
                "final_w_signed": 0.95,
                "final_Pi_bad": 0.02,
                "final_Pi_good": 0.99,
                "final_state_sha256": sha_ok,
                "checkpoints": cps_ok,
            })
    summary = {
        "phase": "engineering",
        "verdict": "CERTIFIED_PHASE11_REMEDIATION_V2",
        "full_cognitive_binom_p": raw_eval.binom_upper_tail(8, 8, 0.5),
        "modes": {m: {"n_pass": 8 if m in ("full_cognitive", "oracle") else 0} for m in raw_eval.CONFIRMATORY_MODES},
    }
    (tmp_path / "raw_trials.json").write_text(json.dumps({"phase": "engineering", "seeds": list(range(25000, 25008)), "trials": trials}), encoding="utf-8")
    (tmp_path / "summary.json").write_text(json.dumps(summary), encoding="utf-8")
    (tmp_path / "mechanistic_assays.json").write_text(json.dumps({
        "audit_seeds": list(range(25000, 25004)),
        "cg4_paired_pulse": {"all_pass": True, "rows": []},
        "cg6_strict_2x2_factorial": {"factorial_2x2_pass": True, "raw_rows": []},
        "cg7_arx_and_info_cuts": {"cg7_remediated_pass": True, "rows": [], "null_counterexamples": {}},
    }), encoding="utf-8")
    (tmp_path / "replay_verification.json").write_text(json.dumps({"all_exact_zero_diff": True, "checks": []}), encoding="utf-8")
    (tmp_path / "numpy_reference_parity.json").write_text(json.dumps({"all_within_1e_10": True, "n_post_fork_steps_compared": 92, "arms": {}}), encoding="utf-8")

    ev = raw_eval.evaluate_dir(tmp_path)
    assert not ev["grid_complete"]
    assert ev["recomputed_verdict"] == "NEGATIVE_OR_INCOMPLETE"
    assert not ev["exact_match_with_summary"]
    assert not ev["gates"]["G3_cg4_paired_pulse_and_sham_rejection"]
    assert not ev["gates"]["G4_cg6_strict_2x2_factorial_per_seed"]
    assert not ev["gates"]["G5_cg7_arx1_physical_info_and_5_nulls"]
    assert not ev["gates"]["G6_full_array_replay_exact"]
    assert not ev["gates"]["G7_numpy_500_post_fork_every_step"]
