"""Clean-Room Independent Pure-NumPy Reference Solver (`P10-10`) for `autopoietic_aco_v3`.

ZERO PyTorch imports. Implemented strictly from the governing equations in pure NumPy `float64`
(including harmonic-face Neumann diffusion, 2nd-order van Leer TVD Strang advection, cohesive
cortex coupling, outer-leaflet T_contact, waste-diffusion size homeostasis, passive lineage tracers,
and stoichiometric S->W motility) to independently verify BOTH calm 5-arm constitutive closure AND
dynamic migrating/storm trajectories against PyTorch to `< 1e-10`.
"""
from __future__ import annotations

import math
from collections import deque
import numpy as np

L_PHYS: float = 40.0
GRID_N: int = 40
DT: float = 0.06
T_AMBIENT: float = 0.42
MOTILITY_COST_K: float = 0.08
CORTEX_MAINT_K: float = 0.002


def _gaussian_kernel_np(dx: float = 1.0, sigma_phys: float = 0.95) -> np.ndarray:
    rad = max(1, int(math.ceil(2.5 * sigma_phys / dx)))
    xs = np.arange(-rad, rad + 1, dtype=np.float64) * dx
    g1 = np.exp(-(xs * xs) / (2.0 * sigma_phys * sigma_phys))
    k2 = np.outer(g1, g1)
    return k2 / k2.sum()


def _disk_kernel_np(r_phys: float = 2.2, dx: float = 1.0) -> np.ndarray:
    rad = max(1, int(math.ceil(r_phys / dx)))
    ys = np.arange(-rad, rad + 1, dtype=np.float64)[:, None] * dx
    xs = np.arange(-rad, rad + 1, dtype=np.float64)[None, :] * dx
    return ((xs * xs + ys * ys) <= (r_phys * r_phys + 1e-9)).astype(np.float64)


def _conv2d_replicate_np(u: np.ndarray, k: np.ndarray) -> np.ndarray:
    rad = k.shape[0] // 2
    up = np.pad(u, ((rad, rad), (rad, rad)), mode="edge")
    n, m = u.shape
    out = np.zeros_like(u)
    for dy in range(k.shape[0]):
        for dx_i in range(k.shape[1]):
            w = k[dy, dx_i]
            if w != 0.0:
                out += w * up[dy : dy + n, dx_i : dx_i + m]
    return out


def _cortex_couple_np(p: np.ndarray, mask: np.ndarray, k_disk: np.ndarray, iters: int = 10) -> np.ndarray:
    denom = _conv2d_replicate_np(mask, k_disk) + 1e-12
    out = p * mask
    for _ in range(iters):
        acc = _conv2d_replicate_np(out, k_disk)
        out = (acc / denom) * mask
    return out


def _grad_xy_np(u: np.ndarray, dx: float) -> tuple[np.ndarray, np.ndarray]:
    up = np.pad(u, ((1, 1), (1, 1)), mode="edge")
    gx = (up[1:-1, 2:] - up[1:-1, :-2]) / (2.0 * dx)
    gy = (up[2:, 1:-1] - up[:-2, 1:-1]) / (2.0 * dx)
    return gx, gy


def _diffuse_neumann_np(u: np.ndarray, D: np.ndarray, dt: float, dx: float) -> np.ndarray:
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


def _advect_tvd_strang_np(u: np.ndarray, vx: np.ndarray, vy: np.ndarray, dt: float, dx: float) -> np.ndarray:
    u = _advect_x_tvd_np(u, vx, 0.5 * dt, dx)
    u = _advect_x_tvd_np(u.T, vy.T, dt, dx).T
    return _advect_x_tvd_np(u, vx, 0.5 * dt, dx)


def _flood_fill_np(C: np.ndarray, M: np.ndarray, T: np.ndarray, tau: float = 0.30) -> dict[str, float]:
    nr, nc = M.shape
    barrier = M >= tau
    ext = np.zeros((nr, nc), dtype=bool)
    q: deque[tuple[int, int]] = deque()
    for r in range(nr):
        for c in (0, nc - 1):
            if not barrier[r, c] and not ext[r, c]:
                ext[r, c] = True
                q.append((r, c))
    for c in range(nc):
        for r in (0, nr - 1):
            if not barrier[r, c] and not ext[r, c]:
                ext[r, c] = True
                q.append((r, c))
    while q:
        r, c = q.popleft()
        for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            rr, cc = r + dr, c + dc
            if 0 <= rr < nr and 0 <= cc < nc and not ext[rr, cc] and not barrier[rr, cc]:
                ext[rr, cc] = True
                q.append((rr, cc))
    interior = (~ext) & (~barrier)
    c_tot = float(C.sum())
    encl = float(C[interior].sum()) / (c_tot + 1e-12) if (c_tot > 1e-12 and interior.any()) else 0.0
    t_in = float(T[interior].mean()) if interior.any() else float(T.mean())
    t_out = float(T[ext].mean()) if ext.any() else 0.0
    return {"enclosed_C_frac": encl, "T_in": t_in, "T_out": t_out}


def make_initial_state_np(cx: float = 20.0, cy: float = 20.0, n: int = GRID_N, L_phys: float = L_PHYS) -> dict[str, np.ndarray]:
    dx = L_phys / n
    coords = (np.arange(n, dtype=np.float64) + 0.5) * dx
    xs, ys = coords[None, :], coords[:, None]
    r2 = (xs - cx) ** 2 + (ys - cy) ** 2
    r = np.sqrt(r2)
    z = np.zeros((n, n), dtype=np.float64)
    return {
        "S": 0.25 + 1.25 * np.exp(-r2 / (2.0 * 5.0 * 5.0)),
        "T": T_AMBIENT / (1.0 + np.exp(-(r - 3.35) / 0.28)),
        "C_init": 1.25 / (1.0 + np.exp((r - 2.40) / 0.28)),
        "C_new": z.copy(),
        "M_init": 1.20 * np.exp(-((r - 3.35) ** 2) / (2.0 * 0.62 * 0.62)),
        "M_new": z.copy(),
        "V": z.copy(),
        "H": z.copy(),
        "W": z.copy(),
        "px": z.copy(),
        "py": z.copy(),
    }


def step_v3_np(
    st: dict[str, np.ndarray],
    *,
    dt: float = DT,
    L_phys: float = L_PHYS,
    food_pos: tuple[float, float] = (20.0, 20.0),
    food_strength: float = 0.88,
    t_walls: tuple[float, float, float, float] = (T_AMBIENT, T_AMBIENT, T_AMBIENT, T_AMBIENT),
    enable_membrane_synth: bool = True,
    membrane_blocks_T: bool = True,
    enable_catalyst_regen: bool = True,
    enable_chemotaxis: bool = False,
    k_rim: np.ndarray | None = None,
    k_disk: np.ndarray | None = None,
) -> dict[str, np.ndarray]:
    n = st["S"].shape[0]
    dx = L_phys / n
    coords = (np.arange(n, dtype=np.float64) + 0.5) * dx
    xs, ys = coords[None, :], coords[:, None]
    if k_rim is None:
        k_rim = _gaussian_kernel_np(dx)
    if k_disk is None:
        k_disk = _disk_kernel_np(2.2, dx)

    S, T, Ci, Cn, Mi, Mn, V, H, W, px, py = (
        st["S"].copy(), st["T"].copy(), st["C_init"].copy(), st["C_new"].copy(),
        st["M_init"].copy(), st["M_new"].copy(), st["V"].copy(), st["H"].copy(),
        st["W"].copy(), st["px"].copy(), st["py"].copy(),
    )

    C = Ci + Cn
    M = Mi + Mn
    H_nbr = _conv2d_replicate_np(H, k_rim)

    D_S = 0.52 / (1.0 + 0.08 * M)
    D_T = 0.72 * np.exp(-(9.5 + 24.0 * (H + H_nbr)) * M) if membrane_blocks_T else np.full_like(M, 0.72)
    D_C = 0.62 * np.exp(-10.5 * M)
    D_V = 0.36 * np.exp(-9.5 * M)
    D_H = np.full_like(H, 0.004)
    D_M = np.full_like(M, 0.005)
    D_W = np.full_like(W, 0.45)

    if enable_chemotaxis:
        gxS, gyS = _grad_xy_np(S, dx)
        gxT, gyT = _grad_xy_np(np.maximum(T - (T_AMBIENT + 0.02), 0.0), dx)
        body = np.clip(C + M, 0.0, 2.0)
        cell_mask = (body > 0.06).astype(np.float64)
        halo_mask = (_conv2d_replicate_np(cell_mask, k_rim) > 0.04).astype(np.float64)
        s_fuel = np.clip(S / 0.15, 0.0, 1.0)
        sens_S = 38.0 * M * s_fuel
        sens_T = (0.35 + 1.2 * np.clip(H + H_nbr, 0.0, 1.0)) * M * s_fuel
        gate = np.clip((_conv2d_replicate_np(C, k_rim) + C) / 0.30, 0.0, 1.0)
        fx_c = (sens_S * gxS - sens_T * gxT) * gate
        fy_c = (sens_S * gyS - sens_T * gyT) * gate
        px = _cortex_couple_np(px + dt * (fx_c - 0.38 * px), halo_mask, k_disk, iters=10)
        py = _cortex_couple_np(py + dt * (fy_c - 0.38 * py), halo_mask, k_disk, iters=10)
        spd = np.sqrt(px * px + py * py + 1e-12)
        cap = 0.34
        sc = np.where(spd > cap, cap / spd, 1.0)
        vx, vy = px * sc, py * sc
        mot_dem = (MOTILITY_COST_K * (vx * vx + vy * vy) + CORTEX_MAINT_K * (spd > 1e-4).astype(np.float64)) * body * dt
        mot_paid = np.minimum(S, mot_dem)
        fuel_r = np.where(mot_dem > 1e-12, mot_paid / (mot_dem + 1e-12), 1.0)
        vx = vx * fuel_r
        vy = vy * fuel_r
        S = S - mot_paid
        W = W + mot_paid

        Ci = _advect_tvd_strang_np(Ci, vx, vy, dt, dx)
        Cn = _advect_tvd_strang_np(Cn, vx, vy, dt, dx)
        Mi = _advect_tvd_strang_np(Mi, vx, vy, dt, dx)
        Mn = _advect_tvd_strang_np(Mn, vx, vy, dt, dx)
        V = _advect_tvd_strang_np(V, vx, vy, dt, dx)
        H = _advect_tvd_strang_np(H, vx, vy, dt, dx)
        T = _advect_tvd_strang_np(T, vx, vy, dt, dx)

    S = _diffuse_neumann_np(S, D_S, dt, dx)
    T = _diffuse_neumann_np(T, D_T, dt, dx)
    tN, tS, tW, tE = t_walls
    T[0, :] = tN
    T[-1, :] = tS
    T[:, 0] = tW
    T[:, -1] = tE
    Ci = _diffuse_neumann_np(Ci, D_C, dt, dx)
    Cn = _diffuse_neumann_np(Cn, D_C, dt, dx)
    Mi = _diffuse_neumann_np(Mi, D_M, dt, dx)
    Mn = _diffuse_neumann_np(Mn, D_M, dt, dx)
    V = _diffuse_neumann_np(V, D_V, dt, dx)
    H = _diffuse_neumann_np(H, D_H, dt, dx)
    W = _diffuse_neumann_np(W, D_W, dt, dx)
    W[0, :] = 0.0
    W[-1, :] = 0.0
    W[:, 0] = 0.0
    W[:, -1] = 0.0

    C = Ci + Cn
    M = Mi + Mn
    C_nbr = _conv2d_replicate_np(C, k_rim)
    M_nbr = _conv2d_replicate_np(M, k_rim)
    T_contact = np.maximum(T, _conv2d_replicate_np(T, k_rim))
    V_nbr = _conv2d_replicate_np(V, k_rim)
    H_nbr = _conv2d_replicate_np(H, k_rim)

    if enable_catalyst_regen:
        c3 = C * C * C
        w_homeo = 1.0 / (1.0 + 0.50 * np.maximum(W - 1.8, 0.0))
        r_C = 1.62 * w_homeo * np.exp(-3.00 * M) * S * (c3 / (0.35 + c3)) * np.maximum(1.48 - C, 0.0)
    else:
        r_C = np.zeros_like(C)

    rim = np.maximum(C_nbr - 0.15, 0.0) * np.exp(-4.8 * C)
    m_coop = 0.55 + 0.95 * np.clip(M_nbr, 0.0, 1.3)
    v_boost = 1.0 + 12.0 * np.clip(V + V_nbr, 0.0, 1.4)
    h_boost = 1.0 + 0.65 * np.clip(H + H_nbr, 0.0, 1.2)
    r_M = (3.55 * rim * m_coop * v_boost * h_boost * S * np.maximum(1.48 - M, 0.0)) if enable_membrane_synth else np.zeros_like(M)

    t_surge_M = np.maximum(T_contact - (T_AMBIENT + 0.14), 0.0)
    toxin_in = C * np.maximum(T - 0.08, 0.0) + 1.20 * M * t_surge_M
    r_V = 22.0 * toxin_in * S * np.maximum(0.95 - V, 0.0)

    tot_S = (r_C + r_M + r_V) * dt
    s_sc = np.where(tot_S > S, S / (tot_S + 1e-12), 1.0)
    dC_p = r_C * dt * s_sc
    dM_p = r_M * dt * s_sc
    dV_p = r_V * dt * s_sc

    S = S - (dC_p + dM_p + dV_p)
    Cn = Cn + dC_p
    Mn = Mn + dM_p
    V = V + dV_p

    dH_p = np.minimum(0.55 * V * (M / (0.25 + M)) * np.maximum(0.90 - H, 0.0) * dt, V)
    V = V - dH_p
    H = H + dH_p

    C = Ci + Cn
    M = Mi + Mn
    f_ci = Ci / (C + 1e-15)
    f_mi = Mi / (M + 1e-15)
    h_loc = H + 0.3 * H_nbr
    m_shield = 1.0 / (1.0 + 45.0 * h_loc * h_loc)
    dC_d = np.minimum(C, (0.14 + 2.45 * T) * C * dt)
    dM_d = np.minimum(M, (0.055 + 0.45 * C + 5.80 * m_shield * t_surge_M) * M * dt)
    dV_d = np.minimum(V, 0.22 * V * dt)
    dH_d = np.minimum(H, (0.0025 + 0.35 * np.exp(-5.0 * M)) * H * dt)

    Ci = np.maximum(Ci - dC_d * f_ci, 0.0)
    Cn = np.maximum(Cn - dC_d * (1.0 - f_ci), 0.0)
    Mi = np.maximum(Mi - dM_d * f_mi, 0.0)
    Mn = np.maximum(Mn - dM_d * (1.0 - f_mi), 0.0)
    V = V - dV_d
    H = H - dH_d
    W = W + dC_d + dM_d + dV_d + dH_d

    r2_f = (xs - food_pos[0]) ** 2 + (ys - food_pos[1]) ** 2
    s_rhs = food_strength * np.exp(-r2_f / (2.0 * 4.8 * 4.8)) * np.maximum(1.50 - S, 0.0) - 0.045 * S
    S = np.maximum(S + dt * s_rhs, 0.0)

    return {
        "S": S, "T": T, "C_init": Ci, "C_new": Cn, "M_init": Mi, "M_new": Mn,
        "V": V, "H": H, "W": W, "px": px, "py": py,
    }


def run_reference_constitutive_closure(steps: int = 1200) -> dict[str, dict[str, float]]:
    """Run all 5 calm constitutive-closure arms PLUS 1 dynamic migrating storm arm in pure NumPy."""
    k_rim = _gaussian_kernel_np(1.0)
    k_disk = _disk_kernel_np(2.2, 1.0)
    arms = {
        "intact": dict(enable_membrane_synth=True, membrane_blocks_T=True, enable_catalyst_regen=True, food_strength=0.88),
        "no_membrane_synth": dict(enable_membrane_synth=False, membrane_blocks_T=True, enable_catalyst_regen=True, food_strength=0.88),
        "permeable_membrane": dict(enable_membrane_synth=True, membrane_blocks_T=False, enable_catalyst_regen=True, food_strength=0.88),
        "no_catalyst_regen": dict(enable_membrane_synth=True, membrane_blocks_T=True, enable_catalyst_regen=False, food_strength=0.88),
        "starvation": dict(enable_membrane_synth=True, membrane_blocks_T=True, enable_catalyst_regen=True, food_strength=0.0),
    }
    out: dict[str, dict[str, float]] = {}
    for name, kw in arms.items():
        st = make_initial_state_np(20.0, 20.0)
        c0 = float(st["C_init"].sum())
        m0 = float(st["M_init"].sum())
        for _ in range(steps):
            st = step_v3_np(st, food_pos=(20.0, 20.0), enable_chemotaxis=False, k_rim=k_rim, k_disk=k_disk, **kw)
        C = st["C_init"] + st["C_new"]
        M = st["M_init"] + st["M_new"]
        ff = _flood_fill_np(C, M, st["T"], tau=0.30)
        out[name] = {
            "C_tot": round(float(C.sum()), 6),
            "M_tot": round(float(M.sum()), 6),
            "C_init_frac": round(float(st["C_init"].sum()) / c0, 6),
            "M_init_frac": round(float(st["M_init"].sum()) / m0, 6),
            "enclosed_C_frac": round(ff["enclosed_C_frac"], 6),
            "T_in": round(ff["T_in"], 6),
            "T_out": round(ff["T_out"], 6),
        }

    # Dynamic migrating + storm verification arm (verifies TVD advection + cortex_couple + T_contact in pure NumPy!)
    st_m = make_initial_state_np(14.0, 20.0)
    c0_m = float(st_m["C_init"].sum())
    m0_m = float(st_m["M_init"].sum())
    for t in range(1, 601):
        frac = (t - 1) / 600.0
        tw = T_AMBIENT + (1.20 if 250 <= t < 450 else 0.0)
        st_m = step_v3_np(
            st_m, food_pos=(14.0 + 7.5 * frac, 20.0), t_walls=(tw, tw, tw, tw),
            enable_chemotaxis=True, k_rim=k_rim, k_disk=k_disk,
        )
    Cm = st_m["C_init"] + st_m["C_new"]
    Mm = st_m["M_init"] + st_m["M_new"]
    ffm = _flood_fill_np(Cm, Mm, st_m["T"], tau=0.30)
    out["dynamic_migrating_storm"] = {
        "C_tot": round(float(Cm.sum()), 6),
        "M_tot": round(float(Mm.sum()), 6),
        "C_init_frac": round(float(st_m["C_init"].sum()) / c0_m, 6),
        "M_init_frac": round(float(st_m["M_init"].sum()) / m0_m, 6),
        "enclosed_C_frac": round(ffm["enclosed_C_frac"], 6),
        "T_in": round(ffm["T_in"], 6),
        "T_out": round(ffm["T_out"], 6),
    }
    return out
