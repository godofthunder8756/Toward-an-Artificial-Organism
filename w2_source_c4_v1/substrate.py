"""Vulnerable 7,983-trace substrate for Gap-Closure Step 3 (W2 + source-attributed C4).

Embeds ALL three vulnerable modules inside ONE shared bounded domain [-4.0, +4.0]
with K=8 signed bipolar bit-planes, triple-modular redundancy, and ZERO protected
weights:
  - W2RNN(6):               244 params x 8 = 1,952 logical bits (5,856 traces)
  - SourceEvalNet(11->6->2): 86 params x 8 =   688 logical bits (2,064 traces)
  - R_maint:                 21 logical bits (                      63 traces)
Total = 2,661 logical bits = 7,983 vulnerable physical traces:
  - Bank 0: 976 cog + 344 eval + 10 R = 1,330 bits = 3,990 traces
  - Bank 1: 976 cog + 344 eval + 11 R = 1,331 bits = 3,993 traces

Also defines the parameter-matched non-recurrent D-RPT rival (FFHistNet8, 263 params)
and the physically isolated dual-channel D-GWT rival (SplitChannelW2RNN, 228 params).
"""
from __future__ import annotations

from dataclasses import dataclass

import torch
from torch import Tensor, nn

from aco_bridge_v1_1.substrate import (
    BIT_STEPS, K_PLANES, ProposeWiring, W_MAX, propose_delta_batched,
)
from sub_a1_phase_a_v2.model import DOMAIN_BOUND, REPAIR_BITS, STEP_BOUND
from w2_source_c4_v1.world import (
    FF_WINDOW, N_CONSUMERS, OBS_DIM, fo_uncertainty_features, make_self_probe_w2,
)

W2_HID = 6
COG_PARAMS = (3 * W2_HID * OBS_DIM + 3 * W2_HID * W2_HID + 6 * W2_HID) + (W2_HID * N_CONSUMERS + N_CONSUMERS)  # 216 + 28 = 244
N_COG_BITS = COG_PARAMS * K_PLANES                                                                              # 1,952
COG_MSB_INDICES = torch.arange(0, N_COG_BITS, K_PLANES, dtype=torch.long)

EVAL_IN = 11   # 9 internal telemetry + 2 first-order content uncertainty features (fo_entropy, fo_cons_gap)
EVAL_HID = 6
EVAL_OUT = 2   # [logit_internal_damage, logit_external_noise]
EVAL_PARAMS = EVAL_IN * EVAL_HID + EVAL_HID + EVAL_HID * EVAL_OUT + EVAL_OUT                                    # 86
N_EVAL_BITS = EVAL_PARAMS * K_PLANES                                                                            # 688

TOTAL_BITS = N_COG_BITS + N_EVAL_BITS + REPAIR_BITS                                                             # 2,661
DESTINATIONS = 3 * TOTAL_BITS                                                                                   # 7,983
BANK0_COG_BITS = N_COG_BITS // 2                                                                                # 976
BANK0_EVAL_BITS = N_EVAL_BITS // 2                                                                              # 344
BANK0_BITS = BANK0_COG_BITS + BANK0_EVAL_BITS + 10                                                              # 1,330
BANK1_BITS = TOTAL_BITS - BANK0_BITS                                                                            # 1,331
BANK0_LEN = 3 * BANK0_BITS                                                                                      # 3,990
BANK1_LEN = 3 * BANK1_BITS                                                                                      # 3,993

SELF_PROBE_W2 = make_self_probe_w2()


class W2RNN(nn.Module):
    """Unified recurrent workspace model (244 params) over variable-horizon W2."""

    def __init__(self, hidden_size: int = W2_HID) -> None:
        super().__init__()
        self.hidden_size = hidden_size
        self.cell = nn.GRUCell(OBS_DIM, hidden_size)
        self.head = nn.Linear(hidden_size, N_CONSUMERS)

    def forward_logits(self, obs: Tensor) -> Tensor:
        h = torch.zeros(obs.shape[0], self.hidden_size, dtype=obs.dtype)
        for t in range(obs.shape[1]):
            h = self.cell(obs[:, t], h)
        return self.head(h)


class FFHistNet8(nn.Module):
    """D-RPT non-recurrent rival (263 params > 244): sees only the last FF_WINDOW=8 steps."""

    def __init__(self, hid: int = 7) -> None:
        super().__init__()
        self.fc1 = nn.Linear(FF_WINDOW * OBS_DIM, hid)
        self.fc2 = nn.Linear(hid, N_CONSUMERS)

    def forward_logits(self, obs: Tensor) -> Tensor:
        win = obs[:, -FF_WINDOW:, :].reshape(obs.shape[0], -1)
        return self.fc2(torch.tanh(self.fc1(win)))


class SplitChannelW2RNN(nn.Module):
    """D-GWT modular rival (228 params): physically isolated A/B recurrent streams + linear consumer heads.

    Each stream retains arbitrary-lag z_A or z_B independently, but without a shared
    nonlinear workspace binding h_A and h_B, linear readouts cannot compute z_A XOR z_B.
    """

    def __init__(self, ch_hid: int = 4) -> None:
        super().__init__()
        self.ch_hid = ch_hid
        self.cell_a = nn.GRUCell(2, ch_hid)
        self.cell_b = nn.GRUCell(2, ch_hid)
        self.head = nn.Linear(2 * ch_hid, N_CONSUMERS)

    def forward_logits(self, obs: Tensor) -> Tensor:
        ha = torch.zeros(obs.shape[0], self.ch_hid, dtype=obs.dtype)
        hb = torch.zeros(obs.shape[0], self.ch_hid, dtype=obs.dtype)
        for t in range(obs.shape[1]):
            ha = self.cell_a(obs[:, t, 0:2], ha)
            hb = self.cell_b(obs[:, t, 2:4], hb)
        return self.head(torch.cat((ha, hb), dim=-1))


class SourceEvalNet(nn.Module):
    """Vulnerable 86-parameter content-and-source-attributed C4 evaluator.

    Combines internal substrate/self-probe telemetry (9) + first-order content uncertainty (2)
    to independently score [internal_substrate_damage, external_sensor_noise].
    """

    def __init__(self) -> None:
        super().__init__()
        self.fc1 = nn.Linear(EVAL_IN, EVAL_HID)
        self.fc2 = nn.Linear(EVAL_HID, EVAL_OUT)

    def forward_logits(self, feat: Tensor) -> Tensor:
        return self.fc2(torch.tanh(self.fc1(feat)))


@dataclass(frozen=True)
class W2C4Layout:
    logical_to_physical: Tensor
    peer1: Tensor
    peer2: Tensor
    repair_mask: Tensor
    eval_mask: Tensor
    bank1_mask: Tensor
    triplet_addresses: Tensor

    @classmethod
    def create(cls, seed: int) -> W2C4Layout:
        gen = torch.Generator().manual_seed(seed)
        cp = torch.randperm(N_COG_BITS, generator=gen)
        ep = torch.randperm(N_EVAL_BITS, generator=gen)
        rp = torch.randperm(REPAIR_BITS, generator=gen)
        off_e = N_COG_BITS
        off_r = off_e + N_EVAL_BITS
        b0 = torch.cat((cp[:BANK0_COG_BITS], off_e + ep[:BANK0_EVAL_BITS], off_r + rp[:10]))
        b1 = torch.cat((cp[BANK0_COG_BITS:], off_e + ep[BANK0_EVAL_BITS:], off_r + rp[10:]))
        l2p = torch.empty(DESTINATIONS, dtype=torch.long)
        l2p[(b0[:, None] * 3 + torch.arange(3)[None, :]).flatten()] = torch.randperm(BANK0_LEN, generator=gen)
        l2p[(b1[:, None] * 3 + torch.arange(3)[None, :]).flatten()] = BANK0_LEN + torch.randperm(BANK1_LEN, generator=gen)

        logical = torch.arange(DESTINATIONS).reshape(-1, 3)
        peer1 = torch.empty(DESTINATIONS, dtype=torch.long)
        peer2 = torch.empty_like(peer1)
        peer1[l2p] = l2p[logical.roll(-1, dims=1).flatten()]
        peer2[l2p] = l2p[logical.roll(-2, dims=1).flatten()]

        emask = torch.zeros(DESTINATIONS, dtype=torch.bool)
        emask[l2p[3 * off_e : 3 * off_r]] = True
        rmask = torch.zeros(DESTINATIONS, dtype=torch.bool)
        rmask[l2p[3 * off_r :]] = True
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

    def pack(self, cog_bits: Tensor, eval_bits: Tensor, r_bits: Tensor) -> Tensor:
        if cog_bits.shape != (N_COG_BITS,) or eval_bits.shape != (N_EVAL_BITS,) or r_bits.shape != (REPAIR_BITS,):
            raise ValueError("Invalid bit shapes for W2C4Layout.pack")
        logical = torch.cat((cog_bits, eval_bits, r_bits)).repeat_interleave(3)
        return torch.zeros_like(logical).scatter(0, self.logical_to_physical, logical).clamp(
            -DOMAIN_BOUND, DOMAIN_BOUND
        )


def _quantize_module(model: nn.Module, expected_params: int) -> Tensor:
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


def quantize_w2_cog(model: W2RNN) -> Tensor:
    return _quantize_module(model, COG_PARAMS)


def quantize_source_eval(model: SourceEvalNet) -> Tensor:
    return _quantize_module(model, EVAL_PARAMS)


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


def decode_w2_cog(values: Tensor, layout: W2C4Layout) -> W2RNN:
    return _decode_bits(values, layout.cog_addresses, COG_PARAMS, W2RNN())  # type: ignore[return-value]


def decode_source_eval(values: Tensor, layout: W2C4Layout) -> SourceEvalNet:
    return _decode_bits(values, layout.eval_addresses, EVAL_PARAMS, SourceEvalNet())  # type: ignore[return-value]


@torch.no_grad()
def source_eval_features(vals_1: Tensor, layout: W2C4Layout, last_delta_abs: float, live_probs: Tensor) -> Tensor:
    """Strictly internal substrate telemetry (9) + first-order world-readout uncertainty (2) = 11 dims."""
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
    m_live = decode_w2_cog(vals_1, layout)
    sp = torch.sigmoid(m_live.forward_logits(SELF_PROBE_W2))
    fo_ent, fo_gap = fo_uncertainty_features(live_probs)
    return torch.tensor([
        mean_abs, low_frac, disagree, spread, bank_asym, r_sat,
        float(sp[0, 2]), float(sp[1, 2]), float(0.5 * (sp[0, 0] + sp[1, 1])),
        fo_ent, fo_gap,
    ], dtype=torch.float32)


__all__ = [
    "BANK0_LEN", "BANK1_LEN", "COG_MSB_INDICES", "COG_PARAMS", "DESTINATIONS",
    "DOMAIN_BOUND", "EVAL_HID", "EVAL_IN", "EVAL_OUT", "EVAL_PARAMS", "K_PLANES",
    "N_COG_BITS", "N_EVAL_BITS", "REPAIR_BITS", "SELF_PROBE_W2", "STEP_BOUND",
    "TOTAL_BITS", "W2_HID", "FFHistNet8", "ProposeWiring", "SourceEvalNet",
    "SplitChannelW2RNN", "W2C4Layout", "W2RNN", "decode_source_eval",
    "decode_w2_cog", "propose_delta_batched", "quantize_source_eval",
    "quantize_w2_cog", "source_eval_features",
]
