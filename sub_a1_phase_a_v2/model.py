"""SUB-A1 Phase A v2 minimal 21-bit vulnerable performing delta circuit + round-robin clock.

Drops the 43-bit discrete top-B score head that failed to acquire reliably in
Gate H2 v1 (SUB_A1_PHASE_A_RESULTS_v1.md). Every performing repair-value
coefficient (W_d1: 18 bits -> 9 ternary weights; w_d2: 3 binary bits; total 21
bits = 63 vulnerable traces = 7.58% of 831 destinations, zero unused padding
bits) remains 100% learned by task BCE alone, binarized at +/- 4.0, vulnerable,
and self-writable under a content-blind uniform round-robin write clock.
"""
from __future__ import annotations

from dataclasses import dataclass

import torch
from torch import Tensor

TASK_BITS = 256
REPAIR_BITS = 21  # 18 bits (W_d1 3x3 ternary) + 3 bits (w_d2 binary); zero padding
TOTAL_BITS = TASK_BITS + REPAIR_BITS  # 277
DESTINATIONS = 3 * TOTAL_BITS         # 831 (768 T = 92.42%, 63 R = 7.58%)

DOMAIN_BOUND = 4.0
STEP_BOUND = 0.05
REGIME_BUDGET = 80
REGIME_HORIZON = 1448
DELTA_INPUT_GAIN = 2.0
DELTA_OUTPUT_GAIN = 4.0


@dataclass(frozen=True)
class ProposeWiring:
    """Runtime wiring visible to ``propose_delta``. Omits repair_mask and labels by type."""

    r_addresses: Tensor
    peer1: Tensor
    peer2: Tensor


@dataclass(frozen=True)
class Layout:
    logical_to_physical: Tensor
    peer1: Tensor
    peer2: Tensor
    repair_mask: Tensor

    @classmethod
    def create(cls, seed: int) -> Layout:
        gen = torch.Generator().manual_seed(seed)
        l2p = torch.randperm(DESTINATIONS, generator=gen)
        logical = torch.arange(DESTINATIONS).reshape(-1, 3)
        peer1 = torch.empty(DESTINATIONS, dtype=torch.long)
        peer2 = torch.empty_like(peer1)
        peer1[l2p] = l2p[logical.roll(-1, dims=1).flatten()]
        peer2[l2p] = l2p[logical.roll(-2, dims=1).flatten()]
        rmask = torch.zeros(DESTINATIONS, dtype=torch.bool)
        rmask[l2p[3 * TASK_BITS:]] = True
        return cls(l2p, peer1, peer2, rmask)

    @property
    def wiring(self) -> ProposeWiring:
        return ProposeWiring(self.logical_to_physical[3 * TASK_BITS:], self.peer1, self.peer2)

    def pack(self, task: Tensor, repair: Tensor) -> Tensor:
        if task.shape != (TASK_BITS,) or repair.shape != (REPAIR_BITS,):
            raise ValueError("Wrong parameter shapes")
        logical = torch.cat((task, repair)).repeat_interleave(3)
        out = torch.zeros_like(logical).scatter(0, self.logical_to_physical, logical)
        return out.clamp(-DOMAIN_BOUND, DOMAIN_BOUND)


def task_logits(values: Tensor, layout: Layout) -> Tensor:
    t_vals = values[..., layout.logical_to_physical[: 3 * TASK_BITS]]
    return t_vals.reshape(*values.shape[:-1], TASK_BITS, 3).mean(dim=-1)


def task_accuracy(values: Tensor, layout: Layout, labels: Tensor) -> Tensor:
    return ((task_logits(values, layout) > 0) == labels.bool()).float().mean(dim=-1)


def decode_r(values: Tensor, wiring: ProposeWiring, *, ste: bool = False) -> Tensor:
    means = values[wiring.r_addresses].reshape(REPAIR_BITS, 3).mean(dim=-1)
    hard = torch.sign(means)
    if not ste:
        return hard
    soft = torch.tanh(means / DOMAIN_BOUND)
    return hard + (soft - soft.detach())


def propose_delta(values: Tensor, wiring: ProposeWiring, *, ste: bool = False) -> Tensor:
    """Compute bounded repair delta using ONLY live damaged 21-bit performing R."""
    rb = decode_r(values, wiring, ste=ste)
    w_d1 = (0.5 * (rb[0:18:2] + rb[1:18:2])).reshape(3, 3)
    w_d2 = rb[18:21]
    x = torch.stack((values, values[wiring.peer1], values[wiring.peer2]), dim=1) / DOMAIN_BOUND
    h_d = torch.tanh(DELTA_INPUT_GAIN * (x @ w_d1))
    return STEP_BOUND * torch.tanh(DELTA_OUTPUT_GAIN * (h_d @ w_d2))


def round_robin_mask(tick: int, budget: int = REGIME_BUDGET) -> Tensor:
    """Content-blind uniform round-robin write clock over all 831 destinations."""
    idx = (torch.arange(budget) + (tick - 1) * budget) % DESTINATIONS
    mask = torch.zeros(DESTINATIONS)
    mask[idx] = 1.0
    return mask


def write(
    values: Tensor,
    delta: Tensor,
    mask: Tensor,
    *,
    intercept: Tensor | None = None,
) -> tuple[Tensor, Tensor]:
    actual = mask if intercept is None else mask * (~intercept).to(mask.dtype)
    proposed = (values + actual * delta).clamp(-DOMAIN_BOUND, DOMAIN_BOUND)
    updated = torch.where(actual != 0, proposed, values)
    changed = (actual != 0) & (updated != values)
    return updated, changed


def ensure_finite(values: Tensor) -> None:
    if not torch.isfinite(values).all():
        raise RuntimeError("Nonfinite live state")


__all__ = [
    "DELTA_INPUT_GAIN", "DELTA_OUTPUT_GAIN", "DESTINATIONS", "DOMAIN_BOUND",
    "REGIME_BUDGET", "REGIME_HORIZON", "REPAIR_BITS", "STEP_BOUND", "TASK_BITS",
    "TOTAL_BITS", "Layout", "ProposeWiring", "decode_r", "ensure_finite",
    "propose_delta", "round_robin_mask", "task_accuracy", "task_logits", "write",
]
