"""Coupled vulnerable substrate for Gate H3 (ACO-Bridge: N1 + N2 + N3 + N5 / O3).

Stores ALL 128 cognitive parameters (W1-RNN hidden_dim=4 + head_reg) as K=6
signed bipolar bit-planes (768 logical cognitive bits = 2,304 vulnerable traces)
alongside the 21-bit vulnerable performing repair circuit R_maint (63 traces)
inside ONE shared bounded domain [-4.0, +4.0], split symmetrically across two
physical banks:
  - Bank 0: 384 cognitive bits + 10 R_maint bits = 1,182 physical traces
  - Bank 1: 384 cognitive bits + 11 R_maint bits = 1,185 physical traces
Zero protected weights, zero unused padding bits, exact 0 -> 0 complete deletion.
"""
from __future__ import annotations

from dataclasses import dataclass

import torch
from torch import Tensor, nn

from sub_a1_phase_a_v2.model import (
    DELTA_INPUT_GAIN, DELTA_OUTPUT_GAIN, DOMAIN_BOUND, REPAIR_BITS, STEP_BOUND,
)
from w1_n2_v1.models import W1RNN

K_PLANES = 6
W_MAX = 4.0
COG_PARAMS = 128            # 123 (W1RNN h=4) + 5 (head_reg Linear(4,1))
N_COG_BITS = COG_PARAMS * K_PLANES  # 768 logical cognitive bits
TOTAL_BITS = N_COG_BITS + REPAIR_BITS  # 789
DESTINATIONS = 3 * TOTAL_BITS          # 2367
BANK0_BITS = 384 + 10       # 394 bits -> 1182 traces
BANK1_BITS = 384 + 11       # 395 bits -> 1185 traces
BANK0_LEN = 3 * BANK0_BITS  # 1182
BANK1_LEN = 3 * BANK1_BITS  # 1185
BIT_STEPS = tuple(W_MAX / (2 ** (b + 1)) for b in range(K_PLANES))


class BridgeCogNet(nn.Module):
    """W1-RNN (S_X, S_Y, S_XOR) + third specialized consumer S_reg (endogenous regulator)."""

    def __init__(self, hidden_dim: int = 4):
        super().__init__()
        self.rnn = W1RNN(hidden_dim)
        self.head_reg = nn.Linear(hidden_dim, 1)

    def encode(self, obs: Tensor) -> Tensor:
        return self.rnn.encode(obs)

    def decode_all(self, h: Tensor) -> tuple[Tensor, Tensor]:
        return self.rnn.decode_logits(h), self.head_reg(h).squeeze(1)

    def forward_logits(self, obs: Tensor) -> tuple[Tensor, Tensor]:
        return self.decode_all(self.encode(obs))


@dataclass(frozen=True)
class ProposeWiring:
    r_addresses: Tensor
    peer1: Tensor
    peer2: Tensor


@dataclass(frozen=True)
class BridgeLayout:
    logical_to_physical: Tensor
    peer1: Tensor
    peer2: Tensor
    repair_mask: Tensor
    bank1_mask: Tensor

    @classmethod
    def create(cls, seed: int) -> BridgeLayout:
        gen = torch.Generator().manual_seed(seed)
        cog_perm = torch.randperm(N_COG_BITS, generator=gen)
        r_perm = torch.randperm(REPAIR_BITS, generator=gen)
        b0_bits = torch.cat((cog_perm[:384], N_COG_BITS + r_perm[:10]))
        b1_bits = torch.cat((cog_perm[384:], N_COG_BITS + r_perm[10:]))
        l2p = torch.empty(DESTINATIONS, dtype=torch.long)
        b0_log = (b0_bits[:, None] * 3 + torch.arange(3)[None, :]).flatten()
        b1_log = (b1_bits[:, None] * 3 + torch.arange(3)[None, :]).flatten()
        l2p[b0_log] = torch.randperm(BANK0_LEN, generator=gen)
        l2p[b1_log] = BANK0_LEN + torch.randperm(BANK1_LEN, generator=gen)

        logical = torch.arange(DESTINATIONS).reshape(-1, 3)
        peer1 = torch.empty(DESTINATIONS, dtype=torch.long)
        peer2 = torch.empty_like(peer1)
        peer1[l2p] = l2p[logical.roll(-1, dims=1).flatten()]
        peer2[l2p] = l2p[logical.roll(-2, dims=1).flatten()]

        rmask = torch.zeros(DESTINATIONS, dtype=torch.bool)
        rmask[l2p[3 * N_COG_BITS:]] = True
        b1mask = torch.zeros(DESTINATIONS, dtype=torch.bool)
        b1mask[BANK0_LEN:] = True
        return cls(l2p, peer1, peer2, rmask, b1mask)

    @property
    def wiring(self) -> ProposeWiring:
        return ProposeWiring(self.logical_to_physical[3 * N_COG_BITS:], self.peer1, self.peer2)

    @property
    def cog_addresses(self) -> Tensor:
        return self.logical_to_physical[: 3 * N_COG_BITS]

    def pack(self, cog_bits_vals: Tensor, r_bits_vals: Tensor) -> Tensor:
        if cog_bits_vals.shape != (N_COG_BITS,) or r_bits_vals.shape != (REPAIR_BITS,):
            raise ValueError("Invalid bit shapes for BridgeLayout.pack")
        logical = torch.cat((cog_bits_vals, r_bits_vals)).repeat_interleave(3)
        return torch.zeros_like(logical).scatter(0, self.logical_to_physical, logical).clamp(
            -DOMAIN_BOUND, DOMAIN_BOUND
        )


def quantize_cog_model(model: BridgeCogNet) -> Tensor:
    """Encode all 128 cognitive weights into 768 bipolar bits initialized at +/- DOMAIN_BOUND."""
    flat = torch.cat([p.detach().flatten() for p in model.parameters()])
    assert flat.numel() == COG_PARAMS
    rem = flat.clamp(-W_MAX, W_MAX).clone()
    bits = torch.empty((COG_PARAMS, K_PLANES), dtype=torch.float32)
    for b, step in enumerate(BIT_STEPS):
        bit = torch.where(rem >= 0, torch.ones_like(rem), -torch.ones_like(rem))
        bits[:, b] = bit
        rem = rem - bit * step
    return (bits.flatten() * DOMAIN_BOUND).detach()


def decode_cog_model(values: Tensor, layout: BridgeLayout) -> BridgeCogNet:
    """Decode live vulnerable cognitive weights from sign(mean_of_3) of substrate traces."""
    steps_t = torch.tensor(BIT_STEPS, dtype=torch.float32)
    signs = torch.sign(values[layout.cog_addresses].reshape(N_COG_BITS, 3).mean(dim=-1))
    w_flat = (signs.reshape(COG_PARAMS, K_PLANES) * steps_t[None, :]).sum(dim=1)
    net = BridgeCogNet(4)
    off = 0
    sd = {}
    for k, v in net.state_dict().items():
        n = v.numel()
        sd[k] = w_flat[off : off + n].reshape(v.shape)
        off += n
    net.load_state_dict(sd)
    return net


def propose_delta_batched(values: Tensor, wiring: ProposeWiring) -> Tensor:
    """Compute bounded repair updates on [A, DESTINATIONS] using live 21-bit vulnerable R_maint."""
    a = values.shape[0]
    rb = torch.sign(values[:, wiring.r_addresses].reshape(a, REPAIR_BITS, 3).mean(dim=-1))
    w_d1 = (0.5 * (rb[:, 0:18:2] + rb[:, 1:18:2])).reshape(a, 3, 3)
    w_d2 = rb[:, 18:21].unsqueeze(-1)
    x = torch.stack((values, values[:, wiring.peer1], values[:, wiring.peer2]), dim=2) / DOMAIN_BOUND
    h_d = torch.tanh(DELTA_INPUT_GAIN * torch.bmm(x, w_d1))
    return STEP_BOUND * torch.tanh(DELTA_OUTPUT_GAIN * torch.bmm(h_d, w_d2).squeeze(-1))


__all__ = [
    "BANK0_LEN", "BANK1_LEN", "BIT_STEPS", "COG_PARAMS", "DESTINATIONS",
    "K_PLANES", "N_COG_BITS", "REPAIR_BITS", "TOTAL_BITS", "W_MAX",
    "BridgeCogNet", "BridgeLayout", "ProposeWiring", "decode_cog_model",
    "propose_delta_batched", "quantize_cog_model",
]
