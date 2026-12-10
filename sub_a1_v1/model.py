"""SUB-A1 bistable sign-coded substrate and 64-bit performing circuit graph.

Every learned parameter in BOTH T (256 task bits) and R (64 performing bits)
is represented as three live continuous traces in the uniform storage domain
[-DOMAIN_BOUND, +DOMAIN_BOUND], decoded by sign(mean_of_3). Zero protected
performing weights, zero host-computed repair targets, zero R/T bank labels,
and zero unused padding bits.
"""
from __future__ import annotations

from dataclasses import dataclass

import torch
from torch import Tensor

TASK_BITS = 256
MOD_SIZE = 16
TASK_MODULES = TASK_BITS // MOD_SIZE  # 16
REPAIR_MODULES = 4
REPAIR_BITS = REPAIR_MODULES * MOD_SIZE  # 64 (zero unused bits: 18+3+18+3+1+20+1)
MODULES = TASK_MODULES + REPAIR_MODULES  # 20
TOTAL_BITS = TASK_BITS + REPAIR_BITS  # 320
DESTINATIONS = 3 * TOTAL_BITS  # 960 (768 T = 80%, 192 R = 20%)

DOMAIN_BOUND = 4.0  # physics-set storage saturation [-M, +M] for both T and R
STEP_BOUND = 0.05  # candidate uniform write step bound |delta| <= 0.05
DEFAULT_BUDGET = 112

# Fixed uniform physics activation gains (content-blind, declared in boundary)
DELTA_INPUT_GAIN = 2.0
DELTA_OUTPUT_GAIN = 4.0
PRIORITY_BONUS_GAIN = 0.5


@dataclass(frozen=True)
class ProposeWiring:
    """Runtime wiring visible to ``propose``. Contains NO bank labels or repair mask."""

    r_addresses: Tensor  # shape [3 * REPAIR_BITS]: physical indices read as R operands
    peer1: Tensor        # shape [DESTINATIONS]: first triplet peer physical address
    peer2: Tensor        # shape [DESTINATIONS]: second triplet peer physical address
    dest_module: Tensor  # shape [DESTINATIONS]: randomly permuted module ID in 0..MODULES-1


@dataclass(frozen=True)
class Layout:
    """Complete seed layout. ``repair_mask`` and ``module_perm`` are evaluator-only."""

    logical_to_physical: Tensor
    peer1: Tensor
    peer2: Tensor
    repair_mask: Tensor
    module_perm: Tensor
    dest_module: Tensor

    @classmethod
    def create(cls, seed: int) -> Layout:
        gen = torch.Generator().manual_seed(seed)
        l2p = torch.randperm(DESTINATIONS, generator=gen)
        logical = torch.arange(DESTINATIONS).reshape(-1, 3)
        peer1 = torch.empty(DESTINATIONS, dtype=torch.long)
        peer2 = torch.empty_like(peer1)
        peer1[l2p] = l2p[logical.roll(-1, dims=1).flatten()]
        peer2[l2p] = l2p[logical.roll(-2, dims=1).flatten()]

        repair_mask = torch.zeros(DESTINATIONS, dtype=torch.bool)
        repair_mask[l2p[3 * TASK_BITS:]] = True

        # Uniformly random permutation over all G = 20 functional modules (no R/T label)
        module_perm = torch.randperm(MODULES, generator=gen)
        logical_module = torch.arange(TOTAL_BITS) // MOD_SIZE
        permuted_module = module_perm[logical_module]
        dest_module = torch.empty(DESTINATIONS, dtype=torch.long)
        dest_module[l2p] = permuted_module.repeat_interleave(3)
        return cls(l2p, peer1, peer2, repair_mask, module_perm, dest_module)

    @property
    def wiring(self) -> ProposeWiring:
        return ProposeWiring(
            r_addresses=self.logical_to_physical[3 * TASK_BITS:],
            peer1=self.peer1,
            peer2=self.peer2,
            dest_module=self.dest_module,
        )

    def pack(self, task: Tensor, repair: Tensor) -> Tensor:
        if task.shape != (TASK_BITS,) or repair.shape != (REPAIR_BITS,):
            raise ValueError("Wrong acquired parameter shapes")
        logical = torch.cat((task, repair)).repeat_interleave(3)
        out = torch.zeros_like(logical).scatter(0, self.logical_to_physical, logical)
        return out.clamp(-DOMAIN_BOUND, DOMAIN_BOUND)

    def logical(self, values: Tensor) -> Tensor:
        return values[..., self.logical_to_physical].reshape(*values.shape[:-1], TOTAL_BITS, 3)


@dataclass(frozen=True)
class Proposal:
    delta: Tensor
    score: Tensor


def task_logits(values: Tensor, layout: Layout) -> Tensor:
    t_vals = values[..., layout.logical_to_physical[: 3 * TASK_BITS]]
    return t_vals.reshape(*values.shape[:-1], TASK_BITS, 3).mean(dim=-1)


def task_accuracy(values: Tensor, layout: Layout, labels: Tensor) -> Tensor:
    logits = task_logits(values, layout)
    return ((logits > 0) == labels.bool()).float().mean(dim=-1)


def decode_r(values: Tensor, wiring: ProposeWiring, *, ste: bool = False) -> Tensor:
    """Decode all 64 live R bits via sign(mean_of_3). Returns 0 when mean == 0."""
    means = values[..., wiring.r_addresses].reshape(*values.shape[:-1], REPAIR_BITS, 3).mean(dim=-1)
    hard = torch.sign(means)
    if not ste:
        return hard
    soft = torch.tanh(means)
    return hard + (soft - soft.detach())


def propose(values: Tensor, wiring: ProposeWiring, *, ste: bool = False) -> Proposal:
    """Compute live repair delta and priority score using ONLY damaged live R bits.

    Bit map of the 64 decoded R bits (zero unused padding bits):
      0..17  (18 bits -> 9 paired ternary weights): W_d1 (3x3) delta input weights
      18..20 (3 binary bits):                       w_d2 (3,)  delta output weights
      21..38 (18 bits -> 9 paired ternary weights): W_s1 (3x3) damage sensor weights
      39..41 (3 binary bits):                       w_s2 (3,)  damage readout weights
      42     (1 binary bit):                        b_one      damage baseline bias
      43..62 (20 binary bits):                      p_mod      permuted module priority
      63     (1 binary bit):                        b_gain     module priority gate
    """
    if values.ndim != 1 or values.shape[0] != DESTINATIONS:
        raise ValueError(f"Expected 1D live values of length {DESTINATIONS}")
    rb = decode_r(values, wiring, ste=ste)
    w_d1 = (0.5 * (rb[0:18:2] + rb[1:18:2])).reshape(3, 3)
    w_d2 = rb[18:21]
    w_s1 = (0.5 * (rb[21:39:2] + rb[22:39:2])).reshape(3, 3)
    w_s2 = rb[39:42]
    b_one = rb[42]
    p_mod = rb[43:63]
    b_gain = rb[63]

    x = torch.stack((values, values[wiring.peer1], values[wiring.peer2]), dim=1) / DOMAIN_BOUND
    h_d = torch.tanh(DELTA_INPUT_GAIN * (x @ w_d1))
    delta = STEP_BOUND * torch.tanh(DELTA_OUTPUT_GAIN * (h_d @ w_d2))

    h_s = (x @ w_s1).abs()
    dmg = torch.relu(b_one + h_s @ w_s2)
    q = p_mod[wiring.dest_module]
    # Damage-gated module bonus: identically 0 whenever dmg == 0 for every q in {-1, 0, +1}
    bonus = torch.relu(dmg + q) - torch.relu(q)
    score = dmg + PRIORITY_BONUS_GAIN * torch.relu(b_gain) * bonus
    return Proposal(delta, score)


def select(score: Tensor, budget: int = DEFAULT_BUDGET) -> Tensor:
    if not 0 <= budget <= DESTINATIONS:
        raise ValueError("Write budget is outside destination range")
    indices = torch.argsort(score, dim=-1, descending=True, stable=True)[..., :budget]
    mask = torch.zeros_like(score)
    return mask.scatter(-1, indices, 1.0)


def write(
    values: Tensor,
    delta: Tensor,
    mask: Tensor,
    *,
    intercept: Tensor | None = None,
) -> tuple[Tensor, Tensor]:
    """Uniform content-blind write primitive with domain clamp [-DOMAIN_BOUND, +DOMAIN_BOUND].

    ``changed`` marks only destinations with nonzero effective mask whose value
    actually changed, preventing no-write clamping from counting as an accepted write.
    """
    if mask.shape != values.shape or delta.shape != values.shape:
        raise ValueError("Mask and delta shapes must match values")
    actual_mask = mask if intercept is None else mask * (~intercept).to(mask.dtype)
    proposed = (values + actual_mask * delta).clamp(-DOMAIN_BOUND, DOMAIN_BOUND)
    updated = torch.where(actual_mask != 0, proposed, values)
    changed = (actual_mask != 0) & (updated != values)
    return updated, changed


def ensure_finite(values: Tensor) -> None:
    if not torch.isfinite(values).all():
        raise RuntimeError("Nonfinite live state: invalid run")


__all__ = [
    "DEFAULT_BUDGET", "DELTA_INPUT_GAIN", "DELTA_OUTPUT_GAIN", "DESTINATIONS",
    "DOMAIN_BOUND", "MOD_SIZE", "MODULES", "PRIORITY_BONUS_GAIN", "REPAIR_BITS",
    "REPAIR_MODULES", "STEP_BOUND", "TASK_BITS", "TASK_MODULES", "TOTAL_BITS",
    "Layout", "Proposal", "ProposeWiring", "decode_r", "ensure_finite",
    "propose", "select", "task_accuracy", "task_logits", "write",
]
