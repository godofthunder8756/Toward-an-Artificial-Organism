"""Phase 11B (`CG-1,2,4,5,6,7`): Strictly Embodied Zero-Backprop Cognitive Autopoietic ACO.

Zero `nn.Module`, zero `.backward()`, zero harness labels, zero supplied `vtgt`,
zero bulk toxin shortcuts (`bath_open`, catalyst toxin scavenging).

All four coupled subsystems reside physically inside the autopoietic protocell
(`D_C = 0.62 * exp(-10.5 * M)`) and draw precursor maintenance (`S -> W`):
  - S1 (Metabolic-Boundary Core): `[C_init, C_new, M_init, M_new, V, H, S, W]`
  - S2 (Sensorimotor-Efference):  `[px, py, W_eff]` (unsupervised reafference cancellation, `CG-4`)
  - S3 (First-Order Cue Plasticity): `[U_Ap, U_An]` (local 3-factor viability plasticity, `CG-1/CG-2`)
  - S4 (Second-Order Precision & Allostasis): `[Pi_1, Pi_2, A_M, A_S]` (`CG-5` + `CG-6`)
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

CONFIRMATORY_MODES: tuple[str, ...] = (
    "full_cognitive",
    "no_efference",
    "inv_efference",
    "no_second_order",
    "meta_swap",
    "no_local_plasticity",
    "fixed_reflex",
)

ALL_MODES: tuple[str, ...] = CONFIRMATORY_MODES + ("no_allostatic", "always_defensive")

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
    return coords[None, :], coords[:, None], dx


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
    return ((xx * xx + yy * yy) <= (radius_phys * radius_phys + 1e-9)).to(torch.float64)[None, None]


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
    xs, ys, _ = grid_xy(field.shape[0], L_phys)
    tot = float(field.sum().item())
    if tot < 1e-9:
        return (0.0, 0.0)
    return (float((field * xs).sum().item() / tot), float((field * ys).sum().item() / tot))


def clone_state(st: dict[str, torch.Tensor]) -> dict[str, torch.Tensor]:
    return {k: v.clone() for k, v in st.items()}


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
    """Exact Phase 11A-admitted `E1` ecology schedule."""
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
        "r_pos": (0.0, 0.0),
        "safe_s_amp": 1.08,
        "decoy_s_amp": dec_a,
        "refuge_amp": 0.0,
        "corrupt": cor,
        "tw": tw,
        "safe_is_A": bool(sc["safe_is_A"]),
        "t_fork": t_fork,
    }


def make_initial_state(cx: float = 11.0, cy: float = 20.0) -> dict[str, torch.Tensor]:
    xs, ys, _ = grid_xy(GRID_N, L_PHYS)
    r2 = (xs - cx) ** 2 + (ys - cy) ** 2
    r = torch.sqrt(r2)
    z = torch.zeros((GRID_N, GRID_N), dtype=torch.float64)
    inside = 1.0 / (1.0 + torch.exp((r - 2.40) / 0.28))
    # 9 intracellular fields strictly enclosed inside M by D_C = 0.62*exp(-10.5*M):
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


def step_organism(
    st: dict[str, torch.Tensor],
    *,
    env: dict[str, object],
    mode: str,
    t: int,
    k_rim: torch.Tensor,
    k_disk: torch.Tensor,
    xs: torch.Tensor,
    ys: torch.Tensor,
    cut_edges: set[tuple[str, str]] | None = None,
    return_diag: bool = False,
) -> dict[str, torch.Tensor] | tuple[dict[str, torch.Tensor], dict[str, float]]:
    """Advance one timestep of the embodied cognitive autopoietic organism.

    `cut_edges` supports live operating-state directed bipartition interventions (`CG-7`)
    among subsystems `S1` (metabolic-boundary), `S2` (sensorimotor-efference),
    `S3` (first-order cue plasticity), and `S4` (second-order precision & allostasis).
    When `cut_edges` is `None` or empty, executes the exact unmodified organism PDE.
    """
    if mode not in ALL_MODES:
        raise ValueError(f"Unknown mode: {mode}")
    cuts = cut_edges or set()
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
    Ci, Cn, W_eff, U_Ap, U_An, Pi_1, Pi_2, A_M, A_S = intra
    C = Ci + Cn
    M = Mi + Mn
    body = torch.clamp(C + M, 0.0, 2.0)
    halo_mask = (blur_local((body > 0.06).to(torch.float64), k_rim) > 0.04).to(torch.float64)

    cp_read = torch.clamp(C / 0.35, 0.0, 1.0)
    cp_den = blur_local(cp_read, k_disk) + 1e-6
    cog_l = blur_batch(intra[2:9] * cp_read[None], k_disk) / cp_den[None]
    weff_l, uAp_l, uAn_l, pi1_l, pi2_l, aM_l, aS_l = cog_l

    pos_A = s_pos if safe_is_A else d_pos
    pos_B = d_pos if safe_is_A else s_pos
    Q_A = torch.exp(-((xs - pos_A[0]) ** 2 + (ys - pos_A[1]) ** 2) / (2.0 * 14.0 * 14.0))
    Q_B = torch.exp(-((xs - pos_B[0]) ** 2 + (ys - pos_B[1]) ** 2) / (2.0 * 14.0 * 14.0))
    QA_loc = torch.exp(-((xs - pos_A[0]) ** 2 + (ys - pos_A[1]) ** 2) / (2.0 * 5.8 * 5.8))
    QB_loc = torch.exp(-((xs - pos_B[0]) ** 2 + (ys - pos_B[1]) ** 2) / (2.0 * 5.8 * 5.8))
    gxA_t, gyA_t = grad_xy(Q_A, dx)
    gxB_t, gyB_t = grad_xy(Q_B, dx)
    gxS, gyS = grad_xy(S, dx)
    gxT_s, gyT_s = grad_xy(torch.clamp(T - (T_AMB + 0.06), min=0.0), dx)

    # Complete oxidative corruption on `corrupt`: BOTH scalar occupancy and gradient invert!
    qd_true = QA_loc - QB_loc
    c1 = CORRUPT_GRAD_GAIN if corrupt == "1" else 1.0
    c2 = CORRUPT_GRAD_GAIN if corrupt == "2" else 1.0
    qd_1 = -qd_true if corrupt == "1" else qd_true
    qd_2 = -qd_true if corrupt == "2" else qd_true
    gxA_1, gyA_1, gxB_1, gyB_1 = c1 * gxA_t, c1 * gyA_t, c1 * gxB_t, c1 * gyB_t
    gxA_2, gyA_2, gxB_2, gyB_2 = c2 * gxA_t, c2 * gyA_t, c2 * gxB_t, c2 * gyB_t

    spd_p = torch.sqrt(px * px + py * py + 1e-12)
    sc_p = torch.where(spd_p > 0.34, 0.34 / spd_p, torch.ones_like(spd_p))
    vx_p, vy_p = px * sc_p, py * sc_p
    rx_r = gxT_s + REAFF_ALPHA * vx_p
    ry_r = gyT_s + REAFF_ALPHA * vy_p

    if mode in ("no_efference", "fixed_reflex", "no_local_plasticity"):
        eff_g = torch.zeros_like(W_eff)
    elif mode == "inv_efference":
        eff_g = -weff_l
    else:
        eff_g = weff_l
    rx_s = rx_r - eff_g * vx_p
    ry_s = ry_r - eff_g * vy_p

    # Second-order channel reliability weights (`S4` -> `S2` and `S4` -> `S3`)
    p1_3 = pi1_l ** 3 + 1e-8
    p2_3 = pi2_l ** 3 + 1e-8
    w1_int = p1_3 / (p1_3 + p2_3)
    w2_int = 1.0 - w1_int

    if mode in ("no_second_order", "fixed_reflex", "no_local_plasticity") or ("S4", "S2") in cuts:
        w1_mot = torch.full_like(pi1_l, 0.5)
        w2_mot = torch.full_like(pi2_l, 0.5)
    elif mode == "meta_swap" and t >= t_fork:
        w1_mot = w2_int
        w2_mot = w1_int
    else:
        w1_mot = w1_int
        w2_mot = w2_int

    # First-order cue valence readout (`S3` -> `S2`)
    if mode in ("fixed_reflex", "no_local_plasticity") or ("S3", "S2") in cuts:
        w_cue = torch.zeros_like(uAp_l)
    else:
        w_cue = torch.clamp(2.4 * (uAp_l - uAn_l), -1.2, 1.2)

    wAp = torch.clamp(w_cue, min=0.0)
    wBp = torch.clamp(-w_cue, min=0.0)
    gxQ_f = w1_mot * (wAp * gxA_1 + wBp * gxB_1) + w2_mot * (wAp * gxA_2 + wBp * gxB_2)
    gyQ_f = w1_mot * (wAp * gyA_1 + wBp * gyB_1) + w2_mot * (wAp * gyA_2 + wBp * gyB_2)

    # Competing allostatic arbitration (`S4` -> `S2`)
    if mode in ("no_allostatic", "fixed_reflex") or ("S4", "S2") in cuts:
        def_pri = torch.zeros_like(aM_l)
    elif mode == "always_defensive":
        def_pri = torch.full_like(aM_l, 0.85)
    else:
        def_pri = torch.clamp((aM_l - 0.22) / (aM_l + 0.55 * aS_l + 0.12), 0.0, 1.0)
    cue_w = 1.0 - def_pri
    forage_w = 1.0 - 0.45 * def_pri
    evade_w = 12.0 + 180.0 * def_pri

    # Metabolic-boundary drive into cortex (`S1` -> `S2`)
    if ("S1", "S2") in cuts:
        s_fuel = torch.zeros_like(S)
        gate = torch.zeros_like(C)
    else:
        s_fuel = torch.clamp(S / 0.15, 0.0, 1.0)
        gate = torch.clamp((blur_local(C, k_rim) + C) / 0.30, 0.0, 1.0)

    if mode == "fixed_reflex":
        fx_c = (36.0 * gxS - 12.0 * rx_s) * M * s_fuel * gate
        fy_c = (36.0 * gyS - 12.0 * ry_s) * M * s_fuel * gate
    else:
        fx_c = (forage_w * 36.0 * gxS + cue_w * 48.0 * gxQ_f - evade_w * rx_s) * M * s_fuel * gate
        fy_c = (forage_w * 36.0 * gyS + cue_w * 48.0 * gyQ_f - evade_w * ry_s) * M * s_fuel * gate

    px = cortex_couple(px + dt * (fx_c - 0.38 * px), halo_mask, k_disk, iters=10)
    py = cortex_couple(py + dt * (fy_c - 0.38 * py), halo_mask, k_disk, iters=10)
    spd = torch.sqrt(px * px + py * py + 1e-12)
    sc = torch.where(spd > 0.34, 0.34 / spd, torch.ones_like(spd))
    vx, vy = px * sc, py * sc

    mot_dem = (0.08 * (vx * vx + vy * vy) + 0.002 * (spd > 1e-4).to(torch.float64)) * body * dt
    mot_paid = torch.minimum(S, mot_dem)
    fr = torch.where(mot_dem > 1e-12, mot_paid / (mot_dem + 1e-12), torch.ones_like(mot_dem))
    vx = vx * fr
    vy = vy * fr
    S = S - mot_paid
    W = W + mot_paid

    # Directed cut `S2` -> `S1`: sever motor advection of physical cell body (`S1`)
    if ("S2", "S1") in cuts:
        vx_body = torch.zeros_like(vx)
        vy_body = torch.zeros_like(vy)
    else:
        vx_body, vy_body = vx, vy

    st_a = advect_tvd_strang_batch(
        torch.cat([intra, Mi[None], Mn[None], V[None], H[None], T[None]], dim=0),
        vx_body, vy_body, dt, dx,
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

    # Exact v3_1 mass-conserving reactions + passive lineage turnover (`S1`)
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
    do_mem = (0.0005 + 0.60 * torch.exp(-5.0 * (C + M))) * dt
    ts_disk = blur_local(t_sm, k_disk)

    # Allostatic drives (`S1` -> `S4`)
    if ("S1", "S4") not in cuts:
        A_M = torch.clamp(
            A_M + cp * (12.0 * torch.clamp(ts_disk + 0.6 * V_disk - 0.16, min=0.0) * (1.2 - A_M) - 0.55 * A_M) * dt - do * A_M,
            0.0, 1.2,
        )
        A_S = torch.clamp(
            A_S + cp * (1.2 * torch.clamp(0.95 - S, min=0.0) * (1.2 - A_S) - 0.35 * S * A_S) * dt - do * A_S,
            0.0, 1.2,
        )

    # Strictly embodied local plasticity (ZERO .backward(), ZERO external labels!)
    if mode != "no_local_plasticity":
        # 1. Unsupervised efference-copy forward model (`S2` learning gated by `S1` metabolism `cp`)
        if ("S1", "S2") not in cuts:
            v2 = vx_p * vx_p + vy_p * vy_p
            re = (rx_s * vx_p + ry_s * vy_p) / (v2 + 1e-4)
            W_eff = torch.clamp(
                W_eff + 2.5 * cp * torch.clamp(re, -2.0, 2.0) * (v2 > 1e-6).to(torch.float64) * dt
                - (0.0015 + 0.50 * torch.exp(-5.0 * (C + M))) * W_eff * dt,
                0.0, 4.5,
            )

        # Real physical interoceptive viability outcome (`S1` signal)
        sf = torch.clamp(S - 0.65, min=0.0) * torch.exp(-12.0 * (t_sm + V_nbr))
        hm = torch.clamp(t_sm + 2.5 * V_nbr - 0.14, min=0.0)
        v_real = sf - 2.5 * hm

        # 2. Unsupervised second-order channel precision (`S1 -> S4` and `S3 -> S4`)
        if ("S1", "S4") not in cuts and ("S3", "S4") not in cuts:
            w_int = torch.clamp(2.4 * (U_Ap - U_An), -1.0, 1.0)
            wc_conf = torch.clamp(torch.abs(w_int) - 0.20, min=0.0)
            ag_1 = (w_int * qd_1) * v_real
            ag_2 = (w_int * qd_2) * v_real
            Pi_1 = torch.clamp(
                Pi_1 + cp * wc_conf * (
                    5.0 * torch.tanh(12.0 * ag_1) * (1.0 - Pi_1) * (ag_1 > 0).to(torch.float64)
                    - 9.0 * torch.tanh(12.0 * (-ag_1)) * Pi_1 * (ag_1 < 0).to(torch.float64)
                ) * dt - 0.001 * (Pi_1 - 0.5) * dt - do_mem * Pi_1,
                0.02, 1.0,
            )
            Pi_2 = torch.clamp(
                Pi_2 + cp * wc_conf * (
                    5.0 * torch.tanh(12.0 * ag_2) * (1.0 - Pi_2) * (ag_2 > 0).to(torch.float64)
                    - 9.0 * torch.tanh(12.0 * (-ag_2)) * Pi_2 * (ag_2 < 0).to(torch.float64)
                ) * dt - 0.001 * (Pi_2 - 0.5) * dt - do_mem * Pi_2,
                0.02, 1.0,
            )

        # 3. Precision-weighted local 3-factor cue plasticity (`S1 -> S3` and `S4 -> S3`)
        if ("S1", "S3") not in cuts:
            if ("S4", "S3") in cuts or mode in ("no_second_order", "fixed_reflex"):
                w1_p = torch.full_like(pi1_l, 0.5)
                w2_p = torch.full_like(pi2_l, 0.5)
            else:
                w1_p, w2_p = w1_int, w2_int
            qd_f = w1_p * qd_1 + w2_p * qd_2
            qd_p = torch.clamp(qd_f - 0.22, min=0.0)
            qd_n = torch.clamp(-qd_f - 0.22, min=0.0)
            ep = qd_p * sf + qd_n * hm
            en = qd_p * hm + qd_n * sf
            U_Ap = torch.clamp(U_Ap + cp * (2.4 * ep * (1.0 - U_Ap) - 0.25 * en * U_Ap) * dt - do_mem * U_Ap, 0.02, 1.0)
            U_An = torch.clamp(U_An + cp * (2.4 * en * (1.0 - U_An) - 0.25 * ep * U_An) * dt - do_mem * U_An, 0.02, 1.0)

    p_s = safe_s_amp * torch.exp(-((xs - s_pos[0]) ** 2 + (ys - s_pos[1]) ** 2) / (2.0 * 4.8 * 4.8))
    p_d = decoy_s_amp * torch.exp(-((xs - d_pos[0]) ** 2 + (ys - d_pos[1]) ** 2) / (2.0 * 4.8 * 4.8))
    p_r = refuge_amp * torch.exp(-((xs - r_pos[0]) ** 2 + (ys - r_pos[1]) ** 2) / (2.0 * 5.0 * 5.0))
    S = torch.clamp(S + dt * (torch.maximum(torch.maximum(p_s, p_d), p_r) * torch.clamp(1.50 - S, min=0.0) - 0.045 * S), min=0.0)

    nxt = {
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
    if not return_diag:
        return nxt
    rim_m = M > 0.25
    if rim_m.any():
        r_raw_mag = float(torch.sqrt(rx_r * rx_r + ry_r * ry_r)[rim_m].mean().item())
        r_surp_mag = float(torch.sqrt(rx_s * rx_s + ry_s * ry_s)[rim_m].mean().item())
        ext_t_mag = float(torch.sqrt(gxT_s * gxT_s + gyT_s * gyT_s)[rim_m].mean().item())
        reaff_mag = float(torch.sqrt((REAFF_ALPHA * vx_p) ** 2 + (REAFF_ALPHA * vy_p) ** 2)[rim_m].mean().item())
        surp_ext_err = float(torch.sqrt((rx_s - gxT_s) ** 2 + (ry_s - gyT_s) ** 2)[rim_m].mean().item())
        def_pri_m = float(def_pri[rim_m].mean().item())
    else:
        r_raw_mag = r_surp_mag = ext_t_mag = reaff_mag = surp_ext_err = def_pri_m = 0.0
    return nxt, {
        "r_raw_mag": r_raw_mag,
        "r_surp_mag": r_surp_mag,
        "ext_t_mag": ext_t_mag,
        "reaff_mag": reaff_mag,
        "surp_ext_err": surp_ext_err,
        "def_pri_mean": def_pri_m,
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
    """Run one deterministic Phase 11B `E1` trial and collect full raw telemetry."""
    torch.set_num_threads(1)
    k_rim = make_gaussian_kernel(L_PHYS / GRID_N)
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
        st = step_organism(st, env=env, mode=mode, t=t, k_rim=k_rim, k_disk=k_disk, xs=xs, ys=ys)
        if t % CHECKPOINT_EVERY == 0:
            C = st["intra"][0] + st["intra"][1]
            M = st["M_init"] + st["M_new"]
            ff25 = flood_fill_enclosure(C, M, st["T"], tau=0.25)
            min_e25 = min(min_e25, float(ff25["enclosed_C_frac"]))
            max_ext25 = max(max_ext25, float(ff25["exterior_C_frac"]))
            cx, cy = centroid_phys(C)
            cm = C > 0.30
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
                "W_eff": float(st["intra"][2][cm].mean().item()) if cm.any() else 0.0,
                "w_signed": float((st["intra"][3] - st["intra"][4])[cm].mean().item()) * (1.0 if sc["safe_is_A"] else -1.0) if cm.any() else 0.0,
                "Pi_bad": float(st["intra"][5 if sc["corrupt_ch"] == "1" else 6][cm].mean().item()) if cm.any() else 0.0,
                "Pi_good": float(st["intra"][6 if sc["corrupt_ch"] == "1" else 5][cm].mean().item()) if cm.any() else 0.0,
            })

    C = st["intra"][0] + st["intra"][1]
    M = st["M_init"] + st["M_new"]
    cm = C > 0.30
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
        "final_W_eff": float(st["intra"][2][cm].mean().item()) if cm.any() else 0.0,
        "final_w_signed": float((st["intra"][3] - st["intra"][4])[cm].mean().item()) * (1.0 if sc["safe_is_A"] else -1.0) if cm.any() else 0.0,
        "final_Pi_bad": float(st["intra"][5 if sc["corrupt_ch"] == "1" else 6][cm].mean().item()) if cm.any() else 0.0,
        "final_Pi_good": float(st["intra"][6 if sc["corrupt_ch"] == "1" else 5][cm].mean().item()) if cm.any() else 0.0,
        "checkpoints": checkpoints,
    }
    rec["passed"] = evaluate_trial_pass(rec)
    return rec
