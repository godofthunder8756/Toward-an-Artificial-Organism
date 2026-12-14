"""Clean-room pure-NumPy reference solver for `embodied_predictive_field_v1` (ZERO `torch` import).

Used for 500-step EVERY-STEP post-fork parity verification (`< 1e-10`) across all 9 modes.
"""
from __future__ import annotations

import math
import numpy as np

GRID_N: int = 40
L_PHYS: float = 40.0
DT: float = 0.06
T_AMB: float = 0.42
REAFF_ALPHA: float = 2.6
COG_UPDATE_COST_K: float = 0.015
CORRUPT_POLE_GAIN: float = 2.2


def grid_xy_np(n: int = GRID_N, L_phys: float = L_PHYS) -> tuple[np.ndarray, np.ndarray, float]:
    dx = L_phys / n
    coords = (np.arange(n, dtype=np.float64) + 0.5) * dx
    return coords[None, :], coords[:, None], dx


def make_gaussian_kernel_np(dx: float = 1.0) -> np.ndarray:
    sigma_phys = 0.95
    rad = max(1, int(math.ceil(2.5 * sigma_phys / dx)))
    xs = np.arange(-rad, rad + 1, dtype=np.float64) * dx
    g1 = np.exp(-(xs * xs) / (2.0 * sigma_phys * sigma_phys))
    k2 = g1[:, None] * g1[None, :]
    return k2 / k2.sum()


def make_disk_kernel_np(radius_phys: float = 2.2, dx: float = 1.0) -> np.ndarray:
    rad_cells = max(1, int(math.ceil(radius_phys / dx)))
    ax = np.arange(-rad_cells, rad_cells + 1, dtype=np.float64) * dx
    yy, xx = np.meshgrid(ax, ax, indexing="ij")
    return ((xx * xx + yy * yy) <= (radius_phys * radius_phys + 1e-9)).astype(np.float64)


def conv2d_replicate_np(u: np.ndarray, k: np.ndarray) -> np.ndarray:
    rad = k.shape[0] // 2
    up = np.pad(u, ((rad, rad), (rad, rad)), mode="edge")
    out = np.zeros_like(u, dtype=np.float64)
    h, w = u.shape
    for dy in range(k.shape[0]):
        for dx_i in range(k.shape[1]):
            kv = float(k[dy, dx_i])
            if kv != 0.0:
                out += kv * up[dy:dy + h, dx_i:dx_i + w]
    return out


def grad_xy_np(u: np.ndarray, dx: float = 1.0) -> tuple[np.ndarray, np.ndarray]:
    up = np.pad(u, ((1, 1), (1, 1)), mode="edge")
    gx = (up[1:-1, 2:] - up[1:-1, :-2]) / (2.0 * dx)
    gy = (up[2:, 1:-1] - up[:-2, 1:-1]) / (2.0 * dx)
    return gx, gy


def cortex_couple_np(p: np.ndarray, halo_mask: np.ndarray, k_disk: np.ndarray, iters: int = 10) -> np.ndarray:
    denom = conv2d_replicate_np(halo_mask, k_disk) + 1e-12
    out = p * halo_mask
    for _ in range(iters):
        out = (conv2d_replicate_np(out, k_disk) / denom) * halo_mask
    return out


def diffuse_neumann_np(u: np.ndarray, D_phys: np.ndarray, dt: float, dx: float) -> np.ndarray:
    inv_dx2 = 1.0 / (dx * dx)
    D_e = (2.0 * D_phys[:, :-1] * D_phys[:, 1:]) / (D_phys[:, :-1] + D_phys[:, 1:] + 1e-12)
    j_x = -D_e * (u[:, 1:] - u[:, :-1]) * inv_dx2
    div_x = np.zeros_like(u)
    div_x[:, :-1] -= j_x
    div_x[:, 1:] += j_x

    D_s = (2.0 * D_phys[:-1, :] * D_phys[1:, :]) / (D_phys[:-1, :] + D_phys[1:, :] + 1e-12)
    j_y = -D_s * (u[1:, :] - u[:-1, :]) * inv_dx2
    div_y = np.zeros_like(u)
    div_y[:-1, :] -= j_y
    div_y[1:, :] += j_y
    return np.maximum(u + dt * (div_x + div_y), 0.0)


def _advect_x_tvd_np(u: np.ndarray, vx: np.ndarray, dt: float, dx: float) -> np.ndarray:
    ve = 0.5 * (vx[:, :-1] + vx[:, 1:])
    lam = dt / dx
    up = np.concatenate([u[:, :1], u, u[:, -1:]], axis=1)
    dl = up[:, 1:-1] - up[:, :-2]
    dr = up[:, 2:] - up[:, 1:-1]
    prod = dl * dr
    slope = np.where(prod > 0.0, 2.0 * prod / (dl + dr + 1e-30), 0.0)
    c_pos = np.clip(ve * lam, 0.0, 0.95)
    c_neg = np.clip(-ve * lam, 0.0, 0.95)
    u_L = u[:, :-1] + 0.5 * (1.0 - c_pos) * slope[:, :-1]
    u_R = u[:, 1:] - 0.5 * (1.0 - c_neg) * slope[:, 1:]
    fx = (ve / dx) * np.where(ve >= 0.0, u_L, u_R)
    out = u.copy()
    out[:, :-1] -= dt * fx
    out[:, 1:] += dt * fx
    return np.maximum(out, 0.0)


def advect_tvd_strang_np(u: np.ndarray, vx: np.ndarray, vy: np.ndarray, dt: float, dx: float) -> np.ndarray:
    u1 = _advect_x_tvd_np(u, vx, 0.5 * dt, dx)
    u2 = _advect_x_tvd_np(u1.T, vy.T, dt, dx).T
    return _advect_x_tvd_np(u2, vx, 0.5 * dt, dx)


def bipolar_plume_np(
    xs: np.ndarray, ys: np.ndarray, pos_p: tuple[float, float], pos_n: tuple[float, float], sigma: float
) -> np.ndarray:
    gp = np.exp(-((xs - pos_p[0]) ** 2 + (ys - pos_p[1]) ** 2) / (2.0 * sigma * sigma))
    gn = np.exp(-((xs - pos_n[0]) ** 2 + (ys - pos_n[1]) ** 2) / (2.0 * sigma * sigma))
    return gp - gn


def basis_phi_np(q0: np.ndarray, q1: np.ndarray, q2: np.ndarray) -> np.ndarray:
    return np.stack([q0, q1, q2, q0 * q1, q0 * q2, q1 * q2], axis=0)


def step_organism_np(
    st: dict[str, np.ndarray],
    *,
    env: dict[str, object],
    mode: str,
    t: int,
    k_rim: np.ndarray,
    k_disk: np.ndarray,
    xs: np.ndarray,
    ys: np.ndarray,
) -> dict[str, np.ndarray]:
    dt = DT
    dx = L_PHYS / GRID_N
    S, T, Mi, Mn, V, H, W, px, py, intra = (
        st["S"], st["T"], st["M_init"], st["M_new"], st["V"], st["H"], st["W"], st["px"], st["py"], st["intra"]
    )
    Ci, Cn, W_eff = intra[0], intra[1], intra[2]
    W_p = intra[3:9]
    W_n = intra[9:15]
    Pi_1, Pi_2, A_M, A_S = intra[15], intra[16], intra[17], intra[18]
    C = Ci + Cn
    M = Mi + Mn
    body = np.clip(C + M, 0.0, 2.0)
    halo_mask = (conv2d_replicate_np((body > 0.06).astype(np.float64), k_rim) > 0.04).astype(np.float64)

    cp_read = np.clip(C / 0.35, 0.0, 1.0)
    cp_den = conv2d_replicate_np(cp_read, k_disk) + 1e-6
    cog_l = np.stack([conv2d_replicate_np(intra[i] * cp_read, k_disk) / cp_den for i in range(2, 19)], axis=0)
    weff_l = cog_l[0]
    wp_signed_l = cog_l[1:7] - cog_l[7:13]
    pi1_l, pi2_l, aM_l, aS_l = cog_l[13], cog_l[14], cog_l[15], cog_l[16]

    q_specs = env.get("q_specs")
    q_unif = env.get("q_uniform")
    q_loc_list = []
    gxp_list, gyp_list, gxn_list, gyn_list = [], [], [], []
    z_grid = np.zeros((GRID_N, GRID_N), dtype=np.float64)
    for k in range(3):
        if q_unif is not None and q_unif[k] is not None:
            qv = np.full((GRID_N, GRID_N), float(q_unif[k]), dtype=np.float64)
            q_loc_list.append(qv)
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
    elif mode in ("no_second_order_pi", "fixed_reflex", "symbolic_4bit_with_eff"):
        w1_mot = np.full_like(pi1_l, 0.5)
        w2_mot = np.full_like(pi1_l, 0.5)
    else:
        w1_mot, w2_mot = w1_int, w2_int

    t_fork = int(env["t_fork"])
    if mode == "oracle":
        ow = env["oracle_w"] if t >= t_fork else [0.0] * 6
        w_use = np.stack([np.full((GRID_N, GRID_N), 1.05 * float(v), dtype=np.float64) for v in ow], axis=0)
    elif mode in ("fixed_reflex", "symbolic_4bit_with_eff"):
        w_use = np.zeros_like(wp_signed_l)
    elif mode == "linear_only_field":
        w_eff_s = np.sign(wp_signed_l) * np.maximum(np.abs(wp_signed_l) - 0.16, 0.0)
        w_use = np.clip(4.0 * w_eff_s, -1.2, 1.2)
        w_use[3:6] = 0.0
    else:
        w_eff_s = np.sign(wp_signed_l) * np.maximum(np.abs(wp_signed_l) - 0.16, 0.0)
        w_use = np.clip(4.0 * w_eff_s, -1.2, 1.2)

    def _chan_grad(q_ch, gp_ch):
        gxp, gyp, gxn, gyn = gp_ch
        dvs = (
            np.clip(w_use[0] + w_use[3] * q_ch[1] + w_use[4] * q_ch[2], -1.2, 1.2),
            np.clip(w_use[1] + w_use[3] * q_ch[0] + w_use[5] * q_ch[2], -1.2, 1.2),
            np.clip(w_use[2] + w_use[4] * q_ch[0] + w_use[5] * q_ch[1], -1.2, 1.2),
        )
        gx_v = np.zeros((GRID_N, GRID_N), dtype=np.float64)
        gy_v = np.zeros((GRID_N, GRID_N), dtype=np.float64)
        for k in range(3):
            dp = np.maximum(dvs[k], 0.0)
            dn = np.maximum(-dvs[k], 0.0)
            gx_v = gx_v + dp * gxp[k] + dn * gxn[k]
            gy_v = gy_v + dp * gyp[k] + dn * gyn[k]
        return gx_v, gy_v

    gxV1, gyV1 = _chan_grad(q_1, gp_1)
    gxV2, gyV2 = _chan_grad(q_2, gp_2)
    gxQ_f = w1_mot * gxV1 + w2_mot * gxV2
    gyQ_f = w1_mot * gyV1 + w2_mot * gyV2

    if mode in ("fixed_reflex", "symbolic_4bit_with_eff"):
        def_pri = np.zeros_like(aM_l)
    else:
        aM_b = cortex_couple_np(aM_l, halo_mask, k_disk, iters=12)
        aS_b = cortex_couple_np(aS_l, halo_mask, k_disk, iters=12)
        def_pri = np.clip((aM_b - 0.22) / (aM_b + 0.55 * aS_b + 0.12), 0.0, 1.0)
    cue_w = 1.0 - def_pri
    forage_w = 1.0 - 0.72 * def_pri
    evade_w = 12.0 + 95.0 * def_pri

    s_fuel = np.clip(S / 0.15, 0.0, 1.0)
    gate = np.clip((conv2d_replicate_np(C, k_rim) + C) / 0.30, 0.0, 1.0)
    if mode == "fixed_reflex":
        fx_c = (36.0 * gxS - 12.0 * rx_s) * M * s_fuel * gate
        fy_c = (36.0 * gyS - 12.0 * ry_s) * M * s_fuel * gate
    elif mode == "symbolic_4bit_with_eff":
        fx_c = (3.4 * np.sign(gxS) - 12.0 * rx_s) * M * s_fuel * gate
        fy_c = (3.4 * np.sign(gyS) - 12.0 * ry_s) * M * s_fuel * gate
    else:
        fx_c = (forage_w * 36.0 * gxS + cue_w * 54.0 * gxQ_f - evade_w * rx_s) * M * s_fuel * gate
        fy_c = (forage_w * 36.0 * gyS + cue_w * 54.0 * gyQ_f - evade_w * ry_s) * M * s_fuel * gate

    px = cortex_couple_np(px + dt * (fx_c - 0.38 * px), halo_mask, k_disk, iters=10)
    py = cortex_couple_np(py + dt * (fy_c - 0.38 * py), halo_mask, k_disk, iters=10)
    spd = np.sqrt(px * px + py * py + 1e-12)
    sc = np.where(spd > 0.34, 0.34 / spd, 1.0)
    vx, vy = px * sc, py * sc

    mot_dem = (0.08 * (vx * vx + vy * vy) + 0.002 * (spd > 1e-4).astype(np.float64)) * body * dt
    mot_paid = np.minimum(S, mot_dem)
    fr = np.where(mot_dem > 1e-12, mot_paid / (mot_dem + 1e-12), 1.0)
    vx, vy = vx * fr, vy * fr
    S = S - mot_paid
    W = W + mot_paid

    intra_a = np.stack([advect_tvd_strang_np(intra[i], vx, vy, dt, dx) for i in range(19)], axis=0)
    Mi = advect_tvd_strang_np(Mi, vx, vy, dt, dx)
    Mn = advect_tvd_strang_np(Mn, vx, vy, dt, dx)
    V = advect_tvd_strang_np(V, vx, vy, dt, dx)
    H = advect_tvd_strang_np(H, vx, vy, dt, dx)
    T = advect_tvd_strang_np(T, vx, vy, dt, dx)

    C = intra_a[0] + intra_a[1]
    M = Mi + Mn
    H_nbr = conv2d_replicate_np(H, k_rim)
    D_S = 0.52 / (1.0 + 0.08 * M)
    D_T = 0.72 * np.exp(-(9.5 + 24.0 * (H + H_nbr)) * M)
    D_C = 0.62 * np.exp(-10.5 * M)
    intra_d = np.stack([diffuse_neumann_np(intra_a[i], D_C, dt, dx) for i in range(19)], axis=0)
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
    C = Ci + Cn
    M = Mi + Mn
    C_nbr = conv2d_replicate_np(C, k_rim)
    M_nbr = conv2d_replicate_np(M, k_rim)
    T_ct = np.maximum(T, conv2d_replicate_np(T, k_rim))
    V_nbr = conv2d_replicate_np(V, k_rim)
    H_nbr = conv2d_replicate_np(H, k_rim)
    k_disk_norm = float(k_disk.sum())
    V_disk = conv2d_replicate_np(V, k_disk) / k_disk_norm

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
    ts_disk = conv2d_replicate_np(t_sm, k_disk) / k_disk_norm

    dA_M = cp * (156.0 * np.maximum(ts_disk + 0.6 * V_disk - 0.0215, 0.0) * (1.2 - A_M) - 0.04 * A_M) * dt
    dA_S = cp * (1.2 * np.maximum(0.95 - S, 0.0) * (1.2 - A_S) - 0.35 * S * A_S) * dt
    dW_eff = np.zeros_like(W_eff)
    dW_p = np.zeros_like(W_p)
    dW_n = np.zeros_like(W_n)
    dPi_1 = np.zeros_like(Pi_1)
    dPi_2 = np.zeros_like(Pi_2)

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
        vh1 = np.clip((W_signed * phi1).sum(axis=0), -1.2, 1.2)
        vh2 = np.clip((W_signed * phi2).sum(axis=0), -1.2, 1.2)
        w_norm = np.sqrt((W_signed * W_signed).sum(axis=0) + 1e-8)
        w_conf = np.clip(w_norm - 0.25, 0.0, 1.0)

        e1_sq = (v_real - vh1) ** 2
        e2_sq = (v_real - vh2) ** 2
        e_adv = e2_sq - e1_sq
        dPi_1 = cp * w_conf * v_active * (
            7.5 * np.tanh(10.0 * e_adv) * (1.0 - Pi_1) * (e_adv > 0.03).astype(np.float64)
            - 12.0 * np.tanh(10.0 * (-e_adv)) * Pi_1 * (e_adv < -0.03).astype(np.float64)
        ) * dt
        dPi_2 = cp * w_conf * v_active * (
            7.5 * np.tanh(10.0 * (-e_adv)) * (1.0 - Pi_2) * (e_adv < -0.03).astype(np.float64)
            - 12.0 * np.tanh(10.0 * e_adv) * Pi_2 * (e_adv > 0.03).astype(np.float64)
        ) * dt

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
    cog_paid = np.minimum(S, cog_dem)
    c_fr = np.where(cog_dem > 1e-15, cog_paid / (cog_dem + 1e-15), 1.0)
    S = S - cog_paid
    W = W + cog_paid

    A_M = np.clip(A_M + c_fr * dA_M - do * A_M, 0.0, 1.2)
    A_S = np.clip(A_S + c_fr * dA_S - do * A_S, 0.0, 1.2)
    W_eff = np.clip(W_eff + c_fr * dW_eff - (0.0015 + 0.50 * np.exp(-5.0 * (C + M))) * W_eff * dt, 0.0, 4.5)
    W_p = np.clip(W_p + c_fr[None] * dW_p - do_mem[None] * W_p, 0.0, 1.25)
    W_n = np.clip(W_n + c_fr[None] * dW_n - do_mem[None] * W_n, 0.0, 1.25)
    Pi_1 = np.clip(Pi_1 + c_fr * dPi_1 - 0.001 * (Pi_1 - 0.5) * dt - do_mem * Pi_1, 0.02, 1.0)
    Pi_2 = np.clip(Pi_2 + c_fr * dPi_2 - 0.001 * (Pi_2 - 0.5) * dt - do_mem * Pi_2, 0.02, 1.0)

    s_pos, d_pos = env["s_pos"], env["d_pos"]
    p_s = float(env["s_amp"]) * np.exp(-((xs - s_pos[0]) ** 2 + (ys - s_pos[1]) ** 2) / (2.0 * 4.8 * 4.8))
    p_d = float(env["d_amp"]) * np.exp(-((xs - d_pos[0]) ** 2 + (ys - d_pos[1]) ** 2) / (2.0 * 4.8 * 4.8))
    S = np.maximum(S + dt * (np.maximum(p_s, p_d) * np.maximum(1.50 - S, 0.0) - 0.045 * S), 0.0)

    return {
        "S": S,
        "T": T,
        "M_init": Mi,
        "M_new": Mn,
        "V": V,
        "H": H,
        "W": W,
        "px": px,
        "py": py,
        "intra": np.concatenate([Ci[None], Cn[None], W_eff[None], W_p, W_n, Pi_1[None], Pi_2[None], A_M[None], A_S[None]], axis=0),
    }
