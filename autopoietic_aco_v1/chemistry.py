"""Homogeneous 2D mass-conserving spatial reaction-diffusion physics for `autopoietic_aco_v1`.

STRICT AUTOPOIETIC CONSTRAINTS (verified statically and numerically by pytest):
- ZERO `nn.Module` neural networks, ZERO `Q0/Q1` projection frames, ZERO `.backward()`,
  ZERO `torch.optim`, ZERO supervised target labels.
- ZERO privileged organism coordinates or global centroid/argmax calls inside `step_pde`.
- Exact finite-volume conservative diffusion & upwind advection on the N x N periodic torus.
- Exact stoichiometric mass conservation S + C + M + V + H + W = const in closed box.
- Exact 0 -> 0 abiotic vacuum stillness (zero C, M remains identically 0.0 forever).
"""
from __future__ import annotations

import math
import torch
import torch.nn.functional as F

GRID_N: int = 32
DT: float = 0.08
T_AMBIENT: float = 0.42

_K8 = torch.tensor(
    [[[[1.0, 1.0, 1.0], [1.0, 0.0, 1.0], [1.0, 1.0, 1.0]]]],
    dtype=torch.float64,
)
_K25 = torch.tensor(
    [[[
        [0.0, 1.0, 1.0, 1.0, 0.0],
        [1.0, 1.0, 1.0, 1.0, 1.0],
        [1.0, 1.0, 1.0, 1.0, 1.0],
        [1.0, 1.0, 1.0, 1.0, 1.0],
        [0.0, 1.0, 1.0, 1.0, 0.0],
    ]]],
    dtype=torch.float64,
)


def nbr8_sum(u: torch.Tensor) -> torch.Tensor:
    """Strictly local 8-neighbor sum on periodic N x N torus."""
    return F.conv2d(F.pad(u[None, None], (1, 1, 1, 1), mode="circular"), _K8)[0, 0]


def nbr8_mean(u: torch.Tensor) -> torch.Tensor:
    return nbr8_sum(u) / 8.0


def cortex_couple(p: torch.Tensor, mask: torch.Tensor, iters: int = 6) -> torch.Tensor:
    """Strictly local 5x5 disk elastic-cortex momentum equilibration inside connected cell body."""
    denom = F.conv2d(F.pad(mask[None, None], (2, 2, 2, 2), mode="circular"), _K25)[0, 0] + 1e-12
    out = p * mask
    for _ in range(iters):
        acc = F.conv2d(F.pad(out[None, None], (2, 2, 2, 2), mode="circular"), _K25)[0, 0]
        out = (acc / denom) * mask
    return out


def conservative_diffuse(u: torch.Tensor, D: torch.Tensor, dt: float) -> torch.Tensor:
    """Exact mass-conserving 2D finite-volume diffusion with harmonic face diffusivity."""
    u_e = torch.roll(u, shifts=-1, dims=1)
    D_e = torch.roll(D, shifts=-1, dims=1)
    j_e = -(2.0 * D * D_e) / (D + D_e + 1e-12) * (u_e - u)

    u_s = torch.roll(u, shifts=-1, dims=0)
    D_s = torch.roll(D, shifts=-1, dims=0)
    j_s = -(2.0 * D * D_s) / (D + D_s + 1e-12) * (u_s - u)

    return u + dt * ((torch.roll(j_e, shifts=1, dims=1) - j_e) + (torch.roll(j_s, shifts=1, dims=0) - j_s))


def _advect_x(u: torch.Tensor, vx: torch.Tensor, dt: float) -> torch.Tensor:
    vx_e = 0.5 * (vx + torch.roll(vx, shifts=-1, dims=1))
    u_e = torch.roll(u, shifts=-1, dims=1)
    fx_e = torch.clamp(vx_e, min=0.0) * u + torch.clamp(vx_e, max=0.0) * u_e
    return u + dt * (torch.roll(fx_e, shifts=1, dims=1) - fx_e)


def _advect_y(u: torch.Tensor, vy: torch.Tensor, dt: float) -> torch.Tensor:
    vy_s = 0.5 * (vy + torch.roll(vy, shifts=-1, dims=0))
    u_s = torch.roll(u, shifts=-1, dims=0)
    fy_s = torch.clamp(vy_s, min=0.0) * u + torch.clamp(vy_s, max=0.0) * u_s
    return u + dt * (torch.roll(fy_s, shifts=1, dims=0) - fy_s)


def conservative_advect(u: torch.Tensor, vx: torch.Tensor, vy: torch.Tensor, dt: float) -> torch.Tensor:
    """Exact mass-conserving Strang-split upwind finite-volume advection (isotropic corner transport on diagonals)."""
    u = _advect_x(u, vx, 0.5 * dt)
    u = _advect_y(u, vy, dt)
    u = _advect_x(u, vx, 0.5 * dt)
    return u


def grad_xy(u: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
    """Central spatial difference on periodic torus."""
    return (
        0.5 * (torch.roll(u, shifts=-1, dims=1) - torch.roll(u, shifts=1, dims=1)),
        0.5 * (torch.roll(u, shifts=-1, dims=0) - torch.roll(u, shifts=1, dims=0)),
    )


def torus_dist2(cx: float, cy: float, n: int = GRID_N) -> tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
    ys = torch.arange(n, dtype=torch.float64)[:, None]
    xs = torch.arange(n, dtype=torch.float64)[None, :]
    dx = (xs - cx + n / 2.0) % n - n / 2.0
    dy = (ys - cy + n / 2.0) % n - n / 2.0
    return dx, dy, dx * dx + dy * dy


def circular_centroid(field: torch.Tensor) -> tuple[float, float]:
    """Diagnostic-only mass-weighted circular centroid on periodic torus (NEVER called by step_pde)."""
    tot = float(field.sum().item())
    if tot < 1e-9:
        return 0.0, 0.0
    n = field.shape[0]
    ang = torch.arange(n, dtype=torch.float64) * (2.0 * math.pi / n)
    wx = field.sum(dim=0)
    wy = field.sum(dim=1)
    cx = (math.atan2(float((wx * torch.sin(ang)).sum()), float((wx * torch.cos(ang)).sum())) % (2.0 * math.pi)) * (n / (2.0 * math.pi))
    cy = (math.atan2(float((wy * torch.sin(ang)).sum()), float((wy * torch.cos(ang)).sum())) % (2.0 * math.pi)) * (n / (2.0 * math.pi))
    return cx, cy


def torus_distance(x1: float, y1: float, x2: float, y2: float, n: int = GRID_N) -> float:
    dx = (x1 - x2 + n / 2.0) % n - n / 2.0
    dy = (y1 - y2 + n / 2.0) % n - n / 2.0
    return math.hypot(dx, dy)


def total_conserved_mass(st: dict[str, torch.Tensor]) -> float:
    """Exact sum of all six stoichiometrically conserved chemical species (S + C + M + V + H + W)."""
    return sum(float(st[k].sum().item()) for k in ("S", "C", "M", "V", "H", "W"))


def make_initial_state(cx: float = 10.0, cy: float = 16.0, *, empty: bool = False) -> dict[str, torch.Tensor]:
    """Initialize 2D spatial fields for a nascent protocell vesicle or abiotic vacuum."""
    _, _, r2 = torus_dist2(cx, cy)
    r = torch.sqrt(r2)
    S = 0.12 + 1.30 * torch.exp(-r2 / (2.0 * 4.5 * 4.5))
    T = torch.full((GRID_N, GRID_N), T_AMBIENT, dtype=torch.float64)
    W = torch.zeros((GRID_N, GRID_N), dtype=torch.float64)
    V = torch.zeros((GRID_N, GRID_N), dtype=torch.float64)
    H = torch.zeros((GRID_N, GRID_N), dtype=torch.float64)
    px = torch.zeros((GRID_N, GRID_N), dtype=torch.float64)
    py = torch.zeros((GRID_N, GRID_N), dtype=torch.float64)
    if empty:
        C = torch.zeros((GRID_N, GRID_N), dtype=torch.float64)
        M = torch.zeros((GRID_N, GRID_N), dtype=torch.float64)
    else:
        C = 1.25 * (r <= 2.4).to(torch.float64)
        M = 1.15 * torch.exp(-((r - 3.3) ** 2) / (2.0 * 0.60 * 0.60))
        T = T * (r > 3.1).to(torch.float64)
    return {"S": S, "T": T, "C": C, "M": M, "V": V, "H": H, "W": W, "px": px, "py": py}


def clone_state(st: dict[str, torch.Tensor]) -> dict[str, torch.Tensor]:
    return {k: v.clone() for k, v in st.items()}


def step_pde(
    st: dict[str, torch.Tensor],
    *,
    dt: float = DT,
    closed_box: bool = False,
    food_pos: tuple[float, float] = (10.0, 16.0),
    food_strength: float = 0.84,
    tox_pos: tuple[float, float] | None = None,
    tox_strength: float = 0.0,
    env_noise_S: torch.Tensor | None = None,
    env_noise_T: torch.Tensor | None = None,
    enable_membrane_synth: bool = True,
    enable_catalyst_regen: bool = True,
    enable_valence_repair: bool = True,
    enable_chemotaxis: bool = True,
    enable_memory_h: bool = True,
    consolidate_h: bool = True,
    random_walk_vel: tuple[float, float] | None = None,
) -> dict[str, torch.Tensor]:
    """Advance all chemical and cortical fields by one strictly local finite-volume step."""
    S, T, C, M, V, H, W, px, py = (
        st["S"], st["T"], st["C"], st["M"], st["V"], st["H"], st["W"], st["px"], st["py"],
    )
    H_eff = H if enable_memory_h else torch.zeros_like(H)
    V_eff = V if enable_valence_repair else torch.zeros_like(V)
    H_nbr = nbr8_mean(H_eff)
    V_nbr = nbr8_mean(V_eff)

    # 1. Spatially varying permeability/diffusivity determined solely by local M and H hardening
    D_S = 0.48 / (1.0 + 0.08 * M)
    D_T = 0.50 * torch.exp(-(8.0 + 30.0 * (H_eff + H_nbr)) * M)
    D_C = 0.58 * torch.exp(-10.5 * M)
    D_V = 0.36 * torch.exp(-9.5 * M)
    D_H = 0.72 * torch.exp(-10.5 * M)
    D_M = torch.full_like(M, 0.005)
    D_W = torch.full_like(W, 0.30)

    # 2. Strictly local cohesive elastic-cortex chemotaxis (senses grad S and grad excess T)
    gxS, gyS = grad_xy(S)
    T_exc = torch.clamp(T - (T_AMBIENT + 0.02), min=0.0)
    gxT, gyT = grad_xy(T_exc)
    body = torch.clamp(C + M, 0.0, 2.0)
    cell_mask = (body > 0.06).to(torch.float64)
    # 1-pixel local halo avoids artificial leading-edge velocity cliff during diagonal motion (100% local 3x3)
    halo_mask = ((cell_mask + nbr8_sum(cell_mask)) > 0.5).to(torch.float64)
    if enable_chemotaxis:
        sens_S = 24.0 * M
        sens_T = (0.5 + 4.5 * torch.clamp(H_eff + H_nbr, 0.0, 0.9)) * (1.0 + 0.5 * torch.clamp(V_eff + V_nbr, 0.0, 1.2)) * M
        gate = torch.clamp((nbr8_mean(C) + C) / 0.30, 0.0, 1.0)
        fx = (sens_S * gxS - sens_T * gxT) * gate
        fy = (sens_S * gyS - sens_T * gyT) * gate
        px = cortex_couple(px + dt * (fx - 0.15 * px), halo_mask, iters=6)
        py = cortex_couple(py + dt * (fy - 0.15 * py), halo_mask, iters=6)
        spd = torch.sqrt(px * px + py * py + 1e-12)
        cap = 0.36
        sc = torch.where(spd > cap, cap / spd, torch.ones_like(spd))
        vx, vy = px * sc, py * sc
    elif random_walk_vel is not None:
        vx = torch.full_like(px, random_walk_vel[0]) * halo_mask
        vy = torch.full_like(py, random_walk_vel[1]) * halo_mask
        px, py = vx, vy
    else:
        vx = torch.zeros_like(px)
        vy = torch.zeros_like(py)
        px, py = vx, vy

    # 3. Exact conservative advection of cell-bound fields + excluded interior solvent T
    if enable_chemotaxis or random_walk_vel is not None:
        C = conservative_advect(C, vx, vy, dt)
        M = conservative_advect(M, vx, vy, dt)
        V = conservative_advect(V, vx, vy, dt)
        H = conservative_advect(H, vx, vy, dt)
        T = conservative_advect(T, vx, vy, dt)

    # 4. Exact conservative finite-volume diffusion
    S = conservative_diffuse(S, D_S, dt)
    T = conservative_diffuse(T, D_T, dt)
    C = conservative_diffuse(C, D_C, dt)
    M = conservative_diffuse(M, D_M, dt)
    V = conservative_diffuse(V, D_V, dt)
    H = conservative_diffuse(H, D_H, dt)
    W = conservative_diffuse(W, D_W, dt)

    # 5. Strictly local stoichiometric mass-conserving reactions
    C_nbr = nbr8_mean(C)
    M_nbr = nbr8_mean(M)
    V_eff = V if enable_valence_repair else torch.zeros_like(V)
    H_eff = H if enable_memory_h else torch.zeros_like(H)
    V_nbr = nbr8_mean(V_eff)
    H_nbr = nbr8_mean(H_eff)

    # 5a. Cooperative Hill-3 autocatalysis S -> C (exact 0 -> 0 abiotic stillness)
    # Midpoint crowding exclusion exp(-2.65 M) keeps the vesicle compact without suffocating C during repair
    if enable_catalyst_regen:
        c3 = C * C * C
        r_C = 1.64 * torch.exp(-2.65 * M) * S * (c3 / (0.32 + c3)) * torch.clamp(1.50 - C, min=0.0)
    else:
        r_C = torch.zeros_like(C)

    # 5b. Interfacial amphiphilic membrane synthesis S -> M strictly at C rim
    rim_signal = torch.clamp(C_nbr - 0.18, min=0.0) * torch.exp(-5.0 * C)
    m_coop = 0.50 + 0.90 * torch.clamp(M_nbr, 0.0, 1.3)
    v_boost = 1.0 + 11.0 * torch.clamp(V_eff + V_nbr, 0.0, 1.4)
    h_boost = 1.0 + 0.50 * torch.clamp(H_eff + H_nbr, 0.0, 0.8)
    if enable_membrane_synth:
        r_M = 2.40 * rim_signal * m_coop * v_boost * h_boost * S * torch.clamp(1.42 - M, min=0.0)
    else:
        r_M = torch.zeros_like(M)

    # 5c. Physical allostatic breach/toxin stress signal S -> V
    toxin_in = C * torch.clamp(T - 0.095, min=0.0) + 0.65 * M * torch.clamp(T - 0.54, min=0.0)
    if enable_valence_repair:
        r_V = 20.0 * toxin_in * S * torch.clamp(0.95 - V, min=0.0)
    else:
        r_V = torch.zeros_like(V)

    tot_S = (r_C + r_M + r_V) * dt
    s_sc = torch.where(tot_S > S, S / (tot_S + 1e-12), torch.ones_like(S))
    dC_p = r_C * dt * s_sc
    dM_p = r_M * dt * s_sc
    dV_p = r_V * dt * s_sc

    S = S - (dC_p + dM_p + dV_p)
    C = C + dC_p
    M = M + dM_p
    V = V + dV_p

    # 5d. Durable internal chemical memory consolidation V -> H (cytoplasmic hormesis / adaptive defense)
    if enable_memory_h and consolidate_h:
        r_H = 0.26 * V * torch.clamp(0.55 - H, min=0.0) * torch.clamp((C + M) / 0.25, 0.0, 1.0)
        dH_p = torch.minimum(r_H * dt, V)
        V = V - dH_p
        H = H + dH_p

    # 5e. Continuous thermodynamic turnover -> conserved waste W
    # Cytoplasmic H shields enclosed interior C & inner M, but hydrolyzes rapidly if exposed to open-ocean T (> 0.16)
    t_exc = torch.clamp(T - (T_AMBIENT + 0.04), min=0.0)
    m_shield = 1.0 / (1.0 + 35.0 * (H_eff + H_nbr))
    c_h_shield = 1.0 / (1.0 + 10.0 * H_eff)
    dC_d = torch.minimum(C, (0.13 + 2.35 * c_h_shield * T) * C * dt)
    dM_d = torch.minimum(M, (0.055 + 0.65 * C + 3.85 * m_shield * t_exc) * M * dt)
    dV_d = torch.minimum(V, 0.22 * V * dt)
    dH_d = torch.minimum(
        H,
        (0.0004 + 6.5 * torch.clamp(T - 0.16, min=0.0) + 0.25 * torch.exp(-6.0 * (C + M))) * H * dt,
    )

    C = C - dC_d
    M = M - dM_d
    V = V - dV_d
    H = H - dH_d
    W = W + dC_d + dM_d + dV_d + dH_d

    # 6. Open-environment boundary exchange (disabled in closed-box mass conservation tests)
    if not closed_box:
        _, _, r2_f = torus_dist2(food_pos[0], food_pos[1])
        patch_f = torch.exp(-r2_f / (2.0 * 4.5 * 4.5))
        s_in = food_strength * patch_f * torch.clamp(1.50 - S, min=0.0) - 0.045 * S
        if env_noise_S is not None:
            s_in = s_in + env_noise_S
        S = torch.clamp(S + dt * s_in, min=0.0)
        W = W * (1.0 - 0.12 * dt)

        bath_open = torch.exp(-12.0 * (C + M))
        T_tgt = torch.full_like(T, T_AMBIENT)
        if tox_pos is not None and tox_strength > 0.0:
            _, _, r2_t = torus_dist2(tox_pos[0], tox_pos[1])
            T_tgt = T_tgt + tox_strength * torch.exp(-r2_t / (2.0 * 4.6 * 4.6))
        if env_noise_T is not None:
            T_tgt = torch.clamp(T_tgt + env_noise_T, min=0.0)
        T = torch.clamp(T + dt * (0.28 * bath_open * (T_tgt - T) - (0.06 + 0.45 * H_eff) * C * T), min=0.0)

    return {"S": S, "T": T, "C": C, "M": M, "V": V, "H": H, "W": W, "px": px, "py": py}


def wound_membrane(st: dict[str, torch.Tensor], angle_deg: float = 0.0, arc_deg: float = 155.0) -> dict[str, torch.Tensor]:
    """Physically excise an angular arc of the self-produced membrane M (conserving M -> W)."""
    cx, cy = circular_centroid(st["C"])
    dx, dy, r2 = torus_dist2(cx, cy)
    r = torch.sqrt(r2)
    theta = torch.atan2(dy, dx) * (180.0 / math.pi)
    diff = (theta - angle_deg + 180.0) % 360.0 - 180.0
    cut = (r >= 1.4) & (r <= 6.2) & (torch.abs(diff) <= arc_deg / 2.0)
    removed = st["M"] * cut.to(torch.float64)
    out = clone_state(st)
    out["M"] = out["M"] - removed
    out["W"] = out["W"] + removed
    return out


def shell_metrics(C: torch.Tensor, M: torch.Tensor, T: torch.Tensor) -> dict[str, float]:
    """Measure topological membrane enclosure, confinement ratio, ring contrast, and T gradient."""
    C_tot = float(C.sum().item())
    M_tot = float(M.sum().item())
    if C_tot < 1e-4:
        return {
            "cx": 0.0,
            "cy": 0.0,
            "C_tot": C_tot,
            "M_tot": M_tot,
            "r_c": 0.0,
            "r_m": 0.0,
            "confinement": 0.0,
            "ring_contrast": 0.0,
            "ring_comp": 0.0,
            "min_sec_M": 0.0,
            "T_in": 0.0,
            "T_out": 0.0,
        }
    cx, cy = circular_centroid(C)
    dx, dy, r2 = torus_dist2(cx, cy)
    r = torch.sqrt(r2)
    r_c = float((C * r).sum().item() / (C_tot + 1e-9))
    r_m = float((M * r).sum().item() / (M_tot + 1e-9)) if M_tot > 1e-5 else 0.0

    r_in = max(1.4, r_m - 1.3)
    r_out = max(r_in + 2.4, r_m + 1.6)
    core_mask = r <= r_in
    ring_mask = (r > r_in) & (r <= r_out)
    ext_mask = r > (r_out + 1.8)

    C_core = float(C[core_mask].mean().item()) if core_mask.any() else 0.0
    C_ext = float(C[ext_mask].mean().item()) if ext_mask.any() else 0.0
    M_core = float(M[core_mask].mean().item()) if core_mask.any() else 0.0
    M_ring = float(M[ring_mask].mean().item()) if ring_mask.any() else 0.0
    M_ext = float(M[ext_mask].mean().item()) if ext_mask.any() else 0.0
    T_in = float(T[core_mask].mean().item()) if core_mask.any() else 0.0
    T_out = float(T[ext_mask].mean().item()) if ext_mask.any() else 0.0

    theta = torch.atan2(dy, dx)
    sec_max = []
    for k in range(12):
        lo = -math.pi + k * (2.0 * math.pi / 12.0)
        hi = lo + (2.0 * math.pi / 12.0)
        smask = ring_mask & (theta >= lo) & (theta < hi)
        sec_max.append(float(M[smask].max().item()) if smask.any() else 0.0)
    return {
        "cx": cx,
        "cy": cy,
        "C_tot": C_tot,
        "M_tot": M_tot,
        "r_c": r_c,
        "r_m": r_m,
        "confinement": C_core / (C_ext + 1e-6),
        "ring_contrast": M_ring / (max(M_core, M_ext) + 1e-6),
        "ring_comp": sum(1 for v in sec_max if v >= 0.30) / 12.0,
        "min_sec_M": min(sec_max),
        "T_in": T_in,
        "T_out": T_out,
    }
