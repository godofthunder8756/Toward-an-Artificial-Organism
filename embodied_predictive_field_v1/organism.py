"""Standalone embodied general-purpose predictive-field autopoietic protocell (`embodied_predictive_field_v1`).

Zero `.backward()`, zero `nn.Module`, zero external labels, zero `vtgt`, zero `bath_open` / `c_scav`,
and zero hardcoded cue-to-meaning slots. All 19 intracellular fields (including 6 non-negative opponent
predictive weight pairs `W_p[0..5], W_n[0..5]` encoding the 6D symmetric local biochemical basis
`[q0, q1, q2, q0*q1, q0*q2, q1*q2]`, `W_eff`, `Pi_1, Pi_2`, and `A_M, A_S`) diffuse inside the
self-producing membrane (`D_C = 0.62*exp(-10.5*M)`) and pay explicit local precursor (`S -> W`) on
every plastic update.
"""
from __future__ import annotations

import hashlib
import math
import torch
import torch.nn.functional as F

from .ecologies import T_AMB, checkpoint_times, ecology_env, family_metadata
from .topology import flood_fill_enclosure

GRID_N: int = 40
L_PHYS: float = 40.0
DT: float = 0.06
REAFF_ALPHA: float = 2.6
COG_UPDATE_COST_K: float = 0.015
CORRUPT_POLE_GAIN: float = 2.2

ALL_MODES: tuple[str, ...] = (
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

HELDOUT_MODES: tuple[str, ...] = (
    "full_predictive",
    "oracle",
    "linear_only_field",
    "hebbian_no_pred_error",
    "no_second_order_pi",
    "plasticity_only_frozen",
)

ALWAYS_FAIL_MODES: tuple[str, ...] = (
    "no_efference",
    "plasticity_only_frozen",
    "symbolic_4bit_with_eff",
    "fixed_reflex",
)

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
    return torch.clamp(u + dt * (div_x + div_y), min=0.0)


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


def centroid_phys(C: torch.Tensor) -> tuple[float, float]:
    xs, ys, _ = grid_xy(int(C.shape[0]), L_PHYS)
    tot = float(C.sum().item())
    if tot < 1e-12:
        return L_PHYS / 2.0, L_PHYS / 2.0
    return float((C * xs).sum().item() / tot), float((C * ys).sum().item() / tot)


def state_tensor_sha256(st: dict[str, torch.Tensor]) -> dict[str, str]:
    out: dict[str, str] = {}
    for k in STATE_KEYS:
        arr = st[k].detach().cpu().contiguous().to(torch.float64).numpy()
        out[k] = hashlib.sha256(arr.tobytes()).hexdigest()
    return out


def make_initial_state(cx: float = 11.0, cy: float = 20.0) -> dict[str, torch.Tensor]:
    xs, ys, _ = grid_xy(GRID_N, L_PHYS)
    r2 = (xs - cx) ** 2 + (ys - cy) ** 2
    r = torch.sqrt(r2)
    z = torch.zeros((GRID_N, GRID_N), dtype=torch.float64)
    inside = 1.0 / (1.0 + torch.exp((r - 2.40) / 0.28))
    # 19 strictly non-negative membrane-enclosed intracellular fields (`D_C = 0.62*exp(-10.5*M)`):
    # 0:C_init, 1:C_new, 2:W_eff,
    # 3..8:  W_p[0..5] (positive opponent concentrations for 6D basis [q0, q1, q2, q01, q02, q12]),
    # 9..14: W_n[0..5] (negative opponent concentrations; signed w_j = W_p[j] - W_n[j]),
    # 15:Pi_1, 16:Pi_2, 17:A_M, 18:A_S
    fields = [1.25 * inside, z.clone(), 0.05 * inside]
    for _ in range(12):
        fields.append(0.05 * inside)
    fields.extend([0.50 * inside, 0.50 * inside, 0.02 * inside, 0.65 * inside])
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
        "intra": torch.stack(fields, dim=0),
    }


def bipolar_plume(
    xs: torch.Tensor, ys: torch.Tensor, pos_p: tuple[float, float], pos_n: tuple[float, float], sigma: float
) -> torch.Tensor:
    gp = torch.exp(-((xs - pos_p[0]) ** 2 + (ys - pos_p[1]) ** 2) / (2.0 * sigma * sigma))
    gn = torch.exp(-((xs - pos_n[0]) ** 2 + (ys - pos_n[1]) ** 2) / (2.0 * sigma * sigma))
    return gp - gn


def basis_phi(q0: torch.Tensor, q1: torch.Tensor, q2: torch.Tensor) -> torch.Tensor:
    """Permutation-symmetric 6D local biochemical basis (3 monomers + 3 heterodimers)."""
    return torch.stack([q0, q1, q2, q0 * q1, q0 * q2, q1 * q2], dim=0)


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
    return_diag: bool = False,
) -> dict[str, torch.Tensor] | tuple[dict[str, torch.Tensor], dict[str, float]]:
    if mode not in ALL_MODES:
        raise ValueError(f"Unknown mode: {mode}")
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
    body = torch.clamp(C + M, 0.0, 2.0)
    halo_mask = (blur_local((body > 0.06).to(torch.float64), k_rim) > 0.04).to(torch.float64)

    cp_read = torch.clamp(C / 0.35, 0.0, 1.0)
    cp_den = blur_local(cp_read, k_disk) + 1e-6
    cog_l = blur_batch(intra[2:19] * cp_read[None], k_disk) / cp_den[None]
    weff_l = cog_l[0]
    wp_signed_l = cog_l[1:7] - cog_l[7:13]
    pi1_l, pi2_l, aM_l, aS_l = cog_l[13], cog_l[14], cog_l[15], cog_l[16]

    q_specs = env.get("q_specs")
    q_unif = env.get("q_uniform")
    q_loc_list = []
    gxp_list, gyp_list, gxn_list, gyn_list = [], [], [], []
    z_grid = torch.zeros((GRID_N, GRID_N), dtype=torch.float64)
    for k in range(3):
        if q_unif is not None and q_unif[k] is not None:
            qv = torch.full((GRID_N, GRID_N), float(q_unif[k]), dtype=torch.float64)
            q_loc_list.append(qv)
            gxp_list.append(z_grid)
            gyp_list.append(z_grid)
            gxn_list.append(z_grid)
            gyn_list.append(z_grid)
        else:
            p_p, p_n = q_specs[k]
            gp_nav = torch.exp(-((xs - p_p[0]) ** 2 + (ys - p_p[1]) ** 2) / (2.0 * 14.0 * 14.0))
            gn_nav = torch.exp(-((xs - p_n[0]) ** 2 + (ys - p_n[1]) ** 2) / (2.0 * 14.0 * 14.0))
            q_loc = bipolar_plume(xs, ys, p_p, p_n, 5.8)
            gxp, gyp = grad_xy(gp_nav, dx)
            gxn, gyn = grad_xy(gn_nav, dx)
            q_loc_list.append(q_loc)
            gxp_list.append(gxp)
            gyp_list.append(gyp)
            gxn_list.append(gxn)
            gyn_list.append(gyn)
    q_true = tuple(q_loc_list)
    gp_true = (tuple(gxp_list), tuple(gyp_list), tuple(gxn_list), tuple(gyn_list))

    cor = env["corrupt"]

    def _corrupt_ch(q_t, gp_t):
        qc = tuple(torch.clamp(-0.75 * q_t[k] - 0.65 * q_t[(k + 1) % 3], -1.0, 1.0) for k in range(3))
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

    gxS, gyS = grad_xy(S, dx)
    gxT_s, gyT_s = grad_xy(torch.clamp(T - (T_AMB + 0.06), min=0.0), dx)

    spd_p = torch.sqrt(px * px + py * py + 1e-12)
    sc_p = torch.where(spd_p > 0.34, 0.34 / spd_p, torch.ones_like(spd_p))
    vx_p, vy_p = px * sc_p, py * sc_p
    rx_r = gxT_s + REAFF_ALPHA * vx_p
    ry_r = gyT_s + REAFF_ALPHA * vy_p

    if mode in ("oracle", "symbolic_4bit_with_eff"):
        eff_g = torch.full_like(W_eff, REAFF_ALPHA)
    elif mode in ("no_efference", "fixed_reflex"):
        eff_g = torch.zeros_like(W_eff)
    else:
        eff_g = weff_l
    rx_s = rx_r - eff_g * vx_p
    ry_s = ry_r - eff_g * vy_p

    p1_3 = pi1_l ** 3 + 1e-8
    p2_3 = pi2_l ** 3 + 1e-8
    w1_int = p1_3 / (p1_3 + p2_3)
    w2_int = 1.0 - w1_int
    if mode == "oracle":
        w1_mot = torch.zeros_like(pi1_l) if cor == "1" else torch.ones_like(pi1_l)
        w2_mot = 1.0 - w1_mot
    elif mode in ("no_second_order_pi", "fixed_reflex", "symbolic_4bit_with_eff"):
        w1_mot = torch.full_like(pi1_l, 0.5)
        w2_mot = torch.full_like(pi1_l, 0.5)
    else:
        w1_mot, w2_mot = w1_int, w2_int

    t_fork = int(env["t_fork"])
    if mode == "oracle":
        ow = env["oracle_w"] if t >= t_fork else [0.0] * 6
        w_use = torch.stack([torch.full((GRID_N, GRID_N), 1.05 * float(v), dtype=torch.float64) for v in ow], dim=0)
    elif mode in ("fixed_reflex", "symbolic_4bit_with_eff"):
        w_use = torch.zeros_like(wp_signed_l)
    elif mode == "linear_only_field":
        w_eff_s = torch.sign(wp_signed_l) * torch.clamp(torch.abs(wp_signed_l) - 0.16, min=0.0)
        w_use = torch.clamp(4.0 * w_eff_s, -1.2, 1.2)
        w_use[3:6] = 0.0
    else:
        w_eff_s = torch.sign(wp_signed_l) * torch.clamp(torch.abs(wp_signed_l) - 0.16, min=0.0)
        w_use = torch.clamp(4.0 * w_eff_s, -1.2, 1.2)

    def _chan_grad(q_ch, gp_ch):
        gxp, gyp, gxn, gyn = gp_ch
        dvs = (
            torch.clamp(w_use[0] + w_use[3] * q_ch[1] + w_use[4] * q_ch[2], -1.2, 1.2),
            torch.clamp(w_use[1] + w_use[3] * q_ch[0] + w_use[5] * q_ch[2], -1.2, 1.2),
            torch.clamp(w_use[2] + w_use[4] * q_ch[0] + w_use[5] * q_ch[1], -1.2, 1.2),
        )
        gx_v = torch.zeros((GRID_N, GRID_N), dtype=torch.float64)
        gy_v = torch.zeros((GRID_N, GRID_N), dtype=torch.float64)
        for k in range(3):
            dp = torch.clamp(dvs[k], min=0.0)
            dn = torch.clamp(-dvs[k], min=0.0)
            gx_v = gx_v + dp * gxp[k] + dn * gxn[k]
            gy_v = gy_v + dp * gyp[k] + dn * gyn[k]
        return gx_v, gy_v

    gxV1, gyV1 = _chan_grad(q_1, gp_1)
    gxV2, gyV2 = _chan_grad(q_2, gp_2)
    gxQ_f = w1_mot * gxV1 + w2_mot * gxV2
    gyQ_f = w1_mot * gyV1 + w2_mot * gyV2

    if mode in ("fixed_reflex", "symbolic_4bit_with_eff"):
        def_pri = torch.zeros_like(aM_l)
    else:
        aM_b = cortex_couple(aM_l, halo_mask, k_disk, iters=12)
        aS_b = cortex_couple(aS_l, halo_mask, k_disk, iters=12)
        def_pri = torch.clamp((aM_b - 0.22) / (aM_b + 0.55 * aS_b + 0.12), 0.0, 1.0)
    cue_w = 1.0 - def_pri
    forage_w = 1.0 - 0.72 * def_pri
    evade_w = 12.0 + 95.0 * def_pri

    s_fuel = torch.clamp(S / 0.15, 0.0, 1.0)
    gate = torch.clamp((blur_local(C, k_rim) + C) / 0.30, 0.0, 1.0)
    if mode == "fixed_reflex":
        fx_c = (36.0 * gxS - 12.0 * rx_s) * M * s_fuel * gate
        fy_c = (36.0 * gyS - 12.0 * ry_s) * M * s_fuel * gate
    elif mode == "symbolic_4bit_with_eff":
        fx_c = (3.4 * torch.sign(gxS) - 12.0 * rx_s) * M * s_fuel * gate
        fy_c = (3.4 * torch.sign(gyS) - 12.0 * ry_s) * M * s_fuel * gate
    else:
        fx_c = (forage_w * 36.0 * gxS + cue_w * 54.0 * gxQ_f - evade_w * rx_s) * M * s_fuel * gate
        fy_c = (forage_w * 36.0 * gyS + cue_w * 54.0 * gyQ_f - evade_w * ry_s) * M * s_fuel * gate

    px = cortex_couple(px + dt * (fx_c - 0.38 * px), halo_mask, k_disk, iters=10)
    py = cortex_couple(py + dt * (fy_c - 0.38 * py), halo_mask, k_disk, iters=10)
    spd = torch.sqrt(px * px + py * py + 1e-12)
    sc = torch.where(spd > 0.34, 0.34 / spd, torch.ones_like(spd))
    vx, vy = px * sc, py * sc

    mot_dem = (0.08 * (vx * vx + vy * vy) + 0.002 * (spd > 1e-4).to(torch.float64)) * body * dt
    mot_paid = torch.minimum(S, mot_dem)
    fr = torch.where(mot_dem > 1e-12, mot_paid / (mot_dem + 1e-12), torch.ones_like(mot_dem))
    vx, vy = vx * fr, vy * fr
    S = S - mot_paid
    W = W + mot_paid

    st_a = advect_tvd_strang_batch(
        torch.cat([intra, Mi[None], Mn[None], V[None], H[None], T[None]], dim=0),
        vx, vy, dt, dx,
    )
    intra = st_a[:19]
    Mi, Mn, V, H, T = st_a[19], st_a[20], st_a[21], st_a[22], st_a[23]

    C = intra[0] + intra[1]
    M = Mi + Mn
    H_nbr = blur_local(H, k_rim)
    D_S = 0.52 / (1.0 + 0.08 * M)
    D_T = 0.72 * torch.exp(-(9.5 + 24.0 * (H + H_nbr)) * M)
    D_C = 0.62 * torch.exp(-10.5 * M)
    intra = diffuse_neumann_batch(intra, D_C[None].expand(19, -1, -1), dt, dx)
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
    tw = env["tw"]
    T[0, :] = tw[0]
    T[-1, :] = tw[1]
    T[:, 0] = tw[2]
    T[:, -1] = tw[3]
    W[0, :] = 0.0
    W[-1, :] = 0.0
    W[:, 0] = 0.0
    W[:, -1] = 0.0

    Ci, Cn, W_eff = intra[0], intra[1], intra[2]
    W_p = intra[3:9]
    W_n = intra[9:15]
    Pi_1, Pi_2, A_M, A_S = intra[15], intra[16], intra[17], intra[18]
    C = Ci + Cn
    M = Mi + Mn
    C_nbr = blur_local(C, k_rim)
    M_nbr = blur_local(M, k_rim)
    T_ct = torch.maximum(T, blur_local(T, k_rim))
    V_nbr = blur_local(V, k_rim)
    H_nbr = blur_local(H, k_rim)
    k_disk_norm = float(k_disk.sum().item())
    V_disk = blur_local(V, k_disk) / k_disk_norm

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
    ts_disk = blur_local(t_sm, k_disk) / k_disk_norm

    dA_M = cp * (156.0 * torch.clamp(ts_disk + 0.6 * V_disk - 0.0215, min=0.0) * (1.2 - A_M) - 0.04 * A_M) * dt
    dA_S = cp * (1.2 * torch.clamp(0.95 - S, min=0.0) * (1.2 - A_S) - 0.35 * S * A_S) * dt
    dW_eff = torch.zeros_like(W_eff)
    dW_p = torch.zeros_like(W_p)
    dW_n = torch.zeros_like(W_n)
    dPi_1 = torch.zeros_like(Pi_1)
    dPi_2 = torch.zeros_like(Pi_2)

    non_plastic = ("plasticity_only_frozen", "oracle", "fixed_reflex", "symbolic_4bit_with_eff")
    if mode not in non_plastic:
        v2 = vx_p * vx_p + vy_p * vy_p
        re = (rx_s * vx_p + ry_s * vy_p) / (v2 + 1e-4)
        dW_eff = 2.5 * cp * torch.clamp(re, -2.0, 2.0) * (v2 > 1e-6).to(torch.float64) * dt

        sf = torch.clamp((S - 0.65) / 0.28, 0.0, 1.0) * torch.exp(-10.0 * (ts_disk + V_disk))
        hm = torch.clamp(
            torch.clamp(0.58 - S, min=0.0) / 0.25 + torch.clamp(ts_disk + 2.5 * V_disk - 0.015, min=0.0) / 0.05,
            0.0, 1.0,
        )
        v_real = torch.clamp(sf - hm, -1.0, 1.0)
        v_active = (torch.abs(v_real) > 0.18).to(torch.float64)

        phi1 = basis_phi(*q_1)
        phi2 = basis_phi(*q_2)
        if mode == "linear_only_field":
            phi1[3:6] = 0.0
            phi2[3:6] = 0.0

        W_signed = W_p - W_n
        vh1 = torch.clamp((W_signed * phi1).sum(dim=0), -1.2, 1.2)
        vh2 = torch.clamp((W_signed * phi2).sum(dim=0), -1.2, 1.2)
        w_norm = torch.sqrt((W_signed * W_signed).sum(dim=0) + 1e-8)
        w_conf = torch.clamp(w_norm - 0.25, 0.0, 1.0)

        e1_sq = (v_real - vh1) ** 2
        e2_sq = (v_real - vh2) ** 2
        e_adv = e2_sq - e1_sq
        dPi_1 = cp * w_conf * v_active * (
            7.5 * torch.tanh(10.0 * e_adv) * (1.0 - Pi_1) * (e_adv > 0.03).to(torch.float64)
            - 12.0 * torch.tanh(10.0 * (-e_adv)) * Pi_1 * (e_adv < -0.03).to(torch.float64)
        ) * dt
        dPi_2 = cp * w_conf * v_active * (
            7.5 * torch.tanh(10.0 * (-e_adv)) * (1.0 - Pi_2) * (e_adv < -0.03).to(torch.float64)
            - 12.0 * torch.tanh(10.0 * e_adv) * Pi_2 * (e_adv > 0.03).to(torch.float64)
        ) * dt

        if mode == "no_second_order_pi":
            w1_p = torch.full_like(pi1_l, 0.5)
            w2_p = torch.full_like(pi1_l, 0.5)
        else:
            w1_p, w2_p = w1_int, w2_int
        phi_f = w1_p[None] * phi1 + w2_p[None] * phi2
        v_hat = torch.clamp((W_signed * phi_f).sum(dim=0), -1.2, 1.2)

        if mode == "hebbian_no_pred_error":
            drv = 0.14 * v_real[None] * phi_f
        else:
            err = v_real - v_hat
            surp_gain = 1.0 + 5.5 * torch.clamp(torch.abs(err) - 1.05, min=0.0)
            drv = 0.85 * surp_gain[None] * err[None] * phi_f

        dp = torch.clamp(drv, min=0.0)
        dn = torch.clamp(-drv, min=0.0)
        dW_p = cp[None] * v_active[None] * (dp * (1.20 - W_p) - dn * W_p - 0.002 * W_p) * dt
        dW_n = cp[None] * v_active[None] * (dn * (1.20 - W_n) - dp * W_n - 0.002 * W_n) * dt

    cog_dem = COG_UPDATE_COST_K * (
        torch.abs(dA_M) + torch.abs(dA_S) + torch.abs(dW_eff)
        + torch.abs(dPi_1) + torch.abs(dPi_2)
        + torch.abs(dW_p).sum(dim=0) + torch.abs(dW_n).sum(dim=0)
    )
    cog_paid = torch.minimum(S, cog_dem)
    c_fr = torch.where(cog_dem > 1e-15, cog_paid / (cog_dem + 1e-15), torch.ones_like(cog_dem))
    S = S - cog_paid
    W = W + cog_paid

    A_M = torch.clamp(A_M + c_fr * dA_M - do * A_M, 0.0, 1.2)
    A_S = torch.clamp(A_S + c_fr * dA_S - do * A_S, 0.0, 1.2)
    W_eff = torch.clamp(W_eff + c_fr * dW_eff - (0.0015 + 0.50 * torch.exp(-5.0 * (C + M))) * W_eff * dt, 0.0, 4.5)
    W_p = torch.clamp(W_p + c_fr[None] * dW_p - do_mem[None] * W_p, 0.0, 1.25)
    W_n = torch.clamp(W_n + c_fr[None] * dW_n - do_mem[None] * W_n, 0.0, 1.25)
    Pi_1 = torch.clamp(Pi_1 + c_fr * dPi_1 - 0.001 * (Pi_1 - 0.5) * dt - do_mem * Pi_1, 0.02, 1.0)
    Pi_2 = torch.clamp(Pi_2 + c_fr * dPi_2 - 0.001 * (Pi_2 - 0.5) * dt - do_mem * Pi_2, 0.02, 1.0)

    s_pos, d_pos = env["s_pos"], env["d_pos"]
    p_s = float(env["s_amp"]) * torch.exp(-((xs - s_pos[0]) ** 2 + (ys - s_pos[1]) ** 2) / (2.0 * 4.8 * 4.8))
    p_d = float(env["d_amp"]) * torch.exp(-((xs - d_pos[0]) ** 2 + (ys - d_pos[1]) ** 2) / (2.0 * 4.8 * 4.8))
    S = torch.clamp(S + dt * (torch.maximum(p_s, p_d) * torch.clamp(1.50 - S, min=0.0) - 0.045 * S), min=0.0)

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
        "intra": torch.cat([Ci[None], Cn[None], W_eff[None], W_p, W_n, Pi_1[None], Pi_2[None], A_M[None], A_S[None]], dim=0),
    }
    if not return_diag:
        return nxt
    return nxt, {"cog_S_paid": float(cog_paid.sum().item())}


def evaluate_trial_pass(rec: dict[str, object]) -> bool:
    g = VIABILITY_GATE
    cps = rec["checkpoints"]
    min_e25 = min(float(cp["encl_25"]) for cp in cps)
    return (
        float(rec["C_final"]) >= g["min_C_final"]
        and float(rec["M_final"]) >= g["min_M_final"]
        and min_e25 >= g["min_cp_encl_25"]
        and float(rec["final_encl_30"]) >= g["min_final_encl_30"]
        and float(rec["final_T_in"]) <= g["max_final_T_in"]
        and float(rec["M_init_retention"]) < g["max_M_init_retention"]
        and float(rec["M_new_share_of_final"]) >= g["min_M_new_share_of_final"]
    )


def run_trial(family: str, mode: str, seed: int) -> dict[str, object]:
    torch.set_num_threads(1)
    k_rim = make_gaussian_kernel(L_PHYS / GRID_N)
    k_disk = make_disk_kernel(2.2, L_PHYS / GRID_N)
    xs, ys, _ = grid_xy(GRID_N, L_PHYS)
    meta = family_metadata(family, seed)
    t_fork = int(meta["t_fork"])
    t_end = int(meta["t_end"])
    cp_set = set(checkpoint_times(family))

    st = make_initial_state(11.0, 20.0)
    m_init_0 = float(st["M_init"].sum().item())
    cps: list[dict[str, float | int]] = []
    cog_paid_total = 0.0
    w_at_fork = [0.0] * 6
    pi_at_fork = [0.5, 0.5]

    for t in range(1, t_end + 1):
        env = ecology_env(meta, t)
        st, dg = step_organism(st, env=env, mode=mode, t=t, k_rim=k_rim, k_disk=k_disk, xs=xs, ys=ys, return_diag=True)
        cog_paid_total += float(dg["cog_S_paid"])
        if t == t_fork:
            C_f = st["intra"][0] + st["intra"][1]
            cw_f = C_f / (C_f.sum() + 1e-8)
            w_at_fork = [float(((st["intra"][3 + j] - st["intra"][9 + j]) * cw_f).sum().item()) for j in range(6)]
            pi_at_fork = [float((st["intra"][15] * cw_f).sum().item()), float((st["intra"][16] * cw_f).sum().item())]
        if t in cp_set:
            C = st["intra"][0] + st["intra"][1]
            M = st["M_init"] + st["M_new"]
            ff25 = flood_fill_enclosure(C, M, st["T"], tau=0.25)
            cps.append({"t": int(t), "C": float(C.sum().item()), "encl_25": float(ff25["enclosed_C_frac"])})

    C = st["intra"][0] + st["intra"][1]
    M = st["M_init"] + st["M_new"]
    ff30 = flood_fill_enclosure(C, M, st["T"], tau=0.30)
    cw = C / (C.sum() + 1e-8)
    m_tot = float(M.sum().item())
    m_init_ret = float(st["M_init"].sum().item()) / max(1e-12, m_init_0)
    m_new_share = float(st["M_new"].sum().item()) / max(1e-12, m_tot) if m_tot > 1e-12 else 0.0
    w_final = [float(((st["intra"][3 + j] - st["intra"][9 + j]) * cw).sum().item()) for j in range(6)]
    p1 = float((st["intra"][15] * cw).sum().item())
    p2 = float((st["intra"][16] * cw).sum().item())
    weff = float((st["intra"][2] * cw).sum().item())
    t_idx = int(meta["target_w_idx"])
    t_sgn = float(meta["target_w_sign"])
    f_cor = meta["final_corrupt_ch"]
    if f_cor == "1":
        pi_bad, pi_good = p1, p2
    elif f_cor == "2":
        pi_bad, pi_good = p2, p1
    else:
        pi_bad, pi_good = min(p1, p2), max(p1, p2)

    rec: dict[str, object] = {
        "family": family,
        "mode": mode,
        "seed": int(seed),
        "t_fork": t_fork,
        "t_end": t_end,
        "C_final": float(C.sum().item()),
        "M_final": m_tot,
        "M_init_retention": m_init_ret,
        "M_new_share_of_final": m_new_share,
        "cog_update_S_paid_total": cog_paid_total,
        "min_cp_encl_25": min(float(cp["encl_25"]) for cp in cps),
        "final_encl_30": float(ff30["enclosed_C_frac"]),
        "final_T_in": float(ff30["T_in"]),
        "final_W_eff": weff,
        "fork_target_w_signed": t_sgn * w_at_fork[t_idx],
        "final_target_w_signed": t_sgn * w_final[t_idx],
        "fork_weights": w_at_fork,
        "final_weights": w_final,
        "fork_Pi": pi_at_fork,
        "final_Pi_bad": pi_bad,
        "final_Pi_good": pi_good,
        "final_state_sha256": state_tensor_sha256(st),
        "checkpoints": cps,
    }
    rec["passed"] = evaluate_trial_pass(rec)
    return rec
