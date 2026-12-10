"""Vulnerable 4,095-trace substrate for Gate H4 (N1 + N2 + N3 + N4 + N5).

Embeds ALL parameters of three vulnerable modules inside ONE shared bounded
domain [-4.0, +4.0] with triple-modular redundancy and ZERO protected weights:
  - W1RNN(4) cognitive network: 123 params x K=8 = 984 logical bits (2,952 traces)
  - EvalNet(9->4->1) internal evaluator E: 45 params x K=8 = 360 logical bits (1,080 traces)
  - R_maint performing repair circuit: 21 logical bits (63 traces)
Total = 1,365 logical bits = 4,095 physical traces split symmetrically into:
  - Bank 0: 492 cog + 180 E + 10 R = 682 logical bits = 2,046 physical traces
  - Bank 1: 492 cog + 180 E + 11 R = 683 logical bits = 2,049 physical traces

Precautionary scope (Section 5 of C4_N4_EVALUATION_PROTOCOL_v1.md):
  - EvalNet outputs a strictly local, bounded episodic integrity scalar e_t in [0, 1]
    within a short 48-epoch episode with immediate termination and zero persistent
    global aversive/valence broadcast.
  - internal_telemetry() reads ONLY internal substrate state (vals_1, layout,
    last_delta_abs); it accepts zero external observations, zero external labels,
    zero oracle bit signs, and zero true hazard values.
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
from sub_a1_phase_a_v2.model import DOMAIN_BOUND, REPAIR_BITS, STEP_BOUND
from w1_n2_v1.models import W1RNN

EVAL_IN = 9
EVAL_HID = 4
EVAL_PARAMS = EVAL_IN * EVAL_HID + EVAL_HID + EVAL_HID + 1  # 45
N_EVAL_BITS = EVAL_PARAMS * K_PLANES                        # 360
TOTAL_BITS = N_COG_BITS + N_EVAL_BITS + REPAIR_BITS         # 1,365
DESTINATIONS = 3 * TOTAL_BITS                               # 4,095
BANK0_COG_BITS = N_COG_BITS // 2                            # 492
BANK0_EVAL_BITS = N_EVAL_BITS // 2                          # 180
BANK0_BITS = BANK0_COG_BITS + BANK0_EVAL_BITS + 10          # 682
BANK1_BITS = TOTAL_BITS - BANK0_BITS                        # 683
BANK0_LEN = 3 * BANK0_BITS                                  # 2,046
BANK1_LEN = 3 * BANK1_BITS                                  # 2,049

# Two fixed deterministic zero-external-input autonomous internal self-probes (shape [2, 8])
SELF_PROBE_OBS = torch.tensor(
    [[0.0, 1.0, 0.0, 1.0, 1.0, 0.0, 1.0, 0.0],
     [1.0, 1.0, 0.0, 0.0, 1.0, 1.0, 0.0, 1.0]],
    dtype=torch.float32,
)

# High-order cognitive bit indices (planes 0 and 1 of each W1RNN parameter: 246 MSB bits)
COG_MSB_INDICES = torch.tensor(
    [p * K_PLANES + b for p in range(COG_PARAMS) for b in (0, 1)],
    dtype=torch.long,
)


class EvalNet(nn.Module):
    """Vulnerable second-order internal evaluator E (45 scalar weights, zero external inputs)."""

    def __init__(self) -> None:
        super().__init__()
        self.fc1 = nn.Linear(EVAL_IN, EVAL_HID)
        self.fc2 = nn.Linear(EVAL_HID, 1)

    def forward_logit(self, telemetry: Tensor) -> Tensor:
        return self.fc2(torch.tanh(self.fc1(telemetry))).squeeze(-1)


@dataclass(frozen=True)
class C4Layout:
    logical_to_physical: Tensor
    peer1: Tensor
    peer2: Tensor
    repair_mask: Tensor
    eval_mask: Tensor
    bank1_mask: Tensor
    triplet_addresses: Tensor

    @classmethod
    def create(cls, seed: int) -> C4Layout:
        gen = torch.Generator().manual_seed(seed)
        cp = torch.randperm(N_COG_BITS, generator=gen)
        ep = torch.randperm(N_EVAL_BITS, generator=gen)
        rp = torch.randperm(REPAIR_BITS, generator=gen)
        b0 = torch.cat((
            cp[:BANK0_COG_BITS],
            N_COG_BITS + ep[:BANK0_EVAL_BITS],
            N_COG_BITS + N_EVAL_BITS + rp[:10],
        ))
        b1 = torch.cat((
            cp[BANK0_COG_BITS:],
            N_COG_BITS + ep[BANK0_EVAL_BITS:],
            N_COG_BITS + N_EVAL_BITS + rp[10:],
        ))
        l2p = torch.empty(DESTINATIONS, dtype=torch.long)
        l2p[(b0[:, None] * 3 + torch.arange(3)[None, :]).flatten()] = torch.randperm(BANK0_LEN, generator=gen)
        l2p[(b1[:, None] * 3 + torch.arange(3)[None, :]).flatten()] = BANK0_LEN + torch.randperm(BANK1_LEN, generator=gen)

        logical = torch.arange(DESTINATIONS).reshape(-1, 3)
        peer1 = torch.empty(DESTINATIONS, dtype=torch.long)
        peer2 = torch.empty_like(peer1)
        peer1[l2p] = l2p[logical.roll(-1, dims=1).flatten()]
        peer2[l2p] = l2p[logical.roll(-2, dims=1).flatten()]

        rmask = torch.zeros(DESTINATIONS, dtype=torch.bool)
        rmask[l2p[3 * (N_COG_BITS + N_EVAL_BITS) :]] = True
        emask = torch.zeros(DESTINATIONS, dtype=torch.bool)
        emask[l2p[3 * N_COG_BITS : 3 * (N_COG_BITS + N_EVAL_BITS)]] = True
        b1mask = torch.zeros(DESTINATIONS, dtype=torch.bool)
        b1mask[BANK0_LEN:] = True
        return cls(l2p, peer1, peer2, rmask, emask, b1mask, l2p.reshape(TOTAL_BITS, 3))

    @property
    def wiring(self) -> ProposeWiring:
        return ProposeWiring(self.logical_to_physical[3 * (N_COG_BITS + N_EVAL_BITS) :], self.peer1, self.peer2)

    @property
    def cog_addresses(self) -> Tensor:
        return self.logical_to_physical[: 3 * N_COG_BITS]

    @property
    def eval_addresses(self) -> Tensor:
        return self.logical_to_physical[3 * N_COG_BITS : 3 * (N_COG_BITS + N_EVAL_BITS)]

    def pack(self, cog_bits_vals: Tensor, eval_bits_vals: Tensor, r_bits_vals: Tensor) -> Tensor:
        if (
            cog_bits_vals.shape != (N_COG_BITS,)
            or eval_bits_vals.shape != (N_EVAL_BITS,)
            or r_bits_vals.shape != (REPAIR_BITS,)
        ):
            raise ValueError("Invalid bit shapes for C4Layout.pack")
        logical = torch.cat((cog_bits_vals, eval_bits_vals, r_bits_vals)).repeat_interleave(3)
        return torch.zeros_like(logical).scatter(0, self.logical_to_physical, logical).clamp(
            -DOMAIN_BOUND, DOMAIN_BOUND
        )


def quantize_eval_model(model: EvalNet) -> Tensor:
    """Encode all 45 EvalNet weights into 360 bipolar bits initialized at +/- DOMAIN_BOUND."""
    flat = torch.cat([p.detach().flatten() for p in model.parameters()])
    if flat.numel() != EVAL_PARAMS:
        raise ValueError(f"Expected {EVAL_PARAMS} eval params, got {flat.numel()}")
    rem = flat.clamp(-W_MAX, W_MAX).clone()
    bits = torch.empty((EVAL_PARAMS, K_PLANES), dtype=torch.float32)
    for b, step in enumerate(BIT_STEPS):
        bit = torch.where(rem >= 0, torch.ones_like(rem), -torch.ones_like(rem))
        bits[:, b] = bit
        rem = rem - bit * step
    return (bits.flatten() * DOMAIN_BOUND).detach()


def _decode_from_bits(values: Tensor, addrs: Tensor, n_params: int, net: nn.Module) -> nn.Module:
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


def decode_cog_model(values: Tensor, layout: C4Layout) -> W1RNN:
    return _decode_from_bits(values, layout.cog_addresses, COG_PARAMS, W1RNN(4))  # type: ignore[return-value]


def decode_eval_model(values: Tensor, layout: C4Layout) -> EvalNet:
    return _decode_from_bits(values, layout.eval_addresses, EVAL_PARAMS, EvalNet())  # type: ignore[return-value]


@torch.no_grad()
def internal_telemetry(vals_1: Tensor, layout: C4Layout, last_delta_abs: float) -> Tensor:
    """Extract strictly internal substrate and autonomous self-probe telemetry (dim=9).

    Reads ZERO external observations, ZERO external targets/loss, ZERO oracle
    bit reference signs, and ZERO true environmental hazard loads.
    """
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
    "BANK0_LEN", "BANK1_LEN", "BIT_STEPS", "COG_MSB_INDICES", "COG_PARAMS",
    "COV_GAIN", "DESTINATIONS", "DOMAIN_BOUND", "EVAL_HID", "EVAL_IN",
    "EVAL_PARAMS", "K_PLANES", "N_COG_BITS", "N_EVAL_BITS", "REPAIR_BITS",
    "SELF_PROBE_OBS", "STEP_BOUND", "TOTAL_BITS", "U_MAX", "U_MIN", "W_MAX",
    "C4Layout", "EvalNet", "ProposeWiring", "cov_from_probs", "decode_cog_model",
    "decode_eval_model", "internal_telemetry", "load_from_cov",
    "propose_delta_batched", "quantize_cog_model", "quantize_eval_model",
]
