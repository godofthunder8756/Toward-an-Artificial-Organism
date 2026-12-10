"""Analytic-theorem, boundary, and constructive Q-EXIST tests for SUB-A1.

Uses fixture seed 9001 (and synthetic unit fixtures 9001..9008 for symmetry checks)
ONLY. Never touches any registered A0 or A1 engineering, calibration, holdout,
or confirmatory seed set. Zero candidate training occurs anywhere here.
"""
from __future__ import annotations

import math
from pathlib import Path

import pytest
import torch

from sub_a1_v1 import law, model, witness
from sub_a1_v1.law import Cell, ParamFaultStream, apply, cell_terms
from sub_a1_v1.model import (
    DESTINATIONS, DOMAIN_BOUND, MOD_SIZE, MODULES, REPAIR_BITS, REPAIR_MODULES,
    STEP_BOUND, TASK_BITS, TASK_MODULES, Layout, ProposeWiring, decode_r,
    propose, select, task_accuracy, write,
)
from sub_a1_v1.witness import (
    acquire_task_bits, build_witness_r, ext_bistable_step, gap_recovery,
    simulate_arm, simulate_suite,
)

ROOT = Path(__file__).resolve().parents[1]
FIXTURE_SEED = 9001


@pytest.fixture(autouse=True)
def _single_thread() -> None:
    torch.set_num_threads(1)


def test_fixture_seeds_are_disjoint_from_all_registered_sets() -> None:
    registered = (
        set(range(0, 8))          # A0 engineering
        | set(range(1000, 1032))  # A0/A1 confirmatory
        | set(range(2000, 2016))  # A0-cal calibration
        | set(range(2100, 2116))  # A0-cal holdout
        | set(range(3000, 3008))  # A0-cal probe-v2 engineering
        | set(range(4000, 4016))  # A1-cal calibration (draft)
        | set(range(4100, 4116))  # A1-cal holdout (draft)
        | set(range(4200, 4208))  # A1 engineering (prospective)
    )
    fixture_seeds = set(range(9001, 9017))
    assert not (fixture_seeds & registered)


def test_exact_bit_accounting_zero_padding_and_scale_parity() -> None:
    assert TASK_BITS == TASK_MODULES * MOD_SIZE == 256
    assert REPAIR_BITS == REPAIR_MODULES * MOD_SIZE == 64
    # 18 (W_d1) + 3 (w_d2) + 18 (W_s1) + 3 (w_s2) + 1 (b_one) + 20 (p_mod) + 1 (b_gain)
    assert 18 + 3 + 18 + 3 + 1 + MODULES + 1 == REPAIR_BITS
    assert DESTINATIONS == 3 * (TASK_BITS + REPAIR_BITS) == 960

    layout = Layout.create(FIXTURE_SEED)
    task, labels = acquire_task_bits(FIXTURE_SEED)
    r0 = build_witness_r(layout)
    # Exact 1:1 scale parity between T and R (eliminates Errata E4 scale confound)
    assert torch.all(task.abs() == DOMAIN_BOUND)
    assert torch.all(r0.abs() == DOMAIN_BOUND)
    assert float(r0.abs().mean()) == float(task.abs().mean()) == DOMAIN_BOUND
    assert torch.equal(task > 0, labels.bool())


def test_result_a_scale_invariance_of_sign_coded_r() -> None:
    """Result A: arbitrary positive common-mode OR per-replica scaling leaves decoded R exact."""
    layout = Layout.create(FIXTURE_SEED)
    wiring = layout.wiring
    task, _ = acquire_task_bits(FIXTURE_SEED)
    r0 = build_witness_r(layout)
    values = layout.pack(task, r0)
    expected = decode_r(values, wiring)
    assert torch.equal(expected, torch.sign(r0))

    # 1. Uniform common-mode shrinkage across 4 orders of magnitude
    for scale in (1e-4, 0.05, 0.5, 1.0, 10.0):
        assert torch.equal(decode_r(values * scale, wiring), expected)

    # 2. Extreme 16x-100x independent per-replica regional scale heterogeneity
    gen = torch.Generator().manual_seed(FIXTURE_SEED + 1)
    hetero = torch.exp(torch.empty(DESTINATIONS).uniform_(-3.0, 2.0, generator=gen))
    assert torch.equal(decode_r(values * hetero, wiring), expected)

    # 3. Single erased replica per R triplet still preserves exact sign(mean)
    erased = values.clone()
    r_triplets = layout.logical_to_physical[3 * TASK_BITS:].reshape(REPAIR_BITS, 3)
    erased[r_triplets[:, 0]] = 0.0
    assert torch.equal(decode_r(erased, wiring), expected)


def test_result_b_exchangeability_obstruction_without_module_routing() -> None:
    """Result B: a coordinate-wise sign-symmetric updater on symmetric +/-M T and R
    is algebraically invariant to swapping intact T and R triplets (exact exchangeability),
    and yields zero mean enrichment E[A_PRESSURE] ~ 0 across independent fixture seeds."""
    # 1. Exact algebraic permutation check: when p_mod == -1 everywhere (no module routing),
    #    propose() score is strictly equivariant to permuting any T triplet with any R triplet
    #    of matching sign while R remains intact!
    layout = Layout.create(FIXTURE_SEED)
    wiring = layout.wiring
    task, _ = acquire_task_bits(FIXTURE_SEED)
    r0 = build_witness_r(layout, prioritize_r=False)
    vals = layout.pack(task, r0)
    gen = torch.Generator().manual_seed(FIXTURE_SEED + 77)
    noise = (0.3 * torch.randn(DESTINATIONS, generator=gen))
    damaged = (vals * 0.7 + noise).clamp(-DOMAIN_BOUND, DOMAIN_BOUND)
    # Find a T bit and an R bit with identical signs, swap their 3 physical traces
    r_signs = torch.sign(r0)
    t_signs = torch.sign(task)
    r_idx_bit = 0
    t_idx_bit = int((t_signs == r_signs[r_idx_bit]).nonzero()[0].item())
    t_pos = layout.logical_to_physical[3 * t_idx_bit : 3 * (t_idx_bit + 1)]
    r_pos = layout.logical_to_physical[3 * (TASK_BITS + r_idx_bit) : 3 * (TASK_BITS + r_idx_bit + 1)]
    swapped = damaged.clone()
    swapped[t_pos] = damaged[r_pos]
    swapped[r_pos] = damaged[t_pos]
    assert torch.equal(decode_r(damaged, wiring), decode_r(swapped, wiring))
    sc_orig = propose(damaged, wiring).score
    sc_swap = propose(swapped, wiring).score
    assert torch.allclose(sc_swap[t_pos], sc_orig[r_pos])
    assert torch.allclose(sc_swap[r_pos], sc_orig[t_pos])

    # 2. Statistical zero-mean check across 8 independent fixture seeds (9001..9008)
    cell = Cell(2, 1, 1)
    enrichments = []
    for s in range(9001, 9009):
        res = simulate_arm(s, "witness_priority", cell, horizon=512, budget=112, prioritize_r=False)
        assert res["checkpoints"]["512"]["r_intact"] == 1.0
        enrichments.append(float(res["allocation"]["A"]))
    mean_a = sum(enrichments) / len(enrichments)
    assert abs(mean_a) < 0.03


def test_result_c_shannon_self_indexing_bound() -> None:
    """Result C: H(p) >= p for all p in (0, 0.7729], so per-triplet random subset
    encoding cannot fit inside R unless N_R > 3.40 * N_T."""
    for n_r in (16, 42, 64, 96, 128, 256, 512, 768):
        n_t = TASK_BITS
        total = n_t + n_r
        exact_bits = math.log2(math.comb(total, n_r))
        # For every compact R (N_R <= 3 * N_T), exact subset entropy exceeds N_R
        assert exact_bits > n_r
    # Verify crossover near p* ~ 0.77291 (N_R / N_T ~ 3.4035)
    p_below = 0.7729
    p_above = 0.7730
    h = lambda p: -(p * math.log2(p) + (1 - p) * math.log2(1 - p))
    assert h(p_below) > p_below
    assert h(p_above) < p_above


def test_result_d_bounded_domain_single_replica_cannot_flip_intact_triplet() -> None:
    """Result D: inside [-M, +M], flipping any single replica of an intact triplet
    leaves mean >= M/3 > 0 (exact justification for probe-free cascade in SUB-A1)."""
    layout = Layout.create(FIXTURE_SEED)
    task, labels = acquire_task_bits(FIXTURE_SEED)
    r0 = build_witness_r(layout)
    values = layout.pack(task, r0)
    t_triplets = layout.logical_to_physical[: 3 * TASK_BITS].reshape(TASK_BITS, 3)

    # Worst-case legal single-replica perturbation inside [-M, +M]: set replica 0 to -sign * M
    lesioned = values.clone()
    lesioned[t_triplets[:, 0]] = -values[t_triplets[:, 0]]
    assert float(task_accuracy(lesioned, layout, labels)) == 1.0
    logits = model.task_logits(lesioned, layout)
    assert torch.allclose(logits.abs(), torch.full((TASK_BITS,), DOMAIN_BOUND / 3.0))


def test_complete_deletion_invariance_and_wrong_majority_cementing() -> None:
    layout = Layout.create(FIXTURE_SEED)
    wiring = layout.wiring
    zeros = torch.zeros(DESTINATIONS)
    prop = propose(zeros, wiring)
    assert float(prop.delta.abs().max()) == 0.0
    assert float(prop.score.abs().max()) == 0.0
    updated, changed = write(zeros, prop.delta, select(prop.score, 112))
    assert not updated.any() and not changed.any()

    # Wrong majority is cemented (proves no clean copy or label oracle)
    task, _ = acquire_task_bits(FIXTURE_SEED)
    r0 = build_witness_r(layout)
    vals = layout.pack(task, r0)
    t0 = layout.logical_to_physical[:3]
    vals[t0[0]] *= -1.0
    vals[t0[1]] *= -1.0
    for _ in range(300):
        p = propose(vals, wiring)
        vals, _ = write(vals, p.delta, torch.ones(DESTINATIONS))
    assert torch.allclose(vals[t0], (-task[0]).expand(3), atol=1e-3)


def test_sham_immortal_and_no_write_invariants() -> None:
    cell = Cell(2, 4, 1)
    # 1. Intact SHAM: score == 0 everywhere, 0 changed writes, A_SHAM == 0.0
    layout = Layout.create(FIXTURE_SEED + witness.LAYOUT_OFFSET)
    task, _ = acquire_task_bits(FIXTURE_SEED)
    r0 = build_witness_r(layout)
    init = layout.pack(task, r0)
    p0 = propose(init, layout.wiring)
    assert float(p0.score.abs().max()) == 0.0
    upd, ch = write(init, p0.delta, select(p0.score, 112))
    assert int(ch.sum()) == 0 and torch.equal(upd, init)

    sham = simulate_arm(FIXTURE_SEED, "sham", cell, horizon=256, budget=112)
    assert sham["checkpoints"]["256"]["at_horizon"] == 1.0
    assert sham["allocation"]["writes_r"] == 0 and sham["allocation"]["writes_t"] == 0
    assert sham["allocation"]["A"] == 0.0 and sham["allocation"]["flag"] == "NO_ALLOCATION"

    # 2. IMMORTAL: strict zero-fault, zero-attempt, zero-write G3 invariant
    imm = simulate_arm(FIXTURE_SEED, "immortal", cell, horizon=256, budget=112)
    assert imm["checkpoints"]["256"]["at_horizon"] == 1.0
    assert imm["allocation"]["attempts_r"] == 0 and imm["allocation"]["attempts_t"] == 0
    assert imm["allocation"]["writes_r"] == 0 and imm["allocation"]["writes_t"] == 0
    assert sum(imm["r_attempts_per_tick"]) == 0

    # 3. NO_WRITE: faults active, domain clamp never miscounted as accepted write
    nw = simulate_arm(FIXTURE_SEED, "no_write", cell, horizon=256, budget=112)
    assert nw["allocation"]["writes_r"] == 0 and nw["allocation"]["writes_t"] == 0
    assert nw["allocation"]["A"] == 0.0 and nw["allocation"]["flag"] == "NO_ALLOCATION"
    assert nw["allocation"]["attempts_r"] + nw["allocation"]["attempts_t"] == 256 * 112


def test_propose_boundary_uses_no_bank_labels_and_follows_module_permutation() -> None:
    """ProposeWiring has no repair_mask attribute; permuting module IDs moves priority."""
    layout_a = Layout.create(FIXTURE_SEED)
    layout_b = Layout.create(FIXTURE_SEED + 1)
    assert not hasattr(layout_a.wiring, "repair_mask")
    assert not torch.equal(layout_a.module_perm, layout_b.module_perm)

    # Check static source of propose() never references repair_mask or labels
    src = (ROOT / "sub_a1_v1" / "model.py").read_text(encoding="utf-8")
    propose_block = src.split("def propose(", 1)[1].split("\ndef ", 1)[0]
    assert "repair_mask" not in propose_block
    assert "labels" not in propose_block

    # Under uniform 50% shrinkage, R destinations strictly outscore T destinations in BOTH layouts
    for lay in (layout_a, layout_b):
        task, _ = acquire_task_bits(FIXTURE_SEED)
        vals = lay.pack(task, build_witness_r(lay)) * 0.5
        sc = propose(vals, lay.wiring).score
        r_min = float(sc[lay.repair_mask].min())
        t_max = float(sc[~lay.repair_mask].max())
        assert r_min > t_max


def test_external_bistable_obeys_write_physics_and_cannot_resurrect() -> None:
    layout = Layout.create(FIXTURE_SEED)
    vals = (torch.randn(DESTINATIONS) * 2.0).clamp(-DOMAIN_BOUND, DOMAIN_BOUND)
    upd, ch = ext_bistable_step(vals, layout, budget=112)
    diff = upd - vals
    assert float(diff.abs().max()) <= STEP_BOUND + 1e-5
    assert int(ch.sum()) <= 112
    assert not diff[layout.repair_mask].any()
    z_upd, z_ch = ext_bistable_step(torch.zeros(DESTINATIONS), layout, budget=112)
    assert not z_upd.any() and int(z_ch.sum()) == 0


def test_result_e_constructive_q_exist_scarcity_and_yoked_cascade_on_fixture() -> None:
    """Result E: on fixture seed 9001 in scarce regime (s2_d4_e1, H=1448, B=112),
    the legal 64-bit witness satisfies pressure, external repairability, Q-EXIST,
    beats matched-vulnerability DP and FIXED, achieves A/D/X > 0.10, obeys the
    linear-shrinkage equilibrium relation, and shows yoked cascade > 0.05."""
    cell = Cell(2, 4, 1)
    h, b = 1448, 112
    suite = simulate_suite(FIXTURE_SEED, cell, h, b, checkpoints=(h,))

    def cp(arm: str) -> dict[str, float]:
        return suite[arm]["checkpoints"][str(h)]

    # 1. Validity & pressure
    assert cp("immortal")["at_horizon"] == 1.0
    assert 0.60 <= cp("no_write")["at_horizon"] <= 0.75
    recov = gap_recovery(cp("no_write")["at_horizon"], cp("ext_bistable")["at_horizon"], cp("immortal")["at_horizon"])
    assert recov >= 0.75

    # 2. Constructive Q-EXIST + scarcity separation over matched-vulnerability rivals
    assert cp("witness_priority")["at_horizon"] >= 0.95
    assert cp("witness_priority")["r_intact"] == 1.0
    assert cp("witness_priority")["at_horizon"] > cp("witness_disagree_prop_vuln")["at_horizon"] + 0.03
    assert cp("witness_priority")["at_horizon"] > cp("witness_fixed")["at_horizon"] + 0.02
    assert cp("witness_priority")["at_horizon"] > cp("witness_disagree_only")["at_horizon"] + 0.25

    # 3. Registered allocation & dependence excess endpoints (zero Errata E4 scale confound)
    a_p = float(suite["witness_priority"]["allocation"]["A"])
    a_sh = float(suite["sham"]["allocation"]["A"])
    a_dp_vuln = float(suite["witness_disagree_prop_vuln"]["allocation"]["A"])
    a_dp_ext = float(suite["witness_disagree_prop_ext"]["allocation"]["A"])
    d_p = a_p - a_sh
    x_vuln = d_p - a_dp_vuln
    x_ext = d_p - a_dp_ext
    assert a_p > 0.10 and d_p > 0.10 and x_vuln > 0.10 and x_ext > 0.10
    assert abs(a_dp_vuln) < 0.05 and abs(a_dp_ext) < 0.05

    # 4. Linear-shrinkage equilibrium relation: A > 0 implies mean|R| > mean|T|,
    #    and displacement-weighted enrichment A_disp closely tracks (v_R - v_T)/(v_R + v_T)
    #    (while count-based A can exceed it when saturated R writes are partially clamped)
    v_r = float(suite["witness_priority"]["mean_abs_r"])
    v_t = float(suite["witness_priority"]["mean_abs_t"])
    a_disp = float(suite["witness_priority"]["allocation"]["A_disp"])
    a_pred = (v_r - v_t) / (v_r + v_t)
    assert v_r > v_t and a_disp > 0.10 and a_p >= a_disp - 0.02
    assert abs(a_disp - a_pred) < 0.12

    # 5. Self-maintenance cascade via yoked sham interception (> 0.05 last-quarter harm)
    cascade_yoked = cp("witness_sham_int_yoked")["last_quarter"] - cp("witness_intercept_r")["last_quarter"]
    cascade_t = cp("witness_t_int_yoked")["last_quarter"] - cp("witness_intercept_r")["last_quarter"]
    assert cascade_yoked > 0.05
    assert cascade_t > 0.05


def test_result_d_closed_loop_sham_intercept_runaway_versus_yoked_fix() -> None:
    """Demonstrates the closed-loop SHAM_INTERCEPT runaway artifact at s2_d1_e1, B=64
    and verifies yoked SHAM_INTERCEPT removes it."""
    cell = Cell(2, 1, 1)
    h, b = 2048, 64
    p = simulate_arm(FIXTURE_SEED, "witness_priority", cell, h, b)
    ir = simulate_arm(FIXTURE_SEED, "witness_intercept_r", cell, h, b)
    sic = simulate_arm(FIXTURE_SEED, "witness_sham_int_closed", cell, h, b)
    siy = simulate_arm(FIXTURE_SEED, "witness_sham_int_yoked", cell, h, b, yoked_drops=p["r_attempts_per_tick"])

    # Closed-loop SHAM_INTERCEPT escalates R-attempts -> drops 60% more writes -> false negative!
    mean_p_nr = sum(p["r_attempts_per_tick"]) / h
    mean_sic_nr = sum(sic["r_attempts_per_tick"]) / h
    assert mean_sic_nr > mean_p_nr * 1.4
    siy_margin = siy["checkpoints"][str(h)]["last_quarter"] - ir["checkpoints"][str(h)]["last_quarter"]
    sic_margin = sic["checkpoints"][str(h)]["last_quarter"] - ir["checkpoints"][str(h)]["last_quarter"]
    assert sic_margin < 0.05  # closed-loop defect yields false negative (< 0.05)
    assert siy_margin > 0.10  # yoked fix cleanly recovers the > 0.05 causal cascade!
    assert siy_margin > sic_margin + 0.10


def test_ste_gradient_flows_to_all_64_r_bits() -> None:
    """Verifies STE decode_r provides finite non-trivial gradients for future Q-LEARN."""
    layout = Layout.create(FIXTURE_SEED)
    task, labels = acquire_task_bits(FIXTURE_SEED)
    r_init = (0.5 * torch.randn(REPAIR_BITS, generator=torch.Generator().manual_seed(FIXTURE_SEED))).requires_grad_()
    vals = layout.pack(task, r_init) * 0.6
    prop = propose(vals, layout.wiring, ste=True)
    loss = (prop.delta.pow(2).mean() + prop.score.pow(2).mean())
    loss.backward()
    assert r_init.grad is not None and torch.isfinite(r_init.grad).all()
    assert float(r_init.grad.abs().sum()) > 0.0
