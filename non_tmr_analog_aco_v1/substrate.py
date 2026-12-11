"""Continuous Analog Holographic Stuart-Landau / Allee Substrate (ZERO bit-planes, ZERO TMR, ZERO protected weights).

Independent cross-architecture replication of operational N1-N5 ACO closure (Gap L4-3):
  - State space: z in [-4.0, +4.0]^{1024} (two continuous analog banks of D_BANK = 512 floats each).
  - ZERO bit-planes, ZERO binary quantization, ZERO triple-modular bit copies, ZERO majority voting.
  - Holographic orthonormal subspace encoding: Q0 in R^{512 x 87}, Q1 in R^{512 x 87} (Q^T Q = I)
    embed ALL 174 continuous parameters directly as continuous linear projections w = Q^T z:
      * W1RNN(4):       123 continuous floats (62 in Bank 0, 61 in Bank 1, balanced random split)
      * EvalNet(9->4->1): 45 continuous floats (22 in Bank 0, 23 in Bank 1)
      * R_analog:          6 continuous floats (3 per bank: linear restoring gain a_b, cubic saturation b_b,
                                                orthogonal-subspace damping c_b)
  - Physical continuous Langevin SDE:
      dz_b = (-(gamma_c + l_b * gamma_s * mult) * z_b + m_b(z_b)) dt + (sigma_c + l_b * sigma_s * mult) dW_b
      m_b(z_b) = gain_b * (a_b(z_b) * p_b - b_b(z_b) * (||p_b||^2 / R_SCALE) * p_b - c_b(z_b) * n_b)
    where p_b = Q_b (Q_b^T z_b) is the manifold projection and n_b = z_b - p_b is orthogonal thermal noise.
  - Exact zero-deletion stillness: at z = 0, w = Q^T 0 = 0 -> a_b = b_b = c_b = 0, p_b = n_b = 0 -> m_b(0) == 0.
  - Self-coupled Allee / saddle-node bifurcation: because R_analog lives inside z_b itself, shrinking z_b
    shrinks both p_b and (a_b, b_b, c_b), creating a genuine supercritical bifurcation and yoked R-cascade.
"""
from __future__ import annotations

from dataclasses import dataclass

import torch
from torch import Tensor, nn

from aco_bridge_v1_1.substrate import COV_GAIN, U_MAX, U_MIN, cov_from_probs, load_from_cov
from c4_n4_v1.substrate import EVAL_PARAMS, SELF_PROBE_OBS, EvalNet
from w1_n2_v1.models import W1RNN

P_COG = 123
P_EVAL = EVAL_PARAMS   # 45
P_R = 6                # 3 continuous Stuart-Landau params per bank
P_COG_B0 = 62
P_COG_B1 = P_COG - P_COG_B0  # 61
P_EVAL_B0 = 22
P_EVAL_B1 = P_EVAL - P_EVAL_B0  # 23
P_B0 = P_COG_B0 + P_EVAL_B0 + 3  # 87
P_B1 = P_COG_B1 + P_EVAL_B1 + 3  # 87

D_BANK = 512
D_TOT = 2 * D_BANK     # 1,024 continuous analog floats
Z_BOUND = 4.0
R_SCALE = 500.0
ORTH_TEL_SCALE = 25.0


@dataclass(frozen=True)
class AnalogLayout:
    q0: Tensor        # (512, 87) orthonormal columns
    q1: Tensor        # (512, 87) orthonormal columns
    cog_perm: Tensor  # (123,) balanced permutation assigning cog params across Bank 0 & Bank 1
    cog_inv: Tensor   # (123,) inverse permutation

    @classmethod
    def create(cls, seed: int) -> AnalogLayout:
        g = torch.Generator().manual_seed(seed)
        q0, _ = torch.linalg.qr(torch.randn(D_BANK, P_B0, generator=g), mode="reduced")
        q1, _ = torch.linalg.qr(torch.randn(D_BANK, P_B1, generator=g), mode="reduced")
        perm = torch.randperm(P_COG, generator=g)
        inv = torch.argsort(perm)
        return cls(q0.contiguous(), q1.contiguous(), perm, inv)

    def pack(self, w_cog: Tensor, w_eval: Tensor, w_r: Tensor) -> Tensor:
        if w_cog.shape != (P_COG,) or w_eval.shape != (P_EVAL,) or w_r.shape != (P_R,):
            raise ValueError("Invalid parameter shapes for AnalogLayout.pack")
        wc_p = w_cog[self.cog_perm]
        w0 = torch.cat((wc_p[:P_COG_B0], w_eval[:P_EVAL_B0], w_r[:3]))
        w1 = torch.cat((wc_p[P_COG_B0:], w_eval[P_EVAL_B0:], w_r[3:]))
        return torch.cat((self.q0 @ w0, self.q1 @ w1)).clamp(-Z_BOUND, Z_BOUND)

    def decode_batched(self, zs: Tensor) -> tuple[Tensor, Tensor, Tensor]:
        w0 = zs[:, :D_BANK] @ self.q0
        w1 = zs[:, D_BANK:] @ self.q1
        wc_p = torch.cat((w0[:, :P_COG_B0], w1[:, :P_COG_B1]), dim=1)
        w_cog = wc_p[:, self.cog_inv]
        w_eval = torch.cat((w0[:, P_COG_B0 : P_COG_B0 + P_EVAL_B0], w1[:, P_COG_B1 : P_COG_B1 + P_EVAL_B1]), dim=1)
        w_r = torch.cat((w0[:, P_COG_B0 + P_EVAL_B0 :], w1[:, P_COG_B1 + P_EVAL_B1 :]), dim=1)
        return w_cog, w_eval, w_r

    def eval_basis(self) -> tuple[Tensor, Tensor]:
        return (
            self.q0[:, P_COG_B0 : P_COG_B0 + P_EVAL_B0],
            self.q1[:, P_COG_B1 : P_COG_B1 + P_EVAL_B1],
        )

    def r_basis(self) -> tuple[Tensor, Tensor]:
        return (
            self.q0[:, P_COG_B0 + P_EVAL_B0 :],
            self.q1[:, P_COG_B1 + P_EVAL_B1 :],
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


def decode_cog_model(z: Tensor, layout: AnalogLayout) -> W1RNN:
    wc = layout.decode_batched(z.unsqueeze(0))[0][0]
    return load_vec_into(W1RNN(4), wc)  # type: ignore[return-value]


def decode_eval_model(z: Tensor, layout: AnalogLayout) -> EvalNet:
    we = layout.decode_batched(z.unsqueeze(0))[1][0]
    return load_vec_into(EvalNet(), we)  # type: ignore[return-value]


def stuart_landau_maint_batched(p: Tensor, n: Tensor, wr: Tensor, gain: Tensor) -> Tensor:
    """Vulnerable continuous analog Stuart-Landau / Allee restoring vector field.

    Strictly zero at z = 0 (wr = 0, p = 0, n = 0 -> 0.0).
    """
    a = wr[:, 0:1].clamp(min=0.0)
    b = wr[:, 1:2].clamp(min=0.0)
    c = wr[:, 2:3].clamp(min=0.0)
    r2 = p.pow(2).sum(dim=1, keepdim=True) / R_SCALE
    return gain * (a * p - b * r2 * p - c * n)


@torch.no_grad()
def analog_telemetry(z: Tensor, layout: AnalogLayout, last_effort: float) -> Tensor:
    """Strictly internal analog field telemetry (dim=9); zero ground-truth labels or external norms."""
    z0, z1 = z[:D_BANK], z[D_BANK:]
    w0 = layout.q0.T @ z0
    w1 = layout.q1.T @ z1
    p0 = layout.q0 @ w0
    p1 = layout.q1 @ w1
    n0 = z0 - p0
    n1 = z1 - p1
    nr0 = float(p0.norm().item()) / 20.0
    nr1 = float(p1.norm().item()) / 20.0
    oe0 = ORTH_TEL_SCALE * float(n0.norm().item()) / (D_BANK ** 0.5)
    oe1 = ORTH_TEL_SCALE * float(n1.norm().item()) / (D_BANK ** 0.5)
    asym = abs(nr0 - nr1)
    wc_p = torch.cat((w0[:P_COG_B0], w1[:P_COG_B1]))
    m_live = load_vec_into(W1RNN(4), wc_p[layout.cog_inv])
    sp = torch.sigmoid(m_live.forward_logits(SELF_PROBE_OBS))
    return torch.tensor([
        nr0, nr1, oe0, oe1, asym, last_effort,
        float(sp[0, 2]), float(sp[1, 2]), float(0.5 * (sp[0, 0] + sp[1, 1])),
    ], dtype=torch.float32)


__all__ = [
    "COV_GAIN", "D_BANK", "D_TOT", "ORTH_TEL_SCALE", "P_B0", "P_B1", "P_COG",
    "P_COG_B0", "P_COG_B1", "P_EVAL", "P_EVAL_B0", "P_EVAL_B1", "P_R",
    "R_SCALE", "U_MAX", "U_MIN", "Z_BOUND", "AnalogLayout", "EvalNet",
    "analog_telemetry", "cov_from_probs", "decode_cog_model", "decode_eval_model",
    "load_from_cov", "load_vec_into", "stuart_landau_maint_batched",
]
