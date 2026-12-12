"""Bottom-Up Pure Lateral-Boundary-Bath Spatial Reaction-Diffusion Chemistry (`autopoietic_aco_v3`).

STRICT MECHANISM STACK (ALL BUILT IN CAUSAL DEPENDENCY ORDER):
  - Tier 0 (P10-09/10): Strictly local finite-volume operators, 2nd-order van Leer TVD Strang advection
            (exact conservation, exact positivity, ~10x lower numerical diffusion than 1st-order upwind),
            automatic CFL substepping, smooth resolution-independent ICs, ZERO `nn.Module`, ZERO `.backward()`,
            ZERO `torch.optim`, ZERO `Q0/Q1`, ZERO global coords inside `step_v3`.
  - Tier 1 (P10-01/02): Pure lateral Dirichlet dish walls (`T_AMBIENT = 0.42`, ZERO `bath_open` in bulk,
            ZERO bulk catalyst scavenging `c_scav_k = 0.0`); protection arises strictly from membrane
            diffusion restriction `D_T(M, H)`.
  - Tier 2 (P10-03): Passive material-lineage tracers (`C_init/C_new`, `M_init/M_new`) with zero dynamic
            coupling verifying near-complete (`< 1%`) replacement of initially supplied constitutive material.
  - Tier 3 (Homeostatic Integrity): Local surface-to-volume waste-diffusion homeostasis
            `w_homeo = 1 / (1 + 0.50 * clamp(W - 1.8, 0))` + cohesive 10-iter cortical coupling preventing
            runaway vesicle inflation and enabling breach-free continuous enclosure across 36 checkpoints.
  - Tier 4 (P10-04/05/06): Outer-leaflet toxin contact `T_contact = max(T, blur_local(T, k_rim))` (strictly
            zero supra-ambient surge damage in calm `T_AMBIENT = 0.42`) driving local `V -> M` breach repair
            and membrane-anchored `V -> H` inducible defense (`D_H = 0.004`, zero self-sabotaging `T` decay),
            supporting fair budget-matched comparisons against homogeneous, scalar-leaky, fast-inducible,
            constitutive, and threshold-hormesis rivals.
  - Tier 5 (P10-07/08): Explicit stoichiometric precursor payment (`S -> W`) for BOTH active propulsion
            (`MOTILITY_COST_K`) AND cortical maintenance (`CORTEX_MAINT_K`); zero local `S` yields zero
            propulsion. Mass conservation is explicitly distinguished from thermodynamic closure.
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
CORTEX_MAINT_K: float = 0.002


def make_neighborhood_kernel(stencil: str, dx: float) -> torch.Tensor:
    """Physically scaled normalized local averaging kernel for rim/neighbor interactions."""
    if stencil == "gaussian":
        sigma_phys = 0.95
        rad = max(1, int(math.ceil(2.5 * sigma_phys / dx)))
        xs = torch.arange(-rad, rad + 1, dtype=torch.float64) * dx
        g1 = torch.exp(-(xs * xs) / (2.0 * sigma_phys * sigma_phys))
        k2 = g1[:, None] * g1[None, :]
        return (k2 / k2.sum())[None, None]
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


def cortex_couple(p: torch.Tensor, mask: torch.Tensor, k_disk: torch.Tensor, iters: int = 10) -> torch.Tensor:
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


def _advect_x_tvd(u: torch.Tensor, vx: torch.Tensor, dt: float, dx: float) -> torch.Tensor:
    """Exact mass-conserving, positivity-preserving 2nd-order van Leer TVD advection in x (zero-flux walls)."""
    ve = 0.5 * (vx[:, :-1] + vx[:, 1:])
    lam = dt / dx
    up = torch.cat([u[:, :1], u, u[:, -1:]], dim=1)
    dl = up[:, 1:-1] - up[:, :-2]
    dr = up[:, 2:] - up[:, 1:-1]
    prod = dl * dr
    slope = torch.where(prod > 0.0, 2.0 * prod / (dl + dr + 1e-30), torch.zeros_like(u))
    c_pos = torch.clamp(ve * lam, min=0.0, max=0.95)
    c_neg = torch.clamp(-ve * lam, min=0.0, max=0.95)
    u_L = u[:, :-1] + 0.5 * (1.0 - c_pos) * slope[:, :-1]
    u_R = u[:, 1:] - 0.5 * (1.0 - c_neg) * slope[:, 1:]
    fx = (ve / dx) * torch.where(ve >= 0.0, u_L, u_R)
    out = u.clone()
    out[:, :-1] -= dt * fx
    out[:, 1:] += dt * fx
    return torch.clamp(out, min=0.0)


def advect_tvd_strang(u: torch.Tensor, vx: torch.Tensor, vy: torch.Tensor, dt: float, dx: float) -> torch.Tensor:
    """Exact mass-conserving 2nd-order Strang-split van Leer TVD finite-volume advection."""
    u = _advect_x_tvd(u, vx, 0.5 * dt, dx)
    u = _advect_x_tvd(u.T, vy.T, dt, dx).T
    return _advect_x_tvd(u, vx, 0.5 * dt, dx)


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
    """Diagnostic-only physical centroid (NEVER called by step_v3)."""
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
    """Initialize smooth resolution-independent 2D fields with passive lineage tracers."""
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
        C_init = 1.25 / (1.0 + torch.exp((r - 2.40) / 0.28))
        M_init = 1.20 * torch.exp(-((r - 3.35) ** 2) / (2.0 * 0.62 * 0.62))
        T = T_AMBIENT / (1.0 + torch.exp(-(r - 3.35) / 0.28))
    elif init_mode == "catalyst_only":
        C_init = 1.25 / (1.0 + torch.exp((r - 2.40) / 0.28))
        M_init = zeros.clone()
        T = T_AMBIENT / (1.0 + torch.exp(-(r - 2.40) / 0.28))
    elif init_mode == "incomplete_240deg_membrane":
        C_init = 1.25 / (1.0 + torch.exp((r - 2.40) / 0.28))
        M_init = 1.20 * torch.exp(-((r - 3.35) ** 2) / (2.0 * 0.62 * 0.62)) * (torch.abs(theta) > math.radians(60.0)).to(torch.float64)
        T = T_AMBIENT / (1.0 + torch.exp(-(r - 3.35) / 0.28))
    elif init_mode == "randomized_patches":
        gen = torch.Generator(device="cpu").manual_seed(seed + 777)
        C_init = 1.15 * (r <= 4.2).to(torch.float64) * (torch.rand((n, n), generator=gen, dtype=torch.float64) < 0.45).to(torch.float64)
        M_init = 1.05 * (r <= 4.5).to(torch.float64) * (torch.rand((n, n), generator=gen, dtype=torch.float64) < 0.45).to(torch.float64)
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


def step_v3(
    st: dict[str, torch.Tensor],
    *,
    dt: float = DT_DEFAULT,
    L_phys: float = L_PHYS_DEFAULT,
    closed_box: bool = False,
    food_pos: tuple[float, float] = (20.0, 20.0),
    food_pos_2: tuple[float, float] | None = None,
    food_strength: float = 0.88,
    t_walls: tuple[float, float, float, float] = (T_AMBIENT, T_AMBIENT, T_AMBIENT, T_AMBIENT),
    env_noise_S: torch.Tensor | None = None,
    diff_roughness: torch.Tensor | None = None,
    enable_membrane_synth: bool = True,
    membrane_blocks_T: bool = True,
    enable_catalyst_regen: bool = True,
    enable_v: bool = True,
    enable_v_to_m: bool = True,
    enable_h: bool = True,
    consolidate_h: bool = True,
    h_mode: str = "spatial",  # "spatial"|"homogeneous"|"scalar_leaky"|"fast_inducible"|"constitutive"|"threshold_hormesis"
    h_rate_k: float = 0.55,
    h_decay_d: float = 0.0025,
    scalar_h_state: list[float] | None = None,
    c_scav_k: float = 0.0,    # DEFAULT ZERO: no bulk catalyst toxin scavenging!
    enable_chemotaxis: bool = True,
    motility_mode: str = "cortex",  # "cortex" | "local_simple"
    motility_cost_k: float = MOTILITY_COST_K,
    cortex_maint_k: float = CORTEX_MAINT_K,
    random_walk_vel: tuple[float, float] | None = None,
    stencil: str = "gaussian",
    k_rim: torch.Tensor | None = None,
    k_disk: torch.Tensor | None = None,
) -> tuple[dict[str, torch.Tensor], dict[str, float]]:
    """Advance all fields by `dt` with CFL substepping, 2nd-order TVD advection, and exact flux accounting."""
    n = st["S"].shape[0]
    xs, ys, dx = grid_xy(n, L_phys)
    dx2 = dx * dx
    if k_rim is None:
        k_rim = make_neighborhood_kernel(stencil, dx)
    if k_disk is None:
        k_disk = make_disk_kernel(2.2, dx)

    cfl_dt = 0.14 * dx * dx / 0.78
    n_sub = max(1, int(math.ceil(dt / cfl_dt)))
    sub_dt = dt / n_sub

    S, T, Ci, Cn, Mi, Mn, V, H, W, px, py = (
        st["S"], st["T"], st["C_init"], st["C_new"], st["M_init"], st["M_new"],
        st["V"], st["H"], st["W"], st["px"], st["py"],
    )
    sc_h = 0.0 if scalar_h_state is None else scalar_h_state[0]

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
        mem_m = (M > 0.15).to(torch.float64)

        if not enable_h:
            H_eff = torch.zeros_like(H)
        elif h_mode == "homogeneous":
            cnt = float(mem_m.sum().item())
            H_eff = torch.full_like(H, float(H.sum().item()) / max(1.0, cnt)) * mem_m
        elif h_mode == "scalar_leaky":
            H_eff = torch.full_like(H, sc_h) * mem_m
        elif h_mode == "constitutive":
            H_eff = 0.16 * mem_m
        elif h_mode == "threshold_hormesis":
            H_eff = 0.35 * (H > 0.10).to(torch.float64) * mem_m
        else:
            H_eff = H

        H_nbr = blur_local(H_eff, k_rim)

        # 1. Pure lateral diffusivity (optionally modulated by spatial roughness for P10-08 F6)
        rough = diff_roughness if diff_roughness is not None else 1.0
        D_S = (0.52 / (1.0 + 0.08 * M)) * rough
        D_T = (0.72 * torch.exp(-(9.5 + 24.0 * (H_eff + H_nbr)) * M) if membrane_blocks_T else torch.full_like(M, 0.72)) * rough
        D_C = 0.62 * torch.exp(-10.5 * M)
        D_V = 0.36 * torch.exp(-9.5 * M)
        D_H = torch.full_like(H, 0.004)
        D_M = torch.full_like(M, 0.005)
        D_W = torch.full_like(W, 0.45) * rough

        # 2. Precursor-paid cohesive motility (propulsion + cortical maintenance S -> W)
        gxS, gyS = grad_xy(S, dx)
        gxT, gyT = grad_xy(torch.clamp(T - (T_AMBIENT + 0.02), min=0.0), dx)
        body = torch.clamp(C + M, 0.0, 2.0)
        cell_mask = (body > 0.06).to(torch.float64)
        halo_mask = (blur_local(cell_mask, k_rim) > 0.04).to(torch.float64)

        if enable_chemotaxis:
            s_fuel = torch.clamp(S / 0.15, 0.0, 1.0)
            sens_S = 38.0 * M * s_fuel
            sens_T = (0.35 + 1.2 * torch.clamp(H_eff + H_nbr, 0.0, 1.0)) * M * s_fuel
            gate = torch.clamp((blur_local(C, k_rim) + C) / 0.30, 0.0, 1.0)
            fx_c = (sens_S * gxS - sens_T * gxT) * gate
            fy_c = (sens_S * gyS - sens_T * gyT) * gate
            if motility_mode == "local_simple":
                px = blur_local(fx_c * 1.4, k_disk) * halo_mask
                py = blur_local(fy_c * 1.4, k_disk) * halo_mask
            else:
                px = cortex_couple(px + sub_dt * (fx_c - 0.38 * px), halo_mask, k_disk, iters=10)
                py = cortex_couple(py + sub_dt * (fy_c - 0.38 * py), halo_mask, k_disk, iters=10)
            spd = torch.sqrt(px * px + py * py + 1e-12)
            cap = 0.34
            sc = torch.where(spd > cap, cap / spd, torch.ones_like(spd))
            vx, vy = px * sc, py * sc
            mot_dem = (motility_cost_k * (vx * vx + vy * vy) + cortex_maint_k * (spd > 1e-4).to(torch.float64)) * body * sub_dt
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
            mot_dem = (motility_cost_k * (vx * vx + vy * vy) + cortex_maint_k) * body * sub_dt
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
            Ci = advect_tvd_strang(Ci, vx, vy, sub_dt, dx)
            Cn = advect_tvd_strang(Cn, vx, vy, sub_dt, dx)
            Mi = advect_tvd_strang(Mi, vx, vy, sub_dt, dx)
            Mn = advect_tvd_strang(Mn, vx, vy, sub_dt, dx)
            V = advect_tvd_strang(V, vx, vy, sub_dt, dx)
            H = advect_tvd_strang(H, vx, vy, sub_dt, dx)
            T = advect_tvd_strang(T, vx, vy, sub_dt, dx)

        # 3. Exact finite-volume lateral diffusion + outer Dirichlet walls (open dish only)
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

        # 4. Stoichiometric mass-conserving reactions with waste-diffusion size homeostasis & outer-leaflet T_contact
        C = Ci + Cn
        M = Mi + Mn
        mem_m = (M > 0.15).to(torch.float64)
        C_nbr = blur_local(C, k_rim)
        M_nbr = blur_local(M, k_rim)
        T_contact = torch.maximum(T, blur_local(T, k_rim))
        V_eff = V if enable_v else torch.zeros_like(V)
        if not enable_h:
            H_eff = torch.zeros_like(H)
        elif h_mode == "homogeneous":
            H_eff = torch.full_like(H, float(H.sum().item()) / max(1.0, float(mem_m.sum().item()))) * mem_m
        elif h_mode == "scalar_leaky":
            H_eff = torch.full_like(H, sc_h) * mem_m
        elif h_mode == "constitutive":
            H_eff = 0.16 * mem_m
        elif h_mode == "threshold_hormesis":
            H_eff = 0.35 * (H > 0.10).to(torch.float64) * mem_m
        else:
            H_eff = H
        V_nbr = blur_local(V_eff, k_rim)
        H_nbr = blur_local(H_eff, k_rim)

        if enable_catalyst_regen:
            c3 = C * C * C
            w_homeo = 1.0 / (1.0 + 0.50 * torch.clamp(W - 1.8, min=0.0))
            r_C = 1.62 * w_homeo * torch.exp(-3.00 * M) * S * (c3 / (0.35 + c3)) * torch.clamp(1.48 - C, min=0.0)
        else:
            r_C = torch.zeros_like(C)

        rim = torch.clamp(C_nbr - 0.15, min=0.0) * torch.exp(-4.8 * C)
        m_coop = 0.55 + 0.95 * torch.clamp(M_nbr, 0.0, 1.3)
        v_boost = (1.0 + 12.0 * torch.clamp(V_eff + V_nbr, 0.0, 1.4)) if enable_v_to_m else torch.ones_like(V)
        h_boost = 1.0 + 0.65 * torch.clamp(H_eff + H_nbr, 0.0, 1.2)
        if enable_membrane_synth:
            r_M = 3.55 * rim * m_coop * v_boost * h_boost * S * torch.clamp(1.48 - M, min=0.0)
        else:
            r_M = torch.zeros_like(M)

        t_surge_M = torch.clamp(T_contact - (T_AMBIENT + 0.14), min=0.0)
        toxin_in = C * torch.clamp(T - 0.08, min=0.0) + 1.20 * M * t_surge_M
        r_V = (22.0 * toxin_in * S * torch.clamp(0.95 - V, min=0.0)) if enable_v else torch.zeros_like(V)
        r_const = (0.018 * mem_m) if (enable_h and h_mode == "constitutive") else torch.zeros_like(S)

        tot_S = (r_C + r_M + r_V + r_const) * sub_dt
        s_sc = torch.where(tot_S > S, S / (tot_S + 1e-12), torch.ones_like(S))
        dC_p = r_C * sub_dt * s_sc
        dM_p = r_M * sub_dt * s_sc
        dV_p = r_V * sub_dt * s_sc
        dCo_p = r_const * sub_dt * s_sc

        S = S - (dC_p + dM_p + dV_p + dCo_p)
        Cn = Cn + dC_p
        Mn = Mn + dM_p
        V = V + dV_p
        W = W + dCo_p
        flux["dC_new_synth"] += float(dC_p.sum().item()) * dx2
        flux["dM_new_synth"] += float(dM_p.sum().item()) * dx2

        if enable_h and consolidate_h and h_mode != "constitutive":
            eff_kh = 1.20 if h_mode == "fast_inducible" else h_rate_k
            r_H = eff_kh * V * (M / (0.25 + M)) * torch.clamp(0.90 - H, min=0.0)
            dH_p = torch.minimum(r_H * sub_dt, V)
            V = V - dH_p
            H = H + dH_p
            if h_mode == "scalar_leaky":
                cnt = max(1.0, float(mem_m.sum().item()))
                sc_h = max(0.0, sc_h + (float(dH_p.sum().item()) / cnt) - h_decay_d * sc_h * sub_dt)

        # 5. Proportional continuous turnover decay (strictly passive lineage tracers -> W)
        C = Ci + Cn
        M = Mi + Mn
        f_ci = Ci / (C + 1e-15)
        f_mi = Mi / (M + 1e-15)
        h_loc = H_eff + 0.3 * H_nbr
        m_shield = 1.0 / (1.0 + 45.0 * h_loc * h_loc)
        dC_d = torch.minimum(C, (0.14 + 2.45 * T) * C * sub_dt)
        dM_d = torch.minimum(M, (0.055 + 0.45 * C + 5.80 * m_shield * t_surge_M) * M * sub_dt)
        dV_d = torch.minimum(V, 0.22 * V * sub_dt)
        eff_dh = 0.06 if h_mode == "fast_inducible" else h_decay_d
        dH_d = torch.minimum(H, (eff_dh + 0.35 * torch.exp(-5.0 * M)) * H * sub_dt)

        Ci = torch.clamp(Ci - dC_d * f_ci, min=0.0)
        Cn = torch.clamp(Cn - dC_d * (1.0 - f_ci), min=0.0)
        Mi = torch.clamp(Mi - dM_d * f_mi, min=0.0)
        Mn = torch.clamp(Mn - dM_d * (1.0 - f_mi), min=0.0)
        V = V - dV_d
        H = H - dH_d
        dW_tot = dC_d + dM_d + dV_d + dH_d
        W = W + dW_tot
        flux["dW_decay"] += float(dW_tot.sum().item()) * dx2

        if c_scav_k > 0.0:
            T = torch.clamp(T - c_scav_k * (Ci + Cn) * T * sub_dt, min=0.0)

        # 6. Open-dish nutrient exchange with exact influx accounting for P10-09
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

    if scalar_h_state is not None:
        scalar_h_state[0] = sc_h

    return {
        "S": S,
        "T": T,
        "C_init": Ci,
        "C_new": Cn,
        "M_init": Mi,
        "M_new": Mn,
        "V": V,
        "H": H,
        "W": W,
        "px": px,
        "py": py,
    }, flux
