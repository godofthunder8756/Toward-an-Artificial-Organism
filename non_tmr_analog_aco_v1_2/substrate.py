"""Dual-Bank Continuous Analog Holographic Superposition Stuart-Landau / Allee Substrate (v1.1).

Independent cross-architecture replication of operational N1-N5 ACO closure (Gap L4-3):
  - ZERO bit-planes, ZERO binary quantization, ZERO TMR triplets, ZERO majority voting, ZERO protected weights.
  - Physical state: z in [-4.0, +4.0]^{1024} (two continuous analog banks of D_BANK = 512 floats each).
  - Orthonormal holographic frames Q0, Q1 in R^{512 x 171} (341 orthogonal thermal bath modes per bank)
    embed ALL 171 continuous floats (123 W1RNN + 45 EvalNet + 3 vulnerable R_analog per bank) directly
    as continuous linear projections:
      w_cog  = 0.5 * (Q0_cog^T  z0 + Q1_cog^T  z1)
      w_eval = 0.5 * (Q0_eval^T z0 + Q1_eval^T z1)
      w_r_b  = Q_b_R^T z_b   (3 vulnerable Stuart-Landau/Allee floats per bank)
  - Physical advantages:
      1. First-order symmetric bank norm cancellation ((1-d)+(1+d))/2 = 1 prevents calm feedback runaway.
      2. Losing either bank cuts effective synaptic gain by 50% (severe Brier degradation); losing both -> 0.750.
      3. Unmasked orthogonal bath damping g_orth keeps orthogonal thermal energy oe_tot an exact internal
         thermometer without hiding storm stress while boosted.
      4. Exact 0 -> 0 deletion stillness: at z = 0, w = 0, m(0) == 0 identically.
"""
from __future__ import annotations

from dataclasses import dataclass

import torch
from torch import Tensor, nn

from aco_bridge_v1_1.substrate import cov_from_probs
from c4_n4_v1.substrate import EVAL_PARAMS, SELF_PROBE_OBS, EvalNet
from w1_n2_v1.models import W1RNN

P_COG = 123
P_EVAL = EVAL_PARAMS   # 45
P_R_BANK = 3
P_R = 2 * P_R_BANK     # 6 total vulnerable R_analog floats
P_TOT = P_COG + P_EVAL + P_R_BANK  # 171 per bank

D_BANK = 512
D_TOT = 2 * D_BANK     # 1,024 continuous analog floats
Z_BOUND = 4.0
R_SCALE = 300.0
ORTH_TEL_SCALE = 70.0
COV_TANH_GAIN = 35.0
LOAD_AMP = 0.30


def load_from_cov(cov: Tensor) -> Tensor:
    """Smooth saturating continuous analog bank-load routing in [0.20, 0.80]."""
    return 0.50 - LOAD_AMP * torch.tanh(COV_TANH_GAIN * cov)


@dataclass(frozen=True)
class AnalogSupLayout:
    q0: Tensor  # (512, 171) orthonormal columns
    q1: Tensor  # (512, 171) orthonormal columns

    @classmethod
    def create(cls, seed: int) -> AnalogSupLayout:
        g = torch.Generator().manual_seed(seed)
        q0, _ = torch.linalg.qr(torch.randn(D_BANK, P_TOT, generator=g), mode="reduced")
        q1, _ = torch.linalg.qr(torch.randn(D_BANK, P_TOT, generator=g), mode="reduced")
        return cls(q0.contiguous(), q1.contiguous())

    def pack(self, w_cog: Tensor, w_eval: Tensor, w_r: Tensor) -> Tensor:
        if w_cog.shape != (P_COG,) or w_eval.shape != (P_EVAL,) or w_r.shape != (P_R,):
            raise ValueError("Invalid parameter shapes for AnalogSupLayout.pack")
        w0 = torch.cat((w_cog, w_eval, w_r[:P_R_BANK]))
        w1 = torch.cat((w_cog, w_eval, w_r[P_R_BANK:]))
        return torch.cat((self.q0 @ w0, self.q1 @ w1)).clamp(-Z_BOUND, Z_BOUND)

    def decode_batched(self, zs: Tensor) -> tuple[Tensor, Tensor, Tensor]:
        w0 = zs[:, :D_BANK] @ self.q0
        w1 = zs[:, D_BANK:] @ self.q1
        w_cog = 0.5 * (w0[:, :P_COG] + w1[:, :P_COG])
        w_eval = 0.5 * (w0[:, P_COG : P_COG + P_EVAL] + w1[:, P_COG : P_COG + P_EVAL])
        w_r = torch.cat((w0[:, P_COG + P_EVAL :], w1[:, P_COG + P_EVAL :]), dim=1)
        return w_cog, w_eval, w_r

    def eval_basis(self) -> tuple[Tensor, Tensor]:
        return (
            self.q0[:, P_COG : P_COG + P_EVAL],
            self.q1[:, P_COG : P_COG + P_EVAL],
        )

    def r_basis(self) -> tuple[Tensor, Tensor]:
        return (
            self.q0[:, P_COG + P_EVAL :],
            self.q1[:, P_COG + P_EVAL :],
        )


def load_vec_into(net: nn.Module, vec: Tensor) -> nn.Module:
    off = 0
    sd = {}
    for k, v in net.state_dict().items():
        n = v.numel()
        sd[k] = vec[off : off + n].reshape(v.shape)
        off += n
    net.load_state_dict(sd)
    return net


def decode_cog_model(z: Tensor, layout: AnalogSupLayout) -> W1RNN:
    wc = layout.decode_batched(z.unsqueeze(0))[0][0]
    return load_vec_into(W1RNN(4), wc)  # type: ignore[return-value]


def decode_eval_model(z: Tensor, layout: AnalogSupLayout) -> EvalNet:
    we = layout.decode_batched(z.unsqueeze(0))[1][0]
    return load_vec_into(EvalNet(), we)  # type: ignore[return-value]


def stuart_landau_maint_batched(
    p: Tensor, n: Tensor, wr: Tensor, g_man: Tensor, g_orth: Tensor | None = None
) -> Tensor:
    """Vulnerable continuous analog Stuart-Landau / Allee restoring vector field.

    Strictly zero at z = 0 (wr = 0, p = 0, n = 0 -> 0.0).
    """
    if g_orth is None:
        g_orth = g_man
    a = wr[:, 0:1].clamp(min=0.0)
    b = wr[:, 1:2].clamp(min=0.0)
    c = wr[:, 2:3].clamp(min=0.0)
    r2 = p.pow(2).sum(dim=1, keepdim=True) / R_SCALE
    return g_man * (a * p - b * r2 * p) - g_orth * (c * n)


@torch.no_grad()
def analog_telemetry(z: Tensor, layout: AnalogSupLayout, last_effort: float) -> Tensor:
    """Strictly internal analog field telemetry (dim=9); zero external norms or ground-truth labels."""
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
        float(sp[0, 2]), float(sp[1, 2]), float(0.5 * (sp[0, 0] + sp[1, 1])),
    ], dtype=torch.float32)


__all__ = [
    "COV_TANH_GAIN", "LOAD_AMP", "D_BANK", "D_TOT", "ORTH_TEL_SCALE", "P_COG", "P_EVAL", "P_R",
    "P_R_BANK", "P_TOT", "R_SCALE", "Z_BOUND",
    "AnalogSupLayout", "EvalNet", "analog_telemetry", "cov_from_probs",
    "decode_cog_model", "decode_eval_model", "load_from_cov", "load_vec_into",
    "stuart_landau_maint_batched",
]
