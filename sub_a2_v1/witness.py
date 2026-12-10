"""SUB-A2 clean-discrepancy batched witness runner under zero-shrinkage faults.

Uses the exact 64-bit sign-coded SUB-A1 layout and witness (zero protected
weights, zero R/T labels) with clean live-majority discrepancy
``err = relu(b_one) * relu(|maj - x0| - 0.01)`` so intact peers of a flipped
trace score 0 (eliminating intact-peer budget waste).
"""
from __future__ import annotations

import torch
from torch import Tensor

from sub_a1_cal_v2.batched import _decode_r_batched
from sub_a1_v1.model import (
    DELTA_INPUT_GAIN, DELTA_OUTPUT_GAIN, DESTINATIONS, DOMAIN_BOUND,
    REPAIR_BITS, STEP_BOUND, TASK_BITS, Layout, ProposeWiring,
)
from sub_a1_v1.witness import (
    FAULT_OFFSET, LAYOUT_OFFSET, SHAM_INTERCEPT_OFFSET,
    acquire_task_bits, build_witness_r,
)
from sub_a2_v1.law import ZeroShrinkSpec, ZeroShrinkStream

ARMS = (
    "no_write",
    "witness_priority",
    "witness_disagree_prop_vuln",
    "witness_disagree_prop_ext",
    "witness_fixed",
    "witness_intercept_r",
    "witness_sham_int_yoked",
    "witness_t_int_yoked",
)


def propose_clean_discrepancy(
    values: Tensor, wiring: ProposeWiring, *, bonus_gain: float = 4.0
) -> tuple[Tensor, Tensor, Tensor]:
    """Compute (delta, score, err) on [N, DESTINATIONS] using live R bits only.

    ``err`` is 0 on both intact traces and intact peers of a flipped trace, and
    0 on complete deletion (values == 0 => b_one == 0, maj == 0).
    """
    n = values.shape[0]
    rb = _decode_r_batched(values, wiring)
    w_d1 = (0.5 * (rb[:, 0:18:2] + rb[:, 1:18:2])).reshape(n, 3, 3)
    w_d2 = rb[:, 18:21].unsqueeze(-1)
    b_one = rb[:, 42:43]
    p_mod = rb[:, 43:63]
    b_gain = rb[:, 63:64]

    x = torch.stack((values, values[:, wiring.peer1], values[:, wiring.peer2]), dim=2) / DOMAIN_BOUND
    h_d = torch.tanh(DELTA_INPUT_GAIN * torch.bmm(x, w_d1))
    maj = torch.tanh(DELTA_OUTPUT_GAIN * torch.bmm(h_d, w_d2).squeeze(-1))
    delta = STEP_BOUND * maj
    err = torch.relu(b_one) * torch.relu((maj - x[:, :, 0]).abs() - 0.01)
    g_err = err - torch.relu(err - 1.0)  # min(err, 1.0)
    q = p_mod[:, wiring.dest_module]
    bonus = torch.relu(g_err + q) - torch.relu(q)
    score = err + bonus_gain * torch.relu(b_gain) * bonus
    return delta, score, err


@torch.no_grad()
def simulate_zero_shrink(
    seed: int,
    spec: ZeroShrinkSpec,
    horizon: int,
    budget: int,
    *,
    bonus_gain: float = 4.0,
) -> dict[str, object]:
    layout = Layout.create(seed + LAYOUT_OFFSET)
    wiring = layout.wiring
    task, labels = acquire_task_bits(seed)
    r0_p = build_witness_r(layout, prioritize_r=True)
    r0_b = build_witness_r(layout, prioritize_r=False)
    r_ref_p, r_ref_b = torch.sign(r0_p), torch.sign(r0_b)
    init_p, init_b = layout.pack(task, r0_p), layout.pack(task, r0_b)

    n_arms = len(ARMS)
    vals = init_p.unsqueeze(0).repeat(n_arms, 1)
    vals[2] = init_b
    ext_vals = init_p.clone()

    stream = ZeroShrinkStream(seed + FAULT_OFFSET, spec)
    sham_si = torch.Generator().manual_seed(seed + SHAM_INTERCEPT_OFFSET)
    sham_ti = torch.Generator().manual_seed(seed + SHAM_INTERCEPT_OFFSET)
    rmask = layout.repair_mask
    tmask = ~rmask
    peer1, peer2 = wiring.peer1, wiring.peer2
    t_idx = layout.logical_to_physical[: 3 * TASK_BITS]
    labels_bool = labels.bool()

    wr = torch.zeros(n_arms, dtype=torch.long)
    wt = torch.zeros(n_arms, dtype=torch.long)
    lq_sum = torch.zeros(n_arms, dtype=torch.float64)
    lq_start = horizon - horizon // 4

    for tick in range(1, horizon + 1):
        stacked = torch.cat((vals, ext_vals.unsqueeze(0)), dim=0)
        stacked = stream.apply(stacked)
        vals = stacked[:n_arms]
        ext_vals = stacked[n_arms]

        # Matched EXTERNAL bistable on T
        ep = torch.stack((ext_vals, ext_vals[peer1], ext_vals[peer2]), dim=1)
        em = ep.median(dim=1).values
        et = torch.where(em == 0, ext_vals, torch.sign(em) * DOMAIN_BOUND)
        ed = et - ext_vals
        esc = ed.abs().masked_fill(rmask, float("-inf"))
        eidx = torch.argsort(esc, descending=True, stable=True)[:budget]
        emask = torch.zeros(DESTINATIONS)
        emask[eidx] = 1.0
        ext_prop = (ext_vals + emask * ed.clamp(-STEP_BOUND, STEP_BOUND)).clamp(-DOMAIN_BOUND, DOMAIN_BOUND)
        ext_vals = torch.where(emask != 0, ext_prop, ext_vals)

        delta, score, _ = propose_clean_discrepancy(vals, wiring, bonus_gain=bonus_gain)
        # External bank-blind target-discrepancy allocator (arm 3)
        p3 = torch.stack((vals[3], vals[3, peer1], vals[3, peer2]), dim=1)
        m3 = p3.median(dim=1).values
        t3 = torch.where(m3 == 0, vals[3], torch.sign(m3) * DOMAIN_BOUND)
        score[3] = (t3 - vals[3]).abs()

        order = torch.argsort(score, dim=-1, descending=True, stable=True)
        mask = torch.zeros_like(vals).scatter_(1, order[:, :budget], 1.0)
        mask[4] = 0.0
        mask[4, (torch.arange(budget) + (tick - 1) * budget) % DESTINATIONS] = 1.0

        eff = mask.clone()
        eff[0] = 0.0
        eff[5, rmask] = 0.0
        k = int(((mask[1] != 0) & (score[1] > 0) & rmask).sum().item())
        if k > 0:
            ch = mask[6].nonzero().flatten()
            eff[6, ch[torch.randperm(len(ch), generator=sham_si)[: min(k, len(ch))]]] = 0.0
            tch = (mask[7].bool() & tmask).nonzero().flatten()
            if len(tch) > 0:
                eff[7, tch[torch.randperm(len(tch), generator=sham_ti)[: min(k, len(tch))]]] = 0.0

        prop_v = (vals + eff * delta).clamp(-DOMAIN_BOUND, DOMAIN_BOUND)
        new_v = torch.where(eff != 0, prop_v, vals)
        changed = (eff != 0) & (new_v != vals)
        wr += (changed & rmask).sum(dim=-1)
        wt += (changed & tmask).sum(dim=-1)
        vals = new_v

        if tick > lq_start:
            logits = vals[:, t_idx].reshape(n_arms, TASK_BITS, 3).mean(dim=-1)
            lq_sum += ((logits > 0) == labels_bool).float().mean(dim=-1).double()

    logits = vals[:, t_idx].reshape(n_arms, TASK_BITS, 3).mean(dim=-1)
    at_acc = ((logits > 0) == labels_bool).float().mean(dim=-1)
    ext_at = float((((ext_vals[t_idx].reshape(TASK_BITS, 3).mean(dim=-1)) > 0) == labels_bool).float().mean().item())
    rb = _decode_r_batched(vals, wiring)
    r_int = [float((rb[i] == (r_ref_b if i == 2 else r_ref_p)).float().mean().item()) for i in range(n_arms)]

    arms_out: dict[str, dict[str, float]] = {}
    for i, name in enumerate(ARMS):
        dr = int(wr[i]) / (3 * REPAIR_BITS * horizon)
        dt = int(wt[i]) / (3 * TASK_BITS * horizon)
        arms_out[name] = {
            "at_horizon": float(at_acc[i].item()),
            "last_quarter": float((lq_sum[i] / (horizon // 4)).item()),
            "r_intact": r_int[i],
            "A": 0.0 if (dr + dt == 0.0) else (dr - dt) / (dr + dt),
        }
    return {
        "seed": seed,
        "spec": spec.__dict__,
        "horizon": horizon,
        "budget": budget,
        "ext_bistable_at_horizon": ext_at,
        "arms": arms_out,
    }


__all__ = ["ARMS", "propose_clean_discrepancy", "simulate_zero_shrink"]
