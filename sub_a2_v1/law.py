"""Zero-shrinkage fault laws for SUB-A2 analytic reduction check.

Removes linear shrinkage (k_shrink = 0) completely so intact traces at +/- M
pay zero continuous maintenance tax. Supports three zero-shrinkage fault classes:
  1. ``erasure``: regional burst zeroing (v -> 0).
  2. ``regional_flip``: regional burst sign inversion (v -> -v).
  3. ``poisson_flip``: i.i.d. von Neumann per-destination sign inversion (v -> -v).
"""
from __future__ import annotations

from dataclasses import dataclass

import torch
from torch import Tensor

from sub_a1_v1.model import DESTINATIONS, DOMAIN_BOUND

REGIONS = 8


@dataclass(frozen=True)
class ZeroShrinkSpec:
    kind: str               # "erasure" | "regional_flip" | "poisson_flip"
    rate: float             # event_prob for regional, per-dest flip prob for poisson_flip
    frac: float = 0.0       # within-region affected fraction for regional modes
    drift_sd: float = 0.0   # optional additive zero-mean Gaussian drift


class ZeroShrinkStream:
    def __init__(self, seed: int, spec: ZeroShrinkSpec):
        if spec.kind not in ("erasure", "regional_flip", "poisson_flip"):
            raise ValueError(f"Unknown zero-shrinkage fault kind: {spec.kind}")
        self.spec = spec
        self.gen = torch.Generator().manual_seed(seed)
        self.regions = torch.arange(DESTINATIONS) % REGIONS

    def apply(self, values: Tensor) -> Tensor:
        """Apply one tick of zero-shrinkage damage to ``values`` of shape [..., DESTINATIONS]."""
        s = self.spec
        mask = torch.zeros(DESTINATIONS, dtype=torch.bool)
        if s.kind in ("erasure", "regional_flip"):
            if torch.rand((), generator=self.gen) < s.rate:
                reg = torch.randint(REGIONS, (), generator=self.gen)
                mask = (self.regions == reg) & (torch.rand(DESTINATIONS, generator=self.gen) < s.frac)
        else:
            mask = torch.rand(DESTINATIONS, generator=self.gen) < s.rate

        out = values
        if s.drift_sd > 0.0:
            drift = s.drift_sd * torch.randn(DESTINATIONS, generator=self.gen)
            out = (out + drift).clamp(-DOMAIN_BOUND, DOMAIN_BOUND)
        if mask.any():
            if s.kind == "erasure":
                out = torch.where(mask, 0.0, out)
            else:
                out = torch.where(mask, -out, out)
        return out


__all__ = ["REGIONS", "ZeroShrinkSpec", "ZeroShrinkStream"]
