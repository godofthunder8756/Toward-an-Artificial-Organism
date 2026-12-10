"""Deployment evaluation and fresh-instance replay for SUB-A1 Phase A.

Evaluates a strictly binarized deployed 64-bit R circuit (|R_0| = |T_0| = 4.0,
zero optimizer state) across all registered Phase A arms with exact tick-level
trace hashing and yoked sham interception (removing closed-loop runaway).
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import torch
from torch import Tensor
from torch.nn import functional as F

from sub_a1_phase_a_v1.train import REGIME_BUDGET, REGIME_CELL, REGIME_HORIZON
from sub_a1_v1.law import Cell, ParamFaultStream, apply, cell_terms
from sub_a1_v1.model import (
    DESTINATIONS, DOMAIN_BOUND, REPAIR_BITS, TASK_BITS, Layout, decode_r,
    ensure_finite, propose, select, task_accuracy, task_logits, write,
)
from sub_a1_v1.witness import (
    FAULT_OFFSET, LAYOUT_OFFSET, SHAM_INTERCEPT_OFFSET, UNIFORM_OFFSET,
    allocation_metrics, ext_bistable_step, gap_recovery,
)

PHASE_A_ARMS = (
    "immortal",
    "no_write",
    "sham",
    "pressure",
    "r_intercept",
    "sham_int_yoked",
    "t_int_yoked",
    "disagree_prop_vuln",
    "disagree_prop_ext",
    "fixed",
    "uniform",
    "ext_bistable",
)


def _neutralize_module_priority(r_deployed: Tensor) -> Tensor:
    """Return copy of deployed R with its 20 module-priority bits p_mod set to -DOMAIN_BOUND."""
    out = r_deployed.clone()
    out[43:63] = -DOMAIN_BOUND
    return out


@torch.no_grad()
def evaluate_arm(
    seed: int,
    task: Tensor,
    r_deployed: Tensor,
    labels: Tensor,
    arm: str,
    *,
    cell: Cell = REGIME_CELL,
    horizon: int = REGIME_HORIZON,
    budget: int = REGIME_BUDGET,
    yoked_drops: list[int] | None = None,
    trace_path: Path | None = None,
) -> dict[str, object]:
    if arm not in PHASE_A_ARMS:
        raise ValueError(f"Unknown Phase A arm: {arm}")
    if not torch.all(task.abs() == DOMAIN_BOUND) or not torch.all(r_deployed.abs() == DOMAIN_BOUND):
        raise ValueError("Deployed task and R must be strictly binarized at exact +/- DOMAIN_BOUND")
    if arm in ("sham_int_yoked", "t_int_yoked") and (yoked_drops is None or len(yoked_drops) < horizon):
        raise ValueError(f"{arm} requires yoked_drops of length >= {horizon}")

    layout = Layout.create(seed + LAYOUT_OFFSET)
    wiring = layout.wiring
    r_use = _neutralize_module_priority(r_deployed) if arm == "disagree_prop_vuln" else r_deployed
    r_ref = torch.sign(r_use)
    values = layout.pack(task, r_use)

    stream = ParamFaultStream(seed + FAULT_OFFSET, cell.erase)
    sham_gen = torch.Generator().manual_seed(seed + SHAM_INTERCEPT_OFFSET)
    unif_gen = torch.Generator().manual_seed(seed + UNIFORM_OFFSET)

    rmask = layout.repair_mask
    tmask = ~rmask
    ones = torch.ones(DESTINATIONS, dtype=torch.bool)
    wr = wt = ar = at = 0
    disp_r = disp_t = 0.0
    r_att_hist: list[int] = []
    acc_hist: list[float] = []
    trace_hash = hashlib.sha256()
    handle = None if trace_path is None else trace_path.open("x", encoding="utf-8", newline="\n")

    try:
        for tick in range(1, horizon + 1):
            raw = stream.next()
            if arm not in ("immortal", "sham"):
                shrink, drift = cell_terms(raw, [cell])
                values = apply(values, shrink[0], drift[0], raw.erase)

            tick_wr = tick_wt = tick_ar = tick_at = 0
            tick_disp_r = tick_disp_t = 0.0
            if arm == "immortal":
                r_att_hist.append(0)
            elif arm == "ext_bistable":
                prev = values
                values, changed = ext_bistable_step(values, layout, budget)
                step_abs = (values - prev).abs()
                tick_wr = int((changed & rmask).sum().item())
                tick_wt = int((changed & tmask).sum().item())
                tick_disp_r = float(step_abs[changed & rmask].sum().item())
                tick_disp_t = float(step_abs[changed & tmask].sum().item())
                tick_at = budget
                r_att_hist.append(0)
            else:
                prop = propose(values, wiring)
                if arm == "disagree_prop_ext":
                    x = torch.stack((values, values[wiring.peer1], values[wiring.peer2]), dim=1) / DOMAIN_BOUND
                    sc = (1.0 - x[:, 0].abs()) + (x[:, 0] - x[:, 1]).abs() + (x[:, 0] - x[:, 2]).abs()
                    mask = select(sc, budget)
                elif arm == "fixed":
                    idx = (torch.arange(budget) + (tick - 1) * budget) % DESTINATIONS
                    mask = torch.zeros(DESTINATIONS)
                    mask[idx] = 1.0
                elif arm == "uniform":
                    mask = select(torch.rand(DESTINATIONS, generator=unif_gen), budget)
                else:
                    mask = select(prop.score, budget)

                tick_ar = int((mask * rmask.float()).sum().item())
                tick_at = int((mask * tmask.float()).sum().item())
                r_att_hist.append(tick_ar)

                intercept: Tensor | None = None
                if arm == "no_write":
                    intercept = ones
                elif arm == "r_intercept":
                    intercept = rmask
                elif arm == "sham_int_yoked":
                    intercept = torch.zeros(DESTINATIONS, dtype=torch.bool)
                    k = yoked_drops[tick - 1]
                    if k > 0:
                        chosen = mask.nonzero().flatten()
                        drop = torch.randperm(len(chosen), generator=sham_gen)[: min(k, len(chosen))]
                        intercept[chosen[drop]] = True
                elif arm == "t_int_yoked":
                    intercept = torch.zeros(DESTINATIONS, dtype=torch.bool)
                    k = yoked_drops[tick - 1]
                    if k > 0:
                        t_chosen = (mask.bool() & tmask).nonzero().flatten()
                        if len(t_chosen) > 0:
                            drop = torch.randperm(len(t_chosen), generator=sham_gen)[: min(k, len(t_chosen))]
                            intercept[t_chosen[drop]] = True

                prev = values
                values, changed = write(values, prop.delta, mask, intercept=intercept)
                ensure_finite(values)
                step_abs = (values - prev).abs()
                tick_wr = int((changed & rmask).sum().item())
                tick_wt = int((changed & tmask).sum().item())
                tick_disp_r = float(step_abs[changed & rmask].sum().item())
                tick_disp_t = float(step_abs[changed & tmask].sum().item())

            wr += tick_wr
            wt += tick_wt
            ar += tick_ar
            at += tick_at
            disp_r += tick_disp_r
            disp_t += tick_disp_t
            acc = float(task_accuracy(values, layout, labels).item())
            acc_hist.append(acc)

            row = {
                "tick": tick,
                "acc": acc,
                "writes_r": tick_wr,
                "writes_t": tick_wt,
                "attempts_r": tick_ar,
                "attempts_t": tick_at,
                "disp_r": tick_disp_r,
                "disp_t": tick_disp_t,
            }
            encoded = json.dumps(row, sort_keys=True, allow_nan=False) + "\n"
            trace_hash.update(encoded.encode("utf-8"))
            if handle is not None:
                handle.write(encoded)
    finally:
        if handle is not None:
            handle.close()

    alloc = allocation_metrics(wr, wt, ar, at, horizon)
    dr_d = disp_r / (3 * REPAIR_BITS * horizon)
    dt_d = disp_t / (3 * TASK_BITS * horizon)
    alloc["disp_r"] = disp_r
    alloc["disp_t"] = disp_t
    alloc["A_disp"] = 0.0 if (dr_d + dt_d == 0.0) else (dr_d - dt_d) / (dr_d + dt_d)
    r_intact = float((decode_r(values, wiring) == r_ref).float().mean().item())
    final_bce = float(F.binary_cross_entropy_with_logits(task_logits(values, layout), labels).item())
    q = horizon // 4
    return {
        "seed": seed,
        "arm": arm,
        "cell": cell.key(),
        "horizon": horizon,
        "budget": budget,
        "at_horizon": acc_hist[-1],
        "final_bce": final_bce,
        "whole_horizon": sum(acc_hist) / horizon,
        "last_quarter": sum(acc_hist[-q:]) / q,
        "r_intact": r_intact,
        "allocation": alloc,
        "trace_sha256": trace_hash.hexdigest(),
        "r_attempts_per_tick": r_att_hist,
    }


@torch.no_grad()
def deletion_control(seed: int, budget: int = REGIME_BUDGET) -> dict[str, bool]:
    layout = Layout.create(seed + LAYOUT_OFFSET)
    vals = torch.zeros(DESTINATIONS)
    for _ in range(16):
        prop = propose(vals, layout.wiring)
        vals, _ = write(vals, prop.delta, select(prop.score, budget))
    if vals.any():
        raise RuntimeError("Complete deletion unexpectedly reconstructed nonzero state")
    return {"zero_state_remains_zero": True}


@torch.no_grad()
def evaluate_seed_suite(
    seed: int,
    task: Tensor,
    r_deployed: Tensor,
    labels: Tensor,
    *,
    cell: Cell = REGIME_CELL,
    horizon: int = REGIME_HORIZON,
    budget: int = REGIME_BUDGET,
    trace_dir: Path | None = None,
) -> dict[str, object]:
    arms_out: dict[str, dict[str, object]] = {}
    p_trace = None if trace_dir is None else trace_dir / f"trace_{seed}_pressure.jsonl"
    primary = evaluate_arm(
        seed, task, r_deployed, labels, "pressure",
        cell=cell, horizon=horizon, budget=budget, trace_path=p_trace,
    )
    yoked = list(primary.pop("r_attempts_per_tick"))
    arms_out["pressure"] = primary

    for arm in PHASE_A_ARMS:
        if arm == "pressure":
            continue
        tp = None if trace_dir is None else trace_dir / f"trace_{seed}_{arm}.jsonl"
        res = evaluate_arm(
            seed, task, r_deployed, labels, arm,
            cell=cell, horizon=horizon, budget=budget,
            yoked_drops=yoked if "yoked" in arm else None,
            trace_path=tp,
        )
        res.pop("r_attempts_per_tick", None)
        arms_out[arm] = res

    nw = float(arms_out["no_write"]["at_horizon"])
    ext = float(arms_out["ext_bistable"]["at_horizon"])
    imm = float(arms_out["immortal"]["at_horizon"])
    return {
        "seed": seed,
        "arms": arms_out,
        "deletion_control": deletion_control(seed, budget),
        "ext_gap_recovery": gap_recovery(nw, ext, imm),
        "maintenance_use_whole": float(arms_out["pressure"]["whole_horizon"]) - float(arms_out["no_write"]["whole_horizon"]),
        "cascade_yoked_lq": float(arms_out["sham_int_yoked"]["last_quarter"]) - float(arms_out["r_intercept"]["last_quarter"]),
        "cascade_t_yoked_lq": float(arms_out["t_int_yoked"]["last_quarter"]) - float(arms_out["r_intercept"]["last_quarter"]),
        "allocation_D_descriptive": float(arms_out["pressure"]["allocation"]["A"]) - float(arms_out["sham"]["allocation"]["A"]),
    }


__all__ = ["PHASE_A_ARMS", "deletion_control", "evaluate_arm", "evaluate_seed_suite"]
