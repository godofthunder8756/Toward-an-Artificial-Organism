"""Matched-capacity architectural perturbation models for Gate H5-B (C6 theory-divergence matrix).

- FFHistNet (D-RPT): purely feedforward 8 -> 10 -> 3 MLP with EXACT 123 scalar weights
  (matching W1RNN(4)'s 123 params 1:1) and zero recurrent feedback.
- SplitChannelRNN (D-GWT): three causally isolated parallel consumer RNNs (X, Y, XOR),
  each GRUCell(3, 2) -> Linear(2, 1) = 45 params x 3 = 135 scalar weights, zero shared
  hidden-state bottleneck between consumers.
- PartitionedIITLayout (D-IIT): 4,158-trace physically partitioned substrate with
  independent bank-local repair circuits R_0 (Bank 0 only) and R_1 (Bank 1 only),
  zero cross-bank repair causal coupling.
"""
from __future__ import annotations

from dataclasses import dataclass

import torch
from torch import Tensor, nn

from aco_bridge_v1_1.substrate import (
    BIT_STEPS, COG_PARAMS, K_PLANES, N_COG_BITS, ProposeWiring, W_MAX,
    propose_delta_batched,
)
from c4_n4_v1.substrate import EVAL_PARAMS, N_EVAL_BITS, SELF_PROBE_OBS, EvalNet
from sub_a1_phase_a_v2.model import DOMAIN_BOUND, REPAIR_BITS, STEP_BOUND

FF_PARAMS = 8 * 10 + 10 + 10 * 3 + 3                 # 123 EXACT (1:1 parity with W1RNN(4))
SPLIT_PARAMS = 3 * (3 * 6 + 2 * 6 + 6 + 6 + 2 + 1)   # 3 * 45 = 135
N_SPLIT_COG_BITS = SPLIT_PARAMS * K_PLANES           # 1,080
SPLIT_TOTAL_BITS = N_SPLIT_COG_BITS + N_EVAL_BITS + REPAIR_BITS  # 1,461
SPLIT_DESTINATIONS = 3 * SPLIT_TOTAL_BITS            # 4,383
SPLIT_BANK0_BITS = (N_SPLIT_COG_BITS // 2) + (N_EVAL_BITS // 2) + 10  # 730
SPLIT_BANK1_BITS = SPLIT_TOTAL_BITS - SPLIT_BANK0_BITS                # 731
SPLIT_BANK0_LEN = 3 * SPLIT_BANK0_BITS               # 2,190
SPLIT_BANK1_LEN = 3 * SPLIT_BANK1_BITS               # 2,193

# D-IIT physically partitioned substrate: 984 cog + 360 eval + 21 R_0 + 21 R_1 = 1,386 bits = 4,158 traces
IIT_TOTAL_BITS = N_COG_BITS + N_EVAL_BITS + 2 * REPAIR_BITS  # 1,386
IIT_DESTINATIONS = 3 * IIT_TOTAL_BITS                        # 4,158
IIT_BANK0_BITS = (N_COG_BITS // 2) + (N_EVAL_BITS // 2) + REPAIR_BITS  # 492 + 180 + 21 = 693
IIT_BANK1_BITS = IIT_TOTAL_BITS - IIT_BANK0_BITS                       # 693
IIT_BANK0_LEN = 3 * IIT_BANK0_BITS                           # 2,079
IIT_BANK1_LEN = 3 * IIT_BANK1_BITS                           # 2,079


class FFHistNet(nn.Module):
    """D-RPT perturbation: purely feedforward MLP over the 8-step window (exact 123 params)."""

    def __init__(self) -> None:
        super().__init__()
        self.fc1 = nn.Linear(8, 10)
        self.fc2 = nn.Linear(10, 3)

    def forward_logits(self, obs: Tensor) -> Tensor:
        return self.fc2(torch.tanh(self.fc1(obs)))


class _SingleChannelRNN(nn.Module):
    def __init__(self) -> None:
        super().__init__()
        self.cell = nn.GRUCell(3, 2)
        self.head = nn.Linear(2, 1)

    def forward_logit(self, obs: Tensor) -> Tensor:
        bsz, steps = obs.shape
        h = torch.zeros(bsz, 2, dtype=obs.dtype, device=obs.device)
        for t in range(steps):
            o = obs[:, t : t + 1]
            inp = torch.cat((o, 1.0 - o, torch.full_like(o, t / max(1, steps - 1))), dim=1)
            h = self.cell(inp, h)
        return self.head(h)


class SplitChannelRNN(nn.Module):
    """D-GWT perturbation: three causally isolated consumer RNN channels (zero shared bottleneck)."""

    def __init__(self) -> None:
        super().__init__()
        self.ch_x = _SingleChannelRNN()
        self.ch_y = _SingleChannelRNN()
        self.ch_xor = _SingleChannelRNN()

    def forward_logits(self, obs: Tensor) -> Tensor:
        return torch.cat((
            self.ch_x.forward_logit(obs),
            self.ch_y.forward_logit(obs),
            self.ch_xor.forward_logit(obs),
        ), dim=1)


def quantize_any(model: nn.Module, expected_params: int) -> Tensor:
    flat = torch.cat([p.detach().flatten() for p in model.parameters()])
    if flat.numel() != expected_params:
        raise ValueError(f"Expected {expected_params} params, got {flat.numel()}")
    rem = flat.clamp(-W_MAX, W_MAX).clone()
    bits = torch.empty((expected_params, K_PLANES), dtype=torch.float32)
    for b, step in enumerate(BIT_STEPS):
        bit = torch.where(rem >= 0, torch.ones_like(rem), -torch.ones_like(rem))
        bits[:, b] = bit
        rem = rem - bit * step
    return (bits.flatten() * DOMAIN_BOUND).detach()


def decode_any(values: Tensor, addrs: Tensor, n_params: int, net: nn.Module) -> nn.Module:
    steps_t = torch.tensor(BIT_STEPS, dtype=torch.float32)
    signs = torch.sign(values[addrs].reshape(n_params * K_PLANES, 3).mean(dim=-1))
    w_flat = (signs.reshape(n_params, K_PLANES) * steps_t[None, :]).sum(dim=1)
    off = 0
    sd = {}
    for k, v in net.state_dict().items():
        n = v.numel()
        sd[k] = w_flat[off : off + n].reshape(v.shape)
        off += n
    net.load_state_dict(sd)
    return net


@dataclass(frozen=True)
class SplitLayout:
    logical_to_physical: Tensor
    peer1: Tensor
    peer2: Tensor
    repair_mask: Tensor
    eval_mask: Tensor
    bank1_mask: Tensor
    triplet_addresses: Tensor

    @classmethod
    def create(cls, seed: int) -> SplitLayout:
        gen = torch.Generator().manual_seed(seed)
        cp = torch.randperm(N_SPLIT_COG_BITS, generator=gen)
        ep = torch.randperm(N_EVAL_BITS, generator=gen)
        rp = torch.randperm(REPAIR_BITS, generator=gen)
        b0 = torch.cat((cp[:540], N_SPLIT_COG_BITS + ep[:180], N_SPLIT_COG_BITS + N_EVAL_BITS + rp[:10]))
        b1 = torch.cat((cp[540:], N_SPLIT_COG_BITS + ep[180:], N_SPLIT_COG_BITS + N_EVAL_BITS + rp[10:]))
        l2p = torch.empty(SPLIT_DESTINATIONS, dtype=torch.long)
        l2p[(b0[:, None] * 3 + torch.arange(3)[None, :]).flatten()] = torch.randperm(SPLIT_BANK0_LEN, generator=gen)
        l2p[(b1[:, None] * 3 + torch.arange(3)[None, :]).flatten()] = SPLIT_BANK0_LEN + torch.randperm(SPLIT_BANK1_LEN, generator=gen)
        logical = torch.arange(SPLIT_DESTINATIONS).reshape(-1, 3)
        p1 = torch.empty(SPLIT_DESTINATIONS, dtype=torch.long)
        p2 = torch.empty_like(p1)
        p1[l2p] = l2p[logical.roll(-1, dims=1).flatten()]
        p2[l2p] = l2p[logical.roll(-2, dims=1).flatten()]
        rmask = torch.zeros(SPLIT_DESTINATIONS, dtype=torch.bool)
        rmask[l2p[3 * (N_SPLIT_COG_BITS + N_EVAL_BITS) :]] = True
        emask = torch.zeros(SPLIT_DESTINATIONS, dtype=torch.bool)
        emask[l2p[3 * N_SPLIT_COG_BITS : 3 * (N_SPLIT_COG_BITS + N_EVAL_BITS)]] = True
        b1mask = torch.zeros(SPLIT_DESTINATIONS, dtype=torch.bool)
        b1mask[SPLIT_BANK0_LEN:] = True
        return cls(l2p, p1, p2, rmask, emask, b1mask, l2p.reshape(SPLIT_TOTAL_BITS, 3))

    @property
    def wiring(self) -> ProposeWiring:
        return ProposeWiring(self.logical_to_physical[3 * (N_SPLIT_COG_BITS + N_EVAL_BITS) :], self.peer1, self.peer2)

    @property
    def cog_addresses(self) -> Tensor:
        return self.logical_to_physical[: 3 * N_SPLIT_COG_BITS]

    @property
    def eval_addresses(self) -> Tensor:
        return self.logical_to_physical[3 * N_SPLIT_COG_BITS : 3 * (N_SPLIT_COG_BITS + N_EVAL_BITS)]

    def pack(self, cog_bits: Tensor, eval_bits: Tensor, r_bits: Tensor) -> Tensor:
        logical = torch.cat((cog_bits, eval_bits, r_bits)).repeat_interleave(3)
        return torch.zeros_like(logical).scatter(0, self.logical_to_physical, logical).clamp(-DOMAIN_BOUND, DOMAIN_BOUND)


@dataclass(frozen=True)
class PartitionedIITLayout:
    """D-IIT physically partitioned layout: Bank 0 has its own R_0; Bank 1 has its own R_1."""
    logical_to_physical: Tensor
    peer1: Tensor
    peer2: Tensor
    r0_mask: Tensor
    r1_mask: Tensor
    bank1_mask: Tensor
    triplet_addresses: Tensor

    @classmethod
    def create(cls, seed: int) -> PartitionedIITLayout:
        gen = torch.Generator().manual_seed(seed)
        cp = torch.randperm(N_COG_BITS, generator=gen)
        ep = torch.randperm(N_EVAL_BITS, generator=gen)
        off_e = N_COG_BITS
        off_r0 = off_e + N_EVAL_BITS
        off_r1 = off_r0 + REPAIR_BITS
        b0 = torch.cat((cp[:492], off_e + ep[:180], off_r0 + torch.arange(REPAIR_BITS)))
        b1 = torch.cat((cp[492:], off_e + ep[180:], off_r1 + torch.arange(REPAIR_BITS)))
        l2p = torch.empty(IIT_DESTINATIONS, dtype=torch.long)
        l2p[(b0[:, None] * 3 + torch.arange(3)[None, :]).flatten()] = torch.randperm(IIT_BANK0_LEN, generator=gen)
        l2p[(b1[:, None] * 3 + torch.arange(3)[None, :]).flatten()] = IIT_BANK0_LEN + torch.randperm(IIT_BANK1_LEN, generator=gen)
        logical = torch.arange(IIT_DESTINATIONS).reshape(-1, 3)
        p1 = torch.empty(IIT_DESTINATIONS, dtype=torch.long)
        p2 = torch.empty_like(p1)
        p1[l2p] = l2p[logical.roll(-1, dims=1).flatten()]
        p2[l2p] = l2p[logical.roll(-2, dims=1).flatten()]
        r0m = torch.zeros(IIT_DESTINATIONS, dtype=torch.bool)
        r0m[l2p[3 * off_r0 : 3 * off_r1]] = True
        r1m = torch.zeros(IIT_DESTINATIONS, dtype=torch.bool)
        r1m[l2p[3 * off_r1 :]] = True
        b1m = torch.zeros(IIT_DESTINATIONS, dtype=torch.bool)
        b1m[IIT_BANK0_LEN:] = True
        return cls(l2p, p1, p2, r0m, r1m, b1m, l2p.reshape(IIT_TOTAL_BITS, 3))

    @property
    def cog_addresses(self) -> Tensor:
        return self.logical_to_physical[: 3 * N_COG_BITS]

    @property
    def r0_wiring(self) -> ProposeWiring:
        off_r0 = N_COG_BITS + N_EVAL_BITS
        return ProposeWiring(self.logical_to_physical[3 * off_r0 : 3 * (off_r0 + REPAIR_BITS)], self.peer1, self.peer2)

    @property
    def r1_wiring(self) -> ProposeWiring:
        off_r1 = N_COG_BITS + N_EVAL_BITS + REPAIR_BITS
        return ProposeWiring(self.logical_to_physical[3 * off_r1 :], self.peer1, self.peer2)

    def pack(self, cog_bits: Tensor, eval_bits: Tensor, r_bits: Tensor) -> Tensor:
        logical = torch.cat((cog_bits, eval_bits, r_bits, r_bits)).repeat_interleave(3)
        return torch.zeros_like(logical).scatter(0, self.logical_to_physical, logical).clamp(-DOMAIN_BOUND, DOMAIN_BOUND)


def propose_delta_partitioned_iit(values: Tensor, layout: PartitionedIITLayout) -> Tensor:
    """Bank 0 deltas computed STRICTLY from Bank 0 R_0; Bank 1 deltas STRICTLY from Bank 1 R_1."""
    d0 = propose_delta_batched(values, layout.r0_wiring)
    d1 = propose_delta_batched(values, layout.r1_wiring)
    return torch.where(layout.bank1_mask.unsqueeze(0), d1, d0)


@torch.no_grad()
def internal_telemetry_generic(vals_1: Tensor, layout: object, bank0_len: int, decode_cog_fn, last_delta_abs: float) -> Tensor:
    abs_v = vals_1.abs()
    mean_abs = float(abs_v.mean().item()) / DOMAIN_BOUND
    low_frac = float((abs_v < 0.85).float().mean().item())
    trip = vals_1[layout.triplet_addresses]  # type: ignore[attr-defined]
    ts = torch.sign(trip)
    disagree = float(((ts[:, 0] != ts[:, 1]) | (ts[:, 1] != ts[:, 2])).float().mean().item())
    spread = float(trip.std(dim=1, unbiased=False).mean().item()) / DOMAIN_BOUND
    bank_asym = abs(float(abs_v[:bank0_len].mean().item()) - float(abs_v[bank0_len:].mean().item())) / DOMAIN_BOUND
    r_sat = last_delta_abs / STEP_BOUND
    m_live = decode_cog_fn(vals_1)
    sp = torch.sigmoid(m_live.forward_logits(SELF_PROBE_OBS))
    return torch.tensor([
        mean_abs, low_frac, disagree, spread, bank_asym, r_sat,
        float(sp[0, 2]), float(sp[1, 2]), float(0.5 * (sp[0, 0] + sp[1, 1])),
    ], dtype=torch.float32)


__all__ = [
    "FF_PARAMS", "IIT_BANK0_LEN", "IIT_BANK1_LEN", "IIT_DESTINATIONS",
    "IIT_TOTAL_BITS", "N_SPLIT_COG_BITS", "SPLIT_BANK0_LEN", "SPLIT_BANK1_LEN",
    "SPLIT_DESTINATIONS", "SPLIT_PARAMS", "SPLIT_TOTAL_BITS",
    "FFHistNet", "PartitionedIITLayout", "SplitChannelRNN", "SplitLayout",
    "decode_any", "internal_telemetry_generic", "propose_delta_partitioned_iit",
    "quantize_any",
]
