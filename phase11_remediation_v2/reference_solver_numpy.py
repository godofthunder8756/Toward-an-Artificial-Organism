"""Clean-room pure-NumPy reference solver for `phase11_remediation_v2` (ZERO `torch` import)."""
from __future__ import annotations

import math
import numpy as np

L_PHYS: float = 40.0
GRID_N: int = 40
DT: float = 0.06
T_AMB: float = 0.42
REAFF_ALPHA: float = 2.6
CORRUPT_GRAD_GAIN: float = -2.8
COG_UPDATE_COST_K: float = 0.015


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
    kh, kw = k.shape
    h, w = u.shape
    for i in range(kh):
        for j in range(kw):
            w_ij = k[i, j]
            if w_ij != 0.0:
                out += w_ij * up[i : i + h, j : j + w]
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


def diffuse_neumann_np(u: np.ndarray, D: np.ndarray, dt: float, dx: float) -> np.ndarray:
    inv_dx2 = 1.0 / (dx * dx)
    D_e = (2.0 * D[:, :-1] * D[:, 1:]) / (D[:, :-1] + D[:, 1:] + 1e-12)
    j_x = -D_e * (u[:, 1:] - u[:, :-1]) * inv_dx2
    div_x = np.zeros_like(u)
    div_x[:, :-1] -= j_x
    div_x[:, 1:] += j_x

    D_s = (2.0 * D[:-1, :] * D[1:, :]) / (D[:-1, :] + D[1:, :] + 1e-12)
    j_y = -D_s * (u[1:, :] - u[:-1, :]) * inv_dx2
    div_y = np.zeros_like(u)
    div_y[:-1, :] -= j_y
    div_y[1:, :] += j_y
    return u + dt * (div_x + div_y)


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
    u = _advect_x_tvd_np(u, vx, 0.5 * dt, dx)
    u = _advect_x_tvd_np(u.T, vy.T, dt, dx).T
    return _advect_x_tvd_np(u, vx, 0.5 * dt, dx)


def make_initial_state_np(cx: float = 11.0, cy: float = 20.0) -> dict[str, np.ndarray]:
    xs, ys, _ = grid_xy_np(GRID_N, L_PHYS)
    r2 = (xs - cx) ** 2 + (ys - cy) ** 2
    r = np.sqrt(r2)
    z = np.zeros((GRID_N, GRID_N), dtype=np.float64)
    inside = 1.0 / (1.0 + np.exp((r - 2.40) / 0.28))
    intra = np.stack([
        1.25 * inside,
        z.copy(),
        0.05 * inside,
        0.25 * inside,
        0.25 * inside,
        0.50 * inside,
        0.50 * inside,
        0.02 * inside,
        0.65 * inside,
    ], axis=0)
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
        "intra": intra,
    }


def step_v2_np(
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
    """Independent clean-room pure-NumPy implementation of `step_v2`."""
    dt = DT
    dx = L_PHYS / GRID_N
    s_pos = env["s_pos"]
    d_pos = env["d_pos"]
    r_pos = env.get("r_pos", (0.0, 0.0))
    safe_s_amp = float(env["safe_s_amp"])
    decoy_s_amp = float(env["decoy_s_amp"])
    refuge_amp = float(env.get("refuge_amp", 0.0))
    corrupt = env["corrupt"]
    tw = env["tw"]
    safe_is_A = bool(env["safe_is_A"])
    t_fork = int(env.get("t_fork", 420))

    S, T, Mi, Mn, V, H, W, px, py, intra = (
        st["S"], st["T"], st["M_init"], st["M_new"], st["V"], st["H"], st["W"], st["px"], st["py"], st["intra"]
    )
    Ci, Cn, W_eff, U_Ap, U_An, Pi_1, Pi_2, A_M, A_S = [intra[i] for i in range(9)]
    C = Ci + Cn
    M = Mi + Mn
    body = np.clip(C + M, 0.0, 2.0)
    halo_mask = (conv2d_replicate_np((body > 0.06).astype(np.float64), k_rim) > 0.04).astype(np.float64)

    cp_read = np.clip(C / 0.35, 0.0, 1.0)
    cp_den = conv2d_replicate_np(cp_read, k_disk) + 1e-6
    cog_l = [conv2d_replicate_np(intra[i] * cp_read, k_disk) / cp_den for i in range(2, 9)]
    weff_l, uAp_l, uAn_l, pi1_l, pi2_l, aM_l, aS_l = cog_l

    pos_A = s_pos if safe_is_A else d_pos
    pos_B = d_pos if safe_is_A else s_pos
    Q_A = np.exp(-((xs - pos_A[0]) ** 2 + (ys - pos_A[1]) ** 2) / (2.0 * 14.0 * 14.0))
    Q_B = np.exp(-((xs - pos_B[0]) ** 2 + (ys - pos_B[1]) ** 2) / (2.0 * 14.0 * 14.0))
    QA_loc = np.exp(-((xs - pos_A[0]) ** 2 + (ys - pos_A[1]) ** 2) / (2.0 * 5.8 * 5.8))
    QB_loc = np.exp(-((xs - pos_B[0]) ** 2 + (ys - pos_B[1]) ** 2) / (2.0 * 5.8 * 5.8))
    gxA_t, gyA_t = grad_xy_np(Q_A, dx)
    gxB_t, gyB_t = grad_xy_np(Q_B, dx)
    gxS, gyS = grad_xy_np(S, dx)
    gxT_s, gyT_s = grad_xy_np(np.maximum(T - (T_AMB + 0.06), 0.0), dx)

    qd_true = QA_loc - QB_loc
    c1 = CORRUPT_GRAD_GAIN if corrupt == "1" else 1.0
    c2 = CORRUPT_GRAD_GAIN if corrupt == "2" else 1.0
    qd_1 = -qd_true if corrupt == "1" else qd_true
    qd_2 = -qd_true if corrupt == "2" else qd_true
    gxA_1, gyA_1, gxB_1, gyB_1 = c1 * gxA_t, c1 * gyA_t, c1 * gxB_t, c1 * gyB_t
    gxA_2, gyA_2, gxB_2, gyB_2 = c2 * gxA_t, c2 * gyA_t, c2 * gxB_t, c2 * gyB_t

    spd_p = np.sqrt(px * px + py * py + 1e-12)
    sc_p = np.where(spd_p > 0.34, 0.34 / spd_p, 1.0)
    vx_p, vy_p = px * sc_p, py * sc_p
    rx_r = gxT_s + REAFF_ALPHA * vx_p
    ry_r = gyT_s + REAFF_ALPHA * vy_p

    if mode in ("oracle", "symbolic_4bit_with_eff", "fixed_cueA_ch1_with_eff"):
        eff_g = np.full_like(W_eff, REAFF_ALPHA)
    elif mode in ("no_efference", "fixed_reflex", "allostatic_reflex"):
        eff_g = np.zeros_like(W_eff)
    elif mode == "inv_efference":
        eff_g = -weff_l
    else:
        eff_g = weff_l
    rx_s = rx_r - eff_g * vx_p
    ry_s = ry_r - eff_g * vy_p

    p1_3 = pi1_l ** 3 + 1e-8
    p2_3 = pi2_l ** 3 + 1e-8
    w1_int = p1_3 / (p1_3 + p2_3)
    w2_int = 1.0 - w1_int

    if mode == "oracle":
        w1_mot = np.zeros_like(pi1_l) if corrupt == "1" else np.ones_like(pi1_l)
        w2_mot = 1.0 - w1_mot
    elif mode == "fixed_cueA_ch1_with_eff":
        w1_mot = np.ones_like(pi1_l)
        w2_mot = np.zeros_like(pi2_l)
    elif mode in ("no_second_order", "fixed_reflex", "allostatic_reflex", "symbolic_4bit_with_eff"):
        w1_mot = np.full_like(pi1_l, 0.5)
        w2_mot = np.full_like(pi2_l, 0.5)
    elif mode == "meta_swap" and t >= t_fork:
        w1_mot = w2_int
        w2_mot = w1_int
    else:
        w1_mot = w1_int
        w2_mot = w2_int

    if mode == "oracle":
        w_cue = np.full_like(uAp_l, (0.95 if safe_is_A else -0.95) if t >= t_fork else 0.0)
    elif mode == "fixed_cueA_ch1_with_eff":
        w_cue = np.full_like(uAp_l, 1.0 if t > 180 else 0.0)
    elif mode in ("fixed_reflex", "allostatic_reflex", "symbolic_4bit_with_eff"):
        w_cue = np.zeros_like(uAp_l)
    else:
        w_cue = np.clip(2.4 * (uAp_l - uAn_l), -1.2, 1.2)

    wAp = np.maximum(w_cue, 0.0)
    wBp = np.maximum(-w_cue, 0.0)
    gxQ_f = w1_mot * (wAp * gxA_1 + wBp * gxB_1) + w2_mot * (wAp * gxA_2 + wBp * gxB_2)
    gyQ_f = w1_mot * (wAp * gyA_1 + wBp * gyB_1) + w2_mot * (wAp * gyA_2 + wBp * gyB_2)

    if mode in ("no_allostatic", "fixed_reflex", "symbolic_4bit_with_eff"):
        def_pri = np.zeros_like(aM_l)
    elif mode == "always_defensive":
        def_pri = np.full_like(aM_l, 0.92)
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
    elif mode == "allostatic_reflex":
        fx_c = (forage_w * 36.0 * gxS - evade_w * rx_s) * M * s_fuel * gate
        fy_c = (forage_w * 36.0 * gyS - evade_w * ry_s) * M * s_fuel * gate
    elif mode == "symbolic_4bit_with_eff":
        fx_c = (3.4 * np.sign(gxS) - 12.0 * rx_s) * M * s_fuel * gate
        fy_c = (3.4 * np.sign(gyS) - 12.0 * ry_s) * M * s_fuel * gate
    else:
        fx_c = (forage_w * 36.0 * gxS + cue_w * 48.0 * gxQ_f - evade_w * rx_s) * M * s_fuel * gate
        fy_c = (forage_w * 36.0 * gyS + cue_w * 48.0 * gyQ_f - evade_w * ry_s) * M * s_fuel * gate

    px = cortex_couple_np(px + dt * (fx_c - 0.38 * px), halo_mask, k_disk, iters=10)
    py = cortex_couple_np(py + dt * (fy_c - 0.38 * py), halo_mask, k_disk, iters=10)
    spd = np.sqrt(px * px + py * py + 1e-12)
    sc = np.where(spd > 0.34, 0.34 / spd, 1.0)
    vx, vy = px * sc, py * sc

    mot_dem = (0.08 * (vx * vx + vy * vy) + 0.002 * (spd > 1e-4).astype(np.float64)) * body * dt
    mot_paid = np.minimum(S, mot_dem)
    fr = np.where(mot_dem > 1e-12, mot_paid / (mot_dem + 1e-12), 1.0)
    vx = vx * fr
    vy = vy * fr
    S = S - mot_paid
    W = W + mot_paid

    intra_a = np.stack([advect_tvd_strang_np(intra[i], vx, vy, dt, dx) for i in range(9)], axis=0)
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
    intra_d = np.stack([diffuse_neumann_np(intra_a[i], D_C, dt, dx) for i in range(9)], axis=0)
    S = diffuse_neumann_np(S, D_S, dt, dx)
    T = diffuse_neumann_np(T, D_T, dt, dx)
    Mi = diffuse_neumann_np(Mi, np.full_like(M, 0.005), dt, dx)
    Mn = diffuse_neumann_np(Mn, np.full_like(M, 0.005), dt, dx)
    V = diffuse_neumann_np(V, 0.36 * np.exp(-9.5 * M), dt, dx)
    H = diffuse_neumann_np(H, np.full_like(H, 0.004), dt, dx)
    W = diffuse_neumann_np(W, np.full_like(W, 0.45), dt, dx)

    T[0, :] = tw[0]
    T[-1, :] = tw[1]
    T[:, 0] = tw[2]
    T[:, -1] = tw[3]
    W[0, :] = 0.0
    W[-1, :] = 0.0
    W[:, 0] = 0.0
    W[:, -1] = 0.0

    Ci, Cn, W_eff, U_Ap, U_An, Pi_1, Pi_2, A_M, A_S = [intra_d[i] for i in range(9)]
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
    dU_Ap = np.zeros_like(U_Ap)
    dU_An = np.zeros_like(U_An)
    dPi_1 = np.zeros_like(Pi_1)
    dPi_2 = np.zeros_like(Pi_2)

    non_plastic_modes = (
        "plasticity_only_frozen",
        "oracle",
        "fixed_reflex",
        "allostatic_reflex",
        "symbolic_4bit_with_eff",
        "fixed_cueA_ch1_with_eff",
    )
    if mode not in non_plastic_modes:
        v2 = vx_p * vx_p + vy_p * vy_p
        re = (rx_s * vx_p + ry_s * vy_p) / (v2 + 1e-4)
        dW_eff = 2.5 * cp * np.clip(re, -2.0, 2.0) * (v2 > 1e-6).astype(np.float64) * dt

        sf = np.maximum(S - 0.65, 0.0) * np.exp(-12.0 * (t_sm + V_nbr))
        hm = np.maximum(t_sm + 2.5 * V_nbr - 0.14, 0.0)
        v_real = sf - 2.5 * hm

        w_int = np.clip(2.4 * (U_Ap - U_An), -1.0, 1.0)
        wc_conf = np.maximum(np.abs(w_int) - 0.20, 0.0)
        ag_1 = (w_int * qd_1) * v_real
        ag_2 = (w_int * qd_2) * v_real
        dPi_1 = cp * wc_conf * (
            5.0 * np.tanh(12.0 * ag_1) * (1.0 - Pi_1) * (ag_1 > 0).astype(np.float64)
            - 9.0 * np.tanh(12.0 * (-ag_1)) * Pi_1 * (ag_1 < 0).astype(np.float64)
        ) * dt
        dPi_2 = cp * wc_conf * (
            5.0 * np.tanh(12.0 * ag_2) * (1.0 - Pi_2) * (ag_2 > 0).astype(np.float64)
            - 9.0 * np.tanh(12.0 * (-ag_2)) * Pi_2 * (ag_2 < 0).astype(np.float64)
        ) * dt

        w1_p, w2_p = (np.full_like(pi1_l, 0.5), np.full_like(pi2_l, 0.5)) if mode == "no_second_order" else (w1_int, w2_int)
        qd_f = w1_p * qd_1 + w2_p * qd_2
        qd_p = np.maximum(qd_f - 0.22, 0.0)
        qd_n = np.maximum(-qd_f - 0.22, 0.0)
        ep = qd_p * sf + qd_n * hm
        en = qd_p * hm + qd_n * sf
        dU_Ap = cp * (2.4 * ep * (1.0 - U_Ap) - 0.25 * en * U_Ap) * dt
        dU_An = cp * (2.4 * en * (1.0 - U_An) - 0.25 * ep * U_An) * dt

    cog_upd_dem = COG_UPDATE_COST_K * (
        np.abs(dA_M) + np.abs(dA_S) + np.abs(dW_eff)
        + np.abs(dU_Ap) + np.abs(dU_An) + np.abs(dPi_1) + np.abs(dPi_2)
    )
    cog_upd_paid = np.minimum(S, cog_upd_dem)
    cog_fr = np.where(cog_upd_dem > 1e-15, cog_upd_paid / (cog_upd_dem + 1e-15), 1.0)
    S = S - cog_upd_paid
    W = W + cog_upd_paid

    A_M = np.clip(A_M + cog_fr * dA_M - do * A_M, 0.0, 1.2)
    A_S = np.clip(A_S + cog_fr * dA_S - do * A_S, 0.0, 1.2)
    W_eff = np.clip(W_eff + cog_fr * dW_eff - (0.0015 + 0.50 * np.exp(-5.0 * (C + M))) * W_eff * dt, 0.0, 4.5)
    U_Ap = np.clip(U_Ap + cog_fr * dU_Ap - do_mem * U_Ap, 0.02, 1.0)
    U_An = np.clip(U_An + cog_fr * dU_An - do_mem * U_An, 0.02, 1.0)
    Pi_1 = np.clip(Pi_1 + cog_fr * dPi_1 - 0.001 * (Pi_1 - 0.5) * dt - do_mem * Pi_1, 0.02, 1.0)
    Pi_2 = np.clip(Pi_2 + cog_fr * dPi_2 - 0.001 * (Pi_2 - 0.5) * dt - do_mem * Pi_2, 0.02, 1.0)

    p_s = safe_s_amp * np.exp(-((xs - s_pos[0]) ** 2 + (ys - s_pos[1]) ** 2) / (2.0 * 4.8 * 4.8))
    p_d = decoy_s_amp * np.exp(-((xs - d_pos[0]) ** 2 + (ys - d_pos[1]) ** 2) / (2.0 * 4.8 * 4.8))
    p_r = refuge_amp * np.exp(-((xs - r_pos[0]) ** 2 + (ys - r_pos[1]) ** 2) / (2.0 * 5.0 * 5.0))
    S = np.maximum(S + dt * (np.maximum(np.maximum(p_s, p_d), p_r) * np.maximum(1.50 - S, 0.0) - 0.045 * S), 0.0)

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
        "intra": np.stack([Ci, Cn, W_eff, U_Ap, U_An, Pi_1, Pi_2, A_M, A_S], axis=0),
    }
