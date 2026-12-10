"""Parameterized A0/A1 fault law over 831 destinations for SUB-A1 Phase A v2."""
from __future__ import annotations

from dataclasses import dataclass

import torch
from torch import Tensor

from sub_a1_phase_a_v2.model import DESTINATIONS, DOMAIN_BOUND

MODES = (1.0, 4.0, 16.0)
REGIONS = 8
SWITCH_PROBABILITY = 1 / 200
BASE_SHRINK = 0.0002
BASE_DRIFT = 0.002
BASE_ERASE_DENOMINATOR = 2000
ERASE_FRACTION = 0.1


@dataclass(frozen=True)
class Cell:
    shrink: int = 2
    drift: int = 4
    erase: int = 8

    def key(self) -> str:
        return f"s{self.shrink}_d{self.drift}_e{self.erase}"


@dataclass(frozen=True)
class RawFault:
    shrink: Tensor
    drift: Tensor
    erase: Tensor


class FaultStream:
    def __init__(self, seed: int, cell: Cell):
        self.cell = cell
        self.erase_prob = cell.erase / BASE_ERASE_DENOMINATOR
        self.gen = torch.Generator().manual_seed(seed)
        self.mode = torch.tensor(MODES)[torch.randint(3, (REGIONS,), generator=self.gen)]
        self.regions = torch.arange(DESTINATIONS) % REGIONS

    def next(self) -> RawFault:
        switches = torch.rand(REGIONS, generator=self.gen) < SWITCH_PROBABILITY
        choices = torch.tensor(MODES)[torch.randint(3, (REGIONS,), generator=self.gen)]
        self.mode = torch.where(switches, choices, self.mode)
        scale = self.mode[self.regions]
        erase = torch.zeros(DESTINATIONS, dtype=torch.bool)
        if torch.rand((), generator=self.gen) < self.erase_prob:
            reg = torch.randint(REGIONS, (), generator=self.gen)
            erase = (self.regions == reg) & (torch.rand(DESTINATIONS, generator=self.gen) < ERASE_FRACTION)
        shrink = (BASE_SHRINK * self.cell.shrink) * scale
        drift = (BASE_DRIFT * self.cell.drift) * scale * torch.randn(DESTINATIONS, generator=self.gen)
        return RawFault(shrink, drift, erase)


def apply_fault(values: Tensor, fault: RawFault) -> Tensor:
    return torch.where(fault.erase, 0.0, values * (1.0 - fault.shrink) + fault.drift).clamp(
        -DOMAIN_BOUND, DOMAIN_BOUND
    )


__all__ = ["Cell", "FaultStream", "RawFault", "apply_fault"]
