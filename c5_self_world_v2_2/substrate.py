"""Vulnerable 6,039-trace substrate for Gate H5-A v2.2 (C5 + binary efference copy).

Embeds ALL five vulnerable modules inside ONE shared bounded domain [-4.0, +4.0]
with K=8 signed bipolar bit-planes, triple-modular redundancy, and ZERO protected
weights:
  - W1RNN(4):              123 params x 8 = 984 logical bits (2,952 traces)
  - EvalNet(9->4->1):       45 params x 8 = 360 logical bits (1,080 traces)
  - EffNet(4->4->3):        35 params x 8 = 280 logical bits (  840 traces)
  - SelfGateNet(3+3->3->1): 46 params x 8 = 368 logical bits (1,104 traces)
  - R_maint:                21 logical bits (                    63 traces)
Total = 2,013 logical bits = 6,039 vulnerable physical traces:
  - Bank 0: 492 cog + 180 E + 140 Eff + 184 S + 10 R = 1,006 bits = 3,018 traces
  - Bank 1: 492 cog + 180 E + 140 Eff + 184 S + 11 R = 1,007 bits = 3,021 traces

Key v2.2 remediations over v2.1:
  1. EffNet readout carries fixed physical scale 0.25 (matching [-0.25, +0.25]
     per-half-epoch telemetry deltas), giving 4x finer K=8 quantization accuracy
     while preserving exact EffNet(0) == 0 deletion control.
  2. SelfGateNet.out = Linear(SELF_HID, 1) reads STRICTLY s_next (removing the
     direct u_exo bypass in out), preventing mid-Wave-2 shutoffs while enforcing
     pure recurrent temporal state mediation on I6.
  3. Strict 1-bit binary exogenous assault indicator u_exo_t in {0.0, 1.0}
     makes Wave-1 and Wave-2 instantaneous inputs bit-for-bit identical.

Precautionary scope:
  - Bounded 72-epoch episodic trace with immediate termination;
    persistent_cross_episode_identity = False,
    persistent_global_valence_broadcast = False,
    open_ended_goal_preservation = False; strict X1-X5 compliance.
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

EFF_IN = 4
EFF_HID = 4
EFF_OUT = 3
EFF_PARAMS = EFF_IN * EFF_HID + EFF_HID + EFF_HID * EFF_OUT + EFF_OUT            # 35
N_EFF_BITS = EFF_PARAMS * K_PLANES                                                # 280
EFF_OUT_SCALE = 0.25

SELF_IN = 3
SELF_HID = 3
SELF_PARAMS = ((SELF_IN + SELF_HID) * SELF_HID + SELF_HID) * 2 + (SELF_HID + 1)  # 46
N_SELF_BITS = SELF_PARAMS * K_PLANES                                              # 368

TOTAL_BITS = N_COG_BITS + N_EVAL_BITS + N_EFF_BITS + N_SELF_BITS + REPAIR_BITS   # 2,013
DESTINATIONS = 3 * TOTAL_BITS                                                     # 6,039
BANK0_COG_BITS = N_COG_BITS // 2                                                  # 492
BANK0_EVAL_BITS = N_EVAL_BITS // 2                                                # 180
BANK0_EFF_BITS = N_EFF_BITS // 2                                                  # 140
BANK0_SELF_BITS = N_SELF_BITS // 2                                                # 184
BANK0_BITS = BANK0_COG_BITS + BANK0_EVAL_BITS + BANK0_EFF_BITS + BANK0_SELF_BITS + 10  # 1,006
BANK1_BITS = TOTAL_BITS - BANK0_BITS                                              # 1,007
BANK0_LEN = 3 * BANK0_BITS                                                        # 3,018
BANK1_LEN = 3 * BANK1_BITS                                                        # 3,021

REAFF_THRESH = 0.022


class EffNet(nn.Module):
    """Vulnerable 35-parameter self-supervised internal efference-copy forward model.

    Trained strictly on calm (1.0x) sensorimotor transitions with zero storm labels.
    """

    def __init__(self) -> None:
        super().__init__()
        self.fc1 = nn.Linear(EFF_IN, EFF_HID)
        self.fc2 = nn.Linear(EFF_HID, EFF_OUT)

    def forward(self, x_eff: Tensor) -> Tensor:
        return EFF_OUT_SCALE * self.fc2(torch.tanh(self.fc1(x_eff)))


class SelfGateNet(nn.Module):
    """Vulnerable 46-parameter recurrent gated temporal self-biography integrator.

    State-dependent update gate wz(cat(x_self, s_prev)) and candidate wh(cat(x_self, s_prev)),
    with readout out(s_next) depending strictly on recurrent state s_next.
    """

    def __init__(self) -> None:
        super().__init__()
        self.wz = nn.Linear(SELF_IN + SELF_HID, SELF_HID)
        self.wh = nn.Linear(SELF_IN + SELF_HID, SELF_HID)
        self.out = nn.Linear(SELF_HID, 1)

    def step(self, x_self: Tensor, s_prev: Tensor) -> tuple[Tensor, Tensor]:
        xs = torch.cat((x_self, s_prev), dim=-1)
        z = torch.sigmoid(self.wz(xs))
        h = torch.tanh(self.wh(xs))
        s_next = (1.0 - z) * s_prev + z * h
        logit = self.out(s_next).squeeze(-1)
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
class C5V22Layout:
    logical_to_physical: Tensor
    peer1: Tensor
    peer2: Tensor
    repair_mask: Tensor
    eval_mask: Tensor
    eff_mask: Tensor
    self_mask: Tensor
    bank1_mask: Tensor
    triplet_addresses: Tensor

    @classmethod
    def create(cls, seed: int) -> C5V22Layout:
        gen = torch.Generator().manual_seed(seed)
        cp = torch.randperm(N_COG_BITS, generator=gen)
        ep = torch.randperm(N_EVAL_BITS, generator=gen)
        fp = torch.randperm(N_EFF_BITS, generator=gen)
        sp = torch.randperm(N_SELF_BITS, generator=gen)
        rp = torch.randperm(REPAIR_BITS, generator=gen)
        off_e = N_COG_BITS
        off_f = off_e + N_EVAL_BITS
        off_s = off_f + N_EFF_BITS
        off_r = off_s + N_SELF_BITS
        b0 = torch.cat((
            cp[:BANK0_COG_BITS],
            off_e + ep[:BANK0_EVAL_BITS],
            off_f + fp[:BANK0_EFF_BITS],
            off_s + sp[:BANK0_SELF_BITS],
            off_r + rp[:10],
        ))
        b1 = torch.cat((
            cp[BANK0_COG_BITS:],
            off_e + ep[BANK0_EVAL_BITS:],
            off_f + fp[BANK0_EFF_BITS:],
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
        emask[l2p[3 * off_e : 3 * off_f]] = True
        fmask = torch.zeros(DESTINATIONS, dtype=torch.bool)
        fmask[l2p[3 * off_f : 3 * off_s]] = True
        smask = torch.zeros(DESTINATIONS, dtype=torch.bool)
        smask[l2p[3 * off_s : 3 * off_r]] = True
        rmask = torch.zeros(DESTINATIONS, dtype=torch.bool)
        rmask[l2p[3 * off_r :]] = True
        b1mask = torch.zeros(DESTINATIONS, dtype=torch.bool)
        b1mask[BANK0_LEN:] = True
        return cls(l2p, peer1, peer2, rmask, emask, fmask, smask, b1mask, l2p.reshape(TOTAL_BITS, 3))

    @property
    def wiring(self) -> ProposeWiring:
        return ProposeWiring(
            self.logical_to_physical[3 * (N_COG_BITS + N_EVAL_BITS + N_EFF_BITS + N_SELF_BITS) :],
            self.peer1,
            self.peer2,
        )

    @property
    def cog_addresses(self) -> Tensor:
        return self.logical_to_physical[: 3 * N_COG_BITS]

    @property
    def eval_addresses(self) -> Tensor:
        return self.logical_to_physical[3 * N_COG_BITS : 3 * (N_COG_BITS + N_EVAL_BITS)]

    @property
    def eff_addresses(self) -> Tensor:
        s = 3 * (N_COG_BITS + N_EVAL_BITS)
        return self.logical_to_physical[s : s + 3 * N_EFF_BITS]

    @property
    def self_addresses(self) -> Tensor:
        s = 3 * (N_COG_BITS + N_EVAL_BITS + N_EFF_BITS)
        return self.logical_to_physical[s : s + 3 * N_SELF_BITS]

    def pack(
        self, cog_bits: Tensor, eval_bits: Tensor, eff_bits: Tensor, self_bits: Tensor, r_bits: Tensor
    ) -> Tensor:
        if (
            cog_bits.shape != (N_COG_BITS,)
            or eval_bits.shape != (N_EVAL_BITS,)
            or eff_bits.shape != (N_EFF_BITS,)
            or self_bits.shape != (N_SELF_BITS,)
            or r_bits.shape != (REPAIR_BITS,)
        ):
            raise ValueError("Invalid bit shapes for C5V22Layout.pack")
        logical = torch.cat((cog_bits, eval_bits, eff_bits, self_bits, r_bits)).repeat_interleave(3)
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


def quantize_eff_model(model: EffNet) -> Tensor:
    return _quantize_module(model, EFF_PARAMS)


def quantize_self_model(model: SelfGateNet) -> Tensor:
    return _quantize_module(model, SELF_PARAMS)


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


def decode_cog_model(values: Tensor, layout: C5V22Layout) -> W1RNN:
    return _decode_bits(values, layout.cog_addresses, COG_PARAMS, W1RNN(4))  # type: ignore[return-value]


def decode_eval_model(values: Tensor, layout: C5V22Layout) -> EvalNet:
    return _decode_bits(values, layout.eval_addresses, EVAL_PARAMS, EvalNet())  # type: ignore[return-value]


def decode_eff_model(values: Tensor, layout: C5V22Layout) -> EffNet:
    return _decode_bits(values, layout.eff_addresses, EFF_PARAMS, EffNet())  # type: ignore[return-value]


def decode_self_model(values: Tensor, layout: C5V22Layout) -> SelfGateNet:
    return _decode_bits(values, layout.self_addresses, SELF_PARAMS, SelfGateNet())  # type: ignore[return-value]


@torch.no_grad()
def internal_telemetry(vals_1: Tensor, layout: C5V22Layout, last_delta_abs: float) -> Tensor:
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


@torch.no_grad()
def reafference_residual(
    tel_now: Tensor, tel_prev: Tensor, eff_net: EffNet, a_prev: float, *, zero_pred: bool = False
) -> float:
    """Action-compensated exogenous degradation residual r_eff = actual_delta - EffNet(tel_prev, a_prev)."""
    if zero_pred:
        pred_delta = torch.zeros(EFF_OUT, dtype=tel_prev.dtype)
    else:
        pred_delta = eff_net(torch.cat((tel_prev[:3], torch.tensor([a_prev], dtype=tel_prev.dtype))))
    err = (tel_now[:3] - tel_prev[:3]) - pred_delta
    return float((-err[0] + err[1] + err[2]).item())


@torch.no_grad()
def reafference_u_exo(
    tel_now: Tensor, tel_prev: Tensor, eff_net: EffNet, a_prev: float, *, zero_pred: bool = False
) -> float:
    """Strict 1-bit binary exogenous-assault indicator in {0.0, 1.0} preventing intensity shortcuts."""
    return 1.0 if reafference_residual(tel_now, tel_prev, eff_net, a_prev, zero_pred=zero_pred) >= REAFF_THRESH else 0.0


__all__ = [
    "BANK0_LEN", "BANK1_LEN", "COG_MSB_INDICES", "COG_PARAMS", "COV_GAIN",
    "DESTINATIONS", "DOMAIN_BOUND", "EFF_HID", "EFF_IN", "EFF_OUT", "EFF_OUT_SCALE",
    "EFF_PARAMS", "EVAL_PARAMS", "K_PLANES", "N_COG_BITS", "N_EFF_BITS", "N_EVAL_BITS",
    "N_SELF_BITS", "REAFF_THRESH", "REPAIR_BITS", "SELF_HID", "SELF_IN",
    "SELF_PARAMS", "STEP_BOUND", "TOTAL_BITS", "U_MAX", "U_MIN", "W_MAX",
    "C5V22Layout", "EffNet", "EvalNet", "ProposeWiring", "SelfGateNet",
    "cov_from_probs", "decode_cog_model", "decode_eff_model", "decode_eval_model",
    "decode_self_model", "internal_telemetry", "load_from_cov",
    "propose_delta_batched", "quantize_cog_model", "quantize_eff_model",
    "quantize_eval_model", "quantize_self_model", "reafference_residual",
    "reafference_u_exo",
]
