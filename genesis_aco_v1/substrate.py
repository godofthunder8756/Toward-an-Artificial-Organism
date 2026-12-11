"""Endogenous Genesis Continuous Analog Holographic Substrate (`genesis_aco_v1`).

ZERO offline neural pretraining, ZERO external optimizer state (no Adam/momentum buffers),
ZERO protected weights, ZERO bit-planes, ZERO TMR, ZERO supplied global clock, `E_INIT = 0.0`:
  - Per bank (D_BANK = 768, Q_b in R^{768 x 439}, 329 orthogonal thermal bath modes/bank):
      * 244 W2RNN(6) floats            (born random noise -> self-assembles online inside z)
      *  86 SourceEvalNet(11->6->2)    (born random noise -> self-assembles online inside z)
      *   3 R_analog floats            (born uncalibrated [6, 12, 3] -> homeostatically self-scales beta)
      *   4 P_plast floats             (biophysical amplitude ~3.0, thresholded relu(wp - 0.40), 7-sigma thermal immunity)
      * 100 PopValenceNet(3->12->4)    (born random noise -> self-assembles online inside z)
      *   2 SelfState floats           (born 0.0 -> accumulates cross-episode trauma biography)

Authorized under `L6_ETHICS_GOVERNANCE_RECORD_v1.md` (`bounded_finite_horizon = True`,
`open_ended_goal_preservation = False`, `c7_phenomenal_claim_made = False`).
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import torch
from torch import Tensor

from unified_aco_v1_2.substrate import (
    D_BANK, D_TOT, FFHistNet8, GAMMA_C, GAMMA_S, ORTH_DAMP_TARGET,
    ORTH_TEL_SCALE, P_COG, P_EVAL, P_R_BANK, P_SELF, P_VAL, PopValenceNet,
    R_SCALE, SELF_PROBE_W2, SIGMA_C, SIGMA_S, STIFF_TARGET, SourceEvalNet,
    SplitChannelW2RNN, U_MAX, U_MIN, W2RNN, Z_BOUND, fo_inv_features,
    load_vec_into, unified_valence_broadcast,
)

P_P_BANK = 4   # (wp_cog, wp_eval, wp_val, wp_r) vulnerable plasticity channels at biophysical SNR ~3.0
P_TOT = P_COG + P_EVAL + P_R_BANK + P_P_BANK + P_VAL + P_SELF  # 439 (329 orthogonal bath modes/bank)
WP_THRESH = 0.40


def active_plast_gain(wp_val: float, scale: float, max_val: float) -> float:
    """Biophysical thresholded plasticity channel: rejects subthreshold Brownian noise (<0.40) and stays 0 at z=0."""
    return min(max_val, scale * max(0.0, wp_val - WP_THRESH))


def stateless_rms_step(grad: Tensor, lr: float, *, max_step: float = 0.75) -> Tensor:
    """Zero-external-state instantaneous RMS-normalized local plasticity write into z."""
    if lr <= 0.0:
        return torch.zeros_like(grad)
    rms = float(torch.sqrt(grad.pow(2).mean() + 1e-6).item())
    step = -(lr / max(rms, 0.02)) * grad
    sn = float(step.norm().item())
    if sn > max_step:
        step = step * (max_step / sn)
    return step


@dataclass(frozen=True)
class GenesisLayout:
    q0: Tensor  # (768, 439)
    q1: Tensor  # (768, 439)

    @classmethod
    def create(cls, seed: int) -> GenesisLayout:
        g = torch.Generator().manual_seed(seed)
        q0, _ = torch.linalg.qr(torch.randn(D_BANK, P_TOT, generator=g), mode="reduced")
        q1, _ = torch.linalg.qr(torch.randn(D_BANK, P_TOT, generator=g), mode="reduced")
        return cls(q0.contiguous(), q1.contiguous())

    def pack(
        self, w_cog: Tensor, w_eval: Tensor, w_r: Tensor, w_p: Tensor, w_v: Tensor, w_s: Tensor
    ) -> Tensor:
        if (
            w_cog.shape != (P_COG,)
            or w_eval.shape != (P_EVAL,)
            or w_r.shape != (2 * P_R_BANK,)
            or w_p.shape != (2 * P_P_BANK,)
            or w_v.shape != (P_VAL,)
            or w_s.shape != (P_SELF,)
        ):
            raise ValueError("Invalid parameter shapes for GenesisLayout.pack")
        w0 = torch.cat((w_cog, w_eval, w_r[:P_R_BANK], w_p[:P_P_BANK], w_v, w_s))
        w1 = torch.cat((w_cog, w_eval, w_r[P_R_BANK:], w_p[P_P_BANK:], w_v, w_s))
        return torch.cat((self.q0 @ w0, self.q1 @ w1)).clamp(-Z_BOUND, Z_BOUND)

    def decode(self, z: Tensor) -> tuple[Tensor, Tensor, Tensor, Tensor, Tensor, Tensor]:
        w0 = self.q0.T @ z[:D_BANK]
        w1 = self.q1.T @ z[D_BANK:]
        o_e = P_COG
        o_r = o_e + P_EVAL
        o_p = o_r + P_R_BANK
        o_v = o_p + P_P_BANK
        o_s = o_v + P_VAL
        return (
            0.5 * (w0[:o_e] + w1[:o_e]),
            0.5 * (w0[o_e:o_r] + w1[o_e:o_r]),
            torch.cat((w0[o_r:o_p], w1[o_r:o_p])),
            0.5 * (w0[o_p:o_v] + w1[o_p:o_v]),
            0.5 * (w0[o_v:o_s] + w1[o_v:o_s]),
            0.5 * (w0[o_s:] + w1[o_s:]),
        )

    def cog_basis(self) -> tuple[Tensor, Tensor]:
        return self.q0[:, :P_COG], self.q1[:, :P_COG]

    def eval_basis(self) -> tuple[Tensor, Tensor]:
        return self.q0[:, P_COG : P_COG + P_EVAL], self.q1[:, P_COG : P_COG + P_EVAL]

    def r_basis(self) -> tuple[Tensor, Tensor]:
        s = P_COG + P_EVAL
        return self.q0[:, s : s + P_R_BANK], self.q1[:, s : s + P_R_BANK]

    def plast_basis(self) -> tuple[Tensor, Tensor]:
        s = P_COG + P_EVAL + P_R_BANK
        return self.q0[:, s : s + P_P_BANK], self.q1[:, s : s + P_P_BANK]

    def valence_basis(self) -> tuple[Tensor, Tensor]:
        s = P_COG + P_EVAL + P_R_BANK + P_P_BANK
        return self.q0[:, s : s + P_VAL], self.q1[:, s : s + P_VAL]

    def self_basis(self) -> tuple[Tensor, Tensor]:
        s = P_COG + P_EVAL + P_R_BANK + P_P_BANK + P_VAL
        return self.q0[:, s:], self.q1[:, s:]


def decode_cog_model(z: Tensor, layout: GenesisLayout) -> W2RNN:
    return load_vec_into(W2RNN(), layout.decode(z)[0])  # type: ignore[return-value]


def decode_eval_model(z: Tensor, layout: GenesisLayout) -> SourceEvalNet:
    return load_vec_into(SourceEvalNet(), layout.decode(z)[1])  # type: ignore[return-value]


def decode_valence_model(z: Tensor, layout: GenesisLayout) -> PopValenceNet:
    return load_vec_into(PopValenceNet(), layout.decode(z)[4])  # type: ignore[return-value]


@torch.no_grad()
def genesis_telemetry(
    z: Tensor, layout: GenesisLayout, last_effort: float, fo_ent: float, fo_cons: float
) -> Tensor:
    z0, z1 = z[:D_BANK], z[D_BANK:]
    w0 = layout.q0.T @ z0
    w1 = layout.q1.T @ z1
    p0 = layout.q0 @ w0
    p1 = layout.q1 @ w1
    nr0 = float(p0.norm().item()) / 35.0
    nr1 = float(p1.norm().item()) / 35.0
    oe0 = ORTH_TEL_SCALE * float((z0 - p0).norm().item()) / (D_BANK ** 0.5)
    oe1 = ORTH_TEL_SCALE * float((z1 - p1).norm().item()) / (D_BANK ** 0.5)
    oe_tot = (oe0 ** 2 + oe1 ** 2) ** 0.5
    wc = 0.5 * (w0[:P_COG] + w1[:P_COG])
    sp = torch.sigmoid(load_vec_into(W2RNN(), wc).forward_logits(SELF_PROBE_W2))
    return torch.tensor([
        nr0, nr1, oe0, oe1, oe_tot, last_effort,
        abs(float(sp[0, 0].item()) - 0.5),
        abs(float(sp[1, 1].item()) - 0.5),
        0.5 * (abs(float(sp[0, 3].item()) - 0.5) + abs(float(sp[1, 3].item()) - 0.5)),
        fo_ent, fo_cons,
    ], dtype=torch.float32)


@torch.no_grad()
def bank_async_step(
    z_b: Tensor,
    q_b: Tensor,
    dt: float,
    l_b: float,
    u_b: float,
    effort: float,
    storm_mult: float,
    gen: torch.Generator,
    *,
    no_write: bool = False,
) -> tuple[Tensor, float]:
    if dt <= 0.0:
        return z_b, 0.0
    n_sub = max(1, min(16, int(math.ceil(dt / 0.02))))
    h = dt / n_sub
    sqrt_h = math.sqrt(h)
    gm = 0.0 if no_write else (u_b * effort)
    go = 0.0 if no_write else u_b
    o_r = P_COG + P_EVAL
    max_m = 0.0
    for _ in range(n_sub):
        wb = q_b.T @ z_b
        pb = q_b @ wb
        wr = wb[o_r : o_r + P_R_BANK]
        st = max(0.0, float(wr[0].item()))
        be = max(0.0, float(wr[1].item()))
        od = max(0.0, float(wr[2].item()))
        p_sq = float((pb * pb).sum().item())
        allee = st - be * (p_sq / R_SCALE)
        m_vec = (gm * allee) * pb - (go * od) * (z_b - pb)
        mn = float(m_vec.norm().item())
        if mn > max_m:
            max_m = mn
        drift = m_vec - (GAMMA_S * storm_mult * l_b) * pb - (GAMMA_C * storm_mult) * (z_b - pb)
        noise = (SIGMA_S * storm_mult * math.sqrt(max(l_b, 0.05))) * torch.randn(D_BANK, generator=gen)
        z_b = (z_b + h * drift + sqrt_h * noise).clamp(-Z_BOUND, Z_BOUND)
    return z_b, max_m


__all__ = [
    "D_BANK", "D_TOT", "FFHistNet8", "GAMMA_C", "GAMMA_S", "GenesisLayout",
    "ORTH_DAMP_TARGET", "ORTH_TEL_SCALE", "P_COG", "P_EVAL", "P_P_BANK",
    "P_R_BANK", "P_SELF", "P_TOT", "P_VAL", "PopValenceNet", "R_SCALE",
    "SELF_PROBE_W2", "SIGMA_C", "SIGMA_S", "STIFF_TARGET", "SourceEvalNet",
    "SplitChannelW2RNN", "U_MAX", "U_MIN", "W2RNN", "WP_THRESH", "Z_BOUND",
    "active_plast_gain", "bank_async_step", "decode_cog_model",
    "decode_eval_model", "decode_valence_model", "fo_inv_features",
    "genesis_telemetry", "load_vec_into", "stateless_rms_step",
    "unified_valence_broadcast",
]
