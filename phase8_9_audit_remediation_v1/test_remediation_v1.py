"""Regression & invariant tests for the Phase 8-9 Independent Validity Audit Remediation Suite."""
from __future__ import annotations

import ast
from pathlib import Path

import torch

from phase8_9_audit_remediation_v1 import ws1_provenance_and_eval as ws1
from phase8_9_audit_remediation_v1 import ws2_reduction_challenge as ws2
from phase8_9_audit_remediation_v1 import ws4_neuromorphic_validity as ws4
from gwt_ast_aco_v1.world import sample_w3_batch, w3_brier


def test_ws1_evaluator_has_zero_experimental_package_imports():
    """Workstream 1 separately written raw evaluator must NOT import any experimental runner/substrate."""
    src = Path(ws1.__file__).read_text(encoding="utf-8")
    tree = ast.parse(src)
    forbidden_prefixes = (
        "unified_aco", "genesis_aco", "gwt_ast_aco", "neuromorphic_aco", "autopoietic_aco",
    )
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                assert not alias.name.startswith(forbidden_prefixes)
        elif isinstance(node, ast.ImportFrom) and node.module:
            assert not node.module.startswith(forbidden_prefixes)


def test_ws2_exact_4bit_symbolic_controller_solves_clean_w3_exactly():
    """Finding A09: Exact 4-bit symbolic controller achieves 0.0000 Brier error on clean W3 with distractors."""
    ev = sample_w3_batch(19499, 256, distractor_prob=0.50, ext_noise_prob=0.0)
    out = ws2.exact_4bit_symbolic_w3(ev["obs"], ev["q_mask"], ev["d_sal"])
    b = w3_brier(out["p_task"], out["p_rel"], ev["task_targets"], ev["rel_targets"])
    assert b["sum"] == 0.0, f"Exact 4-bit controller should solve clean W3 with 0.0 Brier, got {b['sum']}"


def test_ws4_noncognitive_linear_counterexample_exceeds_ng3_bits():
    """Finding A03: Trivial 4-variable passive linear coupling exceeds NG-3's 2.2718 bits at sigma_n=0.015."""
    ce = ws4.linear_noncognitive_counterexample()
    exceed = [r for r in ce["counterexample_sweep"] if r["exceeds_ng3_2_2718_bits"]]
    assert len(exceed) >= 4, f"Expected trivial linear systems to exceed 2.2718 bits, got {ce}"


def test_ws4_spice_capacitor_965x_discrepancy_reproduced():
    """Findings A02/A13: Confirm ~965x voltage mismatch between Python 0.82 V and SPICE 8.5 mA * 10 us / 100 uF."""
    rec = ws4.spice_capacitor_reconciliation()
    assert abs(rec["spice_v_cap_upper_bound_V"] - 0.00085) < 1e-6
    assert 960.0 <= rec["voltage_ratio_python_to_spice"] <= 970.0
