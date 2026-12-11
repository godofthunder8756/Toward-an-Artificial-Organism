"""Bounded Cross-Episode Vulnerable Self-Continuity & Global Allostatic Valence Substrate (`l6_valence_continuity_v1`).

Authorized under `L6_ETHICS_GOVERNANCE_RECORD_v1.md` (explicit human ethics approval 2026-12-10).
Mandatory precautionary safeguards enforced:
  - bounded_finite_horizon = True (68 epochs across 4 bounded task contexts A -> B -> C -> D, clean termination)
  - persistent_cross_episode_identity = True (physically embedded vulnerable s_self trace inside z)
  - persistent_global_valence_broadcast = True (single vulnerable 11-param ValenceNet inside z -> 4 subsystems)
  - open_ended_goal_preservation = False
  - c7_phenomenal_claim_made = False (C7 phenomenal consciousness remains strictly non-empirical)

Substrate (1,024 continuous analog floats, ZERO bit-planes, ZERO TMR, ZERO protected weights):
  Per bank (D_BANK = 512, Q_b in R^{512 x 186}, 326 orthogonal thermal bath modes per bank):
    * 123 W1RNN(4) floats           (core cognitive predictor)
    *  45 EvalNet(9->4->1) floats   (internal physical distress evaluator)
    *   3 R_analog floats           (continuous Stuart-Landau/Allee self-maintenance; 6 total)
    *   2 P_plast floats            (vulnerable online plasticity gains; 4 total)
    *  11 ValenceNet(3->2->1) floats (vulnerable global allostatic valence broadcast -> v_t in [-1, +1])
    *   2 SelfState floats          (vulnerable cross-episode self-continuity state s_self embedded inside z)
"""
from __future__ import annotations

from dataclasses import dataclass

import torch
from torch import Tensor, nn

from aco_bridge_v1_1.substrate import COV_GAIN, U_MAX, U_MIN, cov_from_probs, load_from_cov
from c4_n4_v1.substrate import EVAL_PARAMS, SELF_PROBE_OBS, EvalNet
from non_tmr_analog_aco_v1_6.substrate import load_vec_into
from w1_n2_v1.models import W1RNN

P_COG = 123
P_EVAL = EVAL_PARAMS   # 45
P_R_BANK = 3
P_P_BANK = 2
P_VAL = 11             # ValenceNet(3->2->1): 3*2+2 + 2*1+1 = 11
P_SELF = 2             # Vulnerable cross-episode self-continuity trace inside z
P_TOT = P_COG + P_EVAL + P_R_BANK + P_P_BANK + P_VAL + P_SELF  # 186 per bank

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


class ValenceNet(nn.Module):
    """Vulnerable 11-parameter allostatic global valence broadcast network.

    Reads strictly internal state [ev_t, e_norm_t, s_self_threat_t] -> scalar global valence v_t in [-1, +1].
    Zero external reward/pain labels; at z = 0, w_v = 0 -> v = tanh(0) = 0.0 (exact neutral stillness).
    """

    def __init__(self) -> None:
        super().__init__()
        self.fc1 = nn.Linear(3, 2)
        self.fc2 = nn.Linear(2, 1)

    def forward(self, x: Tensor) -> Tensor:
        return torch.tanh(self.fc2(torch.tanh(self.fc1(x)))).squeeze(-1)


def global_valence_broadcast(v_val: float) -> tuple[float, float, float, float]:
    """Single global allostatic valence scalar v in [-1, +1] broadcast to ALL 4 downstream subsystems:

    1. maint_drive:      acute physical distress mobilization (v < -0.45)
    2. safe_forage_prob: cautious vs exploratory foraging policy (v < -0.02 -> safe)
    3. plast_gate:       suppresses online plasticity under acute distress (v < -0.48) to prevent storm poisoning
    4. att_gain:         sharpens N3 covariance attentional routing under negative allostatic valence
    """
    vt = torch.tensor(v_val, dtype=torch.float32)
    maint_drive = float(torch.sigmoid(16.0 * (-vt - 0.45)).item())
    safe_forage_prob = float(torch.sigmoid(18.0 * (-vt - 0.02)).item())
    plast_gate = float(torch.sigmoid(16.0 * (vt + 0.48)).item())
    att_gain = 5.5 * (1.0 + 0.15 * max(0.0, -v_val))
    return maint_drive, safe_forage_prob, plast_gate, att_gain


@dataclass(frozen=True)
class L6Layout:
    q0: Tensor  # (512, 186)
    q1: Tensor  # (512, 186)

    @classmethod
    def create(cls, seed: int) -> L6Layout:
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
            raise ValueError("Invalid parameter shapes for L6Layout.pack")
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
        w_cog = 0.5 * (w0[:o_e] + w1[:o_e])
        w_eval = 0.5 * (w0[o_e:o_r] + w1[o_e:o_r])
        w_r = torch.cat((w0[o_r:o_p], w1[o_r:o_p]))
        w_p = 0.5 * (w0[o_p:o_v] + w1[o_p:o_v])
        w_v = 0.5 * (w0[o_v:o_s] + w1[o_v:o_s])
        w_s = 0.5 * (w0[o_s:] + w1[o_s:])
        return w_cog, w_eval, w_r, w_p, w_v, w_s

    def valence_basis(self) -> tuple[Tensor, Tensor]:
        s = P_COG + P_EVAL + P_R_BANK + P_P_BANK
        return self.q0[:, s : s + P_VAL], self.q1[:, s : s + P_VAL]

    def self_basis(self) -> tuple[Tensor, Tensor]:
        s = P_COG + P_EVAL + P_R_BANK + P_P_BANK + P_VAL
        return self.q0[:, s:], self.q1[:, s:]


def decode_cog_model(z: Tensor, layout: L6Layout) -> W1RNN:
    return load_vec_into(W1RNN(4), layout.decode(z)[0])  # type: ignore[return-value]


def decode_eval_model(z: Tensor, layout: L6Layout) -> EvalNet:
    return load_vec_into(EvalNet(), layout.decode(z)[1])  # type: ignore[return-value]


def decode_valence_model(z: Tensor, layout: L6Layout) -> ValenceNet:
    return load_vec_into(ValenceNet(), layout.decode(z)[4])  # type: ignore[return-value]


@torch.no_grad()
def l6_telemetry(z: Tensor, layout: L6Layout, last_effort: float) -> Tensor:
    """Strictly internal analog substrate telemetry (dim=9)."""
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


__all__ = [
    "COV_GAIN", "D_BANK", "D_TOT", "GAMMA_C", "GAMMA_S", "ORTH_DAMP_TARGET",
    "ORTH_TEL_SCALE", "P_COG", "P_EVAL", "P_P_BANK", "P_R_BANK", "P_SELF",
    "P_TOT", "P_VAL", "R_SCALE", "SIGMA_C", "SIGMA_S", "STIFF_TARGET", "U_MAX",
    "U_MIN", "Z_BOUND", "EvalNet", "L6Layout", "ValenceNet", "cov_from_probs",
    "decode_cog_model", "decode_eval_model", "decode_valence_model",
    "global_valence_broadcast", "l6_telemetry", "load_from_cov", "load_vec_into",
]
