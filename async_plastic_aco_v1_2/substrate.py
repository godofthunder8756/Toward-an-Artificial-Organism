"""Asynchronous Continuous-Time + Vulnerable Online Plasticity Non-TMR Analog Substrate (`async_plastic_aco_v1`).

Closes BOTH Layer 0 architectural gaps simultaneously inside ONE 1,024-float continuous analog field
(zero bit-planes, zero TMR, zero protected weights, zero supplied synchronous global clock, zero offline
post-deployment optimizer):
  - L0-1 (Asynchronous event-driven continuous-time physics):
      Five independent unsynchronized Poisson processes (Bank-0 maintenance, Bank-1 maintenance,
      internal EvalNet appraisal, world observation arrivals, and online plasticity feedback) fire at
      exponential inter-arrival times over continuous physical time t in [0, T_LIFE]. Each physical bank
      integrates its own asynchronous elapsed interval dt_b = t - t_last_b independently.
  - L0-2 (Online post-deployment vulnerable plasticity):
      Embeds vulnerable plasticity gain parameters w_p = (lr_head, lr_rec) directly inside BOTH banks of
      z via orthonormal holographic frames Q0, Q1 in R^{512 x 173}:
        * 123 continuous W1RNN(4) floats
        *  45 continuous EvalNet(9->4->1) floats
        *   3 continuous vulnerable R_analog floats per bank (6 total)
        *   2 continuous vulnerable P_plast floats per bank (4 total; decoded via superposition)
      Survives a mid-life world-rule inversion (Y_XOR -> 1 - Y_XOR, cov -> -cov) via strictly local
      live gradient updates written directly into z, with exact 0 -> 0 deletion stillness and
      hardware-grounded plast_lesion subspace ablation.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import torch
from torch import Tensor
from torch.nn import functional as F

from aco_bridge_v1_1.substrate import COV_GAIN, U_MAX, U_MIN, cov_from_probs, load_from_cov
from c4_n4_v1.substrate import EVAL_PARAMS, SELF_PROBE_OBS, EvalNet
from non_tmr_analog_aco_v1_6.substrate import load_vec_into
from w1_n2_v1.models import W1RNN

P_COG = 123
P_EVAL = EVAL_PARAMS   # 45
P_R_BANK = 3
P_P_BANK = 2           # (lr_head, lr_rec) vulnerable online plasticity floats per bank
P_TOT = P_COG + P_EVAL + P_R_BANK + P_P_BANK  # 173 per bank (339 orthogonal bath modes/bank)

D_BANK = 512
D_TOT = 2 * D_BANK     # 1,024 continuous analog floats
Z_BOUND = 4.0
R_SCALE = 300.0
ORTH_TEL_SCALE = 70.0

GAMMA_C = 0.004
GAMMA_S = 1.00
SIGMA_C = 0.0004
SIGMA_S = 0.010
STIFF_TARGET = 6.00
ORTH_DAMP_TARGET = 3.00


def make_inverted_pop(pop: dict[str, object]) -> dict[str, object]:
    """Construct the mid-life inverted-XOR W1 world table (Y_XOR -> 1 - Y_XOR, cov -> -cov)."""
    tp = pop["true_post"].clone()
    tp[:, 2] = 1.0 - tp[:, 2]
    cov_inv = cov_from_probs(tp.float())
    return {**pop, "true_post": tp, "cov": cov_inv}


@dataclass(frozen=True)
class AsyncPlasticLayout:
    q0: Tensor  # (512, 173)
    q1: Tensor  # (512, 173)

    @classmethod
    def create(cls, seed: int) -> AsyncPlasticLayout:
        g = torch.Generator().manual_seed(seed)
        q0, _ = torch.linalg.qr(torch.randn(D_BANK, P_TOT, generator=g), mode="reduced")
        q1, _ = torch.linalg.qr(torch.randn(D_BANK, P_TOT, generator=g), mode="reduced")
        return cls(q0.contiguous(), q1.contiguous())

    def pack(self, w_cog: Tensor, w_eval: Tensor, w_r: Tensor, w_p: Tensor) -> Tensor:
        if (
            w_cog.shape != (P_COG,)
            or w_eval.shape != (P_EVAL,)
            or w_r.shape != (2 * P_R_BANK,)
            or w_p.shape != (2 * P_P_BANK,)
        ):
            raise ValueError("Invalid parameter shapes for AsyncPlasticLayout.pack")
        w0 = torch.cat((w_cog, w_eval, w_r[:P_R_BANK], w_p[:P_P_BANK]))
        w1 = torch.cat((w_cog, w_eval, w_r[P_R_BANK:], w_p[P_P_BANK:]))
        return torch.cat((self.q0 @ w0, self.q1 @ w1)).clamp(-Z_BOUND, Z_BOUND)

    def decode(self, z: Tensor) -> tuple[Tensor, Tensor, Tensor, Tensor]:
        w0 = self.q0.T @ z[:D_BANK]
        w1 = self.q1.T @ z[D_BANK:]
        w_cog = 0.5 * (w0[:P_COG] + w1[:P_COG])
        w_eval = 0.5 * (w0[P_COG : P_COG + P_EVAL] + w1[P_COG : P_COG + P_EVAL])
        r0 = w0[P_COG + P_EVAL : P_COG + P_EVAL + P_R_BANK]
        r1 = w1[P_COG + P_EVAL : P_COG + P_EVAL + P_R_BANK]
        w_r = torch.cat((r0, r1))
        w_p = 0.5 * (w0[P_COG + P_EVAL + P_R_BANK :] + w1[P_COG + P_EVAL + P_R_BANK :])
        return w_cog, w_eval, w_r, w_p

    def eval_basis(self) -> tuple[Tensor, Tensor]:
        return (
            self.q0[:, P_COG : P_COG + P_EVAL],
            self.q1[:, P_COG : P_COG + P_EVAL],
        )

    def r_basis(self) -> tuple[Tensor, Tensor]:
        s = P_COG + P_EVAL
        return (
            self.q0[:, s : s + P_R_BANK],
            self.q1[:, s : s + P_R_BANK],
        )

    def plast_basis(self) -> tuple[Tensor, Tensor]:
        s = P_COG + P_EVAL + P_R_BANK
        return (
            self.q0[:, s : s + P_P_BANK],
            self.q1[:, s : s + P_P_BANK],
        )


def decode_cog_model(z: Tensor, layout: AsyncPlasticLayout) -> W1RNN:
    wc = layout.decode(z)[0]
    return load_vec_into(W1RNN(4), wc)  # type: ignore[return-value]


def decode_eval_model(z: Tensor, layout: AsyncPlasticLayout) -> EvalNet:
    we = layout.decode(z)[1]
    return load_vec_into(EvalNet(), we)  # type: ignore[return-value]


@torch.no_grad()
def async_telemetry(z: Tensor, layout: AsyncPlasticLayout, last_effort: float) -> Tensor:
    """Strictly internal analog field telemetry (dim=9); rule-inversion-invariant self-probe sharpness."""
    z0, z1 = z[:D_BANK], z[D_BANK:]
    w0 = layout.q0.T @ z0
    w1 = layout.q1.T @ z1
    p0 = layout.q0 @ w0
    p1 = layout.q1 @ w1
    n0 = z0 - p0
    n1 = z1 - p1
    nr0 = float(p0.norm().item()) / 25.0
    nr1 = float(p1.norm().item()) / 25.0
    oe0 = ORTH_TEL_SCALE * float(n0.norm().item()) / (D_BANK ** 0.5)
    oe1 = ORTH_TEL_SCALE * float(n1.norm().item()) / (D_BANK ** 0.5)
    oe_tot = (oe0 ** 2 + oe1 ** 2) ** 0.5
    wc = 0.5 * (w0[:P_COG] + w1[:P_COG])
    sp = torch.sigmoid(load_vec_into(W1RNN(4), wc).forward_logits(SELF_PROBE_OBS))
    return torch.tensor([
        nr0, nr1, oe0, oe1, oe_tot, last_effort,
        abs(float(sp[0, 2].item()) - 0.5),
        abs(float(sp[1, 2].item()) - 0.5),
        0.5 * (abs(float(sp[0, 0].item()) - 0.5) + abs(float(sp[1, 1].item()) - 0.5)),
    ], dtype=torch.float32)


@torch.no_grad()
def bank_async_step(
    z_b: Tensor,
    q_b: Tensor,
    dt: float,
    l_b: float,
    u_b: float,
    mult: float,
    gt: float,
    *,
    no_write: bool,
    r_intercept: bool,
    eval_lesion: bool,
    plast_lesion: bool,
    fg: torch.Generator,
) -> tuple[Tensor, float]:
    """Advance ONE physical analog bank over its independent asynchronous continuous interval dt."""
    n_sub = max(1, int(math.ceil(dt / 0.02)))
    h = dt / n_sub
    qr = q_b[:, P_COG + P_EVAL : P_COG + P_EVAL + P_R_BANK]
    qe = q_b[:, P_COG : P_COG + P_EVAL]
    qp = q_b[:, P_COG + P_EVAL + P_R_BANK :]
    g_man = 0.0 if no_write else (gt * u_b)
    g_orth = 0.0 if no_write else u_b
    last_m_norm = 0.0
    for _ in range(n_sub):
        w = q_b.T @ z_b
        p = q_b @ w
        n = z_b - p
        wr = w[P_COG + P_EVAL : P_COG + P_EVAL + P_R_BANK]
        a = wr[0].clamp(min=0.0)
        b = wr[1].clamp(min=0.0)
        c = wr[2].clamp(min=0.0)
        r2 = p.pow(2).sum() / R_SCALE
        m = g_man * (a * p - b * r2 * p) - g_orth * (c * n)
        if r_intercept:
            m = m - qr @ (qr.T @ m)
        xi = torch.randn(D_BANK, generator=fg)
        z_b = (
            z_b
            + (-(GAMMA_C + l_b * GAMMA_S * mult) * z_b + m) * h
            + (SIGMA_C + l_b * SIGMA_S * mult) * (h ** 0.5) * xi
        ).clamp(-Z_BOUND, Z_BOUND)
        if eval_lesion:
            z_b = z_b - qe @ (qe.T @ z_b)
        if plast_lesion:
            z_b = z_b - qp @ (qp.T @ z_b)
        last_m_norm = float(m.norm().item()) / (D_BANK ** 0.5)
    return z_b, last_m_norm


def online_vulnerable_plasticity_step(
    z: Tensor, layout: AsyncPlasticLayout, obs_batch: Tensor, y_batch: Tensor
) -> Tensor:
    """Strictly local online post-deployment plasticity driven ONLY by vulnerable w_p inside z.

    Zero external Adam/momentum state; when z = 0 (or plast_lesion zeroes w_p), w_p == 0 -> dz == 0.
    """
    wc, _, _, wp = layout.decode(z)
    lr_head = float(wp[0].clamp(0.0, 1.5).item())
    lr_rec = float(wp[1].clamp(0.0, 0.5).item())
    if lr_head <= 1e-8 and lr_rec <= 1e-8:
        return z
    m = load_vec_into(W1RNN(4), wc.detach().clone())
    for p in m.parameters():
        p.requires_grad_(True)
    logits = m.forward_logits(obs_batch)
    loss = F.binary_cross_entropy_with_logits(logits, y_batch, reduction="none").sum(dim=1).mean()
    grads = torch.autograd.grad(loss, list(m.parameters()))
    g_flat = torch.cat([g.detach().flatten() for g in grads])
    dw_rec = g_flat[:-15].clamp(-1.5, 1.5) * (-lr_rec)
    dw_head = g_flat[-15:].clamp(-1.5, 1.5) * (-lr_head)
    dw = torch.cat((dw_rec, dw_head))
    z0 = (z[:D_BANK] + layout.q0[:, :P_COG] @ dw).clamp(-Z_BOUND, Z_BOUND)
    z1 = (z[D_BANK:] + layout.q1[:, :P_COG] @ dw).clamp(-Z_BOUND, Z_BOUND)
    return torch.cat((z0, z1))


__all__ = [
    "COV_GAIN", "D_BANK", "D_TOT", "GAMMA_C", "GAMMA_S", "ORTH_DAMP_TARGET",
    "ORTH_TEL_SCALE", "P_COG", "P_EVAL", "P_P_BANK", "P_R_BANK", "P_TOT",
    "R_SCALE", "SIGMA_C", "SIGMA_S", "STIFF_TARGET", "U_MAX", "U_MIN", "Z_BOUND",
    "AsyncPlasticLayout", "EvalNet", "async_telemetry", "bank_async_step",
    "cov_from_probs", "decode_cog_model", "decode_eval_model", "load_from_cov",
    "load_vec_into", "make_inverted_pop", "online_vulnerable_plasticity_step",
]
