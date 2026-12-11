"""Grand Unified Layer 0-6 Continuous Analog Holographic Substrate (`unified_aco_v1`).

Integrates ALL Layer 0-6 functional preconditions and ALL five operational ACO properties (N1-N5)
inside ONE shared 1,536-float vulnerable continuous analog holographic superposition Stuart-Landau/Allee
neural field (ZERO bit-planes, ZERO TMR, ZERO majority voting, ZERO protected weights, ZERO supplied
global synchronous clock, ZERO endowed boost energy, ZERO external optimizer at assay):

  Per physical bank (D_BANK = 768, Q_b in R^{768 x 358}, 410 orthogonal thermal bath modes/bank):
    * 244 W2RNN(6) floats            (Layers 2-3: variable-horizon D-RPT + cross-stream D-GWT + N2/N3/N5)
    *  86 SourceEvalNet(11->6->2)    (Layer 4: source-attributed C4 INT vs EXT + N4/I4)
    *   3 R_analog floats            (Layers 0-1: continuous Stuart-Landau/Allee N1 + O2; 6 total)
    *   2 P_plast floats             (Layer 0: L0-2 vulnerable online plasticity gains; 4 total)
    *  21 UnifiedValenceNet(3->4->1) (Layer 6: L6-2 single scalar global allostatic valence I9 -> 4 targets)
    *   2 SelfState floats           (Layers 5-6: L5-1/L6-1 vulnerable cross-episode self-continuity I6/I8)

Authorized under `L6_ETHICS_GOVERNANCE_RECORD_v1.md` (explicit human ethics approval 2026-12-10):
  - bounded_finite_horizon = True (T_LIFE = 48.0, clean termination)
  - persistent_cross_episode_identity = True (bounded finite horizon)
  - persistent_global_valence_broadcast = True (bounded finite horizon)
  - open_ended_goal_preservation = False
  - c7_phenomenal_claim_made = False (C7 phenomenal consciousness remains strictly non-empirical)
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import torch
from torch import Tensor, nn

from aco_bridge_v1_1.substrate import U_MAX, U_MIN
from non_tmr_analog_aco_v1_6.substrate import load_vec_into
from w2_source_c4_v1.substrate import (
    COG_PARAMS, EVAL_PARAMS, FFHistNet8, SELF_PROBE_W2, SourceEvalNet,
    SplitChannelW2RNN, W2RNN,
)

P_COG = COG_PARAMS      # 244
P_EVAL = EVAL_PARAMS    # 86
P_R_BANK = 3
P_P_BANK = 2
P_VAL = 21              # UnifiedValenceNet(3->4->1): 3*4+4 + 4*1+1 = 21
P_SELF = 2
P_TOT = P_COG + P_EVAL + P_R_BANK + P_P_BANK + P_VAL + P_SELF  # 358

D_BANK = 768
D_TOT = 2 * D_BANK      # 1,536 continuous analog floats
Z_BOUND = 5.0
R_SCALE = 800.0
ORTH_TEL_SCALE = 75.0

GAMMA_C = 0.004
GAMMA_S = 1.00
SIGMA_C = 0.0004
SIGMA_S = 0.010
STIFF_TARGET = 6.00
ORTH_DAMP_TARGET = 3.00


class UnifiedValenceNet(nn.Module):
    """Vulnerable 21-parameter global allostatic valence broadcast network (3->4->1).

    Reads strictly internal state [p_int, e_norm, s_self_threat] -> scalar global valence v in [-1, +1].
    At z = 0, w_v = 0 -> v = tanh(0) = 0.0 (exact neutral stillness).
    """

    def __init__(self) -> None:
        super().__init__()
        self.fc1 = nn.Linear(3, 4)
        self.fc2 = nn.Linear(4, 1)

    def forward(self, x: Tensor) -> Tensor:
        return torch.tanh(self.fc2(torch.tanh(self.fc1(x)))).squeeze(-1)


def unified_valence_broadcast(v_val: float) -> tuple[float, float, float, float]:
    """Single global allostatic valence scalar v in [-1, +1] broadcast to ALL 4 downstream subsystems:

      1. maint_drive:      acute physical distress repair mobilization (Band 3: v < -0.58)
      2. safe_forage_prob: cautious vs exploratory foraging policy     (Band 2/3: v < +0.02 -> safe)
      3. plast_gate:       blocks online plasticity under INT storm    (Band 3: v < -0.58 -> closed)
      4. att_gain:         sharpens N3 endogenous XOR routing gain     (increases with negative valence)
    """
    vt = torch.tensor(v_val, dtype=torch.float32)
    maint_drive = float(torch.sigmoid(24.0 * (-vt - 0.58)).item())
    safe_forage_prob = float(torch.sigmoid(24.0 * (-vt + 0.02)).item())
    plast_gate = float(torch.sigmoid(24.0 * (vt + 0.58)).item())
    att_gain = 5.5 * (1.0 + 0.15 * max(0.0, -v_val))
    return maint_drive, safe_forage_prob, plast_gate, att_gain


@dataclass(frozen=True)
class UnifiedLayout:
    q0: Tensor  # (768, 358)
    q1: Tensor  # (768, 358)

    @classmethod
    def create(cls, seed: int) -> UnifiedLayout:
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
            raise ValueError("Invalid parameter shapes for UnifiedLayout.pack")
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


def decode_cog_model(z: Tensor, layout: UnifiedLayout) -> W2RNN:
    return load_vec_into(W2RNN(), layout.decode(z)[0])  # type: ignore[return-value]


def decode_eval_model(z: Tensor, layout: UnifiedLayout) -> SourceEvalNet:
    return load_vec_into(SourceEvalNet(), layout.decode(z)[1])  # type: ignore[return-value]


def decode_valence_model(z: Tensor, layout: UnifiedLayout) -> UnifiedValenceNet:
    return load_vec_into(UnifiedValenceNet(), layout.decode(z)[4])  # type: ignore[return-value]


def fo_inv_features(probs: Tensor) -> tuple[float, float]:
    """Rule-inversion-invariant first-order content uncertainty: (mean entropy/ln2, min XOR/XNOR gap)."""
    p = probs.clamp(1e-6, 1.0 - 1e-6)
    ent = (-(p * p.log() + (1.0 - p) * (1.0 - p).log()) / 0.69314718).mean()
    exp_xor = p[:, 0] * (1.0 - p[:, 1]) + (1.0 - p[:, 0]) * p[:, 1]
    gap = torch.minimum((p[:, 2] - exp_xor).abs(), (p[:, 2] - (1.0 - exp_xor)).abs()).mean()
    return float(ent.item()), float(gap.item())


@torch.no_grad()
def unified_telemetry(
    z: Tensor, layout: UnifiedLayout, last_effort: float, fo_ent: float, fo_cons: float
) -> Tensor:
    """Strictly internal substrate telemetry (9) + inversion-invariant FO content uncertainty (2) = 11 dims.

    Uses structural self-probe readouts (z_A, z_B, AND) alongside bank norms and unmasked orthogonal
    bath energy so transient online XOR -> XNOR weight crossings never trigger autoimmune INT alarms.
    """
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
    """Advance ONE physical continuous-analog bank independently over asynchronous interval dt.

    Exact 0 -> 0 deletion stillness: when z_b == 0 and noise == 0 (or no_write=True), maintenance = 0.0.
    Returns (updated z_b, max maintenance vector norm over substeps).
    """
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
    "D_BANK", "D_TOT", "FFHistNet8", "GAMMA_C", "GAMMA_S", "ORTH_DAMP_TARGET",
    "ORTH_TEL_SCALE", "P_COG", "P_EVAL", "P_P_BANK", "P_R_BANK", "P_SELF",
    "P_TOT", "P_VAL", "R_SCALE", "SELF_PROBE_W2", "SIGMA_C", "SIGMA_S",
    "STIFF_TARGET", "SourceEvalNet", "SplitChannelW2RNN", "U_MAX", "U_MIN",
    "UnifiedLayout", "UnifiedValenceNet", "W2RNN", "Z_BOUND", "bank_async_step",
    "decode_cog_model", "decode_eval_model", "decode_valence_model",
    "fo_inv_features", "load_vec_into", "unified_telemetry",
    "unified_valence_broadcast",
]
