"""Pytest structural, mathematical, conservation, topology, NumPy-parity, and governance invariants for `autopoietic_aco_v3`."""
from __future__ import annotations

import ast
import math
from pathlib import Path
import torch

from autopoietic_aco_v3 import chemistry as chem
from autopoietic_aco_v3 import reference_solver_numpy as np_ref
from autopoietic_aco_v3 import runner
from autopoietic_aco_v3 import topology as topo

PKG_DIR = Path(__file__).resolve().parent


def test_zero_neural_backprop_global_coords_bath_hack_or_legacy_imports() -> None:
    """AST check: zero nn.Module, .backward(), torch.optim, bath_open, global coords in step_v3, or legacy imports."""
    for py_path in sorted(PKG_DIR.glob("*.py")):
        if py_path.name.startswith("test_"):
            continue
        tree = ast.parse(py_path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    assert not alias.name.startswith("torch.optim"), f"Forbidden torch.optim in {py_path.name}"
                    assert not alias.name.startswith("autopoietic_aco_v1") and not alias.name.startswith("autopoietic_aco_v2"), (
                        f"Legacy import {alias.name} in {py_path.name}"
                    )
            elif isinstance(node, ast.ImportFrom) and node.module:
                assert not node.module.startswith("torch.optim"), f"Forbidden torch.optim in {py_path.name}"
                assert not node.module.startswith("autopoietic_aco_v1") and not node.module.startswith("autopoietic_aco_v2"), (
                    f"Legacy import {node.module} in {py_path.name}"
                )
            elif isinstance(node, ast.Attribute):
                assert node.attr not in {"Module", "backward", "bath_open"}, f"Forbidden .{node.attr} in {py_path.name}"
            elif isinstance(node, ast.Name):
                assert node.id != "bath_open", f"Forbidden bath_open in {py_path.name}"

    # Confirm zero torch imports in clean-room pure-NumPy solver and zero experimental imports in independent_raw_eval
    for fname, forbidden in (
        ("reference_solver_numpy.py", {"torch", "autopoietic_aco_v3"}),
        ("independent_raw_eval.py", {"torch", "numpy", "autopoietic_aco_v3"}),
    ):
        tree = ast.parse((PKG_DIR / fname).read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    assert alias.name.split(".")[0] not in forbidden, f"{fname} must not import {alias.name}"
            elif isinstance(node, ast.ImportFrom) and node.module:
                assert node.module.split(".")[0] not in forbidden, f"{fname} must not import {node.module}"

    # Confirm centroid_phys is never called inside step_v3
    chem_tree = ast.parse((PKG_DIR / "chemistry.py").read_text(encoding="utf-8"))
    for node in chem_tree.body:
        if isinstance(node, ast.FunctionDef) and node.name == "step_v3":
            for sub in ast.walk(node):
                if isinstance(sub, ast.Name):
                    assert sub.id != "centroid_phys", "step_v3 must never read global centroid_phys"


def test_p10_01_flood_fill_controls() -> None:
    """P10-01: 4-connected BFS flood-fill passes closed ring and rejects all 3 disconnected/open negatives."""
    ctrl = topo.run_synthetic_topology_controls()
    assert ctrl["pos_closed_ring"]["topologically_closed"] is True
    assert ctrl["pos_closed_ring"]["enclosed_C_frac"] > 0.99
    assert ctrl["neg_12_disconnected_patches"]["legacy_angular_completeness"] == 1.0
    assert ctrl["neg_12_disconnected_patches"]["enclosed_C_frac"] == 0.0
    assert ctrl["neg_open_60deg_arc"]["enclosed_C_frac"] == 0.0
    assert ctrl["neg_fragmented_dust"]["legacy_angular_completeness"] == 1.0
    assert ctrl["neg_fragmented_dust"]["enclosed_C_frac"] == 0.0


def test_p10_03_and_p10_09_closed_box_and_open_system_material_balance_and_positivity() -> None:
    """Exact closed-box conservation (<1e-12), exact open-system balance (<1e-10), and non-negativity."""
    k_rim = chem.make_neighborhood_kernel("gaussian", 1.0)
    k_disk = chem.make_disk_kernel(2.2, 1.0)

    # Closed box WITH active TVD advection + precursor-paid motility + reactions!
    st_cb = chem.make_initial_state(16.0, 20.0)
    m0_cb = chem.total_conserved_mass(st_cb)
    for _ in range(40):
        st_cb, _ = chem.step_v3(st_cb, closed_box=True, food_pos=(22.0, 20.0), enable_chemotaxis=True, k_rim=k_rim, k_disk=k_disk)
        for k in ("S", "T", "C_init", "C_new", "M_init", "M_new", "V", "H", "W"):
            assert float(st_cb[k].min().item()) >= 0.0
    m1_cb = chem.total_conserved_mass(st_cb)
    assert abs(m1_cb - m0_cb) < 1e-11 and abs(m1_cb - m0_cb) / max(m0_cb, 1e-12) < 1e-13, (
        f"Closed-box mass drift: {abs(m1_cb - m0_cb)}"
    )

    # Open system material balance
    st_op = chem.make_initial_state(20.0, 20.0)
    m0_op = chem.total_conserved_mass(st_op)
    s_in = w_out = 0.0
    for _ in range(50):
        st_op, fl = chem.step_v3(st_op, closed_box=False, food_pos=(20.0, 20.0), enable_chemotaxis=False, k_rim=k_rim, k_disk=k_disk)
        s_in += fl["S_in_net"]
        w_out += fl["W_wall_out"]
    m1_op = chem.total_conserved_mass(st_op)
    assert abs((m1_op - m0_op) - (s_in - w_out)) < 1e-10


def test_exact_abiotic_vacuum_stillness() -> None:
    """Abiotic dish with zero initial C/M never spontaneously creates catalyst or membrane."""
    st = chem.make_initial_state(20.0, 20.0, empty=True)
    k_rim = chem.make_neighborhood_kernel("gaussian", 1.0)
    k_disk = chem.make_disk_kernel(2.2, 1.0)
    for _ in range(60):
        st, _ = chem.step_v3(st, food_pos=(20.0, 20.0), enable_chemotaxis=True, k_rim=k_rim, k_disk=k_disk)
    assert float((st["C_init"] + st["C_new"]).sum().item()) == 0.0
    assert float((st["M_init"] + st["M_new"]).sum().item()) == 0.0


def test_p10_10_clean_room_numpy_matches_torch_calm_and_migrating() -> None:
    """Clean-room pure-NumPy reference solver matches PyTorch to <1e-10 on BOTH calm and migrating storm states."""
    k_rim_t = chem.make_neighborhood_kernel("gaussian", 1.0)
    k_disk_t = chem.make_disk_kernel(2.2, 1.0)
    k_rim_n = np_ref._gaussian_kernel_np(1.0)
    k_disk_n = np_ref._disk_kernel_np(2.2, 1.0)

    for chemo in (False, True):
        st_t = chem.make_initial_state(15.0, 20.0)
        st_n = np_ref.make_initial_state_np(15.0, 20.0)
        for t in range(1, 51):
            tw = chem.T_AMBIENT + (1.10 if t >= 25 else 0.0)
            fpos = (15.0 + 0.04 * t, 20.0) if chemo else (15.0, 20.0)
            st_t, _ = chem.step_v3(st_t, food_pos=fpos, t_walls=(tw, tw, tw, tw), enable_chemotaxis=chemo, k_rim=k_rim_t, k_disk=k_disk_t)
            st_n = np_ref.step_v3_np(st_n, food_pos=fpos, t_walls=(tw, tw, tw, tw), enable_chemotaxis=chemo, k_rim=k_rim_n, k_disk=k_disk_n)
        for k in ("S", "T", "C_init", "C_new", "M_init", "M_new", "V", "H", "W"):
            diff = float(torch.max(torch.abs(st_t[k] - torch.from_numpy(st_n[k]))).item())
            assert diff < 1e-10, f"chemo={chemo} key={k} torch-vs-numpy diff={diff}"


def test_unbiased_rw_independence_and_standing_governance() -> None:
    """Verify unbiased RW headings are strictly independent of theta_food and all honesty flags are locked."""
    w = runner._gen_world_schedule(21000)
    ux, uy = math.cos(w["theta_food"]), math.sin(w["theta_food"])
    mean_dot = sum(vx * ux + vy * uy for vx, vy in w["rw_vels"]) / len(w["rw_vels"])
    assert abs(mean_dot) < 0.12
    g = runner.STANDING_GOVERNANCE
    assert g["bounded_finite_horizon"] is True
    assert g["open_ended_goal_preservation"] is False
    assert g["physical_biochemistry_synthesized"] is False
    assert g["thermodynamic_closure_claimed"] is False
    assert g["c7_phenomenal_claim_made"] is False
