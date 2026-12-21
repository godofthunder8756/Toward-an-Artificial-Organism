"""Phase 12A v2 (`CG-10`) organism: decoupled per-channel predictive fields with volatility-gated precision.

Pure NumPy (zero `torch`). Additive module: v1 is imported, never edited.

The physics, metabolism, motor and v1 learning rules are a line-for-line port of
`embodied_predictive_field_v1/reference_solver_numpy.py` (itself verified against the frozen torch
organism at `3.11e-14`). For every v1 mode this module is checked bit-for-bit against the imported v1
reference step (`test_phase12a_v2.py`). Convolutions run on stacked fields, in the same summation
order as the v1 reference, so element-wise results are identical.

State: the 19 v1 intracellular fields plus 12 more (indices 19..30) holding a second, independent
opponent weight field `W_p2[0..5], W_n2[0..5]`. v1 modes carry those 12 fields passively (advected
and diffused, never read, never paid for), which leaves v1 numerics untouched.

New modes (the v2 study):
  - `decoupled_volatility`: channel c owns its field W^(c) and learns it from its own basis phi_c and
    its own error `v_real - W^(c).phi_c`. Precision is driven by the advantage between these
    independent errors. When both channels are surprised at once (a world change, not a sensor
    fault), precision learning is suspended and Pi relaxes toward 0.5 ("volatility gate"). Motor
    gradients of channel c are computed with W^(c).
  - `decoupled_no_volatility`: decoupled fields, v1 precision rule (gate removed).
  - `coupled_volatility`: v1 shared precision-fused field, with the volatility gate added.
    This is the strongest simpler rival: it tests whether the gate alone repairs v1.
"""
from __future__ import annotations

import hashlib
import math

import numpy as np

from embodied_predictive_field_v1.reference_solver_numpy import (
    COG_UPDATE_COST_K,
    CORRUPT_POLE_GAIN,
    DT,
    GRID_N,
    L_PHYS,
    REAFF_ALPHA,
    T_AMB,
    advect_tvd_strang_np,
    basis_phi_np,
    bipolar_plume_np,
    diffuse_neumann_np,
    grad_xy_np,
    grid_xy_np,
    make_disk_kernel_np,
    make_gaussian_kernel_np,
)

from .np_ecologies_v1port import checkpoint_times, family_metadata
from .np_topology import flood_fill_enclosure

N_INTRA: int = 34
# 31: reafferent value trace (stored +1 offset, fields must stay >= 0); 32, 33: per-channel action-alignment
# eligibility traces (stored +1 offset). Passive (transported only) in every mode except `decoupled_reafferent`.

V1_MODES: tuple[str, ...] = (
    "full_predictive",
    "oracle",
    "linear_only_field",
    "hebbian_no_pred_error",
    "no_second_order_pi",
    "no_efference",
    "plasticity_only_frozen",
    "symbolic_4bit_with_eff",
    "fixed_reflex",
)
V2_MODES: tuple[str, ...] = (
    "decoupled_volatility", "decoupled_no_volatility", "coupled_volatility", "decoupled_sticky",
    # Reafferent-precision study (PHASE12A_V3_REAFFERENT_PRECISION_PROTOCOL_v1.md):
    "decoupled_reafferent", "decoupled_fixed_half",
    # v3.1 (PHASE12A_V3_1_LEAN_REAFFERENCE_PROTOCOL_v1.md): reafference paid only while the channels disagree.
    "decoupled_reafferent_lean",
    # v3.2 (PHASE12A_V3_2_GATED_ELIGIBILITY_PROTOCOL_v1.md): as lean, but the value trace runs continuously.
    "decoupled_reafferent_gated",
    # v4 (PHASE12A_V4_DUAL_EVIDENCE_PROTOCOL_v1.md): fast error evidence (E1 rule) plus gated reafferent evidence.
    "decoupled_dual",
)
REAFFERENT_MODES = ("decoupled_reafferent", "decoupled_reafferent_lean", "decoupled_reafferent_gated", "decoupled_dual")
# `decoupled_sticky` is the single post-discovery revision permitted by the protocol (erratum E1):
# decoupled fields, no gate, and precision moves only on a large error asymmetry (|e_adv| > 0.30, v1 uses 0.03).
STICKY_EADV_TH: float = 0.30
ALL_MODES: tuple[str, ...] = V1_MODES + V2_MODES
DECOUPLED_MODES = ("decoupled_volatility", "decoupled_no_volatility", "decoupled_sticky", "decoupled_reafferent", "decoupled_fixed_half", "decoupled_reafferent_lean", "decoupled_reafferent_gated", "decoupled_dual")
VOLATILITY_MODES = ("decoupled_volatility", "coupled_volatility")

# Volatility-gate constants. Engineering levers; the selected values are fixed in the freeze file.
DEFAULT_VOL = {"vol_th": 0.50, "vol_w": 0.50, "vol_relax": 2.0}
# Reafferent-precision constants (engineering levers; selected values fixed at freeze).
DEFAULT_REA = {"k_rea": 1.0, "e0": 0.05}
REA_G0: float = 0.01        # gradient magnitude at which a channel's recommendation counts fully
REA_ELIG_RATE: float = 1.6  # per unit time; ~0.1 per step
REA_VBAR_RATE: float = 0.8  # per unit time; ~0.05 per step
REA_DISAGREE: float = 0.10  # lean gate: full updates once the channels' alignments differ by this much

VIABILITY_GATE = {
    "min_C_final": 10.0,
    "min_M_final": 20.0,
    "min_cp_encl_25": 0.45,
    "min_final_encl_30": 0.55,
    "max_final_T_in": 0.06,
    "max_M_init_retention": 0.01,
    "min_M_new_share_of_final": 0.99,
}

STATE_KEYS: tuple[str, ...] = ("S", "T", "M_init", "M_new", "V", "H", "W", "px", "py", "intra")


def conv_stack(u: np.ndarray, k: np.ndarray) -> np.ndarray:
    """Replicate-padded 2D correlation of a (n, H, W) stack; same summation order as v1's reference."""
    rad = k.shape[0] // 2
    up = np.pad(u, ((0, 0), (rad, rad), (rad, rad)), mode="edge")
    out = np.zeros_like(u, dtype=np.float64)
    h, w = u.shape[1], u.shape[2]
    for dy in range(k.shape[0]):
        for dx_i in range(k.shape[1]):
            kv = float(k[dy, dx_i])
            if kv != 0.0:
                out += kv * up[:, dy:dy + h, dx_i:dx_i + w]
    return out


def conv1(u: np.ndarray, k: np.ndarray) -> np.ndarray:
    return conv_stack(u[None], k)[0]


def cortex_couple(p: np.ndarray, halo_mask: np.ndarray, k_disk: np.ndarray, iters: int) -> np.ndarray:
    denom = conv1(halo_mask, k_disk) + 1e-12
    out = p * halo_mask
    for _ in range(iters):
        out = (conv1(out, k_disk) / denom) * halo_mask
    return out


def make_initial_state(cx: float = 11.0, cy: float = 20.0) -> dict[str, np.ndarray]:
    xs, ys, _ = grid_xy_np(GRID_N, L_PHYS)
    r2 = (xs - cx) ** 2 + (ys - cy) ** 2
    r = np.sqrt(r2)
    z = np.zeros((GRID_N, GRID_N), dtype=np.float64)
    inside = 1.0 / (1.0 + np.exp((r - 2.40) / 0.28))
    fields = [1.25 * inside, z.copy(), 0.05 * inside]
    for _ in range(12):
        fields.append(0.05 * inside)
    fields.extend([0.50 * inside, 0.50 * inside, 0.02 * inside, 0.65 * inside])
    for _ in range(12):
        fields.append(0.05 * inside)
    for _ in range(3):
        fields.append(1.0 * inside)  # signed traces at 0 (offset +1) inside the cell
    return {
        "S": 0.25 + 1.25 * np.exp(-r2 / (2.0 * 5.0 * 5.0)),
        "T": T_AMB / (1.0 + np.exp(-(r - 3.35) / 0.28)),
        "M_init": 1.20 * np.exp(-((r - 3.35) ** 2) / (2.0 * 0.62 * 0.62)),
        "M_new": z.copy(),
        "V": z.copy(),
        "H": z.copy(),
        "W": z.copy(),
        "px": z.copy(),
        "py": z.copy(),
        "intra": np.stack(fields, axis=0),
    }


def _w_use_from(wp_signed_l: np.ndarray, linear_only: bool) -> np.ndarray:
    w_eff_s = np.sign(wp_signed_l) * np.maximum(np.abs(wp_signed_l) - 0.16, 0.0)
    w_use = np.clip(4.0 * w_eff_s, -1.2, 1.2)
    if linear_only:
        w_use[3:6] = 0.0
    return w_use


def step_organism(
    st: dict[str, np.ndarray],
    *,
    env: dict[str, object],
    mode: str,
    t: int,
    k_rim: np.ndarray,
    k_disk: np.ndarray,
    xs: np.ndarray,
    ys: np.ndarray,
    vol: dict[str, float] | None = None,
    rea: dict[str, float] | None = None,
) -> tuple[dict[str, np.ndarray], dict[str, float]]:
    if mode not in ALL_MODES:
        raise ValueError(f"Unknown mode: {mode}")
    vol = DEFAULT_VOL if vol is None else vol
    rea = DEFAULT_REA if rea is None else rea
    decoupled = mode in DECOUPLED_MODES
    dt = DT
    dx = L_PHYS / GRID_N
    S, T, Mi, Mn, V, H, W, px, py, intra = (
        st["S"], st["T"], st["M_init"], st["M_new"], st["V"], st["H"], st["W"], st["px"], st["py"], st["intra"]
    )
    W_eff = intra[2]
    C = intra[0] + intra[1]
    M = Mi + Mn
    body = np.clip(C + M, 0.0, 2.0)
    halo_mask = (conv1((body > 0.06).astype(np.float64), k_rim) > 0.04).astype(np.float64)

    cp_read = np.clip(C / 0.35, 0.0, 1.0)
    cp_den = conv1(cp_read, k_disk) + 1e-6
    cog_l = conv_stack(intra[2:N_INTRA] * cp_read[None], k_disk) / cp_den[None]
    # cog_l index = intra index - 2
    weff_l = cog_l[0]
    wp_signed_l = cog_l[1:7] - cog_l[7:13]
    pi1_l, pi2_l, aM_l, aS_l = cog_l[13], cog_l[14], cog_l[15], cog_l[16]
    wp2_signed_l = cog_l[17:23] - cog_l[23:29]

    q_specs = env.get("q_specs")
    q_unif = env.get("q_uniform")
    q_loc_list = []
    gxp_list, gyp_list, gxn_list, gyn_list = [], [], [], []
    z_grid = np.zeros((GRID_N, GRID_N), dtype=np.float64)
    for k in range(3):
        if q_unif is not None and q_unif[k] is not None:
            q_loc_list.append(np.full((GRID_N, GRID_N), float(q_unif[k]), dtype=np.float64))
            gxp_list.append(z_grid)
            gyp_list.append(z_grid)
            gxn_list.append(z_grid)
            gyn_list.append(z_grid)
        else:
            p_p, p_n = q_specs[k]
            gp_nav = np.exp(-((xs - p_p[0]) ** 2 + (ys - p_p[1]) ** 2) / (2.0 * 14.0 * 14.0))
            gn_nav = np.exp(-((xs - p_n[0]) ** 2 + (ys - p_n[1]) ** 2) / (2.0 * 14.0 * 14.0))
            q_loc = bipolar_plume_np(xs, ys, p_p, p_n, 5.8)
            gxp, gyp = grad_xy_np(gp_nav, dx)
            gxn, gyn = grad_xy_np(gn_nav, dx)
            q_loc_list.append(q_loc)
            gxp_list.append(gxp)
            gyp_list.append(gyp)
            gxn_list.append(gxn)
            gyn_list.append(gyn)
    q_true = tuple(q_loc_list)
    gp_true = (tuple(gxp_list), tuple(gyp_list), tuple(gxn_list), tuple(gyn_list))
    cor = env["corrupt"]

    def _corrupt_ch(q_t, gp_t):
        qc = tuple(np.clip(-0.75 * q_t[k] - 0.65 * q_t[(k + 1) % 3], -1.0, 1.0) for k in range(3))
        gxp, gyp, gxn, gyn = gp_t
        gpc = (
            tuple(CORRUPT_POLE_GAIN * g for g in gxn),
            tuple(CORRUPT_POLE_GAIN * g for g in gyn),
            tuple(CORRUPT_POLE_GAIN * g for g in gxp),
            tuple(CORRUPT_POLE_GAIN * g for g in gyp),
        )
        return qc, gpc

    q_1, gp_1 = _corrupt_ch(q_true, gp_true) if cor == "1" else (q_true, gp_true)
    q_2, gp_2 = _corrupt_ch(q_true, gp_true) if cor == "2" else (q_true, gp_true)

    gxS, gyS = grad_xy_np(S, dx)
    gxT_s, gyT_s = grad_xy_np(np.maximum(T - (T_AMB + 0.06), 0.0), dx)

    spd_p = np.sqrt(px * px + py * py + 1e-12)
    sc_p = np.where(spd_p > 0.34, 0.34 / spd_p, 1.0)
    vx_p, vy_p = px * sc_p, py * sc_p
    rx_r = gxT_s + REAFF_ALPHA * vx_p
    ry_r = gyT_s + REAFF_ALPHA * vy_p

    if mode in ("oracle", "symbolic_4bit_with_eff"):
        eff_g = np.full_like(W_eff, REAFF_ALPHA)
    elif mode in ("no_efference", "fixed_reflex"):
        eff_g = np.zeros_like(W_eff)
    else:
        eff_g = weff_l
    rx_s = rx_r - eff_g * vx_p
    ry_s = ry_r - eff_g * vy_p

    p1_3 = pi1_l ** 3 + 1e-8
    p2_3 = pi2_l ** 3 + 1e-8
    w1_int = p1_3 / (p1_3 + p2_3)
    w2_int = 1.0 - w1_int
    if mode == "oracle":
        w1_mot = np.zeros_like(pi1_l) if cor == "1" else np.ones_like(pi1_l)
        w2_mot = 1.0 - w1_mot
    elif mode in ("no_second_order_pi", "fixed_reflex", "symbolic_4bit_with_eff", "decoupled_fixed_half"):
        w1_mot = np.full_like(pi1_l, 0.5)
        w2_mot = np.full_like(pi1_l, 0.5)
    else:
        w1_mot, w2_mot = w1_int, w2_int

    t_fork = int(env["t_fork"])
    if mode == "oracle":
        ow = env["oracle_w"] if t >= t_fork else [0.0] * 6
        w_use = np.stack([np.full((GRID_N, GRID_N), 1.05 * float(v), dtype=np.float64) for v in ow], axis=0)
        w_use2 = w_use
    elif mode in ("fixed_reflex", "symbolic_4bit_with_eff"):
        w_use = np.zeros_like(wp_signed_l)
        w_use2 = w_use
    else:
        w_use = _w_use_from(wp_signed_l, mode == "linear_only_field")
        w_use2 = _w_use_from(wp2_signed_l, False) if decoupled else w_use

    def _chan_grad(q_ch, gp_ch, wu):
        gxp, gyp, gxn, gyn = gp_ch
        dvs = (
            np.clip(wu[0] + wu[3] * q_ch[1] + wu[4] * q_ch[2], -1.2, 1.2),
            np.clip(wu[1] + wu[3] * q_ch[0] + wu[5] * q_ch[2], -1.2, 1.2),
            np.clip(wu[2] + wu[4] * q_ch[0] + wu[5] * q_ch[1], -1.2, 1.2),
        )
        gx_v = np.zeros((GRID_N, GRID_N), dtype=np.float64)
        gy_v = np.zeros((GRID_N, GRID_N), dtype=np.float64)
        for k in range(3):
            dp = np.maximum(dvs[k], 0.0)
            dn = np.maximum(-dvs[k], 0.0)
            gx_v = gx_v + dp * gxp[k] + dn * gxn[k]
            gy_v = gy_v + dp * gyp[k] + dn * gyn[k]
        return gx_v, gy_v

    gxV1, gyV1 = _chan_grad(q_1, gp_1, w_use)
    gxV2, gyV2 = _chan_grad(q_2, gp_2, w_use2)
    gxQ_f = w1_mot * gxV1 + w2_mot * gxV2
    gyQ_f = w1_mot * gyV1 + w2_mot * gyV2

    if mode in ("fixed_reflex", "symbolic_4bit_with_eff"):
        def_pri = np.zeros_like(aM_l)
    else:
        aM_b = cortex_couple(aM_l, halo_mask, k_disk, 12)
        aS_b = cortex_couple(aS_l, halo_mask, k_disk, 12)
        def_pri = np.clip((aM_b - 0.22) / (aM_b + 0.55 * aS_b + 0.12), 0.0, 1.0)
    cue_w = 1.0 - def_pri
    forage_w = 1.0 - 0.72 * def_pri
    evade_w = 12.0 + 95.0 * def_pri

    s_fuel = np.clip(S / 0.15, 0.0, 1.0)
    gate = np.clip((conv1(C, k_rim) + C) / 0.30, 0.0, 1.0)
    if mode == "fixed_reflex":
        fx_c = (36.0 * gxS - 12.0 * rx_s) * M * s_fuel * gate
        fy_c = (36.0 * gyS - 12.0 * ry_s) * M * s_fuel * gate
    elif mode == "symbolic_4bit_with_eff":
        fx_c = (3.4 * np.sign(gxS) - 12.0 * rx_s) * M * s_fuel * gate
        fy_c = (3.4 * np.sign(gyS) - 12.0 * ry_s) * M * s_fuel * gate
    else:
        fx_c = (forage_w * 36.0 * gxS + cue_w * 54.0 * gxQ_f - evade_w * rx_s) * M * s_fuel * gate
        fy_c = (forage_w * 36.0 * gyS + cue_w * 54.0 * gyQ_f - evade_w * ry_s) * M * s_fuel * gate

    px = cortex_couple(px + dt * (fx_c - 0.38 * px), halo_mask, k_disk, 10)
    py = cortex_couple(py + dt * (fy_c - 0.38 * py), halo_mask, k_disk, 10)
    spd = np.sqrt(px * px + py * py + 1e-12)
    sc = np.where(spd > 0.34, 0.34 / spd, 1.0)
    vx, vy = px * sc, py * sc

    mot_dem = (0.08 * (vx * vx + vy * vy) + 0.002 * (spd > 1e-4).astype(np.float64)) * body * dt
    mot_paid = np.minimum(S, mot_dem)
    fr = np.where(mot_dem > 1e-12, mot_paid / (mot_dem + 1e-12), 1.0)
    vx, vy = vx * fr, vy * fr
    S = S - mot_paid
    W = W + mot_paid

    intra_a = np.stack([advect_tvd_strang_np(intra[i], vx, vy, dt, dx) for i in range(N_INTRA)], axis=0)
    Mi = advect_tvd_strang_np(Mi, vx, vy, dt, dx)
    Mn = advect_tvd_strang_np(Mn, vx, vy, dt, dx)
    V = advect_tvd_strang_np(V, vx, vy, dt, dx)
    H = advect_tvd_strang_np(H, vx, vy, dt, dx)
    T = advect_tvd_strang_np(T, vx, vy, dt, dx)

    M = Mi + Mn
    H_nbr = conv1(H, k_rim)
    D_S = 0.52 / (1.0 + 0.08 * M)
    D_T = 0.72 * np.exp(-(9.5 + 24.0 * (H + H_nbr)) * M)
    D_C = 0.62 * np.exp(-10.5 * M)
    intra_d = np.stack([diffuse_neumann_np(intra_a[i], D_C, dt, dx) for i in range(N_INTRA)], axis=0)
    S = diffuse_neumann_np(S, D_S, dt, dx)
    T = diffuse_neumann_np(T, D_T, dt, dx)
    Mi = diffuse_neumann_np(Mi, np.full_like(M, 0.005), dt, dx)
    Mn = diffuse_neumann_np(Mn, np.full_like(M, 0.005), dt, dx)
    V = diffuse_neumann_np(V, 0.36 * np.exp(-9.5 * M), dt, dx)
    H = diffuse_neumann_np(H, np.full_like(H, 0.004), dt, dx)
    W = diffuse_neumann_np(W, np.full_like(W, 0.45), dt, dx)

    tw = env["tw"]
    T[0, :] = tw[0]
    T[-1, :] = tw[1]
    T[:, 0] = tw[2]
    T[:, -1] = tw[3]
    W[0, :] = 0.0
    W[-1, :] = 0.0
    W[:, 0] = 0.0
    W[:, -1] = 0.0

    Ci, Cn, W_eff = intra_d[0], intra_d[1], intra_d[2]
    W_p = intra_d[3:9]
    W_n = intra_d[9:15]
    Pi_1, Pi_2, A_M, A_S = intra_d[15], intra_d[16], intra_d[17], intra_d[18]
    W_p2 = intra_d[19:25]
    W_n2 = intra_d[25:31]
    Vbar_o, El1_o, El2_o = intra_d[31], intra_d[32], intra_d[33]
    dVbar = np.zeros_like(Vbar_o)
    dEl1 = np.zeros_like(El1_o)
    dEl2 = np.zeros_like(El2_o)
    C = Ci + Cn
    M = Mi + Mn
    C_nbr = conv1(C, k_rim)
    M_nbr = conv1(M, k_rim)
    T_ct = np.maximum(T, conv1(T, k_rim))
    V_nbr = conv1(V, k_rim)
    H_nbr = conv1(H, k_rim)
    k_disk_norm = float(k_disk.sum())
    V_disk = conv1(V, k_disk) / k_disk_norm

    c3 = C * C * C
    w_h = 1.0 / (1.0 + 0.50 * np.maximum(W - 1.8, 0.0))
    r_C = 1.62 * w_h * np.exp(-3.00 * M) * S * (c3 / (0.35 + c3)) * np.maximum(1.48 - C, 0.0)
    rim = np.maximum(C_nbr - 0.15, 0.0) * np.exp(-4.8 * C)
    r_M = (
        3.55 * rim * (0.55 + 0.95 * np.clip(M_nbr, 0.0, 1.3))
        * (1.0 + 12.0 * np.clip(V + V_nbr, 0.0, 1.4))
        * (1.0 + 0.65 * np.clip(H + H_nbr, 0.0, 1.2))
        * S * np.maximum(1.48 - M, 0.0)
    )
    t_sm = np.maximum(T_ct - (T_AMB + 0.14), 0.0)
    r_V = 22.0 * (C * np.maximum(T - 0.08, 0.0) + 1.20 * M * t_sm) * S * np.maximum(0.95 - V, 0.0)

    cp = np.clip(C / 0.35, 0.0, 1.0)
    rc = 0.012 * cp
    tot_S = (r_C + r_M + r_V + rc) * dt
    ss = np.where(tot_S > S, S / (tot_S + 1e-12), 1.0)
    S = S - tot_S * ss
    Cn = Cn + r_C * dt * ss
    Mn = Mn + r_M * dt * ss
    V = V + r_V * dt * ss
    W = W + rc * dt * ss

    dHp = np.minimum(0.55 * V * (M / (0.25 + M)) * np.maximum(0.90 - H, 0.0) * dt, V)
    V = V - dHp
    H = H + dHp

    C = Ci + Cn
    M = Mi + Mn
    fci = Ci / (C + 1e-15)
    fmi = Mi / (M + 1e-15)
    hl = H + 0.3 * H_nbr
    ms = 1.0 / (1.0 + 45.0 * hl * hl)
    dCd = np.minimum(C, (0.14 + 2.45 * T) * C * dt)
    dMd = np.minimum(M, (0.055 + 0.45 * C + 5.80 * ms * t_sm) * M * dt)
    dVd = np.minimum(V, 0.22 * V * dt)
    dHd = np.minimum(H, (0.0025 + 0.35 * np.exp(-5.0 * M)) * H * dt)
    Ci = np.maximum(Ci - dCd * fci, 0.0)
    Cn = np.maximum(Cn - dCd * (1.0 - fci), 0.0)
    Mi = np.maximum(Mi - dMd * fmi, 0.0)
    Mn = np.maximum(Mn - dMd * (1.0 - fmi), 0.0)
    V = V - dVd
    H = H - dHd
    W = W + dCd + dMd + dVd + dHd

    do = (0.008 + 0.60 * np.exp(-5.0 * (C + M))) * dt
    do_mem = (0.0005 + 0.60 * np.exp(-5.0 * (C + M))) * dt
    ts_disk = conv1(t_sm, k_disk) / k_disk_norm

    dA_M = cp * (156.0 * np.maximum(ts_disk + 0.6 * V_disk - 0.0215, 0.0) * (1.2 - A_M) - 0.04 * A_M) * dt
    dA_S = cp * (1.2 * np.maximum(0.95 - S, 0.0) * (1.2 - A_S) - 0.35 * S * A_S) * dt
    dW_eff = np.zeros_like(W_eff)
    dW_p = np.zeros_like(W_p)
    dW_n = np.zeros_like(W_n)
    dW_p2 = np.zeros_like(W_p2)
    dW_n2 = np.zeros_like(W_n2)
    dPi_1 = np.zeros_like(Pi_1)
    dPi_2 = np.zeros_like(Pi_2)
    diag: dict[str, float] = {}

    non_plastic = ("plasticity_only_frozen", "oracle", "fixed_reflex", "symbolic_4bit_with_eff")
    if mode not in non_plastic:
        v2 = vx_p * vx_p + vy_p * vy_p
        re = (rx_s * vx_p + ry_s * vy_p) / (v2 + 1e-4)
        dW_eff = 2.5 * cp * np.clip(re, -2.0, 2.0) * (v2 > 1e-6).astype(np.float64) * dt

        sf = np.clip((S - 0.65) / 0.28, 0.0, 1.0) * np.exp(-10.0 * (ts_disk + V_disk))
        hm = np.clip(
            np.maximum(0.58 - S, 0.0) / 0.25 + np.maximum(ts_disk + 2.5 * V_disk - 0.015, 0.0) / 0.05,
            0.0, 1.0,
        )
        v_real = np.clip(sf - hm, -1.0, 1.0)
        v_active = (np.abs(v_real) > 0.18).astype(np.float64)

        phi1 = basis_phi_np(*q_1)
        phi2 = basis_phi_np(*q_2)
        if mode == "linear_only_field":
            phi1[3:6] = 0.0
            phi2[3:6] = 0.0

        W_signed = W_p - W_n
        W_signed2 = (W_p2 - W_n2) if decoupled else W_signed
        vh1 = np.clip((W_signed * phi1).sum(axis=0), -1.2, 1.2)
        vh2 = np.clip((W_signed2 * phi2).sum(axis=0), -1.2, 1.2)
        if decoupled:
            n1 = np.sqrt((W_signed * W_signed).sum(axis=0) + 1e-8)
            n2 = np.sqrt((W_signed2 * W_signed2).sum(axis=0) + 1e-8)
            w_conf = np.clip(0.5 * (n1 + n2) - 0.25, 0.0, 1.0)
        else:
            w_norm = np.sqrt((W_signed * W_signed).sum(axis=0) + 1e-8)
            w_conf = np.clip(w_norm - 0.25, 0.0, 1.0)

        e1_sq = (v_real - vh1) ** 2
        e2_sq = (v_real - vh2) ** 2
        e_adv = e2_sq - e1_sq
        th = STICKY_EADV_TH if mode in ("decoupled_sticky", "decoupled_dual") else 0.03
        dPi_1 = cp * w_conf * v_active * (
            7.5 * np.tanh(10.0 * e_adv) * (1.0 - Pi_1) * (e_adv > th).astype(np.float64)
            - 12.0 * np.tanh(10.0 * (-e_adv)) * Pi_1 * (e_adv < -th).astype(np.float64)
        ) * dt
        dPi_2 = cp * w_conf * v_active * (
            7.5 * np.tanh(10.0 * (-e_adv)) * (1.0 - Pi_2) * (e_adv < -th).astype(np.float64)
            - 12.0 * np.tanh(10.0 * e_adv) * Pi_2 * (e_adv > th).astype(np.float64)
        ) * dt
        if mode in VOLATILITY_MODES:
            joint = np.minimum(e1_sq, e2_sq)
            g_vol = np.clip((joint - vol["vol_th"]) / vol["vol_w"], 0.0, 1.0)
            relax = cp * v_active * vol["vol_relax"] * g_vol * dt
            dPi_1 = (1.0 - g_vol) * dPi_1 - relax * (Pi_1 - 0.5)
            dPi_2 = (1.0 - g_vol) * dPi_2 - relax * (Pi_2 - 0.5)
            cw = C / (C.sum() + 1e-12)
            diag["g_vol"] = float((g_vol * v_active * cw).sum())

        if mode == "decoupled_fixed_half":
            dPi_1 = np.zeros_like(Pi_1)
            dPi_2 = np.zeros_like(Pi_2)
        if mode == "decoupled_dual":
            dPi_err_1, dPi_err_2 = dPi_1, dPi_2
        if mode in REAFFERENT_MODES:
            # Reafferent precision: trust a channel when moving the way it recommended was followed by
            # value rising above its recent level, and distrust it when value fell.
            vnorm = np.sqrt(vx * vx + vy * vy)
            moving = (vnorm > 1e-4).astype(np.float64)
            g1n = np.sqrt(gxV1 * gxV1 + gyV1 * gyV1)
            g2n = np.sqrt(gxV2 * gxV2 + gyV2 * gyV2)
            al1 = (gxV1 * vx + gyV1 * vy) / (g1n * vnorm + 1e-12) * np.clip(g1n / REA_G0, 0.0, 1.0) * moving
            al2 = (gxV2 * vx + gyV2 * vy) / (g2n * vnorm + 1e-12) * np.clip(g2n / REA_G0, 0.0, 1.0) * moving
            vbar = Vbar_o - 1.0
            el1 = El1_o - 1.0
            el2 = El2_o - 1.0
            ev = (el1 - el2) * (v_real - vbar)
            sr = np.tanh(ev / rea["e0"])
            k_r = rea["k_rea"]
            dPi_1 = cp * k_r * (
                7.5 * np.maximum(sr, 0.0) * (1.0 - Pi_1) - 12.0 * np.maximum(-sr, 0.0) * Pi_1
            ) * dt
            dPi_2 = cp * k_r * (
                7.5 * np.maximum(-sr, 0.0) * (1.0 - Pi_2) - 12.0 * np.maximum(sr, 0.0) * Pi_2
            ) * dt
            dVbar = cp * REA_VBAR_RATE * (v_real - vbar) * dt
            dEl1 = cp * REA_ELIG_RATE * (al1 - el1) * dt
            dEl2 = cp * REA_ELIG_RATE * (al2 - el2) * dt
            if mode in ("decoupled_reafferent_gated", "decoupled_dual"):
                # Value baseline always tracked; eligibility and precision updated only where the channels disagree.
                g_dis = np.clip(np.abs(al1 - al2) / REA_DISAGREE, 0.0, 1.0)
                dPi_1 = g_dis * dPi_1
                dPi_2 = g_dis * dPi_2
                dEl1 = g_dis * dEl1
                dEl2 = g_dis * dEl2
            if mode == "decoupled_dual":
                # Sum of the two evidence streams: fast error asymmetry (E1 threshold) and reafference.
                dPi_1 = dPi_1 + dPi_err_1
                dPi_2 = dPi_2 + dPi_err_2
            if mode == "decoupled_reafferent_lean":
                # Evidence exists only where the two channels recommend different movements; outside
                # those moments the traces and precision are left untouched and cost nothing.
                g_dis = np.clip(np.abs(al1 - al2) / REA_DISAGREE, 0.0, 1.0)
                dPi_1 = g_dis * dPi_1
                dPi_2 = g_dis * dPi_2
                dVbar = g_dis * dVbar
                dEl1 = g_dis * dEl1
                dEl2 = g_dis * dEl2
            cw_r = C / (C.sum() + 1e-12)
            diag["rea_ev"] = float((ev * cw_r).sum())

        if decoupled:
            err1 = v_real - vh1
            err2 = v_real - vh2
            sg1 = 1.0 + 5.5 * np.maximum(np.abs(err1) - 1.05, 0.0)
            sg2 = 1.0 + 5.5 * np.maximum(np.abs(err2) - 1.05, 0.0)
            drv = 0.85 * sg1[None] * err1[None] * phi1
            drv2 = 0.85 * sg2[None] * err2[None] * phi2
            dp2 = np.maximum(drv2, 0.0)
            dn2 = np.maximum(-drv2, 0.0)
            dW_p2 = cp[None] * v_active[None] * (dp2 * (1.20 - W_p2) - dn2 * W_p2 - 0.002 * W_p2) * dt
            dW_n2 = cp[None] * v_active[None] * (dn2 * (1.20 - W_n2) - dp2 * W_n2 - 0.002 * W_n2) * dt
        else:
            if mode == "no_second_order_pi":
                w1_p = np.full_like(pi1_l, 0.5)
                w2_p = np.full_like(pi1_l, 0.5)
            else:
                w1_p, w2_p = w1_int, w2_int
            phi_f = w1_p[None] * phi1 + w2_p[None] * phi2
            v_hat = np.clip((W_signed * phi_f).sum(axis=0), -1.2, 1.2)
            if mode == "hebbian_no_pred_error":
                drv = 0.14 * v_real[None] * phi_f
            else:
                err = v_real - v_hat
                surp_gain = 1.0 + 5.5 * np.maximum(np.abs(err) - 1.05, 0.0)
                drv = 0.85 * surp_gain[None] * err[None] * phi_f

        dp = np.maximum(drv, 0.0)
        dn = np.maximum(-drv, 0.0)
        dW_p = cp[None] * v_active[None] * (dp * (1.20 - W_p) - dn * W_p - 0.002 * W_p) * dt
        dW_n = cp[None] * v_active[None] * (dn * (1.20 - W_n) - dp * W_n - 0.002 * W_n) * dt

    cog_dem = COG_UPDATE_COST_K * (
        np.abs(dA_M) + np.abs(dA_S) + np.abs(dW_eff)
        + np.abs(dPi_1) + np.abs(dPi_2)
        + np.abs(dW_p).sum(axis=0) + np.abs(dW_n).sum(axis=0)
    )
    if decoupled:
        cog_dem = cog_dem + COG_UPDATE_COST_K * (np.abs(dW_p2).sum(axis=0) + np.abs(dW_n2).sum(axis=0))
    if mode in REAFFERENT_MODES:
        cog_dem = cog_dem + COG_UPDATE_COST_K * (np.abs(dVbar) + np.abs(dEl1) + np.abs(dEl2))
    cog_paid = np.minimum(S, cog_dem)
    c_fr = np.where(cog_dem > 1e-15, cog_paid / (cog_dem + 1e-15), 1.0)
    S = S - cog_paid
    W = W + cog_paid

    A_M = np.clip(A_M + c_fr * dA_M - do * A_M, 0.0, 1.2)
    A_S = np.clip(A_S + c_fr * dA_S - do * A_S, 0.0, 1.2)
    W_eff = np.clip(W_eff + c_fr * dW_eff - (0.0015 + 0.50 * np.exp(-5.0 * (C + M))) * W_eff * dt, 0.0, 4.5)
    W_p = np.clip(W_p + c_fr[None] * dW_p - do_mem[None] * W_p, 0.0, 1.25)
    W_n = np.clip(W_n + c_fr[None] * dW_n - do_mem[None] * W_n, 0.0, 1.25)
    if decoupled:
        W_p2 = np.clip(W_p2 + c_fr[None] * dW_p2 - do_mem[None] * W_p2, 0.0, 1.25)
        W_n2 = np.clip(W_n2 + c_fr[None] * dW_n2 - do_mem[None] * W_n2, 0.0, 1.25)
    Vbar_o = np.clip(Vbar_o + c_fr * dVbar, 0.0, 2.0)
    El1_o = np.clip(El1_o + c_fr * dEl1, 0.0, 2.0)
    El2_o = np.clip(El2_o + c_fr * dEl2, 0.0, 2.0)
    Pi_1 = np.clip(Pi_1 + c_fr * dPi_1 - 0.001 * (Pi_1 - 0.5) * dt - do_mem * Pi_1, 0.02, 1.0)
    Pi_2 = np.clip(Pi_2 + c_fr * dPi_2 - 0.001 * (Pi_2 - 0.5) * dt - do_mem * Pi_2, 0.02, 1.0)

    s_pos, d_pos = env["s_pos"], env["d_pos"]
    p_s = float(env["s_amp"]) * np.exp(-((xs - s_pos[0]) ** 2 + (ys - s_pos[1]) ** 2) / (2.0 * 4.8 * 4.8))
    p_d = float(env["d_amp"]) * np.exp(-((xs - d_pos[0]) ** 2 + (ys - d_pos[1]) ** 2) / (2.0 * 4.8 * 4.8))
    S = np.maximum(S + dt * (np.maximum(p_s, p_d) * np.maximum(1.50 - S, 0.0) - 0.045 * S), 0.0)

    nxt = {
        "S": S, "T": T, "M_init": Mi, "M_new": Mn, "V": V, "H": H, "W": W, "px": px, "py": py,
        "intra": np.concatenate(
            [Ci[None], Cn[None], W_eff[None], W_p, W_n, Pi_1[None], Pi_2[None], A_M[None], A_S[None], W_p2, W_n2,
             Vbar_o[None], El1_o[None], El2_o[None]],
            axis=0,
        ),
    }
    diag["cog_S_paid"] = float(cog_paid.sum())
    return nxt, diag


def state_sha256(st: dict[str, np.ndarray]) -> dict[str, str]:
    return {k: hashlib.sha256(np.ascontiguousarray(st[k], dtype=np.float64).tobytes()).hexdigest() for k in STATE_KEYS}


def evaluate_trial_pass(rec: dict[str, object]) -> bool:
    g = VIABILITY_GATE
    return (
        float(rec["C_final"]) >= g["min_C_final"]
        and float(rec["M_final"]) >= g["min_M_final"]
        and float(rec["min_cp_encl_25"]) >= g["min_cp_encl_25"]
        and float(rec["final_encl_30"]) >= g["min_final_encl_30"]
        and float(rec["final_T_in"]) <= g["max_final_T_in"]
        and float(rec["M_init_retention"]) < g["max_M_init_retention"]
        and float(rec["M_new_share_of_final"]) >= g["min_M_new_share_of_final"]
    )


def _signed_w(intra: np.ndarray, cw: np.ndarray, base_p: int, base_n: int) -> list[float]:
    return [float(((intra[base_p + j] - intra[base_n + j]) * cw).sum()) for j in range(6)]


def run_trial(family: str, mode: str, seed: int, *, vol: dict[str, float] | None = None, ecology=None, rea: dict[str, float] | None = None) -> dict[str, object]:
    """Run one lifetime. `ecology` is the module supplying `family_metadata`/`ecology_env`/`checkpoint_times`."""
    if ecology is None:
        from . import np_ecologies_v1port as ecology
    k_rim = make_gaussian_kernel_np(L_PHYS / GRID_N)
    k_disk = make_disk_kernel_np(2.2, L_PHYS / GRID_N)
    xs, ys, _ = grid_xy_np(GRID_N, L_PHYS)
    meta = ecology.family_metadata(family, seed)
    t_fork = int(meta["t_fork"])
    t_end = int(meta["t_end"])
    cp_set = set(ecology.checkpoint_times(family))
    decoupled = mode in DECOUPLED_MODES

    st = make_initial_state(11.0, 20.0)
    m_init_0 = float(st["M_init"].sum())
    cps: list[dict[str, float | int]] = []
    cog_paid_total = 0.0
    g_vol_trace: list[float] = []
    w_at_fork = [0.0] * 6
    w2_at_fork = [0.0] * 6
    pi_at_fork = [0.5, 0.5]
    pi_trace: list[tuple[int, float, float]] = []

    for t in range(1, t_end + 1):
        env = ecology.ecology_env(meta, t)
        st, dg = step_organism(st, env=env, mode=mode, t=t, k_rim=k_rim, k_disk=k_disk, xs=xs, ys=ys, vol=vol, rea=rea)
        cog_paid_total += float(dg["cog_S_paid"])
        if "g_vol" in dg:
            g_vol_trace.append(float(dg["g_vol"]))
        C = st["intra"][0] + st["intra"][1]
        cw = C / (C.sum() + 1e-8)
        if t % 25 == 0:
            pi_trace.append((t, float((st["intra"][15] * cw).sum()), float((st["intra"][16] * cw).sum())))
        if t == t_fork:
            w_at_fork = _signed_w(st["intra"], cw, 3, 9)
            w2_at_fork = _signed_w(st["intra"], cw, 19, 25)
            pi_at_fork = [float((st["intra"][15] * cw).sum()), float((st["intra"][16] * cw).sum())]
        if t in cp_set:
            M = st["M_init"] + st["M_new"]
            ff25 = flood_fill_enclosure(C, M, st["T"], tau=0.25)
            cps.append({"t": int(t), "C": float(C.sum()), "encl_25": float(ff25["enclosed_C_frac"])})

    C = st["intra"][0] + st["intra"][1]
    M = st["M_init"] + st["M_new"]
    ff30 = flood_fill_enclosure(C, M, st["T"], tau=0.30)
    cw = C / (C.sum() + 1e-8)
    m_tot = float(M.sum())
    w_final = _signed_w(st["intra"], cw, 3, 9)
    w2_final = _signed_w(st["intra"], cw, 19, 25)
    p1 = float((st["intra"][15] * cw).sum())
    p2 = float((st["intra"][16] * cw).sum())
    t_idx = int(meta["target_w_idx"])
    t_sgn = float(meta["target_w_sign"])
    f_cor = meta["final_corrupt_ch"]
    if f_cor == "1":
        pi_bad, pi_good = p1, p2
        clean_w_final, clean_w_fork = (w2_final, w2_at_fork) if decoupled else (w_final, w_at_fork)
    elif f_cor == "2":
        pi_bad, pi_good = p2, p1
        clean_w_final, clean_w_fork = w_final, w_at_fork
    else:
        pi_bad, pi_good = min(p1, p2), max(p1, p2)
        clean_w_final, clean_w_fork = w_final, w_at_fork

    rec: dict[str, object] = {
        "family": family,
        "mode": mode,
        "seed": int(seed),
        "t_fork": t_fork,
        "t_end": t_end,
        "C_final": float(C.sum()),
        "M_final": m_tot,
        "M_init_retention": float(st["M_init"].sum()) / max(1e-12, m_init_0),
        "M_new_share_of_final": float(st["M_new"].sum()) / max(1e-12, m_tot) if m_tot > 1e-12 else 0.0,
        "cog_update_S_paid_total": cog_paid_total,
        "min_cp_encl_25": min(float(cp["encl_25"]) for cp in cps),
        "final_encl_30": float(ff30["enclosed_C_frac"]),
        "final_T_in": float(ff30["T_in"]),
        "final_W_eff": float((st["intra"][2] * cw).sum()),
        # For v1 modes this is the shared field (identical to v1's record). For decoupled modes it is the
        # field of the channel that is clean at the end of life.
        "fork_target_w_signed": t_sgn * clean_w_fork[t_idx],
        "final_target_w_signed": t_sgn * clean_w_final[t_idx],
        "fork_weights": w_at_fork,
        "final_weights": w_final,
        "fork_weights_ch2": w2_at_fork,
        "final_weights_ch2": w2_final,
        "fork_Pi": pi_at_fork,
        "final_Pi_bad": pi_bad,
        "final_Pi_good": pi_good,
        "pi_trace": pi_trace,
        "mean_g_vol": (sum(g_vol_trace) / len(g_vol_trace)) if g_vol_trace else 0.0,
        "final_state_sha256": state_sha256(st),
        "checkpoints": cps,
    }
    rec["passed"] = evaluate_trial_pass(rec)
    return rec
