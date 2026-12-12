"""Clean-Room Separately Implemented Pure-NumPy Reference Solver (`P10-10`).

ZERO `torch` imports and ZERO imports from `autopoietic_aco_v2.chemistry`!
Independently implements the exact governing finite-volume equations from
`AUTOPOIETIC_ACO_REMEDIATION_PROTOCOL_v1.md` using plain NumPy to verify the
central constitutive-closure, lineage-replacement, and flood-fill enclosure results.
"""
from __future__ import annotations

import math
from collections import deque
import numpy as np

L_PHYS = 40.0
T_AMB = 0.42


def _make_gauss(sigma_phys: float, dx: float) -> np.ndarray:
    rad = max(1, int(math.ceil(2.5 * sigma_phys / dx)))
    xs = np.arange(-rad, rad + 1, dtype=np.float64) * dx
    g1 = np.exp(-(xs * xs) / (2.0 * sigma_phys * sigma_phys))
    k = np.outer(g1, g1)
    return k / k.sum()


def _conv_replicate(u: np.ndarray, k: np.ndarray) -> np.ndarray:
    rad = k.shape[0] // 2
    up = np.pad(u, ((rad, rad), (rad, rad)), mode="edge")
    n = u.shape[0]
    out = np.zeros_like(u)
    for di in range(k.shape[0]):
        for dj in range(k.shape[1]):
            w = k[di, dj]
            if w != 0.0:
                out += w * up[di : di + n, dj : dj + n]
    return out


def _diffuse_neumann(u: np.ndarray, D: np.ndarray, dt: float, dx: float) -> np.ndarray:
    inv_dx2 = 1.0 / (dx * dx)
    D_e = (2.0 * D[:, :-1] * D[:, 1:]) / (D[:, :-1] + D[:, 1:] + 1e-12)
    jx = -D_e * (u[:, 1:] - u[:, :-1]) * inv_dx2
    D_s = (2.0 * D[:-1, :] * D[1:, :]) / (D[:-1, :] + D[1:, :] + 1e-12)
    jy = -D_s * (u[1:, :] - u[:-1, :]) * inv_dx2
    out = u.copy()
    out[:, :-1] -= dt * jx
    out[:, 1:] += dt * jx
    out[:-1, :] -= dt * jy
    out[1:, :] += dt * jy
    return out


def _flood_fill_np(C: np.ndarray, M: np.ndarray, T: np.ndarray, tau: float = 0.30) -> dict[str, float]:
    n = M.shape[0]
    bar = M >= tau
    vis = np.zeros((n, n), dtype=bool)
    q: deque[tuple[int, int]] = deque()
    for i in range(n):
        for j in (0, n - 1):
            if not bar[i, j] and not vis[i, j]:
                vis[i, j] = True
                q.append((i, j))
    for j in range(n):
        for i in (0, n - 1):
            if not bar[i, j] and not vis[i, j]:
                vis[i, j] = True
                q.append((i, j))
    while q:
        r, c = q.popleft()
        for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            nr, nc = r + dr, c + dc
            if 0 <= nr < n and 0 <= nc < n and not vis[nr, nc] and not bar[nr, nc]:
                vis[nr, nc] = True
                q.append((nr, nc))
    interior = (~vis) & (~bar)
    c_tot = float(C.sum())
    return {
        "n_interior_px": int(interior.sum()),
        "enclosed_C_frac": float(C[interior].sum()) / (c_tot + 1e-12) if c_tot > 1e-12 else 0.0,
        "T_in": float(T[interior].mean()) if interior.any() else float(T.mean()),
        "T_out": float(T[vis].mean()) if vis.any() else 0.0,
    }


def run_numpy_constitutive_closure(
    *,
    n: int = 40,
    steps: int = 1200,
    dt: float = 0.06,
    enable_membrane_synth: bool = True,
    membrane_blocks_T: bool = True,
    enable_catalyst_regen: bool = True,
    food_strength: float = 0.88,
) -> dict[str, float]:
    """Independently simulate constitutive maintenance + passive lineage replacement in pure NumPy."""
    dx = L_PHYS / n
    coords = (np.arange(n, dtype=np.float64) + 0.5) * dx
    xs, ys = coords[None, :], coords[:, None]
    cx, cy = 20.0, 20.0
    r2 = (xs - cx) ** 2 + (ys - cy) ** 2
    r = np.sqrt(r2)

    S = 0.25 + 1.25 * np.exp(-r2 / (2.0 * 5.0 * 5.0))
    T = np.full((n, n), T_AMB, dtype=np.float64) * (r > 3.1)
    Ci = 1.25 * (r <= 2.4).astype(np.float64)
    Cn = np.zeros_like(Ci)
    Mi = 1.15 * np.exp(-((r - 3.3) ** 2) / (2.0 * 0.60 * 0.60))
    Mn = np.zeros_like(Mi)
    V = np.zeros_like(S)
    H = np.zeros_like(S)
    W = np.zeros_like(S)
    c0_mass = float(Ci.sum()) * dx * dx
    m0_mass = float(Mi.sum()) * dx * dx

    k_rim = _make_gauss(0.95, dx)
    patch_f = np.exp(-r2 / (2.0 * 4.8 * 4.8))

    for _ in range(steps):
        C = Ci + Cn
        M = Mi + Mn
        H_nbr = _conv_replicate(H, k_rim)
        D_S = 0.52 / (1.0 + 0.08 * M)
        D_T = (0.72 * np.exp(-(9.5 + 28.0 * (H + H_nbr)) * M)) if membrane_blocks_T else np.full_like(M, 0.72)
        D_C = 0.62 * np.exp(-10.5 * M)
        D_V = 0.36 * np.exp(-9.5 * M)
        D_H = 0.72 * np.exp(-10.5 * M)
        D_M = np.full_like(M, 0.005)
        D_W = np.full_like(W, 0.35)

        S = _diffuse_neumann(S, D_S, dt, dx)
        T = _diffuse_neumann(T, D_T, dt, dx)
        T[0, :] = T_AMB; T[-1, :] = T_AMB; T[:, 0] = T_AMB; T[:, -1] = T_AMB
        Ci = _diffuse_neumann(Ci, D_C, dt, dx)
        Cn = _diffuse_neumann(Cn, D_C, dt, dx)
        Mi = _diffuse_neumann(Mi, D_M, dt, dx)
        Mn = _diffuse_neumann(Mn, D_M, dt, dx)
        V = _diffuse_neumann(V, D_V, dt, dx)
        H = _diffuse_neumann(H, D_H, dt, dx)
        W = _diffuse_neumann(W, D_W, dt, dx)
        W[0, :] = 0.0; W[-1, :] = 0.0; W[:, 0] = 0.0; W[:, -1] = 0.0

        C = Ci + Cn
        M = Mi + Mn
        C_nbr = _conv_replicate(C, k_rim)
        M_nbr = _conv_replicate(M, k_rim)
        V_nbr = _conv_replicate(V, k_rim)
        H_nbr = _conv_replicate(H, k_rim)

        c3 = C * C * C
        r_C = (1.62 * np.exp(-2.85 * M) * S * (c3 / (0.35 + c3)) * np.maximum(1.48 - C, 0.0)) if enable_catalyst_regen else np.zeros_like(C)
        rim = np.maximum(C_nbr - 0.16, 0.0) * np.exp(-4.8 * C)
        m_coop = 0.50 + 0.90 * np.clip(M_nbr, 0.0, 1.3)
        v_boost = 1.0 + 11.0 * np.clip(V + V_nbr, 0.0, 1.4)
        h_boost = 1.0 + 0.55 * np.clip(H + H_nbr, 0.0, 0.8)
        r_M = (2.85 * rim * m_coop * v_boost * h_boost * S * np.maximum(1.42 - M, 0.0)) if enable_membrane_synth else np.zeros_like(M)
        toxin_in = C * np.maximum(T - 0.08, 0.0) + 0.70 * M * np.maximum(T - 0.52, 0.0)
        r_V = 20.0 * toxin_in * S * np.maximum(0.95 - V, 0.0)

        tot_S = (r_C + r_M + r_V) * dt
        s_sc = np.where(tot_S > S, S / (tot_S + 1e-12), 1.0)
        dC_p, dM_p, dV_p = r_C * dt * s_sc, r_M * dt * s_sc, r_V * dt * s_sc
        S -= (dC_p + dM_p + dV_p)
        Cn += dC_p
        Mn += dM_p
        V += dV_p

        r_H = 0.32 * V * np.maximum(0.55 - H, 0.0) * np.clip((C + M) / 0.25, 0.0, 1.0)
        dH_p = np.minimum(r_H * dt, V)
        V -= dH_p
        H += dH_p

        C = Ci + Cn
        M = Mi + Mn
        f_ci = Ci / (C + 1e-15)
        f_mi = Mi / (M + 1e-15)
        t_exc = np.maximum(T - (T_AMB + 0.04), 0.0)
        m_shield = 1.0 / (1.0 + 40.0 * (H + H_nbr))
        dC_d = np.minimum(C, (0.14 + 2.45 * T) * C * dt)
        dM_d = np.minimum(M, (0.055 + 0.65 * C + 4.80 * m_shield * t_exc) * M * dt)
        dV_d = np.minimum(V, 0.22 * V * dt)
        dH_d = np.minimum(H, (0.0004 + 6.5 * np.maximum(T - 0.16, 0.0) + 0.25 * np.exp(-6.0 * (C + M))) * H * dt)
        Ci = np.maximum(Ci - dC_d * f_ci, 0.0)
        Cn = np.maximum(Cn - dC_d * (1.0 - f_ci), 0.0)
        Mi = np.maximum(Mi - dM_d * f_mi, 0.0)
        Mn = np.maximum(Mn - dM_d * (1.0 - f_mi), 0.0)
        V -= dV_d
        H -= dH_d
        W += dC_d + dM_d + dV_d + dH_d

        S = np.maximum(S + dt * (food_strength * patch_f * np.maximum(1.50 - S, 0.0) - 0.045 * S), 0.0)

    C = Ci + Cn
    M = Mi + Mn
    topo = _flood_fill_np(C, M, T, tau=0.30)
    return {
        "C_tot": float(C.sum()) * dx * dx,
        "M_tot": float(M.sum()) * dx * dx,
        "C_init_frac": (float(Ci.sum()) * dx * dx) / max(c0_mass, 1e-12),
        "M_init_frac": (float(Mi.sum()) * dx * dx) / max(m0_mass, 1e-12),
        **topo,
    }


def run_reference_suite() -> dict[str, dict[str, float]]:
    return {
        "intact": run_numpy_constitutive_closure(),
        "no_membrane_synth": run_numpy_constitutive_closure(enable_membrane_synth=False),
        "permeable_membrane": run_numpy_constitutive_closure(membrane_blocks_T=False),
        "no_catalyst_regen": run_numpy_constitutive_closure(enable_catalyst_regen=False),
        "starvation_control": run_numpy_constitutive_closure(food_strength=0.0),
    }
