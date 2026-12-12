"""Comprehensive unit, topology, mass-balance, NumPy-reference, and invariant tests for `autopoietic_aco_v2`."""
from __future__ import annotations

import ast
import inspect
import math
from pathlib import Path

import torch

from autopoietic_aco_v2 import chemistry as chem
from autopoietic_aco_v2 import independent_raw_eval as raw_eval
from autopoietic_aco_v2 import reference_solver_numpy as np_ref
from autopoietic_aco_v2 import runner
from autopoietic_aco_v2 import topology as topo


def test_zero_neural_backprop_global_coords_or_bulk_bath_hack():
    """Verify AP-2/AP-5 & P10-02: zero nn.Module, zero .backward(), zero bath_open, zero global coords in step_v2."""
    pkg = Path(chem.__file__).resolve().parent
    forbidden = {"Module", "backward", "MSELoss", "BCELoss", "Adam", "SGD", "bath_open"}
    for py_f in (pkg / "chemistry.py", pkg / "runner.py", pkg / "topology.py"):
        src = py_f.read_text(encoding="utf-8")
        tree = ast.parse(src, filename=str(py_f))
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and node.module and "optim" in node.module:
                raise AssertionError(f"Forbidden torch.optim import in {py_f.name}")
            if isinstance(node, ast.Attribute) and node.attr in forbidden:
                raise AssertionError(f"Forbidden attr {node.attr!r} in {py_f.name}")
            if isinstance(node, ast.Name) and node.id in forbidden:
                raise AssertionError(f"Forbidden symbol {node.id!r} in {py_f.name}")
    step_tree = ast.parse(inspect.getsource(chem.step_v2))
    for node in ast.walk(step_tree):
        if isinstance(node, ast.Name) and node.id in {"centroid_phys", "flood_fill_enclosure"}:
            raise AssertionError(f"Global helper {node.id!r} inside step_v2!")


def test_p10_01_flood_fill_rejects_disconnected_12_patches_and_open_arc():
    """P10-01: Flood-fill passes closed ring and rejects 12-patch ring that fools legacy angular completeness."""
    ctrl = topo.run_synthetic_topology_controls()
    assert ctrl["pos_closed_ring"]["topologically_closed"] is True
    assert ctrl["pos_closed_ring"]["enclosed_C_frac"] > 0.95
    # Disconnected 12-patch ring fools legacy angular completeness (= 1.00) but is REJECTED by flood-fill (= 0.00)!
    assert ctrl["neg_12_disconnected_patches"]["legacy_angular_completeness"] == 1.0
    assert ctrl["neg_12_disconnected_patches"]["topologically_closed"] is False
    assert ctrl["neg_12_disconnected_patches"]["enclosed_C_frac"] == 0.0
    assert ctrl["neg_open_60deg_arc"]["topologically_closed"] is False
    assert ctrl["neg_open_60deg_arc"]["enclosed_C_frac"] == 0.0
    assert ctrl["neg_fragmented_dust"]["topologically_closed"] is False


def test_p10_03_and_p10_09_closed_box_and_open_system_material_balance_and_positivity():
    """Verify exact closed-box mass conservation, open-system material balance, and strict non-negativity."""
    st = chem.make_initial_state(20.0, 20.0)
    m0 = chem.total_conserved_mass(st)
    for _ in range(80):
        st, _ = chem.step_v2(st, closed_box=True)
    m1 = chem.total_conserved_mass(st)
    assert abs(m1 - m0) < 1e-10, f"Closed-box mass drift: {abs(m1 - m0):.3e}"

    st_o = chem.make_initial_state(20.0, 20.0)
    m_start = chem.total_conserved_mass(st_o)
    s_in = w_out = 0.0
    for _ in range(80):
        st_o, fl = chem.step_v2(st_o, food_pos=(20.0, 20.0))
        s_in += fl["S_in_net"]
        w_out += fl["W_wall_out"]
        for k in ("S", "T", "C_init", "C_new", "M_init", "M_new", "V", "H", "W"):
            assert float(st_o[k].min().item()) >= 0.0
    m_end = chem.total_conserved_mass(st_o)
    assert abs((m_end - m_start) - (s_in - w_out)) < 1e-10


def test_exact_abiotic_vacuum_stillness():
    """Exact 0 -> 0 abiotic stillness under nutrient enrichment."""
    st = chem.make_initial_state(20.0, 20.0, empty=True)
    for _ in range(100):
        st, _ = chem.step_v2(st, food_pos=(20.0, 20.0))
    for k in ("C_init", "C_new", "M_init", "M_new", "V", "H"):
        assert float(st[k].max().item()) == 0.0


def test_p10_10_clean_room_numpy_reference_solver_matches_torch_exact():
    """Clean-room NumPy solver (zero torch imports) matches PyTorch chemistry.py to < 1e-10!"""
    ref_src = Path(np_ref.__file__).read_text(encoding="utf-8")
    ref_tree = ast.parse(ref_src)
    for node in ast.walk(ref_tree):
        if isinstance(node, ast.Import):
            assert all(a.name != "torch" for a in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            assert not node.module.startswith(("torch", "autopoietic_aco"))

    # Zero-import check on independent_raw_eval.py
    ev_tree = ast.parse(Path(raw_eval.__file__).read_text(encoding="utf-8"))
    for node in ast.walk(ev_tree):
        if isinstance(node, ast.ImportFrom) and node.module:
            assert not node.module.startswith(("torch", "numpy", "autopoietic_aco"))

    # Quantitative agreement over 120 calm steps between NumPy reference solver and PyTorch solver
    r_np = np_ref.run_numpy_constitutive_closure(steps=120)
    st = chem.make_initial_state(20.0, 20.0)
    k_rim = chem.make_neighborhood_kernel("gaussian", 1.0)
    k_disk = chem.make_disk_kernel(2.2, 1.0)
    for _ in range(120):
        st, _ = chem.step_v2(st, food_pos=(20.0, 20.0), enable_chemotaxis=False, k_rim=k_rim, k_disk=k_disk)
    c_pt = float((st["C_init"] + st["C_new"]).sum().item())
    m_pt = float((st["M_init"] + st["M_new"]).sum().item())
    assert abs(r_np["C_tot"] - c_pt) < 1e-10, f"NumPy vs PyTorch C mismatch: {abs(r_np['C_tot'] - c_pt):.3e}"
    assert abs(r_np["M_tot"] - m_pt) < 1e-10, f"NumPy vs PyTorch M mismatch: {abs(r_np['M_tot'] - m_pt):.3e}"


def test_unbiased_rw_and_standing_governance():
    """Verify unbiased run-and-tumble has zero theta_food coupling and standing honesty flags hold."""
    src = inspect.getsource(runner._gen_world_schedule)
    assert "theta_food" not in src.split("rw_gen")[1]
    assert runner.STANDING_GOVERNANCE == {
        "bounded_finite_horizon": True,
        "open_ended_goal_preservation": False,
        "physical_biochemistry_synthesized": False,
        "thermodynamic_closure_claimed": False,
        "c7_phenomenal_claim_made": False,
    }
