"""Parameterized SUB-A1 fault law (A0 law over 960 destinations + domain clamp).

Same 8 physical regions, hidden modes {1, 4, 16}, switch probability 1/200,
base shrinkage 0.0002, base drift 0.002, and erase probability erase/2000 as
SUB-A0. Storage domain clamping to [-DOMAIN_BOUND, +DOMAIN_BOUND] is applied
inside ``apply`` as part of uniform physical storage dynamics.
"""
from __future__ import annotations

from dataclasses import dataclass

import torch
from torch import Tensor

from sub_a1_v1.model import DESTINATIONS, DOMAIN_BOUND

MODES = (1.0, 4.0, 16.0)
REGIONS = 8
SWITCH_PROBABILITY = 1 / 200
BASE_SHRINK = 0.0002
BASE_DRIFT = 0.002
BASE_ERASE_DENOMINATOR = 2000
ERASE_FRACTION = 0.1


@dataclass(frozen=True)
class Cell:
    shrink: int = 1
    drift: int = 1
    erase: int = 1

    def key(self) -> str:
        return f"s{self.shrink}_d{self.drift}_e{self.erase}"


@dataclass(frozen=True)
class RawFault:
    scale: Tensor
    unit_drift: Tensor
    erase: Tensor
    entered_high: Tensor
    erase_event: bool


class ParamFaultStream:
    def __init__(self, seed: int, erase: int = 1):
        if erase < 1:
            raise ValueError("Erase multiplier must be >= 1")
        self.erase_probability = erase / BASE_ERASE_DENOMINATOR
        self.gen = torch.Generator().manual_seed(seed)
        self.mode = torch.tensor(MODES)[torch.randint(3, (REGIONS,), generator=self.gen)]
        self.regions = torch.arange(DESTINATIONS) % REGIONS

    def next(self) -> RawFault:
        switches = torch.rand(REGIONS, generator=self.gen) < SWITCH_PROBABILITY
        choices = torch.tensor(MODES)[torch.randint(3, (REGIONS,), generator=self.gen)]
        entered_high = switches & (choices == 16.0) & (self.mode != 16.0)
        self.mode = torch.where(switches, choices, self.mode)
        scale = self.mode[self.regions]
        erase = torch.zeros(DESTINATIONS, dtype=torch.bool)
        event = False
        if torch.rand((), generator=self.gen) < self.erase_probability:
            event = True
            region = torch.randint(REGIONS, (), generator=self.gen)
            erase = (self.regions == region) & (
                torch.rand(DESTINATIONS, generator=self.gen) < ERASE_FRACTION
            )
        unit_drift = torch.randn(DESTINATIONS, generator=self.gen)
        return RawFault(scale, unit_drift, erase, entered_high, event)


def cell_terms(raw: RawFault, cells: list[Cell]) -> tuple[Tensor, Tensor]:
    shrink = torch.stack([(BASE_SHRINK * c.shrink) * raw.scale for c in cells])
    drift = torch.stack([(BASE_DRIFT * c.drift) * raw.scale * raw.unit_drift for c in cells])
    return shrink, drift


def apply(values: Tensor, shrink: Tensor, drift: Tensor, erase: Tensor) -> Tensor:
    """Apply shrinkage, drift, erasure, and uniform physical domain clamping."""
    damaged = torch.where(erase, 0.0, values * (1.0 - shrink) + drift)
    return damaged.clamp(-DOMAIN_BOUND, DOMAIN_BOUND)


__all__ = [
    "BASE_DRIFT", "BASE_ERASE_DENOMINATOR", "BASE_SHRINK", "ERASE_FRACTION",
    "MODES", "REGIONS", "SWITCH_PROBABILITY", "Cell", "ParamFaultStream",
    "RawFault", "apply", "cell_terms",
]
