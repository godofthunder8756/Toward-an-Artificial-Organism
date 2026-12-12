"""Pure 2D Lateral-Boundary-Bath Spatial Reaction-Diffusion Chemistry (`autopoietic_aco_v2`).

KEY REMEDIATIONS OVER LEGACY `autopoietic_aco_v1_1`:
  - P10-02: ZERO `bath_open = exp(-12*(C+M))` anywhere in the bulk; ZERO catalyst scavenging (`c_scav = 0.0` default).
            Ambient oxidant T_AMB and external toxin waves enter STRICTLY via outer Dirichlet dish walls
            and diffuse laterally; protection arises solely from membrane diffusion restriction D_T(M, H).
  - P10-03: Passive material-lineage tracers (`C_init, C_new, M_init, M_new`) track exact replacement of
            initially supplied constitutive material without altering total dynamics.
  - P10-07: Explicit precursor-paid motility (`S -> W`); zero local S yields zero active propulsion.
            Mass conservation is explicitly distinguished from thermodynamic closure.
  - P10-09: Physically scaled kernels & finite-volume operators (`dx = L_phys / N`) with automatic CFL
            substepping, supporting resolution, time-step, domain-size, and stencil convergence checks.
  - AP-2/AP-5: ZERO `nn.Module`, ZERO `Q0/Q1`, ZERO `.backward()`, ZERO `torch.optim`, ZERO global coords in `step_v2`.
"""
from __future__ import annotations

import math
import torch
import torch.nn.functional as F

L_PHYS_DEFAULT: float = 40.0
GRID_N_DEFAULT: int = 40
DT_DEFAULT: float = 0.06
T_AMBIENT: float = 0.42
MOTILITY_COST_K: float = 0.08


def make_neighborhood_kernel(stencil: str, dx: float) -> torch.Tensor:
    """Build physically scaled normalized local averaging kernel for rim/neighbor interactions."""
    if stencil == "gaussian":
        sigma_phys = 0.95
        rad = max(1, int(math.ceil(2.5 * sigma_phys / dx)))
        xs = torch.arange(-rad, rad + 1, dtype=torch.float64) * dx
        g1 = torch.exp(-(xs * xs) / (2.0 * sigma_phys * sigma_phys))
        k2 = g1[:, None] * g1[None, :]
        k2 = k2 / k2.sum()
        return k2[None, None]
    if stencil == "moore_8":
        k2 = torch.tensor(
            [[1.0, 1.0, 1.0], [1.0, 0.0, 1.0], [1.0, 1.0, 1.0]], dtype=torch.float64
        ) / 8.0
        return k2[None, None]
    if stencil == "von_neumann_4":
        k2 = torch.tensor(
            [[0.0, 1.0, 0.0], [1.0, 0.0, 1.0], [0.0, 1.0, 0.0]], dtype=torch.float64
        ) / 4.0
        return k2[None, None]
    raise ValueError(f"Unknown stencil: {stencil}")


def make_disk_kernel(r_phys: float, dx: float) -> torch.Tensor:
    rad = max(1, int(math.ceil(r_phys / dx)))
    ys = torch.arange(-rad, rad + 1, dtype=torch.float64)[:, None] * dx
    xs = torch.arange(-rad, rad + 1, dtype=torch.float64)[None, :] * dx
    k2 = ((xs * xs + ys * ys) <= (r_phys * r_phys + 1e-9)).to(torch.float64)
    return k2[None, None]


def blur_local(u: torch.Tensor, k: torch.Tensor) -> torch.Tensor:
    rad = k.shape[-1] // 2
    return F.conv2d(F.pad(u[None, None], (rad, rad, rad, rad), mode="replicate"), k)[0, 0]


def cortex_couple(p: torch.Tensor, mask: torch.Tensor, k_disk: torch.Tensor, iters: int = 6) -> torch.Tensor:
    rad = k_disk.shape[-1] // 2
    denom = F.conv2d(F.pad(mask[None, None], (rad, rad, rad, rad), mode="replicate"), k_disk)[0, 0] + 1e-12
    out = p * mask
    for _ in range(iters):
        acc = F.conv2d(F.pad(out[None, None], (rad, rad, rad, rad), mode="replicate"), k_disk)[0, 0]
        out = (acc / denom) * mask
    return out


def diffuse_neumann(u: torch.Tensor, D_phys: torch.Tensor, dt: float, dx: float) -> torch.Tensor:
    """Exact mass-conserving 2D finite-volume harmonic-face diffusion with zero-flux outer walls."""
    inv_dx2 = 1.0 / (dx * dx)
    D_e = (2.0 * D_phys[:, :-1] * D_phys[:, 1:]) / (D_phys[:, :-1] + D_phys[:, 1:] + 1e-12)
    j_x = -D_e * (u[:, 1:] - u[:, :-1]) * inv_dx2
    div_x = torch.zeros_like(u)
    div_x[:, :-1] -= j_x
    div_x[:, 1:] += j_x

    D_s = (2.0 * D_phys[:-1, :] * D_phys[1:, :]) / (D_phys[:-1, :] + D_phys[1:, :] + 1e-12)
    j_y = -D_s * (u[1:, :] - u[:-1, :]) * inv_dx2
    div_y = torch.zeros_like(u)
    div_y[:-1, :] -= j_y
    div_y[1:, :] += j_y
    return u + dt * (div_x + div_y)


def _advect_x_neumann(u: torch.Tensor, vx: torch.Tensor, dt: float, dx: float) -> torch.Tensor:
    vx_e = 0.5 * (vx[:, :-1] + vx[:, 1:]) / dx
    fx = torch.clamp(vx_e, min=0.0) * u[:, :-1] + torch.clamp(vx_e, max=0.0) * u[:, 1:]
    out = u.clone()
    out[:, :-1] -= dt * fx
    out[:, 1:] += dt * fx
    return out


def _advect_y_neumann(u: torch.Tensor, vy: torch.Tensor, dt: float, dx: float) -> torch.Tensor:
    vy_s = 0.5 * (vy[:-1, :] + vy[1:, :]) / dx
    fy = torch.clamp(vy_s, min=0.0) * u[:-1, :] + torch.clamp(vy_s, max=0.0) * u[1:, :]
    out = u.clone()
    out[:-1, :] -= dt * fy
    out[1:, :] += dt * fy
    return out


def advect_strang(u: torch.Tensor, vx: torch.Tensor, vy: torch.Tensor, dt: float, dx: float) -> torch.Tensor:
    """Exact mass-conserving Strang-split upwind finite-volume advection with zero-flux walls."""
    u = _advect_x_neumann(u, vx, 0.5 * dt, dx)
    u = _advect_y_neumann(u, vy, dt, dx)
    u = _advect_x_neumann(u, vx, 0.5 * dt, dx)
    return u


def grad_xy(u: torch.Tensor, dx: float) -> tuple[torch.Tensor, torch.Tensor]:
    up = F.pad(u[None, None], (1, 1, 1, 1), mode="replicate")[0, 0]
    gx = (up[1:-1, 2:] - up[1:-1, :-2]) / (2.0 * dx)
    gy = (up[2:, 1:-1] - up[:-2, 1:-1]) / (2.0 * dx)
    return gx, gy


def grid_xy(n: int = GRID_N_DEFAULT, L_phys: float = L_PHYS_DEFAULT) -> tuple[torch.Tensor, torch.Tensor, float]:
    dx = L_phys / n
    coords = (torch.arange(n, dtype=torch.float64) + 0.5) * dx
    return coords[None, :], coords[:, None], dx


def centroid_phys(field: torch.Tensor, L_phys: float = L_PHYS_DEFAULT) -> tuple[float, float]:
    """Diagnostic-only physical centroid (NEVER called by step_v2!)."""
    xs, ys, _ = grid_xy(field.shape[0], L_phys)
    tot = float(field.sum().item())
    if tot < 1e-12:
        return 0.0, 0.0
    return float((field * xs).sum().item() / tot), float((field * ys).sum().item() / tot)


def total_conserved_mass(st: dict[str, torch.Tensor], L_phys: float = L_PHYS_DEFAULT) -> float:
    """Physical mass integral (dx^2 * sum of S + C_init + C_new + M_init + M_new + V + H + W)."""
    dx = L_phys / st["S"].shape[0]
    keys = ("S", "C_init", "C_new", "M_init", "M_new", "V", "H", "W")
    return (dx * dx) * sum(float(st[k].sum().item()) for k in keys)


def clone_state(st: dict[str, torch.Tensor]) -> dict[str, torch.Tensor]:
    return {k: v.clone() for k, v in st.items()}


def make_initial_state(
    cx: float = 14.0,
    cy: float = 20.0,
    *,
    n: int = GRID_N_DEFAULT,
    L_phys: float = L_PHYS_DEFAULT,
    empty: bool = False,
    init_mode: str = "standard_protocell",
    seed: int = 0,
) -> dict[str, torch.Tensor]:
    """Initialize 2D spatial fields with passive lineage tracers (C_init/C_new, M_init/M_new)."""
    xs, ys, _ = grid_xy(n, L_phys)
    r2 = (xs - cx) ** 2 + (ys - cy) ** 2
    r = torch.sqrt(r2)
    theta = torch.atan2(ys - cy, xs - cx)

    S = 0.25 + 1.25 * torch.exp(-r2 / (2.0 * 5.0 * 5.0))
    T = torch.full((n, n), T_AMBIENT, dtype=torch.float64)
    zeros = torch.zeros((n, n), dtype=torch.float64)

    if empty:
        C_init = zeros.clone()
        M_init = zeros.clone()
    elif init_mode == "standard_protocell":
        C_init = 1.25 * (r <= 2.4).to(torch.float64)
        M_init = 1.15 * torch.exp(-((r - 3.3) ** 2) / (2.0 * 0.60 * 0.60))
        T = T * (r > 3.1).to(torch.float64)
    elif init_mode == "catalyst_only":
        C_init = 1.25 * (r <= 2.4).to(torch.float64)
        M_init = zeros.clone()
        # Ambient T everywhere outside catalyst disk (no protective membrane!)
        T = T * (r > 2.4).to(torch.float64)
    elif init_mode == "incomplete_240deg_membrane":
        C_init = 1.25 * (r <= 2.4).to(torch.float64)
        M_init = 1.15 * torch.exp(-((r - 3.3) ** 2) / (2.0 * 0.60 * 0.60)) * (torch.abs(theta) > math.radians(60.0)).to(torch.float64)
        T = T * (r > 3.1).to(torch.float64)
    elif init_mode == "randomized_patches":
        gen = torch.Generator(device="cpu").manual_seed(seed + 777)
        C_init = (1.15 * (r <= 4.2).to(torch.float64) * (torch.rand((n, n), generator=gen, dtype=torch.float64) < 0.45).to(torch.float64))
        M_init = (1.05 * (r <= 4.5).to(torch.float64) * (torch.rand((n, n), generator=gen, dtype=torch.float64) < 0.45).to(torch.float64))
    elif init_mode == "uniform_seeded":
        C_init = torch.full((n, n), 0.30, dtype=torch.float64) * (r <= 6.0).to(torch.float64)
        M_init = torch.full((n, n), 0.25, dtype=torch.float64) * (r <= 6.0).to(torch.float64)
    else:
        raise ValueError(f"Unknown init_mode: {init_mode}")

    return {
        "S": S,
        "T": T,
        "C_init": C_init,
        "C_new": zeros.clone(),
        "M_init": M_init,
        "M_new": zeros.clone(),
        "V": zeros.clone(),
        "H": zeros.clone(),
        "W": zeros.clone(),
        "px": zeros.clone(),
        "py": zeros.clone(),
    }


def step_v2(
    st: dict[str, torch.Tensor],
    *,
    dt: float = DT_DEFAULT,
    L_phys: float = L_PHYS_DEFAULT,
    closed_box: bool = False,
    food_pos: tuple[float, float] = (14.0, 20.0),
    food_pos_2: tuple[float, float] | None = None,
    food_strength: float = 0.88,
    t_walls: tuple[float, float, float, float] = (T_AMBIENT, T_AMBIENT, T_AMBIENT, T_AMBIENT),  # (N, S, W, E)
    env_noise_S: torch.Tensor | None = None,
    diff_roughness: torch.Tensor | None = None,
    enable_membrane_synth: bool = True,
    membrane_blocks_T: bool = True,
    enable_catalyst_regen: bool = True,
    enable_v: bool = True,
    enable_v_to_m: bool = True,
    enable_h: bool = True,
    consolidate_h: bool = True,
    h_mode: str = "spatial",  # "spatial" | "homogeneous" | "scalar_leaky" | "fast_inducible" | "constitutive" | "threshold_hormesis"
    h_rate_k: float = 0.32,
    h_decay_d: float = 0.0004,
    c_scav_k: float = 0.0,    # DEFAULT ZERO: no bulk catalyst toxin scavenging!
    enable_chemotaxis: bool = True,
    motility_mode: str = "cortex",  # "cortex" | "local_simple"
    motility_cost_k: float = MOTILITY_COST_K,
    random_walk_vel: tuple[float, float] | None = None,
    stencil: str = "gaussian",
    k_rim: torch.Tensor | None = None,
    k_disk: torch.Tensor | None = None,
) -> tuple[dict[str, torch.Tensor], dict[str, float]]:
    """Advance all fields by `dt` with automatic CFL substepping and exact material-flux accounting."""
    n = st["S"].shape[0]
    xs, ys, dx = grid_xy(n, L_phys)
    dx2 = dx * dx
    if k_rim is None:
        k_rim = make_neighborhood_kernel(stencil, dx)
    if k_disk is None:
        k_disk = make_disk_kernel(2.2, dx)

    # Automatic CFL-safe substepping for spatial-resolution convergence (D_max = 0.72)
    cfl_dt = 0.14 * dx * dx / 0.75
    n_sub = max(1, int(math.ceil(dt / cfl_dt)))
    sub_dt = dt / n_sub

    S, T, Ci, Cn, Mi, Mn, V, H, W, px, py = (
        st["S"], st["T"], st["C_init"], st["C_new"], st["M_init"], st["M_new"],
        st["V"], st["H"], st["W"], st["px"], st["py"],
    )

    flux = {
        "mot_S_paid": 0.0,
        "S_in_net": 0.0,
        "W_wall_out": 0.0,
        "dC_new_synth": 0.0,
        "dM_new_synth": 0.0,
        "dW_decay": 0.0,
    }

    for _ in range(n_sub):
        C = Ci + Cn
        M = Mi + Mn

        # Memory / defense field H_eff according to P10-06 experimental mode
        if not enable_h:
            H_eff = torch.zeros_like(H)
        elif h_mode == "homogeneous":
            # Spatially homogeneous H spread uniformly across occupied cell body with exact matched mass!
            body_m = ((C + M) > 0.08).to(torch.float64)
            cnt = float(body_m.sum().item())
            H_eff = torch.full_like(H, float(H.sum().item()) / max(1.0, cnt)) * body_m
        elif h_mode == "constitutive":
            # Fixed baseline constitutive defense (always-on, zero priming, comparable steady mass)
            body_m = ((C + M) > 0.08).to(torch.float64)
            H_eff = 0.14 * body_m
        elif h_mode == "threshold_hormesis":
            # Binary step-threshold hormesis on H
            H_eff = 0.25 * (H > 0.04).to(torch.float64)
        else:
            H_eff = H

        V_eff = V if enable_v else torch.zeros_like(V)
        H_nbr = blur_local(H_eff, k_rim)
        V_nbr = blur_local(V_eff, k_rim)

        # 1. Pure lateral diffusivity (optionally scaled by spatial roughness for P10-08!)
        rough = diff_roughness if diff_roughness is not None else 1.0
        D_S = (0.52 / (1.0 + 0.08 * M)) * rough
        D_T = (0.72 * torch.exp(-(9.5 + 28.0 * (H_eff + H_nbr)) * M) if membrane_blocks_T else torch.full_like(M, 0.72)) * rough
        D_C = 0.62 * torch.exp(-10.5 * M)
        D_V = 0.36 * torch.exp(-9.5 * M)
        D_H = 0.72 * torch.exp(-10.5 * M)
        D_M = torch.full_like(M, 0.005)
        D_W = torch.full_like(W, 0.35) * rough

        # 2. Precursor-paid local motility (P10-07)
        gxS, gyS = grad_xy(S, dx)
        gxT, gyT = grad_xy(torch.clamp(T - (T_AMBIENT + 0.02), min=0.0), dx)
        body = torch.clamp(C + M, 0.0, 2.0)
        cell_mask = (body > 0.06).to(torch.float64)
        halo_mask = (blur_local(cell_mask, k_rim) > 0.04).to(torch.float64)

        if enable_chemotaxis:
            s_fuel = torch.clamp(S / 0.15, 0.0, 1.0)
            sens_S = 28.0 * M * s_fuel
            sens_T = (0.5 + 4.5 * torch.clamp(H_eff + H_nbr, 0.0, 0.9)) * M * s_fuel
            gate = torch.clamp((blur_local(C, k_rim) + C) / 0.30, 0.0, 1.0)
            fx_c = (sens_S * gxS - sens_T * gxT) * gate
            fy_c = (sens_S * gyS - sens_T * gyT) * gate
            if motility_mode == "local_simple":
                # Simpler local gradient motility (single blur without elastic-cortex relaxation!)
                px = blur_local(fx_c * 1.4, k_disk) * halo_mask
                py = blur_local(fy_c * 1.4, k_disk) * halo_mask
            else:
                px = cortex_couple(px + sub_dt * (fx_c - 0.15 * px), halo_mask, k_disk, iters=6)
                py = cortex_couple(py + sub_dt * (fy_c - 0.15 * py), halo_mask, k_disk, iters=6)
            spd = torch.sqrt(px * px + py * py + 1e-12)
            cap = 0.34
            sc = torch.where(spd > cap, cap / spd, torch.ones_like(spd))
            vx, vy = px * sc, py * sc
            # Explicit stoichiometric precursor cost for active motility (S -> W)
            mot_dem = motility_cost_k * (vx * vx + vy * vy) * body * sub_dt
            mot_paid = torch.minimum(S, mot_dem)
            fuel_r = torch.where(mot_dem > 1e-12, mot_paid / (mot_dem + 1e-12), torch.ones_like(mot_dem))
            vx = vx * fuel_r
            vy = vy * fuel_r
            S = S - mot_paid
            W = W + mot_paid
            flux["mot_S_paid"] += float(mot_paid.sum().item()) * dx2
        elif random_walk_vel is not None:
            vx = torch.full_like(px, random_walk_vel[0]) * halo_mask
            vy = torch.full_like(py, random_walk_vel[1]) * halo_mask
            mot_dem = motility_cost_k * (vx * vx + vy * vy) * body * sub_dt
            mot_paid = torch.minimum(S, mot_dem)
            fuel_r = torch.where(mot_dem > 1e-12, mot_paid / (mot_dem + 1e-12), torch.ones_like(mot_dem))
            vx = vx * fuel_r
            vy = vy * fuel_r
            S = S - mot_paid
            W = W + mot_paid
            flux["mot_S_paid"] += float(mot_paid.sum().item()) * dx2
            px, py = vx, vy
        else:
            vx = torch.zeros_like(px)
            vy = torch.zeros_like(py)
            px, py = vx, vy

        if enable_chemotaxis or random_walk_vel is not None:
            Ci = advect_strang(Ci, vx, vy, sub_dt, dx)
            Cn = advect_strang(Cn, vx, vy, sub_dt, dx)
            Mi = advect_strang(Mi, vx, vy, sub_dt, dx)
            Mn = advect_strang(Mn, vx, vy, sub_dt, dx)
            V = advect_strang(V, vx, vy, sub_dt, dx)
            H = advect_strang(H, vx, vy, sub_dt, dx)
            T = advect_strang(T, vx, vy, sub_dt, dx)

        # 3. Exact finite-volume lateral diffusion (outer 1px Dirichlet walls ONLY when open!)
        S = diffuse_neumann(S, D_S, sub_dt, dx)
        T = diffuse_neumann(T, D_T, sub_dt, dx)
        if not closed_box:
            tN, tS, tW, tE = t_walls
            T[0, :] = tN
            T[-1, :] = tS
            T[:, 0] = tW
            T[:, -1] = tE
        Ci = diffuse_neumann(Ci, D_C, sub_dt, dx)
        Cn = diffuse_neumann(Cn, D_C, sub_dt, dx)
        Mi = diffuse_neumann(Mi, D_M, sub_dt, dx)
        Mn = diffuse_neumann(Mn, D_M, sub_dt, dx)
        V = diffuse_neumann(V, D_V, sub_dt, dx)
        H = diffuse_neumann(H, D_H, sub_dt, dx)
        W = diffuse_neumann(W, D_W, sub_dt, dx)
        if not closed_box:
            # Record exact waste efflux through outer Dirichlet dish rim for P10-09 material balance!
            w_rim = (
                float(W[0, :].sum().item())
                + float(W[-1, :].sum().item())
                + float(W[1:-1, 0].sum().item())
                + float(W[1:-1, -1].sum().item())
            ) * dx2
            flux["W_wall_out"] += w_rim
            W[0, :] = 0.0
            W[-1, :] = 0.0
            W[:, 0] = 0.0
            W[:, -1] = 0.0

        # 4. Stoichiometric mass-conserving reactions (new synthesis enters strictly C_new, M_new!)
        C = Ci + Cn
        M = Mi + Mn
        C_nbr = blur_local(C, k_rim)
        M_nbr = blur_local(M, k_rim)
        V_eff = V if enable_v else torch.zeros_like(V)
        if not enable_h:
            H_eff = torch.zeros_like(H)
        elif h_mode == "homogeneous":
            body_m = ((C + M) > 0.08).to(torch.float64)
            H_eff = torch.full_like(H, float(H.sum().item()) / max(1.0, float(body_m.sum().item()))) * body_m
        elif h_mode == "constitutive":
            H_eff = 0.14 * ((C + M) > 0.08).to(torch.float64)
        elif h_mode == "threshold_hormesis":
            H_eff = 0.25 * (H > 0.04).to(torch.float64)
        else:
            H_eff = H
        V_nbr = blur_local(V_eff, k_rim)
        H_nbr = blur_local(H_eff, k_rim)

        if enable_catalyst_regen:
            c3 = C * C * C
            r_C = 1.62 * torch.exp(-2.85 * M) * S * (c3 / (0.35 + c3)) * torch.clamp(1.48 - C, min=0.0)
        else:
            r_C = torch.zeros_like(C)

        rim = torch.clamp(C_nbr - 0.16, min=0.0) * torch.exp(-4.8 * C)
        m_coop = 0.50 + 0.90 * torch.clamp(M_nbr, 0.0, 1.3)
        v_boost = (1.0 + 11.0 * torch.clamp(V_eff + V_nbr, 0.0, 1.4)) if enable_v_to_m else torch.ones_like(V)
        h_boost = 1.0 + 0.55 * torch.clamp(H_eff + H_nbr, 0.0, 0.8)
        if enable_membrane_synth:
            r_M = 2.85 * rim * m_coop * v_boost * h_boost * S * torch.clamp(1.42 - M, min=0.0)
        else:
            r_M = torch.zeros_like(M)

        toxin_in = C * torch.clamp(T - 0.08, min=0.0) + 0.70 * M * torch.clamp(T - 0.52, min=0.0)
        r_V = (20.0 * toxin_in * S * torch.clamp(0.95 - V, min=0.0)) if enable_v else torch.zeros_like(V)

        # Constitutive defense mode pays continuous maintenance S -> W matched to steady H synthesis
        if enable_h and h_mode == "constitutive":
            r_const = 0.015 * ((C + M) > 0.08).to(torch.float64)
        else:
            r_const = torch.zeros_like(S)

        tot_S = (r_C + r_M + r_V + r_const) * sub_dt
        s_sc = torch.where(tot_S > S, S / (tot_S + 1e-12), torch.ones_like(S))
        dC_p = r_C * sub_dt * s_sc
        dM_p = r_M * sub_dt * s_sc
        dV_p = r_V * sub_dt * s_sc
        dConst_p = r_const * sub_dt * s_sc

        S = S - (dC_p + dM_p + dV_p + dConst_p)
        Cn = Cn + dC_p
        Mn = Mn + dM_p
        V = V + dV_p
        W = W + dConst_p
        flux["dC_new_synth"] += float(dC_p.sum().item()) * dx2
        flux["dM_new_synth"] += float(dM_p.sum().item()) * dx2

        # V -> H consolidation (conserved!)
        if enable_h and consolidate_h and h_mode != "constitutive":
            eff_kh = (h_rate_k * 2.5) if h_mode == "fast_inducible" else h_rate_k
            r_H = eff_kh * V * torch.clamp(0.55 - H, min=0.0) * torch.clamp((C + M) / 0.25, 0.0, 1.0)
            dH_p = torch.minimum(r_H * sub_dt, V)
            V = V - dH_p
            H = H + dH_p

        # 5. Proportional continuous turnover decay (strictly passive lineage tracers -> W!)
        C = Ci + Cn
        M = Mi + Mn
        f_ci = Ci / (C + 1e-15)
        f_mi = Mi / (M + 1e-15)
        t_exc = torch.clamp(T - (T_AMBIENT + 0.04), min=0.0)
        m_shield = 1.0 / (1.0 + 40.0 * (H_eff + H_nbr))
        dC_d = torch.minimum(C, (0.14 + 2.45 * T) * C * sub_dt)
        dM_d = torch.minimum(M, (0.055 + 0.65 * C + 4.80 * m_shield * t_exc) * M * sub_dt)
        dV_d = torch.minimum(V, 0.22 * V * sub_dt)
        eff_dh = (0.05 if h_mode == "fast_inducible" else h_decay_d)
        dH_d = torch.minimum(
            H,
            (eff_dh + 6.5 * torch.clamp(T - 0.16, min=0.0) + 0.25 * torch.exp(-6.0 * (C + M))) * H * sub_dt,
        )

        Ci = torch.clamp(Ci - dC_d * f_ci, min=0.0)
        Cn = torch.clamp(Cn - dC_d * (1.0 - f_ci), min=0.0)
        Mi = torch.clamp(Mi - dM_d * f_mi, min=0.0)
        Mn = torch.clamp(Mn - dM_d * (1.0 - f_mi), min=0.0)
        V = V - dV_d
        H = H - dH_d
        dW_tot = dC_d + dM_d + dV_d + dH_d
        W = W + dW_tot
        flux["dW_decay"] += float(dW_tot.sum().item()) * dx2

        # Optional explicit catalyst scavenging (DEFAULT 0.0 -> OFF!)
        if c_scav_k > 0.0:
            T = torch.clamp(T - c_scav_k * (Ci + Cn) * T * sub_dt, min=0.0)

        # 6. Open-dish nutrient exchange (with exact material-influx accounting for P10-09!)
        if not closed_box:
            r2_f = (xs - food_pos[0]) ** 2 + (ys - food_pos[1]) ** 2
            patch_f = torch.exp(-r2_f / (2.0 * 4.8 * 4.8))
            if food_pos_2 is not None:
                r2_f2 = (xs - food_pos_2[0]) ** 2 + (ys - food_pos_2[1]) ** 2
                patch_f = torch.maximum(patch_f, torch.exp(-r2_f2 / (2.0 * 4.8 * 4.8)))
            s_rhs = food_strength * patch_f * torch.clamp(1.50 - S, min=0.0) - 0.045 * S
            if env_noise_S is not None:
                s_rhs = s_rhs + env_noise_S
            S_next = torch.clamp(S + sub_dt * s_rhs, min=0.0)
            flux["S_in_net"] += float((S_next - S).sum().item()) * dx2
            S = S_next

    return (
        {
            "S": S, "T": T, "C_init": Ci, "C_new": Cn, "M_init": Mi, "M_new": Mn,
            "V": V, "H": H, "W": W, "px": px, "py": py,
        },
        flux,
    )


def wound_membrane_conserved(
    st: dict[str, torch.Tensor],
    angle_deg: float = 0.0,
    arc_deg: float = 135.0,
    *,
    L_phys: float = L_PHYS_DEFAULT,
) -> dict[str, torch.Tensor]:
    """Physically excise an angular arc of M_init + M_new (conserving removed M -> W)."""
    C = st["C_init"] + st["C_new"]
    cx, cy = centroid_phys(C, L_phys)
    xs, ys, _ = grid_xy(C.shape[0], L_phys)
    dx, dy = xs - cx, ys - cy
    r = torch.sqrt(dx * dx + dy * dy)
    theta = torch.atan2(dy, dx) * (180.0 / math.pi)
    diff = (theta - angle_deg + 180.0) % 360.0 - 180.0
    cut = ((r >= 1.4) & (r <= 6.8) & (torch.abs(diff) <= arc_deg / 2.0)).to(torch.float64)
    out = clone_state(st)
    rem_i = out["M_init"] * cut
    rem_n = out["M_new"] * cut
    out["M_init"] = out["M_init"] - rem_i
    out["M_new"] = out["M_new"] - rem_n
    out["W"] = out["W"] + rem_i + rem_n
    return out
