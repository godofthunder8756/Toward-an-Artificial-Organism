"""Vulnerable 4,599-trace substrate for Gate H5-A (C5 temporal self/world organization).

Embeds ALL four vulnerable modules inside ONE shared bounded domain [-4.0, +4.0]
with K=8 signed bipolar bit-planes, triple-modular redundancy, and ZERO protected
weights:
  - W1RNN(4):        123 params x 8 = 984 logical bits (2,952 traces)
  - EvalNet(9->4->1): 45 params x 8 = 360 logical bits (1,080 traces)
  - SelfGateNet(3->2->1): 21 params x 8 = 168 logical bits (504 traces)
  - R_maint:          21 logical bits (63 traces)
Total = 1,533 logical bits = 4,599 vulnerable physical traces:
  - Bank 0: 492 cog + 180 E + 84 S + 10 R = 766 bits = 2,298 traces
  - Bank 1: 492 cog + 180 E + 84 S + 11 R = 767 bits = 2,301 traces

Precautionary scope:
  - Bounded short-horizon episodic trace (72 epochs with immediate termination),
    zero persistent cross-episode identity, zero persistent global valence broadcast.
"""
from __future__ import annotations

from dataclasses import dataclass

import torch
from torch import Tensor, nn

from aco_bridge_v1_1.substrate import (
    BIT_STEPS, COG_PARAMS, COV_GAIN, K_PLANES, N_COG_BITS, ProposeWiring,
    U_MAX, U_MIN, W_MAX, cov_from_probs, load_from_cov, propose_delta_batched,
    quantize_cog_model,
)
from c4_n4_v1.substrate import (
    COG_MSB_INDICES, EVAL_HID, EVAL_IN, EVAL_PARAMS, N_EVAL_BITS,
    SELF_PROBE_OBS, EvalNet, quantize_eval_model,
)
from sub_a1_phase_a_v2.model import DOMAIN_BOUND, REPAIR_BITS, STEP_BOUND
from w1_n2_v1.models import W1RNN

SELF_IN = 3
SELF_HID = 2
SELF_PARAMS = (SELF_IN * SELF_HID + SELF_HID) * 2 + (SELF_HID + 2 + 1)  # 8 + 8 + 5 = 21
N_SELF_BITS = SELF_PARAMS * K_PLANES                                    # 168
TOTAL_BITS = N_COG_BITS + N_EVAL_BITS + N_SELF_BITS + REPAIR_BITS       # 1,533
DESTINATIONS = 3 * TOTAL_BITS                                           # 4,599
BANK0_COG_BITS = N_COG_BITS // 2                                        # 492
BANK0_EVAL_BITS = N_EVAL_BITS // 2                                      # 180
BANK0_SELF_BITS = N_SELF_BITS // 2                                      # 84
BANK0_BITS = BANK0_COG_BITS + BANK0_EVAL_BITS + BANK0_SELF_BITS + 10    # 766
BANK1_BITS = TOTAL_BITS - BANK0_BITS                                    # 767
BANK0_LEN = 3 * BANK0_BITS                                              # 2,298
BANK1_LEN = 3 * BANK1_BITS                                              # 2,301


class SelfGateNet(nn.Module):
    """Vulnerable 21-parameter gated leaky self-history integrator (S_self + P_self).

    Reads strictly internal self-bookkeeping [ev_t, prev_boost_t, tok_spent_frac_t].
    """

    def __init__(self) -> None:
        super().__init__()
        self.wz = nn.Linear(SELF_IN, SELF_HID)
        self.wh = nn.Linear(SELF_IN, SELF_HID)
        self.out = nn.Linear(SELF_HID + 2, 1)

    def step(self, x_self: Tensor, s_prev: Tensor) -> tuple[Tensor, Tensor]:
        z = torch.sigmoid(self.wz(x_self))
        h = torch.tanh(self.wh(x_self))
        s_next = (1.0 - z) * s_prev + z * h
        logit = self.out(torch.cat((s_next, x_self[..., 0:1], x_self[..., 2:3]), dim=-1)).squeeze(-1)
        return s_next, logit

    def forward_seq(self, x_seq: Tensor) -> Tensor:
        bsz, steps, _ = x_seq.shape
        s = torch.zeros(bsz, SELF_HID, dtype=x_seq.dtype)
        logits = []
        for t in range(steps):
            s, lg = self.step(x_seq[:, t], s)
            logits.append(lg)
        return torch.stack(logits, dim=1)


@dataclass(frozen=True)
class C5Layout:
    logical_to_physical: Tensor
    peer1: Tensor
    peer2: Tensor
    repair_mask: Tensor
    eval_mask: Tensor
    self_mask: Tensor
    bank1_mask: Tensor
    triplet_addresses: Tensor

    @classmethod
    def create(cls, seed: int) -> C5Layout:
        gen = torch.Generator().manual_seed(seed)
        cp = torch.randperm(N_COG_BITS, generator=gen)
        ep = torch.randperm(N_EVAL_BITS, generator=gen)
        sp = torch.randperm(N_SELF_BITS, generator=gen)
        rp = torch.randperm(REPAIR_BITS, generator=gen)
        off_e = N_COG_BITS
        off_s = off_e + N_EVAL_BITS
        off_r = off_s + N_SELF_BITS
        b0 = torch.cat((
            cp[:BANK0_COG_BITS],
            off_e + ep[:BANK0_EVAL_BITS],
            off_s + sp[:BANK0_SELF_BITS],
            off_r + rp[:10],
        ))
        b1 = torch.cat((
            cp[BANK0_COG_BITS:],
            off_e + ep[BANK0_EVAL_BITS:],
            off_s + sp[BANK0_SELF_BITS:],
            off_r + rp[10:],
        ))
        l2p = torch.empty(DESTINATIONS, dtype=torch.long)
        l2p[(b0[:, None] * 3 + torch.arange(3)[None, :]).flatten()] = torch.randperm(BANK0_LEN, generator=gen)
        l2p[(b1[:, None] * 3 + torch.arange(3)[None, :]).flatten()] = BANK0_LEN + torch.randperm(BANK1_LEN, generator=gen)

        logical = torch.arange(DESTINATIONS).reshape(-1, 3)
        peer1 = torch.empty(DESTINATIONS, dtype=torch.long)
        peer2 = torch.empty_like(peer1)
        peer1[l2p] = l2p[logical.roll(-1, dims=1).flatten()]
        peer2[l2p] = l2p[logical.roll(-2, dims=1).flatten()]

        emask = torch.zeros(DESTINATIONS, dtype=torch.bool)
        emask[l2p[3 * off_e : 3 * off_s]] = True
        smask = torch.zeros(DESTINATIONS, dtype=torch.bool)
        smask[l2p[3 * off_s : 3 * off_r]] = True
        rmask = torch.zeros(DESTINATIONS, dtype=torch.bool)
        rmask[l2p[3 * off_r :]] = True
        b1mask = torch.zeros(DESTINATIONS, dtype=torch.bool)
        b1mask[BANK0_LEN:] = True
        return cls(l2p, peer1, peer2, rmask, emask, smask, b1mask, l2p.reshape(TOTAL_BITS, 3))

    @property
    def wiring(self) -> ProposeWiring:
        return ProposeWiring(self.logical_to_physical[3 * (N_COG_BITS + N_EVAL_BITS + N_SELF_BITS) :], self.peer1, self.peer2)

    @property
    def cog_addresses(self) -> Tensor:
        return self.logical_to_physical[: 3 * N_COG_BITS]

    @property
    def eval_addresses(self) -> Tensor:
        return self.logical_to_physical[3 * N_COG_BITS : 3 * (N_COG_BITS + N_EVAL_BITS)]

    @property
    def self_addresses(self) -> Tensor:
        return self.logical_to_physical[3 * (N_COG_BITS + N_EVAL_BITS) : 3 * (N_COG_BITS + N_EVAL_BITS + N_SELF_BITS)]

    def pack(self, cog_bits: Tensor, eval_bits: Tensor, self_bits: Tensor, r_bits: Tensor) -> Tensor:
        if (
            cog_bits.shape != (N_COG_BITS,)
            or eval_bits.shape != (N_EVAL_BITS,)
            or self_bits.shape != (N_SELF_BITS,)
            or r_bits.shape != (REPAIR_BITS,)
        ):
            raise ValueError("Invalid bit shapes for C5Layout.pack")
        logical = torch.cat((cog_bits, eval_bits, self_bits, r_bits)).repeat_interleave(3)
        return torch.zeros_like(logical).scatter(0, self.logical_to_physical, logical).clamp(
            -DOMAIN_BOUND, DOMAIN_BOUND
        )


def quantize_self_model(model: SelfGateNet) -> Tensor:
    flat = torch.cat([p.detach().flatten() for p in model.parameters()])
    if flat.numel() != SELF_PARAMS:
        raise ValueError(f"Expected {SELF_PARAMS} self params, got {flat.numel()}")
    rem = flat.clamp(-W_MAX, W_MAX).clone()
    bits = torch.empty((SELF_PARAMS, K_PLANES), dtype=torch.float32)
    for b, step in enumerate(BIT_STEPS):
        bit = torch.where(rem >= 0, torch.ones_like(rem), -torch.ones_like(rem))
        bits[:, b] = bit
        rem = rem - bit * step
    return (bits.flatten() * DOMAIN_BOUND).detach()


def _decode_bits(values: Tensor, addrs: Tensor, n_params: int, net: nn.Module) -> nn.Module:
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


def decode_cog_model(values: Tensor, layout: C5Layout) -> W1RNN:
    return _decode_bits(values, layout.cog_addresses, COG_PARAMS, W1RNN(4))  # type: ignore[return-value]


def decode_eval_model(values: Tensor, layout: C5Layout) -> EvalNet:
    return _decode_bits(values, layout.eval_addresses, EVAL_PARAMS, EvalNet())  # type: ignore[return-value]


def decode_self_model(values: Tensor, layout: C5Layout) -> SelfGateNet:
    return _decode_bits(values, layout.self_addresses, SELF_PARAMS, SelfGateNet())  # type: ignore[return-value]


@torch.no_grad()
def internal_telemetry(vals_1: Tensor, layout: C5Layout, last_delta_abs: float) -> Tensor:
    """Strictly internal substrate and autonomous self-probe telemetry (dim=9)."""
    abs_v = vals_1.abs()
    mean_abs = float(abs_v.mean().item()) / DOMAIN_BOUND
    low_frac = float((abs_v < 0.85).float().mean().item())
    trip = vals_1[layout.triplet_addresses]
    ts = torch.sign(trip)
    disagree = float(((ts[:, 0] != ts[:, 1]) | (ts[:, 1] != ts[:, 2])).float().mean().item())
    spread = float(trip.std(dim=1, unbiased=False).mean().item()) / DOMAIN_BOUND
    bank_asym = abs(
        float(abs_v[:BANK0_LEN].mean().item()) - float(abs_v[BANK0_LEN:].mean().item())
    ) / DOMAIN_BOUND
    r_sat = last_delta_abs / STEP_BOUND
    m_live = decode_cog_model(vals_1, layout)
    sp = torch.sigmoid(m_live.forward_logits(SELF_PROBE_OBS))
    return torch.tensor([
        mean_abs, low_frac, disagree, spread, bank_asym, r_sat,
        float(sp[0, 2]), float(sp[1, 2]), float(0.5 * (sp[0, 0] + sp[1, 1])),
    ], dtype=torch.float32)


__all__ = [
    "BANK0_LEN", "BANK1_LEN", "COG_MSB_INDICES", "COG_PARAMS", "COV_GAIN",
    "DESTINATIONS", "DOMAIN_BOUND", "EVAL_PARAMS", "K_PLANES", "N_COG_BITS",
    "N_EVAL_BITS", "N_SELF_BITS", "REPAIR_BITS", "SELF_HID", "SELF_IN",
    "SELF_PARAMS", "STEP_BOUND", "TOTAL_BITS", "U_MAX", "U_MIN", "W_MAX",
    "C5Layout", "EvalNet", "ProposeWiring", "SelfGateNet", "cov_from_probs",
    "decode_cog_model", "decode_eval_model", "decode_self_model",
    "internal_telemetry", "load_from_cov", "propose_delta_batched",
    "quantize_cog_model", "quantize_eval_model", "quantize_self_model",
]
