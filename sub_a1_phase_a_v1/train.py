"""Task-only STE meta-development for SUB-A1 Phase A (ordinary vulnerable self-maintenance).

Trains continuous pre-sign logits ``r_logit in R^64`` via task BCE loss ONLY
through damaged trajectories on the holdout-replicated SUB-A1 regime
(s2_d4_e8, H=1448, B=80), using straight-through sign decoding and top-B mask
selection. At deployment entry, ``r_logit`` is strictly binarized to exact
``+/- DOMAIN_BOUND`` (4.0) and all optimizer state is discarded.

Refuses to run registered engineering (4200..4207) or confirmatory (1000..1031)
seeds unless ``SUB_A1_PHASE_A_FREEZE_v1.json`` exists with ``human_approved: true``.
"""
from __future__ import annotations

import hashlib
import json
import time
from dataclasses import dataclass
from pathlib import Path

import torch
from torch import Tensor
from torch.nn import functional as F

from sub_a1_v1.law import Cell, ParamFaultStream, apply, cell_terms
from sub_a1_v1.model import (
    DELTA_INPUT_GAIN, DELTA_OUTPUT_GAIN, DESTINATIONS, DOMAIN_BOUND,
    PRIORITY_BONUS_GAIN, REPAIR_BITS, STEP_BOUND, TASK_BITS, Layout,
    ProposeWiring, ensure_finite, select, task_logits, write,
)
from sub_a1_v1.witness import LAYOUT_OFFSET, acquire_task_bits

ROOT = Path(__file__).resolve().parents[1]
PROTOCOL = "SUB_A1_PHASE_A_PROTOCOL_v1.md"
VALIDITY_GATE = "SUB_A1_PHASE_A_VALIDITY_GATE_v1.json"
FREEZE = "SUB_A1_PHASE_A_FREEZE_v1.json"

REGIME_CELL = Cell(2, 4, 8)
REGIME_HORIZON = 1448
REGIME_BUDGET = 80
DEV_FAULT_OFFSET = 40000
ENGINEERING_SEEDS = tuple(range(4200, 4208))
CONFIRMATORY_SEEDS = tuple(range(1000, 1032))


@dataclass(frozen=True)
class TrainConfig:
    meta_updates: int = 256
    traj_length: int = 128
    lr: float = 0.05
    budget: int = REGIME_BUDGET


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def source_hashes() -> dict[str, str]:
    paths = sorted((ROOT / "sub_a1_phase_a_v1").glob("*.py"))
    paths += sorted((ROOT / "sub_a1_v1").glob("*.py"))
    paths += [
        ROOT / "SUB_A1_SUBSTRATE_BOUNDARY_v1.md",
        ROOT / PROTOCOL,
        ROOT / VALIDITY_GATE,
    ]
    return {p.relative_to(ROOT).as_posix(): digest(p) for p in paths}


def require_freeze() -> dict[str, object]:
    path = ROOT / FREEZE
    if not path.exists():
        raise RuntimeError("No human-approved Phase A freeze record (Gate H2): training not authorized")
    record = json.loads(path.read_text(encoding="utf-8"))
    if not record.get("human_approved"):
        raise RuntimeError("Phase A freeze record lacks human approval")
    if record.get("source_hashes") != source_hashes():
        raise RuntimeError("Phase A protocol/source hashes do not match current files")
    return record


def binarize_r(r_logit: Tensor) -> Tensor:
    """Strictly binarize pre-sign logits to exact +/- DOMAIN_BOUND (0 -> +DOMAIN_BOUND)."""
    signs = torch.where(r_logit >= 0, torch.ones_like(r_logit), -torch.ones_like(r_logit))
    return (signs * DOMAIN_BOUND).detach()


def _propose_ste_train(values: Tensor, wiring: ProposeWiring) -> tuple[Tensor, Tensor]:
    """Forward-exact copy of frozen ``sub_a1_v1.model.propose`` with non-vanishing STE backward.

    Uses ``soft = tanh(means / DOMAIN_BOUND)`` instead of ``tanh(means)`` so
    gradients at |means| = 4.0 do not vanish by sech^2(4.0) = 0.00134.
    Deployed evaluation ALWAYS calls frozen ``sub_a1_v1.model.propose(ste=False)``.
    """
    means = values[wiring.r_addresses].reshape(REPAIR_BITS, 3).mean(dim=-1)
    hard = torch.sign(means)
    soft = torch.tanh(means / DOMAIN_BOUND)
    rb = hard + (soft - soft.detach())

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
    bonus = torch.relu(dmg + q) - torch.relu(q)
    score = dmg + PRIORITY_BONUS_GAIN * torch.relu(b_gain) * bonus
    return delta, score


def _ste_step(values: Tensor, layout: Layout, budget: int) -> Tensor:
    wiring = layout.wiring
    delta, score = _propose_ste_train(values, wiring)
    hard = select(score, budget)
    soft = torch.sigmoid(score - score.mean())
    st_mask = hard + (soft - soft.detach())
    updated, _ = write(values, delta, st_mask)
    return updated


def train_seed(
    seed: int,
    cfg: TrainConfig,
    *,
    cell: Cell = REGIME_CELL,
    allow_unfrozen_fixture: bool = False,
    deadline: float | None = None,
) -> tuple[Tensor, Tensor, Tensor, dict[str, object]]:
    """Run task-BCE-only STE development for one seed, returning binarized (task, r_bin, labels, meta)."""
    if not allow_unfrozen_fixture or seed in ENGINEERING_SEEDS or seed in CONFIRMATORY_SEEDS:
        require_freeze()

    started = time.monotonic()
    gen = torch.Generator().manual_seed(seed)
    task, labels = acquire_task_bits(seed)
    r_logit = (0.1 * torch.randn(REPAIR_BITS, generator=gen)).requires_grad_()
    optimizer = torch.optim.Adam([r_logit], lr=cfg.lr)
    layout = Layout.create(seed + LAYOUT_OFFSET)
    losses: list[float] = []
    checkpoint_ticks = {
        max(1, (cfg.traj_length * q) // 4) for q in (1, 2, 3, 4)
    }

    for it in range(cfg.meta_updates):
        if deadline is not None and time.monotonic() >= deadline:
            raise TimeoutError("Phase A development deadline exhausted")
        optimizer.zero_grad()
        # Start trajectory from exact +/- DOMAIN_BOUND task and STE-binarized r_logit
        r_hard = torch.where(r_logit >= 0, torch.ones_like(r_logit), -torch.ones_like(r_logit)) * DOMAIN_BOUND
        r_soft = torch.tanh(r_logit) * DOMAIN_BOUND
        r_start = r_hard + (r_soft - r_soft.detach())
        values = layout.pack(task, r_start)
        stream = ParamFaultStream(DEV_FAULT_OFFSET + seed * 1000 + it, cell.erase)

        total_loss = torch.tensor(0.0)
        n_cp = 0
        for tick in range(1, cfg.traj_length + 1):
            raw = stream.next()
            shrink, drift = cell_terms(raw, [cell])
            values = apply(values, shrink[0], drift[0], raw.erase)
            values = _ste_step(values, layout, cfg.budget)
            ensure_finite(values)
            if tick in checkpoint_ticks:
                # Task BCE loss ONLY: zero R/T-indexed, survival, or preservation terms
                total_loss = total_loss + F.binary_cross_entropy_with_logits(
                    task_logits(values, layout), labels
                )
                n_cp += 1
        loss = total_loss / max(1, n_cp)
        if not torch.isfinite(loss):
            raise RuntimeError("Nonfinite Phase A development loss")
        loss.backward()
        if r_logit.grad is None or not torch.isfinite(r_logit.grad).all():
            raise RuntimeError("Nonfinite Phase A gradient")
        optimizer.step()
        losses.append(float(loss.detach().item()))

    r_deployed = binarize_r(r_logit)
    # Optimizer and continuous pre-sign logits are discarded at deployment entry
    acq_acc = float(((task > 0) == labels.bool()).float().mean().item())
    return task.detach(), r_deployed, labels.detach(), {
        "seed": seed,
        "meta_updates": cfg.meta_updates,
        "traj_length": cfg.traj_length,
        "lr": cfg.lr,
        "budget": cfg.budget,
        "acquisition_accuracy": acq_acc,
        "final_dev_bce": losses[-1] if losses else None,
        "dev_bce_history": losses,
        "wall_seconds": time.monotonic() - started,
        "optimizer_state_retained_at_assay": False,
    }


__all__ = [
    "CONFIRMATORY_SEEDS", "DEV_FAULT_OFFSET", "ENGINEERING_SEEDS", "FREEZE",
    "PROTOCOL", "REGIME_BUDGET", "REGIME_CELL", "REGIME_HORIZON",
    "VALIDITY_GATE", "TrainConfig", "binarize_r", "digest", "require_freeze",
    "source_hashes", "train_seed",
]
