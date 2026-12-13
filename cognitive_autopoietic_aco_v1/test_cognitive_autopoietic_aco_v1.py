"""Unit tests for Phase 11B (`cognitive_autopoietic_aco_v1`, CG-1,2,4,5,6,7)."""
from __future__ import annotations

import ast
from pathlib import Path

import torch

from cognitive_autopoietic_aco_v1 import assays as mod_assays
from cognitive_autopoietic_aco_v1 import organism as org
from cognitive_autopoietic_aco_v1.runner import run_numpy_parity

REPO_ROOT = Path(__file__).resolve().parent.parent


def test_zero_backprop_zero_nn_module_zero_bath_cheat() -> None:
    src = (REPO_ROOT / "cognitive_autopoietic_aco_v1" / "organism.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    names = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)}
    attrs = {n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute)}
    for forbidden in ("bath_open", "c_scav", "c_scav_k", "Module", "backward", "Adam", "SGD", "vtgt"):
        assert forbidden not in names and forbidden not in attrs


def test_numpy_reference_has_zero_torch_import() -> None:
    src = (REPO_ROOT / "cognitive_autopoietic_aco_v1" / "reference_solver_numpy.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            assert all(alias.name != "torch" for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            assert node.module != "torch" and not str(node.module or "").startswith("torch.")


def test_independent_raw_eval_has_zero_package_or_torch_import() -> None:
    src = (REPO_ROOT / "cognitive_autopoietic_aco_v1" / "independent_raw_eval.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                assert not alias.name.startswith(("torch", "numpy", "cognitive_autopoietic_aco_v1"))
        elif isinstance(node, ast.ImportFrom):
            mod = str(node.module or "")
            assert not mod.startswith(("torch", "numpy", "cognitive_autopoietic_aco_v1"))


def test_exact_reflection_and_channel_symmetry() -> None:
    k_rim = org.make_gaussian_kernel(1.0)
    k_disk = org.make_disk_kernel(2.2, 1.0)
    xs, ys, _ = org.grid_xy(org.GRID_N, org.L_PHYS)
    st_a = org.make_initial_state(11.0, 20.0)
    st_b = org.make_initial_state(11.0, 20.0)
    sc_a = {"seed": 0, "safe_dir": +1, "safe_is_A": True, "corrupt_ch": "1", "j_drift": 0.0, "t_fork": 420}
    sc_b = {"seed": 1, "safe_dir": -1, "safe_is_A": False, "corrupt_ch": "2", "j_drift": 0.0, "t_fork": 420}
    for t in range(1, 321):
        st_a = org.step_organism(st_a, env=org.ecology_schedule_at(sc_a, t), mode="full_cognitive", t=t, k_rim=k_rim, k_disk=k_disk, xs=xs, ys=ys)
        st_b = org.step_organism(st_b, env=org.ecology_schedule_at(sc_b, t), mode="full_cognitive", t=t, k_rim=k_rim, k_disk=k_disk, xs=xs, ys=ys)
    c_a = (st_a["intra"][0] + st_a["intra"][1]).sum().item()
    c_b = (st_b["intra"][0] + st_b["intra"][1]).sum().item()
    assert abs(c_a - c_b) < 1e-10
    # Under safe_is_A flip, U_Ap <-> U_An swap identically; under corrupt_ch flip, Pi_1 <-> Pi_2 swap identically!
    assert float(torch.max(torch.abs(st_a["intra"][3] - torch.flip(st_b["intra"][4], dims=[0]))).item()) < 1e-10
    assert float(torch.max(torch.abs(st_a["intra"][5] - torch.flip(st_b["intra"][6], dims=[0]))).item()) < 1e-10


def test_clean_room_numpy_parity_all_7_modes_past_fork() -> None:
    res = run_numpy_parity(seed=24000, n_steps=460)
    assert res["all_within_1e_10"], f"NumPy parity failed: {res}"
    assert res["max_abs_diff_overall"] < 1e-10


def test_cg7_all_4_null_counterexamples_rejected() -> None:
    nulls = mod_assays._run_null_counterexamples()
    assert len(nulls) == 4
    for name, rec in nulls.items():
        assert rec["correctly_rejected_as_null"], f"Null counterexample failed rejection: {name}: {rec}"
        assert rec["nonlinear_gated_bidir_mip"] < 1e-3
