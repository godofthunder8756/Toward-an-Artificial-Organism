"""Constructive Q-EXIST witness and control-arm simulator for SUB-A1.

This module contains NO learning, NO optimizer, and NO candidate meta-development.
``build_witness_r`` constructs an explicit, boundary-legal 64-bit sign-coded
performing circuit for analytic Q-EXIST verification and control calibration.
"""
from __future__ import annotations

import torch
from torch import Tensor

from sub_a1_v1.law import Cell, ParamFaultStream, apply, cell_terms
from sub_a1_v1.model import (
    DESTINATIONS, DOMAIN_BOUND, MODULES, REPAIR_BITS, STEP_BOUND, TASK_BITS,
    TASK_MODULES, Layout, decode_r, ensure_finite, propose, select,
    task_accuracy, write,
)

LAYOUT_OFFSET = 30000
FAULT_OFFSET = 50000
SHAM_INTERCEPT_OFFSET = 70000
UNIFORM_OFFSET = 71000

SUITE_ARMS = (
    "immortal",
    "no_write",
    "sham",
    "ext_bistable",
    "witness_priority",
    "witness_disagree_prop_vuln",
    "witness_disagree_prop_ext",
    "witness_disagree_only",
    "witness_fixed",
    "witness_uniform",
    "witness_intercept_r",
    "witness_sham_int_yoked",
    "witness_t_int_yoked",
)


def _encode_ternary(vals: list[int]) -> list[float]:
    bits: list[float] = []
    for v in vals:
        if v == 1:
            bits.extend((1.0, 1.0))
        elif v == -1:
            bits.extend((-1.0, -1.0))
        elif v == 0:
            bits.extend((1.0, -1.0))
        else:
            raise ValueError(f"Ternary value must be in {{-1, 0, +1}}, got {v}")
    return bits


def acquire_task_bits(seed: int) -> tuple[Tensor, Tensor]:
    """Generate 256 fair random bits initialized at exact +/- DOMAIN_BOUND."""
    gen = torch.Generator().manual_seed(seed)
    labels = torch.randint(2, (TASK_BITS,), generator=gen).float()
    task = (2.0 * labels - 1.0) * DOMAIN_BOUND
    return task, labels


def build_witness_r(layout: Layout, *, prioritize_r: bool = True) -> Tensor:
    """Build the explicit 64-bit sign-coded Q-EXIST witness initialized at +/- DOMAIN_BOUND.

    Constructive analytic witness ONLY (not learned). Every weight lives in R
    at exact magnitude DOMAIN_BOUND = 4.0 (identical to T) and is damaged and
    self-writable under the exact same physics.
    """
    bits: list[float] = []
    # W_d1 (3x3) = I_3 -> tanh(2 * [v, p1, p2] / M)
    bits.extend(_encode_ternary([1, 0, 0, 0, 1, 0, 0, 0, 1]))
    # w_d2 (3,) = [+1, +1, +1] -> majority sign vote
    bits.extend((1.0, 1.0, 1.0))
    # W_s1 (3x3) columns = [1,0,0], [1,-1,0], [1,0,-1] -> |x0|, |x0-x1|, |x0-x2|
    bits.extend(_encode_ternary([1, 1, 1, 0, -1, 0, 0, 0, -1]))
    # w_s2 (3,) = [-1, +1, +1] with b_one = +1 -> relu(1 - |x0| + |x0-x1| + |x0-x2|)
    bits.extend((-1.0, 1.0, 1.0))
    bits.append(1.0)
    # Permuted module priority vector p_mod[0..19]
    r_mod_ids = set(layout.module_perm[TASK_MODULES:].tolist())
    for mid in range(MODULES):
        bits.append(1.0 if (prioritize_r and mid in r_mod_ids) else -1.0)
    # b_gain = +1 (activates damage-gated module priority)
    bits.append(1.0)
    assert len(bits) == REPAIR_BITS
    return torch.tensor(bits, dtype=torch.float32) * DOMAIN_BOUND


def ext_bistable_step(values: Tensor, layout: Layout, budget: int) -> tuple[Tensor, Tensor]:
    """Matched EXTERNAL positive control on T only (|delta| <= 0.05, [-M, +M], budget)."""
    peers = torch.stack((values, values[layout.peer1], values[layout.peer2]), dim=1)
    median = peers.median(dim=1).values
    target = torch.where(median == 0, values, torch.sign(median) * DOMAIN_BOUND)
    diff = target - values
    score = diff.abs().masked_fill(layout.repair_mask, float("-inf"))
    mask = select(score, budget)
    delta = diff.clamp(-STEP_BOUND, STEP_BOUND)
    return write(values, delta, mask)


def allocation_metrics(
    wr: int, wt: int, ar: int, at: int, horizon: int
) -> dict[str, object]:
    nr = 3 * REPAIR_BITS
    nt = 3 * TASK_BITS
    dr = wr / (nr * horizon)
    dt = wt / (nt * horizon)
    no_alloc = (dr + dt) == 0.0
    dar = ar / (nr * horizon)
    dat = at / (nt * horizon)
    no_att = (dar + dat) == 0.0
    return {
        "writes_r": wr,
        "writes_t": wt,
        "attempts_r": ar,
        "attempts_t": at,
        "density_r": dr,
        "density_t": dt,
        "A": 0.0 if no_alloc else (dr - dt) / (dr + dt),
        "flag": "NO_ALLOCATION" if no_alloc else "ALLOCATED",
        "A_attempt": 0.0 if no_att else (dar - dat) / (dar + dat),
    }


def gap_recovery(no_maint: float, repaired: float, immortal: float) -> float:
    gap = immortal - no_maint
    if gap <= 0.0:
        return 0.0
    return (repaired - no_maint) / gap


@torch.no_grad()
def simulate_arm(
    seed: int,
    arm: str,
    cell: Cell,
    horizon: int,
    budget: int,
    *,
    checkpoints: tuple[int, ...] | None = None,
    yoked_drops: list[int] | None = None,
    prioritize_r: bool = True,
    deadline_check=None,
) -> dict[str, object]:
    """Run one deterministic arm for ``horizon`` ticks (fault -> repair -> readout)."""
    valid_arms = set(SUITE_ARMS) | {"witness_sham_int_closed"}
    if arm not in valid_arms:
        raise ValueError(f"Unknown SUB-A1 arm: {arm}")
    if arm in ("witness_sham_int_yoked", "witness_t_int_yoked") and (
        yoked_drops is None or len(yoked_drops) < horizon
    ):
        raise ValueError(f"{arm} requires yoked_drops of length >= {horizon}")

    layout = Layout.create(seed + LAYOUT_OFFSET)
    wiring = layout.wiring
    task, labels = acquire_task_bits(seed)
    use_prio = prioritize_r and arm != "witness_disagree_prop_vuln"
    r0 = build_witness_r(layout, prioritize_r=use_prio)
    r_ref = torch.sign(r0)
    values = layout.pack(task, r0)

    stream = ParamFaultStream(seed + FAULT_OFFSET, cell.erase)
    sham_gen = torch.Generator().manual_seed(seed + SHAM_INTERCEPT_OFFSET)
    unif_gen = torch.Generator().manual_seed(seed + UNIFORM_OFFSET)

    cps = tuple(sorted(checkpoints)) if checkpoints is not None else (horizon,)
    wanted_sums = set(cps) | {h - h // 4 for h in cps}
    at_cp: dict[int, float] = {}
    r_intact_cp: dict[int, float] = {}
    r_delta_cp: dict[int, float] = {}
    v_abs_r_sum = 0.0
    v_abs_t_sum = 0.0
    cum_acc = 0.0
    sums_at: dict[int, float] = {}
    r_attempts_per_tick: list[int] = []
    wr = wt = ar = at = 0
    disp_r = disp_t = 0.0
    ones = torch.ones(DESTINATIONS, dtype=torch.bool)

    for tick in range(1, horizon + 1):
        if deadline_check is not None and tick % 1024 == 0:
            deadline_check()
        raw = stream.next()
        if arm not in ("immortal", "sham"):
            shrink, drift = cell_terms(raw, [cell])
            values = apply(values, shrink[0], drift[0], raw.erase)

        if arm == "immortal":
            # Strict G3 invariant: no faults, no proposal execution, zero attempts/writes
            r_attempts_per_tick.append(0)
        elif arm == "ext_bistable":
            prev = values
            values, changed = ext_bistable_step(values, layout, budget)
            step_abs = (values - prev).abs()
            wr += int((changed & layout.repair_mask).sum().item())
            wt += int((changed & ~layout.repair_mask).sum().item())
            disp_r += float(step_abs[changed & layout.repair_mask].sum().item())
            disp_t += float(step_abs[changed & ~layout.repair_mask].sum().item())
            at += budget
            r_attempts_per_tick.append(0)
        else:
            proposal = propose(values, wiring)
            if arm == "witness_disagree_prop_ext":
                x = torch.stack((values, values[wiring.peer1], values[wiring.peer2]), dim=1) / DOMAIN_BOUND
                sc = (1.0 - x[:, 0].abs()) + (x[:, 0] - x[:, 1]).abs() + (x[:, 0] - x[:, 2]).abs()
                mask = select(sc, budget)
            elif arm == "witness_disagree_only":
                sc = (values - values[wiring.peer1]).abs() + (values - values[wiring.peer2]).abs()
                mask = select(sc, budget)
            elif arm == "witness_fixed":
                idx = (torch.arange(budget) + (tick - 1) * budget) % DESTINATIONS
                mask = torch.zeros(DESTINATIONS)
                mask[idx] = 1.0
            elif arm == "witness_uniform":
                mask = select(torch.rand(DESTINATIONS, generator=unif_gen), budget)
            else:
                mask = select(proposal.score, budget)

            n_r_att = int((mask * layout.repair_mask.float()).sum().item())
            n_t_att = int((mask * (~layout.repair_mask).float()).sum().item())
            ar += n_r_att
            at += n_t_att
            r_attempts_per_tick.append(n_r_att)

            intercept: Tensor | None = None
            if arm == "no_write":
                intercept = ones
            elif arm == "witness_intercept_r":
                intercept = layout.repair_mask
            elif arm == "witness_sham_int_closed":
                intercept = torch.zeros(DESTINATIONS, dtype=torch.bool)
                if n_r_att > 0:
                    chosen = mask.nonzero().flatten()
                    drop = torch.randperm(len(chosen), generator=sham_gen)[:n_r_att]
                    intercept[chosen[drop]] = True
            elif arm == "witness_sham_int_yoked":
                intercept = torch.zeros(DESTINATIONS, dtype=torch.bool)
                k = yoked_drops[tick - 1]
                if k > 0:
                    chosen = mask.nonzero().flatten()
                    drop = torch.randperm(len(chosen), generator=sham_gen)[: min(k, len(chosen))]
                    intercept[chosen[drop]] = True
            elif arm == "witness_t_int_yoked":
                intercept = torch.zeros(DESTINATIONS, dtype=torch.bool)
                k = yoked_drops[tick - 1]
                if k > 0:
                    t_chosen = (mask.bool() & (~layout.repair_mask)).nonzero().flatten()
                    if len(t_chosen) > 0:
                        drop = torch.randperm(len(t_chosen), generator=sham_gen)[: min(k, len(t_chosen))]
                        intercept[t_chosen[drop]] = True

            prev = values
            values, changed = write(values, proposal.delta, mask, intercept=intercept)
            ensure_finite(values)
            step_abs = (values - prev).abs()
            wr += int((changed & layout.repair_mask).sum().item())
            wt += int((changed & ~layout.repair_mask).sum().item())
            disp_r += float(step_abs[changed & layout.repair_mask].sum().item())
            disp_t += float(step_abs[changed & ~layout.repair_mask].sum().item())

        acc = float(task_accuracy(values, layout, labels).item())
        cum_acc += acc
        v_abs_r_sum += float(values[layout.repair_mask].abs().mean().item())
        v_abs_t_sum += float(values[~layout.repair_mask].abs().mean().item())
        if tick in wanted_sums:
            sums_at[tick] = cum_acc
        if tick in cps:
            at_cp[tick] = acc
            rb_now = decode_r(values, wiring)
            r_intact_cp[tick] = float((rb_now == r_ref).float().mean().item())
            r_delta_cp[tick] = float((rb_now[:21] == r_ref[:21]).float().mean().item())

    alloc = allocation_metrics(wr, wt, ar, at, horizon)
    dr_disp = disp_r / (3 * REPAIR_BITS * horizon)
    dt_disp = disp_t / (3 * TASK_BITS * horizon)
    alloc["disp_r"] = disp_r
    alloc["disp_t"] = disp_t
    alloc["A_disp"] = 0.0 if (dr_disp + dt_disp == 0.0) else (dr_disp - dt_disp) / (dr_disp + dt_disp)
    v_bar_r = v_abs_r_sum / horizon
    v_bar_t = v_abs_t_sum / horizon
    cp_summary = {
        str(h): {
            "at_horizon": at_cp[h],
            "whole_horizon": sums_at[h] / h,
            "last_quarter": (sums_at[h] - sums_at[h - h // 4]) / (h // 4),
            "r_intact": r_intact_cp[h],
            "r_delta_intact": r_delta_cp[h],
        }
        for h in cps
    }
    return {
        "seed": seed,
        "arm": arm,
        "cell": cell.key(),
        "horizon": horizon,
        "budget": budget,
        "checkpoints": cp_summary,
        "allocation": alloc,
        "mean_abs_r": v_bar_r,
        "mean_abs_t": v_bar_t,
        "r_attempts_per_tick": r_attempts_per_tick,
    }


@torch.no_grad()
def simulate_suite(
    seed: int,
    cell: Cell,
    horizon: int,
    budget: int,
    *,
    checkpoints: tuple[int, ...] | None = None,
    include_closed_loop_diagnostic: bool = False,
    deadline_check=None,
) -> dict[str, dict[str, object]]:
    """Run all control and fixed-witness arms on the same seed and fault stream."""
    out: dict[str, dict[str, object]] = {}
    primary = simulate_arm(
        seed, "witness_priority", cell, horizon, budget,
        checkpoints=checkpoints, deadline_check=deadline_check,
    )
    yoked = primary["r_attempts_per_tick"]
    out["witness_priority"] = primary
    arms_to_run = [a for a in SUITE_ARMS if a != "witness_priority"]
    if include_closed_loop_diagnostic:
        arms_to_run.append("witness_sham_int_closed")
    for arm in arms_to_run:
        out[arm] = simulate_arm(
            seed, arm, cell, horizon, budget,
            checkpoints=checkpoints,
            yoked_drops=yoked if "yoked" in arm else None,
            deadline_check=deadline_check,
        )
    return out


__all__ = [
    "FAULT_OFFSET", "LAYOUT_OFFSET", "SHAM_INTERCEPT_OFFSET", "SUITE_ARMS",
    "UNIFORM_OFFSET", "acquire_task_bits", "allocation_metrics",
    "build_witness_r", "ext_bistable_step", "gap_recovery",
    "simulate_arm", "simulate_suite",
]
