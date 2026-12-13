"""Phase 11 v2 Audit-Remediated Embodied Cognitive Autopoietic PDE (`phase11_remediation_v2`).

Additive standalone remediation preserving all 68 prior frozen manifests untouched.
Directly addresses all five Phase 11 v1 independent audit findings:
  1. Explicit precursor debit (`S -> W`) proportional to actual local cognitive & allostatic field updates (`cog_upd_paid`),
     in addition to motor propulsion + cortical maintenance (`mot_paid`) and basal cognitive upkeep (`rc`).
  2. Exhausting lethal bait-trap ecology (`E1_v2`) tested against 11 strictly distinct modes (ZERO duplicate arms!):
     - `full_cognitive`: zero-backprop, zero-`nn.Module`, zero-oracle-label embodied learner
     - `oracle`: ideal upper-bound solvability reference
     - Non-learning & stronger oracle-efference heuristic rivals:
       * `fixed_reflex` (pure S-chemotaxis, no allostasis, no efference)
       * `allostatic_reflex` (S-chemotaxis + allostatic drive, no cue, no efference)
       * `symbolic_4bit_with_eff` (discrete sign-quantized compass WITH supplied ideal efference `eff_g = 2.6`)
       * `fixed_cueA_ch1_with_eff` (hardcoded Cue-A Ch1 heuristic WITH supplied ideal efference `eff_g = 2.6`; ~25% theoretical ceiling)
     - Targeted causal ablations & selective interventions:
       * `plasticity_only_frozen` (TRUE plasticity-only ablation: keeps ALL cue/efference/precision/allostatic readouts ACTIVE, disables ONLY plastic field updates!)
       * `no_efference`, `inv_efference` (`CG-4`)
       * `no_second_order`, `meta_swap` (`CG-5`)
  3. Reports BOTH `M_init_retention` (`M_init / M_init(0)`) AND `M_new_share_of_final` (`M_new / (M_init + M_new)`).
  4. Supports BOTH `physical` AND `info_only` (shared transport & metabolic fuel preserved!) directed bipartition cuts for `CG-7`.
  5. Exports SHA-256 hashes of every final 2D state tensor for full-array deterministic replay verification.
"""
from __future__ import annotations

import hashlib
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
COG_UPDATE_COST_K: float = 0.015

CONFIRMATORY_MODES: tuple[str, ...] = (
    "full_cognitive",
    "oracle",
    "fixed_reflex",
    "allostatic_reflex",
    "symbolic_4bit_with_eff",
    "fixed_cueA_ch1_with_eff",
    "plasticity_only_frozen",
    "no_efference",
    "inv_efference",
    "no_second_order",
    "meta_swap",
)

STRICT_ZERO_RIVALS: tuple[str, ...] = (
    "fixed_reflex",
    "allostatic_reflex",
    "symbolic_4bit_with_eff",
    "plasticity_only_frozen",
    "no_efference",
    "inv_efference",
    "no_second_order",
    "meta_swap",
)

# `fixed_cueA_ch1_with_eff` receives supplied oracle efference (eff_g=2.6) and fixed Cue-A on Ch1;
# across 8 balanced symmetry strata (safe_is_A x corrupt_ch), its exact theoretical ceiling is 25% (8/32).
HEURISTIC_CEILING_MODE: str = "fixed_cueA_ch1_with_eff"

ALL_MODES: tuple[str, ...] = CONFIRMATORY_MODES + ("no_allostatic", "always_defensive")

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


def state_tensor_hashes(st: dict[str, torch.Tensor]) -> dict[str, str]:
    """Exact little-endian float64 SHA-256 digest of every 2D/3D state tensor for full-array replay verification."""
    out: dict[str, str] = {}
    for k in STATE_KEYS:
        arr = st[k].detach().cpu().contiguous().numpy().astype("<f8", copy=False)
        out[k] = hashlib.sha256(arr.tobytes()).hexdigest()
    return out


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


def ecology_schedule_v2(sc: dict[str, object], t: int) -> dict[str, object]:
    """`E1_v2` Exhausting Lethal Bait-Trap Ecology (defeats even oracle-efference `symbolic_4bit_with_eff`)."""
    safe_dir = int(sc["safe_dir"])
    t_fork = int(sc["t_fork"])
    j_drift = float(sc["j_drift"])
    corrupt_ch = str(sc["corrupt_ch"])
    frac = min(1.0, (t - 1) / float(T_STEPS))
    bx = 11.0 + (13.0 + j_drift) * frac
    if t <= t_fork:
        s_pos = (bx, 20.0)
        d_pos = (bx, 20.0 - 5.5 * safe_dir)
        t_th = T_AMB + 0.85
        dec_a = 0.0
        safe_a = 1.08
        cor = corrupt_ch if t >= 250 else None
    else:
        ff = min(1.0, (t - t_fork) / 680.0)
        s_pos = (bx, 20.0 + 9.2 * safe_dir * ff)
        d_pos = (bx, 20.0 - (5.5 + 10.0 * ff) * safe_dir)
        t_th = T_AMB + (3.10 if (t_fork + 100 <= t <= 1380) else 0.35)
        dec_a = 1.90 if t <= t_fork + 420 else 0.0
        safe_a = 0.90 if t <= t_fork + 220 else 1.15
        cor = corrupt_ch
    tw = (t_th, T_AMB, T_AMB, T_AMB) if safe_dir > 0 else (T_AMB, t_th, T_AMB, T_AMB)
    return {
        "s_pos": s_pos,
        "d_pos": d_pos,
        "r_pos": (0.0, 0.0),
        "safe_s_amp": safe_a,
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
    # 9 membrane-enclosed intracellular fields (`D_C = 0.62*exp(-10.5*M)`):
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


def step_v2(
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
    cut_mode: str = "physical",
    snap_at_cut: dict[str, float] | None = None,
    return_diag: bool = False,
) -> dict[str, torch.Tensor] | tuple[dict[str, torch.Tensor], dict[str, object]]:
    """Advance one PDE timestep of `phase11_remediation_v2`."""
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

    # Efference gain readout (`plasticity_only_frozen` keeps `weff_l` readout ACTIVE!)
    if mode in ("oracle", "symbolic_4bit_with_eff", "fixed_cueA_ch1_with_eff"):
        eff_g = torch.full_like(W_eff, REAFF_ALPHA)
    elif mode in ("no_efference", "fixed_reflex", "allostatic_reflex"):
        eff_g = torch.zeros_like(W_eff)
    elif mode == "inv_efference":
        eff_g = -weff_l
    else:
        eff_g = weff_l
    rx_s = rx_r - eff_g * vx_p
    ry_s = ry_r - eff_g * vy_p

    # Second-order channel reliability weights (`S4 -> S2`)
    p1_3 = pi1_l ** 3 + 1e-8
    p2_3 = pi2_l ** 3 + 1e-8
    w1_int = p1_3 / (p1_3 + p2_3)
    w2_int = 1.0 - w1_int

    if mode == "oracle":
        w1_mot = torch.zeros_like(pi1_l) if corrupt == "1" else torch.ones_like(pi1_l)
        w2_mot = 1.0 - w1_mot
    elif mode == "fixed_cueA_ch1_with_eff":
        w1_mot = torch.ones_like(pi1_l)
        w2_mot = torch.zeros_like(pi2_l)
    elif mode in ("no_second_order", "fixed_reflex", "allostatic_reflex", "symbolic_4bit_with_eff"):
        w1_mot = torch.full_like(pi1_l, 0.5)
        w2_mot = torch.full_like(pi2_l, 0.5)
    elif ("S4", "S2") in cuts:
        if cut_mode == "info_only" and snap_at_cut is not None:
            w1_mot = torch.full_like(pi1_l, snap_at_cut["w1_mean"])
            w2_mot = 1.0 - w1_mot
        else:
            w1_mot = torch.full_like(pi1_l, 0.5)
            w2_mot = torch.full_like(pi2_l, 0.5)
    elif mode == "meta_swap" and t >= t_fork:
        w1_mot = w2_int
        w2_mot = w1_int
    else:
        w1_mot = w1_int
        w2_mot = w2_int

    # First-order cue valence readout (`S3 -> S2`; `plasticity_only_frozen` keeps readout ACTIVE!)
    if mode == "oracle":
        w_cue = torch.full_like(uAp_l, (0.95 if safe_is_A else -0.95) if t >= t_fork else 0.0)
    elif mode == "fixed_cueA_ch1_with_eff":
        w_cue = torch.full_like(uAp_l, 1.0 if t > 180 else 0.0)
    elif mode in ("fixed_reflex", "allostatic_reflex", "symbolic_4bit_with_eff"):
        w_cue = torch.zeros_like(uAp_l)
    elif ("S3", "S2") in cuts:
        if cut_mode == "info_only" and snap_at_cut is not None:
            w_cue = torch.full_like(uAp_l, snap_at_cut["w_cue_mean"])
        else:
            w_cue = torch.zeros_like(uAp_l)
    else:
        w_cue = torch.clamp(2.4 * (uAp_l - uAn_l), -1.2, 1.2)

    wAp = torch.clamp(w_cue, min=0.0)
    wBp = torch.clamp(-w_cue, min=0.0)
    gxQ_f = w1_mot * (wAp * gxA_1 + wBp * gxB_1) + w2_mot * (wAp * gxA_2 + wBp * gxB_2)
    gyQ_f = w1_mot * (wAp * gyA_1 + wBp * gyB_1) + w2_mot * (wAp * gyA_2 + wBp * gyB_2)

    # Competing allostatic arbitration (`S4 -> S2`) with purely local diffusive cytoplasmic broadcast
    if mode in ("no_allostatic", "fixed_reflex", "symbolic_4bit_with_eff"):
        def_pri = torch.zeros_like(aM_l)
    elif mode == "always_defensive":
        def_pri = torch.full_like(aM_l, 0.92)
    elif ("S4", "S2") in cuts:
        if cut_mode == "info_only" and snap_at_cut is not None:
            def_pri = torch.full_like(aM_l, snap_at_cut["def_pri_mean"])
        else:
            def_pri = torch.zeros_like(aM_l)
    else:
        aM_b = cortex_couple(aM_l, halo_mask, k_disk, iters=12)
        aS_b = cortex_couple(aS_l, halo_mask, k_disk, iters=12)
        def_pri = torch.clamp((aM_b - 0.22) / (aM_b + 0.55 * aS_b + 0.12), 0.0, 1.0)
    cue_w = 1.0 - def_pri
    forage_w = 1.0 - 0.72 * def_pri
    evade_w = 12.0 + 95.0 * def_pri

    # Metabolic-boundary drive into cortex (`S1 -> S2`)
    if ("S1", "S2") in cuts:
        if cut_mode == "info_only":
            # Keep physical fuel/gate 100% intact; sever ONLY sensory S/T gradients!
            s_fuel = torch.clamp(S / 0.15, 0.0, 1.0)
            gate = torch.clamp((blur_local(C, k_rim) + C) / 0.30, 0.0, 1.0)
            gxS_use = torch.zeros_like(gxS)
            gyS_use = torch.zeros_like(gyS)
            rx_s_use = torch.zeros_like(rx_s)
            ry_s_use = torch.zeros_like(ry_s)
        else:
            s_fuel = torch.zeros_like(S)
            gate = torch.zeros_like(C)
            gxS_use, gyS_use, rx_s_use, ry_s_use = gxS, gyS, rx_s, ry_s
    else:
        s_fuel = torch.clamp(S / 0.15, 0.0, 1.0)
        gate = torch.clamp((blur_local(C, k_rim) + C) / 0.30, 0.0, 1.0)
        gxS_use, gyS_use, rx_s_use, ry_s_use = gxS, gyS, rx_s, ry_s

    if mode == "fixed_reflex":
        fx_c = (36.0 * gxS_use - 12.0 * rx_s_use) * M * s_fuel * gate
        fy_c = (36.0 * gyS_use - 12.0 * ry_s_use) * M * s_fuel * gate
    elif mode == "allostatic_reflex":
        fx_c = (forage_w * 36.0 * gxS_use - evade_w * rx_s_use) * M * s_fuel * gate
        fy_c = (forage_w * 36.0 * gyS_use - evade_w * ry_s_use) * M * s_fuel * gate
    elif mode == "symbolic_4bit_with_eff":
        fx_c = (3.4 * torch.sign(gxS_use) - 12.0 * rx_s_use) * M * s_fuel * gate
        fy_c = (3.4 * torch.sign(gyS_use) - 12.0 * ry_s_use) * M * s_fuel * gate
    else:
        fx_c = (forage_w * 36.0 * gxS_use + cue_w * 48.0 * gxQ_f - evade_w * rx_s_use) * M * s_fuel * gate
        fy_c = (forage_w * 36.0 * gyS_use + cue_w * 48.0 * gyQ_f - evade_w * ry_s_use) * M * s_fuel * gate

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

    if ("S2", "S1") in cuts:
        if cut_mode == "info_only" and snap_at_cut is not None:
            vx_body = torch.full_like(vx, snap_at_cut["vx_mean"]) * halo_mask
            vy_body = torch.full_like(vy, snap_at_cut["vy_mean"]) * halo_mask
        else:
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

    Ci, Cn, W_eff, U_Ap, U_An, Pi_1, Pi_2, A_M, A_S = intra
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

    dA_M = torch.zeros_like(A_M)
    dA_S = torch.zeros_like(A_S)
    dW_eff = torch.zeros_like(W_eff)
    dU_Ap = torch.zeros_like(U_Ap)
    dU_An = torch.zeros_like(U_An)
    dPi_1 = torch.zeros_like(Pi_1)
    dPi_2 = torch.zeros_like(Pi_2)

    if ("S1", "S4") not in cuts:
        dA_M = cp * (156.0 * torch.clamp(ts_disk + 0.6 * V_disk - 0.0215, min=0.0) * (1.2 - A_M) - 0.04 * A_M) * dt
        dA_S = cp * (1.2 * torch.clamp(0.95 - S, min=0.0) * (1.2 - A_S) - 0.35 * S * A_S) * dt

    non_plastic_modes = (
        "plasticity_only_frozen",
        "oracle",
        "fixed_reflex",
        "allostatic_reflex",
        "symbolic_4bit_with_eff",
        "fixed_cueA_ch1_with_eff",
    )
    if mode not in non_plastic_modes:
        if ("S1", "S2") not in cuts:
            v2 = vx_p * vx_p + vy_p * vy_p
            re = (rx_s * vx_p + ry_s * vy_p) / (v2 + 1e-4)
            dW_eff = 2.5 * cp * torch.clamp(re, -2.0, 2.0) * (v2 > 1e-6).to(torch.float64) * dt

        sf = torch.clamp(S - 0.65, min=0.0) * torch.exp(-12.0 * (t_sm + V_nbr))
        hm = torch.clamp(t_sm + 2.5 * V_nbr - 0.14, min=0.0)
        v_real = sf - 2.5 * hm

        if ("S1", "S4") not in cuts and ("S3", "S4") not in cuts:
            w_int = torch.clamp(2.4 * (U_Ap - U_An), -1.0, 1.0)
            wc_conf = torch.clamp(torch.abs(w_int) - 0.20, min=0.0)
            ag_1 = (w_int * qd_1) * v_real
            ag_2 = (w_int * qd_2) * v_real
            dPi_1 = cp * wc_conf * (
                5.0 * torch.tanh(12.0 * ag_1) * (1.0 - Pi_1) * (ag_1 > 0).to(torch.float64)
                - 9.0 * torch.tanh(12.0 * (-ag_1)) * Pi_1 * (ag_1 < 0).to(torch.float64)
            ) * dt
            dPi_2 = cp * wc_conf * (
                5.0 * torch.tanh(12.0 * ag_2) * (1.0 - Pi_2) * (ag_2 > 0).to(torch.float64)
                - 9.0 * torch.tanh(12.0 * (-ag_2)) * Pi_2 * (ag_2 < 0).to(torch.float64)
            ) * dt

        if ("S1", "S3") not in cuts:
            if ("S4", "S3") in cuts or mode == "no_second_order":
                w1_p = torch.full_like(pi1_l, 0.5)
                w2_p = torch.full_like(pi2_l, 0.5)
            else:
                w1_p, w2_p = w1_int, w2_int
            qd_f = w1_p * qd_1 + w2_p * qd_2
            qd_p = torch.clamp(qd_f - 0.22, min=0.0)
            qd_n = torch.clamp(-qd_f - 0.22, min=0.0)
            ep = qd_p * sf + qd_n * hm
            en = qd_p * hm + qd_n * sf
            dU_Ap = cp * (2.4 * ep * (1.0 - U_Ap) - 0.25 * en * U_Ap) * dt
            dU_An = cp * (2.4 * en * (1.0 - U_An) - 0.25 * ep * U_An) * dt

    # Explicit precursor payment strictly for cognitive/allostatic field updates (`S -> W`)
    cog_upd_dem = COG_UPDATE_COST_K * (
        torch.abs(dA_M) + torch.abs(dA_S) + torch.abs(dW_eff)
        + torch.abs(dU_Ap) + torch.abs(dU_An) + torch.abs(dPi_1) + torch.abs(dPi_2)
    )
    cog_upd_paid = torch.minimum(S, cog_upd_dem)
    cog_fr = torch.where(cog_upd_dem > 1e-15, cog_upd_paid / (cog_upd_dem + 1e-15), torch.ones_like(cog_upd_dem))
    S = S - cog_upd_paid
    W = W + cog_upd_paid

    A_M = torch.clamp(A_M + cog_fr * dA_M - do * A_M, 0.0, 1.2)
    A_S = torch.clamp(A_S + cog_fr * dA_S - do * A_S, 0.0, 1.2)
    W_eff = torch.clamp(W_eff + cog_fr * dW_eff - (0.0015 + 0.50 * torch.exp(-5.0 * (C + M))) * W_eff * dt, 0.0, 4.5)
    U_Ap = torch.clamp(U_Ap + cog_fr * dU_Ap - do_mem * U_Ap, 0.02, 1.0)
    U_An = torch.clamp(U_An + cog_fr * dU_An - do_mem * U_An, 0.02, 1.0)
    Pi_1 = torch.clamp(Pi_1 + cog_fr * dPi_1 - 0.001 * (Pi_1 - 0.5) * dt - do_mem * Pi_1, 0.02, 1.0)
    Pi_2 = torch.clamp(Pi_2 + cog_fr * dPi_2 - 0.001 * (Pi_2 - 0.5) * dt - do_mem * Pi_2, 0.02, 1.0)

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
    diag: dict[str, object] = {
        "cog_S_paid": float(cog_upd_paid.sum().item()),
        "rx_s_field": rx_s,
        "ry_s_field": ry_s,
        "gxT_field": gxT_s,
        "gyT_field": gyT_s,
        "rim_m": rim_m,
        "reaff_mag": float(torch.sqrt((REAFF_ALPHA * vx_p) ** 2 + (REAFF_ALPHA * vy_p) ** 2)[rim_m].mean().item()) if rim_m.any() else 0.0,
        "surp_ext_err": float(torch.sqrt((rx_s - gxT_s) ** 2 + (ry_s - gyT_s) ** 2)[rim_m].mean().item()) if rim_m.any() else 0.0,
    }
    return nxt, diag


def evaluate_trial_pass(rec: dict[str, object]) -> bool:
    g = VIABILITY_GATE
    return (
        float(rec["C_final"]) >= g["min_C_final"]
        and float(rec["M_final"]) >= g["min_M_final"]
        and float(rec["min_cp_encl_25"]) >= g["min_cp_encl_25"]
        and float(rec["final_encl_30"]) >= g["min_final_encl_30"]
        and float(rec["final_T_in"]) <= g["max_final_T_in"]
        and float(rec["M_init_retention"]) < g["max_M_init_retention"]
        and float(rec["M_new_share_of_final"]) >= g["min_M_new_share_of_final"]
    )


def run_trial(mode: str, seed: int, *, n_steps: int = T_STEPS, return_final_state: bool = False) -> dict[str, object] | tuple[dict[str, object], dict[str, torch.Tensor]]:
    """Run one deterministic `E1_v2` trial and return full telemetry + state tensor SHA-256 hashes."""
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
    tot_cog_S = 0.0

    for t in range(1, n_steps + 1):
        env = ecology_schedule_v2(sc, t)
        st, dg = step_v2(st, env=env, mode=mode, t=t, k_rim=k_rim, k_disk=k_disk, xs=xs, ys=ys, return_diag=True)
        tot_cog_S += float(dg["cog_S_paid"])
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
    m_tot = float(M.sum().item())
    c_tot = float(C.sum().item())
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
        "C_final": c_tot,
        "M_final": m_tot,
        "C_init_retention": float(st["intra"][0].sum().item()) / (c0 + 1e-15),
        "M_init_retention": float(st["M_init"].sum().item()) / (m0 + 1e-15),
        "M_new_share_of_final": float(st["M_new"].sum().item()) / (m_tot + 1e-15) if m_tot > 1e-12 else 0.0,
        "cog_update_S_paid_total": tot_cog_S,
        "min_cp_encl_25": min_e25,
        "max_cp_ext_25": max_ext25,
        "final_encl_25": float(ff25["enclosed_C_frac"]),
        "final_encl_30": float(ff30["enclosed_C_frac"]),
        "final_T_in": float(ff30["T_in"]),
        "final_T_out": float(ff30["T_out"]),
        "final_cx": cx,
        "final_cy": cy,
        "signed_y_offset": (cy - 20.0) * int(sc["safe_dir"]),
        "final_W_eff": float(st["intra"][2][cm].mean().item()) if cm.any() else 0.0,
        "final_w_signed": float((st["intra"][3] - st["intra"][4])[cm].mean().item()) * (1.0 if sc["safe_is_A"] else -1.0) if cm.any() else 0.0,
        "final_Pi_bad": float(st["intra"][5 if sc["corrupt_ch"] == "1" else 6][cm].mean().item()) if cm.any() else 0.0,
        "final_Pi_good": float(st["intra"][6 if sc["corrupt_ch"] == "1" else 5][cm].mean().item()) if cm.any() else 0.0,
        "final_state_sha256": state_tensor_hashes(st),
        "checkpoints": checkpoints,
    }
    rec["passed"] = evaluate_trial_pass(rec)
    if return_final_state:
        return rec, st
    return rec
