"""Self-contained Phase 11A (`CG-3`) Embodied Ecology PDE & Symmetrized Forking-River Benchmark.

Preserves `autopoietic_aco_v3_1` core reaction-diffusion-advection physics unchanged:
  - 40x40 physical dish (L = 40.0, dx = 1.0, dt = 0.06, T_ambient = 0.42),
  - Pure lateral Dirichlet toxin walls (ZERO bulk bath_open, ZERO catalyst toxin scavenging),
  - 2nd-order van Leer TVD Strang-split advection & harmonic-mean Neumann diffusion,
  - Waste-diffusion size homeostasis, outer-leaflet T_contact, precursor-paid propulsion + cortex maintenance,
  - Strictly passive initial/newly-synthesized material lineage tracers (`C_init/C_new`, `M_init/M_new`).

Adds the `E1` Symmetrized Forking Safe-vs-Toxic-Decoy River Ecology with:
  1. 8 balanced symmetry quadrants (`safe_dir in {+1,-1} x safe_is_A in {True,False} x corrupt_ch in {"1","2"}`),
  2. Continuous deterministic per-seed trajectory jitter (`j_drift`, `j_fork_t`),
  3. Brighter toxic decoy nutrient lure (`1.75` vs `1.08`),
  4. Active self-motion bow-wave reafferent shear (`+2.6 * v` on rim threat receptor),
  5. Complete oxidative receptor channel corruption on `corrupt_ch` (both scalar occupancy AND gradient invert).

Phase 11A tests ONLY ecology admission (`CG-3`):
  - Ideal `oracle` (upper-bound solvability check),
  - Four non-cognitive simpler rivals: `fixed_reflex`, `scalar_only`, `symbolic_4bit`, `no_local_plasticity`.
"""
from __future__ import annotations

import math
import torch
import torch.nn.functional as F

from .topology import flood_fill_enclosure

L_PHYS: float = 40.0
GRID_N: int = 40
DT: float = 0.06
T_AMB: float = 0.42
T_STEPS: int = 1450
CHECKPOINT_EVERY: int = 50
REAFF_ALPHA: float = 2.6
CORRUPT_GRAD_GAIN: float = -2.8

ADMISSION_MODES: tuple[str, ...] = (
    "oracle",
    "fixed_reflex",
    "scalar_only",
    "symbolic_4bit",
    "no_local_plasticity",
)

# Prospectively frozen per-trial viability gate (must hold continuously across ALL 29 checkpoints)
VIABILITY_GATE = {
    "min_C_final": 10.0,
    "min_M_final": 20.0,
    "min_cp_encl_25": 0.45,
    "min_final_encl_30": 0.55,
    "max_final_T_in": 0.06,
    "max_M_init_frac": 0.01,
}


def grid_xy(n: int = GRID_N, L_phys: float = L_PHYS) -> tuple[torch.Tensor, torch.Tensor, float]:
    dx = L_phys / n
    coords = (torch.arange(n, dtype=torch.float64) + 0.5) * dx
    ys = coords[:, None]
    xs = coords[None, :]
    return xs, ys, dx


def make_gaussian_kernel(dx: float = 1.0) -> torch.Tensor:
    sigma_phys = 0.95
    rad = max(1, int(math.ceil(2.5 * sigma_phys / dx)))
    xs = torch.arange(-rad, rad + 1, dtype=torch.float64) * dx
    g1 = torch.exp(-(xs * xs) / (2.0 * sigma_phys * sigma_phys))
    k2 = g1[:, None] * g1[None, :]
    return (k2 / k2.sum())[None, None]


def make_disk_kernel(radius_phys: float = 2.2, dx: float = 1.0) -> torch.Tensor:
    rad_cells = max(1, int(math.ceil(radius_phys / dx)))
    ax = torch.arange(-rad_cells, rad_cells + 1, dtype=torch.float64) * dx
    yy, xx = torch.meshgrid(ax, ax, indexing="ij")
    mask = ((xx * xx + yy * yy) <= (radius_phys * radius_phys + 1e-9)).to(torch.float64)
    return mask[None, None]


def blur_local(u: torch.Tensor, k: torch.Tensor) -> torch.Tensor:
    rad = k.shape[-1] // 2
    return F.conv2d(F.pad(u[None, None], (rad, rad, rad, rad), mode="replicate"), k)[0, 0]


def blur_batch(u: torch.Tensor, k: torch.Tensor) -> torch.Tensor:
    rad = k.shape[-1] // 2
    return F.conv2d(F.pad(u[:, None], (rad, rad, rad, rad), mode="replicate"), k)[:, 0]


def grad_xy(u: torch.Tensor, dx: float = 1.0) -> tuple[torch.Tensor, torch.Tensor]:
    up = F.pad(u[None, None], (1, 1, 1, 1), mode="replicate")[0, 0]
    gx = (up[1:-1, 2:] - up[1:-1, :-2]) / (2.0 * dx)
    gy = (up[2:, 1:-1] - up[:-2, 1:-1]) / (2.0 * dx)
    return gx, gy


def cortex_couple(p: torch.Tensor, halo_mask: torch.Tensor, k_disk: torch.Tensor, iters: int = 10) -> torch.Tensor:
    rad = k_disk.shape[-1] // 2
    denom = F.conv2d(F.pad(halo_mask[None, None], (rad, rad, rad, rad), mode="replicate"), k_disk)[0, 0] + 1e-12
    out = p * halo_mask
    for _ in range(iters):
        acc = F.conv2d(F.pad(out[None, None], (rad, rad, rad, rad), mode="replicate"), k_disk)[0, 0]
        out = (acc / denom) * halo_mask
    return out


def diffuse_neumann_batch(u: torch.Tensor, D_phys: torch.Tensor, dt: float, dx: float) -> torch.Tensor:
    inv_dx2 = 1.0 / (dx * dx)
    D_e = (2.0 * D_phys[:, :, :-1] * D_phys[:, :, 1:]) / (D_phys[:, :, :-1] + D_phys[:, :, 1:] + 1e-12)
    j_x = -D_e * (u[:, :, 1:] - u[:, :, :-1]) * inv_dx2
    div_x = torch.zeros_like(u)
    div_x[:, :, :-1] -= j_x
    div_x[:, :, 1:] += j_x

    D_s = (2.0 * D_phys[:, :-1, :] * D_phys[:, 1:, :]) / (D_phys[:, :-1, :] + D_phys[:, 1:, :] + 1e-12)
    j_y = -D_s * (u[:, 1:, :] - u[:, :-1, :]) * inv_dx2
    div_y = torch.zeros_like(u)
    div_y[:, :-1, :] -= j_y
    div_y[:, 1:, :] += j_y
    return u + dt * (div_x + div_y)


def _advect_x_tvd_batch(u: torch.Tensor, vx: torch.Tensor, dt: float, dx: float) -> torch.Tensor:
    ve = 0.5 * (vx[:, :-1] + vx[:, 1:])[None, :, :]
    lam = dt / dx
    up = torch.cat([u[:, :, :1], u, u[:, :, -1:]], dim=2)
    dl = up[:, :, 1:-1] - up[:, :, :-2]
    dr = up[:, :, 2:] - up[:, :, 1:-1]
    prod = dl * dr
    slope = torch.where(prod > 0.0, 2.0 * prod / (dl + dr + 1e-30), torch.zeros_like(u))
    c_pos = torch.clamp(ve * lam, min=0.0, max=0.95)
    c_neg = torch.clamp(-ve * lam, min=0.0, max=0.95)
    u_L = u[:, :, :-1] + 0.5 * (1.0 - c_pos) * slope[:, :, :-1]
    u_R = u[:, :, 1:] - 0.5 * (1.0 - c_neg) * slope[:, :, 1:]
    fx = (ve / dx) * torch.where(ve >= 0.0, u_L, u_R)
    out = u.clone()
    out[:, :, :-1] -= dt * fx
    out[:, :, 1:] += dt * fx
    return torch.clamp(out, min=0.0)


def advect_tvd_strang_batch(u: torch.Tensor, vx: torch.Tensor, vy: torch.Tensor, dt: float, dx: float) -> torch.Tensor:
    u = _advect_x_tvd_batch(u, vx, 0.5 * dt, dx)
    u = _advect_x_tvd_batch(u.transpose(1, 2), vy.T, dt, dx).transpose(1, 2)
    return _advect_x_tvd_batch(u, vx, 0.5 * dt, dx)


def centroid_phys(field: torch.Tensor, L_phys: float = L_PHYS) -> tuple[float, float]:
    n = field.shape[0]
    xs, ys, _ = grid_xy(n, L_phys)
    tot = float(field.sum().item())
    if tot < 1e-9:
        return (0.0, 0.0)
    return (float((field * xs).sum().item() / tot), float((field * ys).sum().item() / tot))


def seed_scenario(seed: int) -> dict[str, object]:
    """Deterministic balanced 8-quadrant symmetry assignment + continuous jitter."""
    safe_dir = +1 if (seed % 2 == 0) else -1
    safe_is_A = ((seed // 2) % 2 == 0)
    corrupt_ch = "1" if ((seed // 4) % 2 == 0) else "2"
    gen = torch.Generator(device="cpu").manual_seed(seed * 1009 + 17)
    j_drift = float(torch.empty(1, dtype=torch.float64).uniform_(-0.8, 0.8, generator=gen).item())
    j_fork_t = int(torch.randint(-20, 21, (1,), generator=gen).item())
    return {
        "seed": int(seed),
        "safe_dir": safe_dir,
        "safe_is_A": safe_is_A,
        "corrupt_ch": corrupt_ch,
        "j_drift": j_drift,
        "t_fork": 420 + j_fork_t,
    }


def ecology_schedule_at(sc: dict[str, object], t: int) -> dict[str, object]:
    """Compute exact environmental positions, pure lateral toxin walls, and channel corruption at step `t`."""
    safe_dir = int(sc["safe_dir"])
    t_fork = int(sc["t_fork"])
    j_drift = float(sc["j_drift"])
    corrupt_ch = str(sc["corrupt_ch"])

    frac = min(1.0, (t - 1) / float(T_STEPS))
    bx = 11.0 + (13.0 + j_drift) * frac
    if t <= t_fork:
        s_pos = (bx, 20.0)
        d_pos = (bx, 20.0 - 6.0 * safe_dir)
        t_th = T_AMB + 0.85
        dec_a = 0.0
        cor = corrupt_ch if t >= 250 else None
    else:
        ff = min(1.0, (t - t_fork) / 720.0)
        s_pos = (bx, 20.0 + 9.2 * safe_dir * ff)
        d_pos = (bx, 20.0 - (6.0 + 6.5 * ff) * safe_dir)
        t_th = T_AMB + (2.40 if (t_fork + 20 <= t <= 1360) else 0.35)
        dec_a = 1.75
        cor = corrupt_ch
    tw = (t_th, T_AMB, T_AMB, T_AMB) if safe_dir > 0 else (T_AMB, t_th, T_AMB, T_AMB)
    return {
        "s_pos": s_pos,
        "d_pos": d_pos,
        "safe_s_amp": 1.08,
        "decoy_s_amp": dec_a,
        "corrupt": cor,
        "tw": tw,
        "safe_is_A": bool(sc["safe_is_A"]),
    }


def make_initial_state(cx: float = 11.0, cy: float = 20.0) -> dict[str, torch.Tensor]:
    xs, ys, _ = grid_xy(GRID_N, L_PHYS)
    r2 = (xs - cx) ** 2 + (ys - cy) ** 2
    r = torch.sqrt(r2)
    z = torch.zeros((GRID_N, GRID_N), dtype=torch.float64)
    inside = 1.0 / (1.0 + torch.exp((r - 2.40) / 0.28))
    # 9 strictly membrane-enclosed intracellular fields (all diffuse with D_C = 0.62*exp(-10.5*M)):
    # 0:C_init, 1:C_new, 2:W_eff, 3:U_Ap, 4:U_An, 5:Pi_1, 6:Pi_2, 7:A_M, 8:A_S
    intra = torch.stack([
        1.25 * inside,
        z.clone(),
        0.05 * inside,
        0.25 * inside,
        0.25 * inside,
        0.50 * inside,
        0.50 * inside,
        0.02 * inside,
        0.65 * inside,
    ], dim=0)
    return {
        "S": 0.25 + 1.25 * torch.exp(-r2 / (2.0 * 5.0 * 5.0)),
        "T": T_AMB / (1.0 + torch.exp(-(r - 3.35) / 0.28)),
        "M_init": 1.20 * torch.exp(-((r - 3.35) ** 2) / (2.0 * 0.62 * 0.62)),
        "M_new": z.clone(),
        "V": z.clone(),
        "H": z.clone(),
        "W": z.clone(),
        "px": z.clone(),
        "py": z.clone(),
        "intra": intra,
    }


def step_ecology(
    st: dict[str, torch.Tensor],
    *,
    env: dict[str, object],
    mode: str,
    t: int,
    k_rim: torch.Tensor,
    k_disk: torch.Tensor,
    xs: torch.Tensor,
    ys: torch.Tensor,
) -> dict[str, torch.Tensor]:
    """Advance one PDE timestep of the Phase 11A `E1` ecology under `mode`."""
    if mode not in ADMISSION_MODES:
        raise ValueError(f"Unsupported Phase 11A admission mode: {mode}")
    dt = DT
    dx = L_PHYS / GRID_N
    s_pos = env["s_pos"]
    d_pos = env["d_pos"]
    safe_s_amp = float(env["safe_s_amp"])
    decoy_s_amp = float(env["decoy_s_amp"])
    corrupt = env["corrupt"]
    tw = env["tw"]
    safe_is_A = bool(env["safe_is_A"])

    S, T, Mi, Mn, V, H, W, px, py, intra = (
        st["S"], st["T"], st["M_init"], st["M_new"], st["V"], st["H"], st["W"], st["px"], st["py"], st["intra"]
    )
    Ci, Cn, W_eff, U_Ap, U_An, Pi_1, Pi_2, A_M, A_S = intra
    C = Ci + Cn
    M = Mi + Mn
    body = torch.clamp(C + M, 0.0, 2.0)
    halo_mask = (blur_local((body > 0.06).to(torch.float64), k_rim) > 0.04).to(torch.float64)

    # Normalized local cytoplasmic-to-rim readout (radius 2.2 cells)
    cp_read = torch.clamp(C / 0.35, 0.0, 1.0)
    cp_den = blur_local(cp_read, k_disk) + 1e-6
    cog_l = blur_batch(intra[2:9] * cp_read[None], k_disk) / cp_den[None]
    weff_l, uAp_l, uAn_l, pi1_l, pi2_l, aM_l, aS_l = cog_l

    pos_A = s_pos if safe_is_A else d_pos
    pos_B = d_pos if safe_is_A else s_pos
    Q_A = torch.exp(-((xs - pos_A[0]) ** 2 + (ys - pos_A[1]) ** 2) / (2.0 * 14.0 * 14.0))
    Q_B = torch.exp(-((xs - pos_B[0]) ** 2 + (ys - pos_B[1]) ** 2) / (2.0 * 14.0 * 14.0))
    gxA_t, gyA_t = grad_xy(Q_A, dx)
    gxB_t, gyB_t = grad_xy(Q_B, dx)
    gxS, gyS = grad_xy(S, dx)
    gxT_s, gyT_s = grad_xy(torch.clamp(T - (T_AMB + 0.06), min=0.0), dx)

    c1 = CORRUPT_GRAD_GAIN if corrupt == "1" else 1.0
    c2 = CORRUPT_GRAD_GAIN if corrupt == "2" else 1.0
    gxA_1, gyA_1, gxB_1, gyB_1 = c1 * gxA_t, c1 * gyA_t, c1 * gxB_t, c1 * gyB_t
    gxA_2, gyA_2, gxB_2, gyB_2 = c2 * gxA_t, c2 * gyA_t, c2 * gxB_t, c2 * gyB_t

    spd_p = torch.sqrt(px * px + py * py + 1e-12)
    sc_p = torch.where(spd_p > 0.34, 0.34 / spd_p, torch.ones_like(spd_p))
    vx_p, vy_p = px * sc_p, py * sc_p
    rx_r = gxT_s + REAFF_ALPHA * vx_p
    ry_r = gyT_s + REAFF_ALPHA * vy_p

    if mode == "oracle":
        eff_g = torch.full_like(W_eff, REAFF_ALPHA)
        w1 = torch.zeros_like(pi1_l) if corrupt == "1" else torch.ones_like(pi1_l)
        w2 = 1.0 - w1
        w_cue = torch.full_like(uAp_l, (1.0 if safe_is_A else -1.0) if t > 180 else 0.0)
    else:
        eff_g = torch.zeros_like(W_eff)
        w1 = torch.full_like(pi1_l, 0.5)
        w2 = torch.full_like(pi2_l, 0.5)
        w_cue = torch.zeros_like(uAp_l)

    rx_s = rx_r - eff_g * vx_p
    ry_s = ry_r - eff_g * vy_p

    wAp = torch.clamp(w_cue, min=0.0)
    wBp = torch.clamp(-w_cue, min=0.0)
    gxQ_f = w1 * (wAp * gxA_1 + wBp * gxB_1) + w2 * (wAp * gxA_2 + wBp * gxB_2)
    gyQ_f = w1 * (wAp * gyA_1 + wBp * gyB_1) + w2 * (wAp * gyA_2 + wBp * gyB_2)

    if mode in ("fixed_reflex", "symbolic_4bit"):
        def_pri = torch.zeros_like(aM_l)
    else:
        def_pri = torch.clamp((aM_l - 0.22) / (aM_l + 0.55 * aS_l + 0.12), 0.0, 1.0)
    cue_w = 1.0 - def_pri
    forage_w = 1.0 - 0.45 * def_pri
    evade_w = 12.0 + 180.0 * def_pri

    s_fuel = torch.clamp(S / 0.15, 0.0, 1.0)
    gate = torch.clamp((blur_local(C, k_rim) + C) / 0.30, 0.0, 1.0)
    if mode == "fixed_reflex":
        fx_c = (36.0 * gxS - 12.0 * rx_s) * M * s_fuel * gate
        fy_c = (36.0 * gyS - 12.0 * ry_s) * M * s_fuel * gate
    elif mode == "scalar_only":
        fx_c = (forage_w * 36.0 * gxS - evade_w * rx_s) * M * s_fuel * gate
        fy_c = (forage_w * 36.0 * gyS - evade_w * ry_s) * M * s_fuel * gate
    elif mode == "symbolic_4bit":
        fx_c = (3.4 * torch.sign(gxS) - 12.0 * rx_s) * M * s_fuel * gate
        fy_c = (3.4 * torch.sign(gyS) - 12.0 * ry_s) * M * s_fuel * gate
    else:
        fx_c = (forage_w * 36.0 * gxS + cue_w * 48.0 * gxQ_f - evade_w * rx_s) * M * s_fuel * gate
        fy_c = (forage_w * 36.0 * gyS + cue_w * 48.0 * gyQ_f - evade_w * ry_s) * M * s_fuel * gate

    px = cortex_couple(px + dt * (fx_c - 0.38 * px), halo_mask, k_disk, iters=10)
    py = cortex_couple(py + dt * (fy_c - 0.38 * py), halo_mask, k_disk, iters=10)
    spd = torch.sqrt(px * px + py * py + 1e-12)
    sc = torch.where(spd > 0.34, 0.34 / spd, torch.ones_like(spd))
    vx, vy = px * sc, py * sc

    # Precursor-paid propulsion + cortical maintenance (exact v3_1)
    mot_dem = (0.08 * (vx * vx + vy * vy) + 0.002 * (spd > 1e-4).to(torch.float64)) * body * dt
    mot_paid = torch.minimum(S, mot_dem)
    fr = torch.where(mot_dem > 1e-12, mot_paid / (mot_dem + 1e-12), torch.ones_like(mot_dem))
    vx = vx * fr
    vy = vy * fr
    S = S - mot_paid
    W = W + mot_paid

    # 2nd-order van Leer TVD Strang advection
    st_a = advect_tvd_strang_batch(
        torch.cat([intra, Mi[None], Mn[None], V[None], H[None], T[None]], dim=0),
        vx, vy, dt, dx,
    )
    intra = st_a[:9]
    Mi, Mn, V, H, T = st_a[9], st_a[10], st_a[11], st_a[12], st_a[13]

    # Exact v3_1 pure lateral diffusion + outer Dirichlet walls
    C = intra[0] + intra[1]
    M = Mi + Mn
    H_nbr = blur_local(H, k_rim)
    D_S = 0.52 / (1.0 + 0.08 * M)
    D_T = 0.72 * torch.exp(-(9.5 + 24.0 * (H + H_nbr)) * M)
    D_C = 0.62 * torch.exp(-10.5 * M)
    intra = diffuse_neumann_batch(intra, D_C[None].expand(9, -1, -1), dt, dx)
    ext = diffuse_neumann_batch(
        torch.stack([S, T, Mi, Mn, V, H, W], dim=0),
        torch.stack([
            D_S,
            D_T,
            torch.full_like(M, 0.005),
            torch.full_like(M, 0.005),
            0.36 * torch.exp(-9.5 * M),
            torch.full_like(H, 0.004),
            torch.full_like(W, 0.45),
        ], dim=0),
        dt, dx,
    )
    S, T, Mi, Mn, V, H, W = ext
    T[0, :] = tw[0]
    T[-1, :] = tw[1]
    T[:, 0] = tw[2]
    T[:, -1] = tw[3]
    W[0, :] = 0.0
    W[-1, :] = 0.0
    W[:, 0] = 0.0
    W[:, -1] = 0.0

    # Exact v3_1 mass-conserving reactions + passive lineage turnover
    Ci, Cn, W_eff, U_Ap, U_An, Pi_1, Pi_2, A_M, A_S = intra
    C = Ci + Cn
    M = Mi + Mn
    C_nbr = blur_local(C, k_rim)
    M_nbr = blur_local(M, k_rim)
    T_ct = torch.maximum(T, blur_local(T, k_rim))
    V_nbr = blur_local(V, k_rim)
    H_nbr = blur_local(H, k_rim)
    V_disk = blur_local(V, k_disk)

    c3 = C * C * C
    w_h = 1.0 / (1.0 + 0.50 * torch.clamp(W - 1.8, min=0.0))
    r_C = 1.62 * w_h * torch.exp(-3.00 * M) * S * (c3 / (0.35 + c3)) * torch.clamp(1.48 - C, min=0.0)
    rim = torch.clamp(C_nbr - 0.15, min=0.0) * torch.exp(-4.8 * C)
    r_M = (
        3.55 * rim * (0.55 + 0.95 * torch.clamp(M_nbr, 0.0, 1.3))
        * (1.0 + 12.0 * torch.clamp(V + V_nbr, 0.0, 1.4))
        * (1.0 + 0.65 * torch.clamp(H + H_nbr, 0.0, 1.2))
        * S * torch.clamp(1.48 - M, min=0.0)
    )
    t_sm = torch.clamp(T_ct - (T_AMB + 0.14), min=0.0)
    r_V = 22.0 * (C * torch.clamp(T - 0.08, min=0.0) + 1.20 * M * t_sm) * S * torch.clamp(0.95 - V, min=0.0)

    cp = torch.clamp(C / 0.35, 0.0, 1.0)
    rc = 0.012 * cp
    tot_S = (r_C + r_M + r_V + rc) * dt
    ss = torch.where(tot_S > S, S / (tot_S + 1e-12), torch.ones_like(S))
    S = S - tot_S * ss
    Cn = Cn + r_C * dt * ss
    Mn = Mn + r_M * dt * ss
    V = V + r_V * dt * ss
    W = W + rc * dt * ss

    dHp = torch.minimum(0.55 * V * (M / (0.25 + M)) * torch.clamp(0.90 - H, min=0.0) * dt, V)
    V = V - dHp
    H = H + dHp

    C = Ci + Cn
    M = Mi + Mn
    fci = Ci / (C + 1e-15)
    fmi = Mi / (M + 1e-15)
    hl = H + 0.3 * H_nbr
    ms = 1.0 / (1.0 + 45.0 * hl * hl)
    dCd = torch.minimum(C, (0.14 + 2.45 * T) * C * dt)
    dMd = torch.minimum(M, (0.055 + 0.45 * C + 5.80 * ms * t_sm) * M * dt)
    dVd = torch.minimum(V, 0.22 * V * dt)
    dHd = torch.minimum(H, (0.0025 + 0.35 * torch.exp(-5.0 * M)) * H * dt)
    Ci = torch.clamp(Ci - dCd * fci, min=0.0)
    Cn = torch.clamp(Cn - dCd * (1.0 - fci), min=0.0)
    Mi = torch.clamp(Mi - dMd * fmi, min=0.0)
    Mn = torch.clamp(Mn - dMd * (1.0 - fmi), min=0.0)
    V = V - dVd
    H = H - dHd
    W = W + dCd + dMd + dVd + dHd

    do = (0.008 + 0.60 * torch.exp(-5.0 * (C + M))) * dt
    ts_disk = blur_local(t_sm, k_disk)
    A_M = torch.clamp(
        A_M + cp * (12.0 * torch.clamp(ts_disk + 0.6 * V_disk - 0.16, min=0.0) * (1.2 - A_M) - 0.55 * A_M) * dt - do * A_M,
        0.0, 1.2,
    )
    A_S = torch.clamp(
        A_S + cp * (1.2 * torch.clamp(0.95 - S, min=0.0) * (1.2 - A_S) - 0.35 * S * A_S) * dt - do * A_S,
        0.0, 1.2,
    )

    p_s = safe_s_amp * torch.exp(-((xs - s_pos[0]) ** 2 + (ys - s_pos[1]) ** 2) / (2.0 * 4.8 * 4.8))
    p_d = decoy_s_amp * torch.exp(-((xs - d_pos[0]) ** 2 + (ys - d_pos[1]) ** 2) / (2.0 * 4.8 * 4.8))
    S = torch.clamp(S + dt * (torch.maximum(p_s, p_d) * torch.clamp(1.50 - S, min=0.0) - 0.045 * S), min=0.0)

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
        "intra": torch.stack([Ci, Cn, W_eff, U_Ap, U_An, Pi_1, Pi_2, A_M, A_S], dim=0),
    }


def evaluate_trial_pass(rec: dict[str, object]) -> bool:
    g = VIABILITY_GATE
    return (
        float(rec["C_final"]) >= g["min_C_final"]
        and float(rec["M_final"]) >= g["min_M_final"]
        and float(rec["min_cp_encl_25"]) >= g["min_cp_encl_25"]
        and float(rec["final_encl_30"]) >= g["min_final_encl_30"]
        and float(rec["final_T_in"]) <= g["max_final_T_in"]
        and float(rec["M_init_frac"]) < g["max_M_init_frac"]
    )


def run_trial(mode: str, seed: int, *, n_steps: int = T_STEPS) -> dict[str, object]:
    """Run one deterministic Phase 11A trial and return complete raw telemetry + checkpoints."""
    torch.set_num_threads(1)
    k_rim = make_gaussian_kernel()
    k_disk = make_disk_kernel(2.2, L_PHYS / GRID_N)
    xs, ys, _ = grid_xy(GRID_N, L_PHYS)
    sc = seed_scenario(seed)
    st = make_initial_state(11.0, 20.0)
    m0 = float(st["M_init"].sum().item())
    c0 = float(st["intra"][0].sum().item())
    checkpoints: list[dict[str, float | int]] = []
    min_e25 = 1.0
    max_ext25 = 0.0

    for t in range(1, n_steps + 1):
        env = ecology_schedule_at(sc, t)
        st = step_ecology(st, env=env, mode=mode, t=t, k_rim=k_rim, k_disk=k_disk, xs=xs, ys=ys)
        if t % CHECKPOINT_EVERY == 0:
            C = st["intra"][0] + st["intra"][1]
            M = st["M_init"] + st["M_new"]
            ff25 = flood_fill_enclosure(C, M, st["T"], tau=0.25)
            min_e25 = min(min_e25, float(ff25["enclosed_C_frac"]))
            max_ext25 = max(max_ext25, float(ff25["exterior_C_frac"]))
            cx, cy = centroid_phys(C)
            checkpoints.append({
                "t": t,
                "C": float(C.sum().item()),
                "M": float(M.sum().item()),
                "encl_25": float(ff25["enclosed_C_frac"]),
                "ext_25": float(ff25["exterior_C_frac"]),
                "T_in": float(ff25["T_in"]),
                "T_out": float(ff25["T_out"]),
                "cx": cx,
                "cy": cy,
            })

    C = st["intra"][0] + st["intra"][1]
    M = st["M_init"] + st["M_new"]
    ff25 = flood_fill_enclosure(C, M, st["T"], tau=0.25)
    ff30 = flood_fill_enclosure(C, M, st["T"], tau=0.30)
    cx, cy = centroid_phys(C)
    rec: dict[str, object] = {
        "mode": mode,
        "seed": int(seed),
        "scenario": sc,
        "n_steps": int(n_steps),
        "n_checkpoints": len(checkpoints),
        "C_final": float(C.sum().item()),
        "M_final": float(M.sum().item()),
        "C_init_frac": float(st["intra"][0].sum().item()) / (c0 + 1e-15),
        "M_init_frac": float(st["M_init"].sum().item()) / (m0 + 1e-15),
        "min_cp_encl_25": min_e25,
        "max_cp_ext_25": max_ext25,
        "final_encl_25": float(ff25["enclosed_C_frac"]),
        "final_encl_30": float(ff30["enclosed_C_frac"]),
        "final_T_in": float(ff30["T_in"]),
        "final_T_out": float(ff30["T_out"]),
        "final_cx": cx,
        "final_cy": cy,
        "checkpoints": checkpoints,
    }
    rec["passed"] = evaluate_trial_pass(rec)
    return rec
