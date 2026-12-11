"""Grand Unified Layer 0-6 Continuous Analog Holographic Substrate (`unified_aco_v1_1`).

Reuses the exact 1,536-float dual-bank holographic Stuart-Landau/Allee layout from `unified_aco_v1`
(`D_BANK = 768`, `P_TOT = 358`, 410 orthogonal thermal bath modes/bank, zero bit-planes, zero TMR,
zero protected weights, exact 0 -> 0 deletion stillness) with widened Band 2 / Band 3 global valence
dead-band clearance (`-0.60` acute distress threshold vs Band 2 `-0.28` post-storm calm).
"""
from __future__ import annotations

import torch

from unified_aco_v1.substrate import (
    D_BANK, D_TOT, FFHistNet8, GAMMA_C, GAMMA_S, ORTH_DAMP_TARGET,
    ORTH_TEL_SCALE, P_COG, P_EVAL, P_P_BANK, P_R_BANK, P_SELF, P_TOT, P_VAL,
    R_SCALE, SELF_PROBE_W2, SIGMA_C, SIGMA_S, STIFF_TARGET, SourceEvalNet,
    SplitChannelW2RNN, U_MAX, U_MIN, UnifiedLayout, UnifiedValenceNet, W2RNN,
    Z_BOUND, bank_async_step, decode_cog_model, decode_eval_model,
    decode_valence_model, fo_inv_features, load_vec_into, unified_telemetry,
)


def unified_valence_broadcast(v_val: float) -> tuple[float, float, float, float]:
    """Single global allostatic valence scalar v in [-1, +1] broadcast to ALL 4 downstream subsystems:

      Band 1 (naive calm,      v ~ +0.30): maint OFF, safe OFF (exploratory), plast OPEN
      Band 2 (post-storm calm, v ~ -0.28): maint OFF, safe ON  (cautious),    plast OPEN
      Band 3 (acute INT storm, v <= -0.74): maint ON, safe ON,                plast CLOSED, att sharpened
    """
    vt = torch.tensor(v_val, dtype=torch.float32)
    maint_drive = float(torch.sigmoid(24.0 * (-vt - 0.60)).item())
    safe_forage_prob = float(torch.sigmoid(24.0 * (-vt + 0.02)).item())
    plast_gate = float(torch.sigmoid(24.0 * (vt + 0.60)).item())
    att_gain = 5.5 * (1.0 + 0.15 * max(0.0, -v_val))
    return maint_drive, safe_forage_prob, plast_gate, att_gain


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
