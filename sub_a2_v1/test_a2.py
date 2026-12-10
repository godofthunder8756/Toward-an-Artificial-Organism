"""Unit and analytic-reduction tests for SUB-A2 zero-shrinkage burst/flip physics.

Uses disjoint fixture seeds (9001..9008) ONLY; zero training, zero registered seeds.
"""
from __future__ import annotations

import statistics

import torch

from sub_a1_v1.model import DESTINATIONS, DOMAIN_BOUND, Layout
from sub_a1_v1.witness import acquire_task_bits, build_witness_r
from sub_a2_v1.law import ZeroShrinkSpec
from sub_a2_v1.witness import propose_clean_discrepancy, simulate_zero_shrink

FIXTURE_SEED = 9001


def test_clean_discrepancy_zero_on_intact_sham_intact_peers_and_complete_deletion() -> None:
    torch.set_num_threads(1)
    layout = Layout.create(FIXTURE_SEED)
    wiring = layout.wiring
    task, _ = acquire_task_bits(FIXTURE_SEED)
    r0 = build_witness_r(layout)
    init = layout.pack(task, r0)

    # 1. Complete deletion -> delta == 0, score == 0, err == 0
    dz, sz, ez = propose_clean_discrepancy(torch.zeros(1, DESTINATIONS), wiring)
    assert float(dz.abs().max()) == 0.0 and float(sz.abs().max()) == 0.0 and float(ez.abs().max()) == 0.0

    # 2. Intact SHAM -> err == 0, score == 0 everywhere (zero shrinkage tax!)
    _, s0, e0 = propose_clean_discrepancy(init.unsqueeze(0), wiring)
    assert float(e0.abs().max()) == 0.0 and float(s0.abs().max()) == 0.0

    # 3. Single flipped trace scores > 0, while its two intact peers score EXACTLY 0!
    flipped = init.clone()
    t0 = layout.logical_to_physical[:3]
    flipped[t0[0]] = -flipped[t0[0]]
    _, sf, ef = propose_clean_discrepancy(flipped.unsqueeze(0), wiring)
    assert float(ef[0, t0[0]]) > 1.9
    assert float(ef[0, t0[1]]) == 0.0 and float(ef[0, t0[2]]) == 0.0
    assert float(sf[0, t0[1]]) == 0.0 and float(sf[0, t0[2]]) == 0.0


def test_zero_shrinkage_poisson_flip_still_reduces_to_damage_proportional_repair() -> None:
    """Even with zero linear shrinkage and zero intact-peer waste, matched-vulnerability
    bank-blind DISAGREE_PROP_VULN matches or beats R-priority at B=16 on fixture seeds."""
    torch.set_num_threads(1)
    spec = ZeroShrinkSpec(kind="poisson_flip", rate=0.00015)
    rows = [simulate_zero_shrink(s, spec, horizon=2048, budget=16) for s in range(9001, 9005)]
    wp_med = statistics.median(r["arms"]["witness_priority"]["at_horizon"] for r in rows)
    dp_med = statistics.median(r["arms"]["witness_disagree_prop_vuln"]["at_horizon"] for r in rows)
    a_wp = statistics.median(r["arms"]["witness_priority"]["A"] for r in rows)
    a_dp = statistics.median(r["arms"]["witness_disagree_prop_vuln"]["A"] for r in rows)
    assert a_wp > 0.10
    assert abs(a_dp) < 0.10
    # Bank-blind DPv matches or exceeds R-prioritizing WP even without linear shrinkage!
    assert dp_med >= wp_med - 0.01
