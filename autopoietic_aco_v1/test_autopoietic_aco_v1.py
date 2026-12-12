"""Unit & invariant tests for Phase 10 Constitutive Spatial Adaptive Autopoiesis (`autopoietic_aco_v1`)."""
from __future__ import annotations

import ast
import inspect
from pathlib import Path

import torch

from autopoietic_aco_v1 import chemistry as chem
from autopoietic_aco_v1 import runner


def test_zero_neural_backprop_or_global_scaffolds():
    """AST verification of AP-2 and AP-5: zero nn.Module, zero .backward(), zero torch.optim, zero supervised losses."""
    pkg_dir = Path(chem.__file__).resolve().parent
    forbidden_attrs = {"Module", "backward", "MSELoss", "BCELoss", "CrossEntropyLoss", "Adam", "SGD"}
    for py_file in (pkg_dir / "chemistry.py", pkg_dir / "runner.py"):
        tree = ast.parse(py_file.read_text(encoding="utf-8"), filename=str(py_file))
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and node.module and "optim" in node.module:
                raise AssertionError(f"Forbidden torch.optim import in {py_file.name}")
            if isinstance(node, ast.Attribute) and node.attr in forbidden_attrs:
                raise AssertionError(f"Forbidden non-autopoietic attribute {node.attr!r} in {py_file.name}")
            if isinstance(node, ast.Name) and node.id in forbidden_attrs:
                raise AssertionError(f"Forbidden non-autopoietic symbol {node.id!r} in {py_file.name}")
    step_tree = ast.parse(inspect.getsource(chem.step_pde))
    for node in ast.walk(step_tree):
        if isinstance(node, ast.Name) and node.id in {"circular_centroid", "torus_distance"}:
            raise AssertionError(f"Global coordinate helper {node.id!r} referenced inside step_pde!")


def test_exact_closed_box_stoichiometric_mass_conservation():
    """AP-3: In a closed box, total mass S + C + M + V + H + W is conserved to machine precision."""
    st = chem.make_initial_state(11.0, 17.0)
    m0 = chem.total_conserved_mass(st)
    for _ in range(120):
        st = chem.step_pde(st, closed_box=True)
    m1 = chem.total_conserved_mass(st)
    assert abs(m1 - m0) < 1e-10, f"Mass conservation drift too large: {abs(m1 - m0):.3e}"


def test_exact_spatial_translation_invariance():
    """AP-2: Homogeneous periodic torus PDE has zero privileged coordinates."""
    st_a = chem.make_initial_state(9.0, 14.0)
    st_b = chem.make_initial_state(22.0, 4.0)  # dx=+13, dy=-10
    for _ in range(60):
        st_a = chem.step_pde(st_a, food_pos=(11.0, 14.0), tox_pos=(4.0, 14.0), tox_strength=0.8)
        st_b = chem.step_pde(st_b, food_pos=(24.0, 4.0), tox_pos=(17.0, 4.0), tox_strength=0.8)
    for key in ("S", "T", "C", "M", "V", "H", "W"):
        aligned = torch.roll(torch.roll(st_b[key], shifts=10, dims=0), shifts=-13, dims=1)
        err = float((st_a[key] - aligned).abs().max().item())
        assert err < 1e-12, f"Translation invariance failed for {key}: {err:.3e}"


def test_exact_abiotic_vacuum_stillness():
    """Zero C and zero M remain identically 0.0 under nutrient enrichment (0 -> 0 vacuum stillness)."""
    st = chem.make_initial_state(10.0, 16.0, empty=True)
    for _ in range(150):
        st = chem.step_pde(st, food_pos=(10.0, 16.0), food_strength=0.90)
    assert float(st["C"].max().item()) == 0.0
    assert float(st["M"].max().item()) == 0.0
    assert float(st["V"].max().item()) == 0.0
    assert float(st["H"].max().item()) == 0.0


def test_standing_governance_flags_and_single_seed_replay():
    """Verify standing honesty flags and deterministic world schedule generation."""
    assert runner.STANDING_GOVERNANCE == {
        "bounded_finite_horizon": True,
        "open_ended_goal_preservation": False,
        "physical_biochemistry_synthesized": False,
        "c7_phenomenal_claim_made": False,
    }
    w1 = runner._gen_world_schedule(19000)
    w2 = runner._gen_world_schedule(19000)
    assert w1["x0"] == w2["x0"] and w1["theta_food"] == w2["theta_food"]
    assert float((w1["noise_S"] - w2["noise_S"]).abs().max().item()) == 0.0
