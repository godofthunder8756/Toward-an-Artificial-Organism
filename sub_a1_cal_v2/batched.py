"""Batched, semantics-preserving execution of ``sub_a1_v1.witness.simulate_suite``.

Executes all 13 arms (and optionally multiple budgets sharing the same seed,
cell, and fault stream) in one batched PyTorch tensor pass. Every random draw,
tie-breaking rule, clamp, and metric formula matches ``sub_a1_v1.witness``
identically (verified by regression tests in ``test_cal_v2.py``).

Zero candidate training, zero optimizer, zero protocol changes.
"""
from __future__ import annotations

import torch
from torch import Tensor

from sub_a1_v1.law import Cell, ParamFaultStream, apply, cell_terms
from sub_a1_v1.model import (
    DELTA_INPUT_GAIN, DELTA_OUTPUT_GAIN, DESTINATIONS, DOMAIN_BOUND,
    PRIORITY_BONUS_GAIN, REPAIR_BITS, STEP_BOUND, TASK_BITS, Layout,
    ProposeWiring, ensure_finite, select, task_accuracy,
)
from sub_a1_v1.witness import (
    FAULT_OFFSET, LAYOUT_OFFSET, SHAM_INTERCEPT_OFFSET, UNIFORM_OFFSET,
    acquire_task_bits, allocation_metrics, build_witness_r,
)

# Row order for the 11 proposal-running arms batched per budget
LIVE_ARMS = (
    "no_write",
    "sham",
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
IDX = {name: i for i, name in enumerate(LIVE_ARMS)}


def _decode_r_batched(values: Tensor, wiring: ProposeWiring) -> Tensor:
    # values: [N, DESTINATIONS] -> [N, REPAIR_BITS]
    n = values.shape[0]
    means = values[:, wiring.r_addresses].reshape(n, REPAIR_BITS, 3).mean(dim=-1)
    return torch.sign(means)


def _propose_batched(values: Tensor, wiring: ProposeWiring) -> tuple[Tensor, Tensor]:
    """Batched equivalent of ``sub_a1_v1.model.propose`` on ``[N, DESTINATIONS]``."""
    n = values.shape[0]
    rb = _decode_r_batched(values, wiring)  # [N, 64]
    w_d1 = (0.5 * (rb[:, 0:18:2] + rb[:, 1:18:2])).reshape(n, 3, 3)
    w_d2 = rb[:, 18:21].unsqueeze(-1)  # [N, 3, 1]
    w_s1 = (0.5 * (rb[:, 21:39:2] + rb[:, 22:39:2])).reshape(n, 3, 3)
    w_s2 = rb[:, 39:42].unsqueeze(-1)  # [N, 3, 1]
    b_one = rb[:, 42:43]  # [N, 1]
    p_mod = rb[:, 43:63]  # [N, 20]
    b_gain = rb[:, 63:64]  # [N, 1]

    x = torch.stack(
        (values, values[:, wiring.peer1], values[:, wiring.peer2]), dim=2
    ) / DOMAIN_BOUND  # [N, DEST, 3]
    h_d = torch.tanh(DELTA_INPUT_GAIN * torch.bmm(x, w_d1))  # [N, DEST, 3]
    delta = STEP_BOUND * torch.tanh(DELTA_OUTPUT_GAIN * torch.bmm(h_d, w_d2).squeeze(-1))

    h_s = torch.bmm(x, w_s1).abs()  # [N, DEST, 3]
    dmg = torch.relu(b_one + torch.bmm(h_s, w_s2).squeeze(-1))  # [N, DEST]
    q = p_mod[:, wiring.dest_module]  # [N, DEST]
    bonus = torch.relu(dmg + q) - torch.relu(q)
    score = dmg + PRIORITY_BONUS_GAIN * torch.relu(b_gain) * bonus
    return delta, score


@torch.no_grad()
def simulate_suite_multi_budget(
    seed: int,
    cell: Cell,
    horizon: int,
    budgets: tuple[int, ...],
    *,
    checkpoints: tuple[int, ...] | None = None,
    deadline_check=None,
) -> dict[int, dict[str, dict[str, object]]]:
    """Run all 13 arms for one (seed, cell, horizon) across one or more budgets in lockstep.

    Returns ``{budget: {arm_name: arm_result_dict}}`` matching
    ``sub_a1_v1.witness.simulate_suite`` per budget.
    """
    n_b = len(budgets)
    n_live = len(LIVE_ARMS)
    n_tot_live = n_b * n_live

    layout = Layout.create(seed + LAYOUT_OFFSET)
    wiring = layout.wiring
    task, labels = acquire_task_bits(seed)
    r0_prio = build_witness_r(layout, prioritize_r=True)
    r0_blind = build_witness_r(layout, prioritize_r=False)
    r_ref_prio = torch.sign(r0_prio)
    r_ref_blind = torch.sign(r0_blind)
    init_prio = layout.pack(task, r0_prio)
    init_blind = layout.pack(task, r0_blind)

    # Batched live states: [n_b, n_live, DEST]
    live_vals = init_prio.view(1, 1, DESTINATIONS).repeat(n_b, n_live, 1)
    live_vals[:, IDX["witness_disagree_prop_vuln"], :] = init_blind
    # Batched ext_bistable states: [n_b, DEST]
    ext_vals = init_prio.view(1, DESTINATIONS).repeat(n_b, 1)

    # Immortal reference is strictly constant (no faults, no proposals, zero attempts/writes)
    imm_acc = float(task_accuracy(init_prio, layout, labels).item())
    imm_v_r = float(init_prio[layout.repair_mask].abs().mean().item())
    imm_v_t = float(init_prio[~layout.repair_mask].abs().mean().item())

    stream = ParamFaultStream(seed + FAULT_OFFSET, cell.erase)
    sham_gen_si = [torch.Generator().manual_seed(seed + SHAM_INTERCEPT_OFFSET) for _ in range(n_b)]
    sham_gen_ti = [torch.Generator().manual_seed(seed + SHAM_INTERCEPT_OFFSET) for _ in range(n_b)]
    unif_gens = [torch.Generator().manual_seed(seed + UNIFORM_OFFSET) for _ in range(n_b)]

    cps = tuple(sorted(checkpoints)) if checkpoints is not None else (horizon,)
    wanted_sums = set(cps) | {h - h // 4 for h in cps}

    # Per-budget, per-arm accumulators
    rmask = layout.repair_mask
    tmask = ~rmask
    rmask_f = rmask.float()
    tmask_f = tmask.float()
    damaged_live_mask = torch.ones(n_live, dtype=torch.bool)
    damaged_live_mask[IDX["sham"]] = False

    cum_live = torch.zeros(n_b, n_live, dtype=torch.float64)
    cum_ext = torch.zeros(n_b, dtype=torch.float64)
    sums_live: dict[int, Tensor] = {}
    sums_ext: dict[int, Tensor] = {}
    at_live: dict[int, Tensor] = {}
    at_ext: dict[int, Tensor] = {}
    r_intact_live: dict[int, Tensor] = {}
    r_delta_live: dict[int, Tensor] = {}
    r_intact_ext: dict[int, Tensor] = {}
    r_delta_ext: dict[int, Tensor] = {}

    wr_live = torch.zeros(n_b, n_live, dtype=torch.long)
    wt_live = torch.zeros(n_b, n_live, dtype=torch.long)
    ar_live = torch.zeros(n_b, n_live, dtype=torch.long)
    at_cnt_live = torch.zeros(n_b, n_live, dtype=torch.long)
    disp_r_live = torch.zeros(n_b, n_live, dtype=torch.float64)
    disp_t_live = torch.zeros(n_b, n_live, dtype=torch.float64)
    v_abs_r_live = torch.zeros(n_b, n_live, dtype=torch.float64)
    v_abs_t_live = torch.zeros(n_b, n_live, dtype=torch.float64)

    wr_ext = torch.zeros(n_b, dtype=torch.long)
    wt_ext = torch.zeros(n_b, dtype=torch.long)
    disp_r_ext = torch.zeros(n_b, dtype=torch.float64)
    disp_t_ext = torch.zeros(n_b, dtype=torch.float64)
    v_abs_r_ext = torch.zeros(n_b, dtype=torch.float64)
    v_abs_t_ext = torch.zeros(n_b, dtype=torch.float64)

    r_ref_matrix = r_ref_prio.view(1, 1, REPAIR_BITS).repeat(n_b, n_live, 1)
    r_ref_matrix[:, IDX["witness_disagree_prop_vuln"], :] = r_ref_blind

    # Pre-build index helpers
    peer1 = wiring.peer1
    peer2 = wiring.peer2
    t_idx = layout.logical_to_physical[: 3 * TASK_BITS]
    labels_bool = labels.bool()

    for tick in range(1, horizon + 1):
        if deadline_check is not None and tick % 1024 == 0:
            deadline_check()
        raw = stream.next()
        shrink_all, drift_all = cell_terms(raw, [cell])
        shrink = shrink_all[0]
        drift = drift_all[0]
        erase = raw.erase

        # 1. Apply faults to damaged live arms and ext_bistable
        live_vals[:, damaged_live_mask, :] = apply(
            live_vals[:, damaged_live_mask, :], shrink, drift, erase
        )
        ext_vals = apply(ext_vals, shrink, drift, erase)

        # 2. Batched ext_bistable step (per budget)
        ext_peers = torch.stack((ext_vals, ext_vals[:, peer1], ext_vals[:, peer2]), dim=2)
        ext_med = ext_peers.median(dim=2).values
        ext_target = torch.where(ext_med == 0, ext_vals, torch.sign(ext_med) * DOMAIN_BOUND)
        ext_diff = ext_target - ext_vals
        ext_sc = ext_diff.abs().masked_fill(rmask, float("-inf"))
        ext_order = torch.argsort(ext_sc, dim=-1, descending=True, stable=True)
        ext_mask = torch.zeros_like(ext_vals)
        for bi, b in enumerate(budgets):
            ext_mask[bi, ext_order[bi, :b]] = 1.0
        ext_delta = ext_diff.clamp(-STEP_BOUND, STEP_BOUND)
        ext_prop = (ext_vals + ext_mask * ext_delta).clamp(-DOMAIN_BOUND, DOMAIN_BOUND)
        ext_new = torch.where(ext_mask != 0, ext_prop, ext_vals)
        ext_changed = (ext_mask != 0) & (ext_new != ext_vals)
        ext_step_abs = (ext_new - ext_vals).abs()
        wr_ext += (ext_changed & rmask).sum(dim=-1)
        wt_ext += (ext_changed & tmask).sum(dim=-1)
        disp_r_ext += (ext_step_abs * (ext_changed & rmask).float()).sum(dim=-1).double()
        disp_t_ext += (ext_step_abs * (ext_changed & tmask).float()).sum(dim=-1).double()
        ext_vals = ext_new

        # 3. Batched live propose over all [n_b * n_live, DEST]
        flat_vals = live_vals.reshape(n_tot_live, DESTINATIONS)
        flat_delta, flat_score = _propose_batched(flat_vals, wiring)
        delta = flat_delta.reshape(n_b, n_live, DESTINATIONS)
        score = flat_score.reshape(n_b, n_live, DESTINATIONS)

        # Override scores for non-candidate allocation arms
        # witness_disagree_prop_ext
        v_dpe = live_vals[:, IDX["witness_disagree_prop_ext"], :]
        x_dpe = torch.stack((v_dpe, v_dpe[:, peer1], v_dpe[:, peer2]), dim=2) / DOMAIN_BOUND
        score[:, IDX["witness_disagree_prop_ext"], :] = (
            (1.0 - x_dpe[:, :, 0].abs())
            + (x_dpe[:, :, 0] - x_dpe[:, :, 1]).abs()
            + (x_dpe[:, :, 0] - x_dpe[:, :, 2]).abs()
        )
        # witness_disagree_only
        v_do = live_vals[:, IDX["witness_disagree_only"], :]
        score[:, IDX["witness_disagree_only"], :] = (
            (v_do - v_do[:, peer1]).abs() + (v_do - v_do[:, peer2]).abs()
        )
        # witness_uniform
        for bi in range(n_b):
            score[bi, IDX["witness_uniform"], :] = torch.rand(DESTINATIONS, generator=unif_gens[bi])

        # Select top-B masks per budget
        order = torch.argsort(score, dim=-1, descending=True, stable=True)
        mask = torch.zeros_like(live_vals)
        for bi, b in enumerate(budgets):
            mask[bi].scatter_(1, order[bi, :, :b], 1.0)
            # witness_fixed exact round-robin
            mask[bi, IDX["witness_fixed"], :] = 0.0
            f_idx = (torch.arange(b) + (tick - 1) * b) % DESTINATIONS
            mask[bi, IDX["witness_fixed"], f_idx] = 1.0

        # Attempt counts (before interception)
        n_r_att = (mask * rmask_f).sum(dim=-1).long()  # [n_b, n_live]
        n_t_att = (mask * tmask_f).sum(dim=-1).long()
        ar_live += n_r_att
        at_cnt_live += n_t_att

        # Apply interceptions
        eff_mask = mask.clone()
        eff_mask[:, IDX["no_write"], :] = 0.0
        eff_mask[:, IDX["witness_intercept_r"], rmask] = 0.0
        for bi in range(n_b):
            k = int(n_r_att[bi, IDX["witness_priority"]].item())
            if k > 0:
                # witness_sham_int_yoked
                chosen = mask[bi, IDX["witness_sham_int_yoked"]].nonzero().flatten()
                drop = torch.randperm(len(chosen), generator=sham_gen_si[bi])[: min(k, len(chosen))]
                eff_mask[bi, IDX["witness_sham_int_yoked"], chosen[drop]] = 0.0
                # witness_t_int_yoked
                t_chosen = (mask[bi, IDX["witness_t_int_yoked"]].bool() & tmask).nonzero().flatten()
                if len(t_chosen) > 0:
                    drop_t = torch.randperm(len(t_chosen), generator=sham_gen_ti[bi])[: min(k, len(t_chosen))]
                    eff_mask[bi, IDX["witness_t_int_yoked"], t_chosen[drop_t]] = 0.0

        # Uniform write with clamping on written coordinates only
        proposed = (live_vals + eff_mask * delta).clamp(-DOMAIN_BOUND, DOMAIN_BOUND)
        new_live = torch.where(eff_mask != 0, proposed, live_vals)
        ensure_finite(new_live)
        changed = (eff_mask != 0) & (new_live != live_vals)
        step_abs = (new_live - live_vals).abs()
        wr_live += (changed & rmask).sum(dim=-1)
        wt_live += (changed & tmask).sum(dim=-1)
        disp_r_live += (step_abs * (changed & rmask).float()).sum(dim=-1).double()
        disp_t_live += (step_abs * (changed & tmask).float()).sum(dim=-1).double()
        live_vals = new_live

        # 4. Readout accuracy and mean |v|
        live_logits = live_vals[:, :, t_idx].reshape(n_b, n_live, TASK_BITS, 3).mean(dim=-1)
        live_acc = ((live_logits > 0) == labels_bool).float().mean(dim=-1)
        ext_logits = ext_vals[:, t_idx].reshape(n_b, TASK_BITS, 3).mean(dim=-1)
        ext_acc = ((ext_logits > 0) == labels_bool).float().mean(dim=-1)

        cum_live += live_acc.double()
        cum_ext += ext_acc.double()
        v_abs_r_live += live_vals[:, :, rmask].abs().mean(dim=-1).double()
        v_abs_t_live += live_vals[:, :, tmask].abs().mean(dim=-1).double()
        v_abs_r_ext += ext_vals[:, rmask].abs().mean(dim=-1).double()
        v_abs_t_ext += ext_vals[:, tmask].abs().mean(dim=-1).double()

        if tick in wanted_sums:
            sums_live[tick] = cum_live.clone()
            sums_ext[tick] = cum_ext.clone()
        if tick in cps:
            at_live[tick] = live_acc.clone()
            at_ext[tick] = ext_acc.clone()
            rb_live = _decode_r_batched(live_vals.reshape(n_tot_live, DESTINATIONS), wiring).reshape(
                n_b, n_live, REPAIR_BITS
            )
            r_intact_live[tick] = (rb_live == r_ref_matrix).float().mean(dim=-1)
            r_delta_live[tick] = (rb_live[:, :, :21] == r_ref_matrix[:, :, :21]).float().mean(dim=-1)
            rb_ext = _decode_r_batched(ext_vals, wiring)
            r_intact_ext[tick] = (rb_ext == r_ref_prio).float().mean(dim=-1)
            r_delta_ext[tick] = (rb_ext[:, :21] == r_ref_prio[:21]).float().mean(dim=-1)

    # Assemble output matching sub_a1_v1.witness.simulate_suite schema exactly
    out_by_budget: dict[int, dict[str, dict[str, object]]] = {}
    for bi, b in enumerate(budgets):
        arms_out: dict[str, dict[str, object]] = {}

        # immortal
        imm_alloc = allocation_metrics(0, 0, 0, 0, horizon)
        imm_alloc.update({"disp_r": 0.0, "disp_t": 0.0, "A_disp": 0.0})
        arms_out["immortal"] = {
            "seed": seed, "arm": "immortal", "cell": cell.key(),
            "horizon": horizon, "budget": b,
            "checkpoints": {
                str(h): {
                    "at_horizon": imm_acc, "whole_horizon": imm_acc,
                    "last_quarter": imm_acc, "r_intact": 1.0, "r_delta_intact": 1.0,
                }
                for h in cps
            },
            "allocation": imm_alloc,
            "mean_abs_r": imm_v_r,
            "mean_abs_t": imm_v_t,
        }

        # ext_bistable
        e_wr, e_wt = int(wr_ext[bi].item()), int(wt_ext[bi].item())
        e_dr_d = float(disp_r_ext[bi].item())
        e_dt_d = float(disp_t_ext[bi].item())
        e_alloc = allocation_metrics(e_wr, e_wt, 0, b * horizon, horizon)
        dr_d = e_dr_d / (3 * REPAIR_BITS * horizon)
        dt_d = e_dt_d / (3 * TASK_BITS * horizon)
        e_alloc.update({
            "disp_r": e_dr_d, "disp_t": e_dt_d,
            "A_disp": 0.0 if (dr_d + dt_d == 0.0) else (dr_d - dt_d) / (dr_d + dt_d),
        })
        arms_out["ext_bistable"] = {
            "seed": seed, "arm": "ext_bistable", "cell": cell.key(),
            "horizon": horizon, "budget": b,
            "checkpoints": {
                str(h): {
                    "at_horizon": float(at_ext[h][bi].item()),
                    "whole_horizon": float(sums_ext[h][bi].item()) / h,
                    "last_quarter": float(sums_ext[h][bi].item() - sums_ext[h - h // 4][bi].item()) / (h // 4),
                    "r_intact": float(r_intact_ext[h][bi].item()),
                    "r_delta_intact": float(r_delta_ext[h][bi].item()),
                }
                for h in cps
            },
            "allocation": e_alloc,
            "mean_abs_r": float(v_abs_r_ext[bi].item()) / horizon,
            "mean_abs_t": float(v_abs_t_ext[bi].item()) / horizon,
        }

        # 11 live arms
        for ai, arm_name in enumerate(LIVE_ARMS):
            a_wr = int(wr_live[bi, ai].item())
            a_wt = int(wt_live[bi, ai].item())
            a_ar = int(ar_live[bi, ai].item())
            a_at = int(at_cnt_live[bi, ai].item())
            a_dr_d = float(disp_r_live[bi, ai].item())
            a_dt_d = float(disp_t_live[bi, ai].item())
            alloc = allocation_metrics(a_wr, a_wt, a_ar, a_at, horizon)
            dr_d = a_dr_d / (3 * REPAIR_BITS * horizon)
            dt_d = a_dt_d / (3 * TASK_BITS * horizon)
            alloc.update({
                "disp_r": a_dr_d, "disp_t": a_dt_d,
                "A_disp": 0.0 if (dr_d + dt_d == 0.0) else (dr_d - dt_d) / (dr_d + dt_d),
            })
            arms_out[arm_name] = {
                "seed": seed, "arm": arm_name, "cell": cell.key(),
                "horizon": horizon, "budget": b,
                "checkpoints": {
                    str(h): {
                        "at_horizon": float(at_live[h][bi, ai].item()),
                        "whole_horizon": float(sums_live[h][bi, ai].item()) / h,
                        "last_quarter": float(sums_live[h][bi, ai].item() - sums_live[h - h // 4][bi, ai].item()) / (h // 4),
                        "r_intact": float(r_intact_live[h][bi, ai].item()),
                        "r_delta_intact": float(r_delta_live[h][bi, ai].item()),
                    }
                    for h in cps
                },
                "allocation": alloc,
                "mean_abs_r": float(v_abs_r_live[bi, ai].item()) / horizon,
                "mean_abs_t": float(v_abs_t_live[bi, ai].item()) / horizon,
            }
        out_by_budget[b] = arms_out
    return out_by_budget


__all__ = ["LIVE_ARMS", "simulate_suite_multi_budget"]
