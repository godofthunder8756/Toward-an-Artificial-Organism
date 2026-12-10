"""Minimal ordinary recurrent candidate (W1-RNN) and strong matched rivals.

All learned models consume ONLY the length-8 binary observation sequence.
- ``W1RNN``: single small GRU (hidden_dim in {4, 8}) + three separate linear
  specialist heads (S_X, S_Y, S_XOR). Exposes ``encode`` and ``decode`` for I2.
- ``FactorizedRNN`` (R1): two stream-isolated GRUs (X-only and Y-only, zero
  cross-stream connections) combining marginals via pX + pY - 2*pX*pY.
- ``CurrentOnlyModel`` (R2): memoryless model reading only final observation o_7.
- ``fit_empirical_lookup`` (R3): Laplace-smoothed 256-entry empirical lookup table.
"""
from __future__ import annotations

import torch
from torch import Tensor, nn

from w1_n2_v1.data import HORIZON, N_HISTORIES


class W1RNN(nn.Module):
    def __init__(self, hidden_dim: int):
        super().__init__()
        self.hidden_dim = hidden_dim
        self.cell = nn.GRUCell(3, hidden_dim)
        self.head_x = nn.Linear(hidden_dim, 1)
        self.head_y = nn.Linear(hidden_dim, 1)
        self.head_xor = nn.Linear(hidden_dim, 1)

    def encode(self, obs: Tensor) -> Tensor:
        batch = obs.shape[0]
        h = torch.zeros(batch, self.hidden_dim, dtype=obs.dtype, device=obs.device)
        for t in range(HORIZON):
            val = 2.0 * obs[:, t] - 1.0
            is_x = torch.full_like(val, 1.0 if t % 2 == 0 else 0.0)
            is_y = 1.0 - is_x
            inp = torch.stack((val, is_x, is_y), dim=1)
            h = self.cell(inp, h)
        return h

    def decode_logits(self, h: Tensor) -> Tensor:
        return torch.cat((self.head_x(h), self.head_y(h), self.head_xor(h)), dim=1)

    def decode(self, h: Tensor) -> Tensor:
        return torch.sigmoid(self.decode_logits(h))

    def forward_logits(self, obs: Tensor) -> Tensor:
        return self.decode_logits(self.encode(obs))

    def forward(self, obs: Tensor) -> Tensor:
        return torch.sigmoid(self.forward_logits(obs))


class FactorizedRNN(nn.Module):
    """R1: two stream-isolated GRUs with zero cross-stream recurrent coupling."""

    def __init__(self, hidden_dim: int):
        super().__init__()
        half = max(2, hidden_dim // 2)
        self.half = half
        self.gru_x = nn.GRUCell(1, half)
        self.gru_y = nn.GRUCell(1, half)
        self.head_x = nn.Linear(half, 1)
        self.head_y = nn.Linear(half, 1)

    def forward(self, obs: Tensor) -> Tensor:
        batch = obs.shape[0]
        hx = torch.zeros(batch, self.half, dtype=obs.dtype, device=obs.device)
        hy = torch.zeros(batch, self.half, dtype=obs.dtype, device=obs.device)
        for t in range(HORIZON):
            inp = (2.0 * obs[:, t] - 1.0).unsqueeze(1)
            if t % 2 == 0:
                hx = self.gru_x(inp, hx)
            else:
                hy = self.gru_y(inp, hy)
        px = torch.sigmoid(self.head_x(hx)).squeeze(1)
        py = torch.sigmoid(self.head_y(hy)).squeeze(1)
        pxor = px + py - 2.0 * px * py
        return torch.stack((px, py, pxor), dim=1)


class CurrentOnlyModel(nn.Module):
    """R2: memoryless predictor reading ONLY final observation o_7."""

    def __init__(self) -> None:
        super().__init__()
        self.lin = nn.Linear(1, 3)

    def forward_logits(self, obs: Tensor) -> Tensor:
        o7 = (2.0 * obs[:, -1] - 1.0).unsqueeze(1)
        return self.lin(o7)

    def forward(self, obs: Tensor) -> Tensor:
        return torch.sigmoid(self.forward_logits(obs))


def fit_empirical_lookup(obs: Tensor, targets: Tensor) -> Tensor:
    """R3: Laplace-smoothed 256-entry direct-history lookup table [256, 3]."""
    weights = (2 ** torch.arange(HORIZON - 1, -1, -1, dtype=torch.long))
    indices = (obs.long() * weights).sum(dim=1)
    counts = torch.zeros(N_HISTORIES, dtype=torch.float64)
    sums = torch.zeros((N_HISTORIES, 3), dtype=torch.float64)
    counts.scatter_add_(0, indices, torch.ones(obs.shape[0], dtype=torch.float64))
    sums.scatter_add_(0, indices.unsqueeze(1).expand(-1, 3), targets.double())
    # Laplace smoothing (alpha = 0.5) handles any rare unseen history cleanly
    return ((sums + 0.5) / (counts.unsqueeze(1) + 1.0)).float()


__all__ = ["CurrentOnlyModel", "FactorizedRNN", "W1RNN", "fit_empirical_lookup"]
