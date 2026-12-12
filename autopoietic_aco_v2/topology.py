"""Rigorous 2D topological enclosure and membrane-connectivity analysis (`P10-01`).

Distinguishes:
  1. Geometric angular-sector presence (the legacy metric fooled by disconnected patches),
  2. Rigorous topological enclosure via 4-connected exterior BFS flood-fill from dish boundary
     (or largest exterior component on periodic domains) + 8-connected membrane components,
  3. Functional transmembrane exclusion (`T_in` strictly inside enclosed region vs `T_out` in exterior).
"""
from __future__ import annotations

import math
from collections import deque
import torch


def flood_fill_enclosure(
    C: torch.Tensor,
    M: torch.Tensor,
    T: torch.Tensor | None = None,
    *,
    tau: float = 0.30,
    periodic: bool = False,
) -> dict[str, float | int | bool]:
    """Compute rigorous topological enclosure and membrane connectivity at threshold `tau`."""
    n_rows, n_cols = int(M.shape[0]), int(M.shape[1])
    barrier = (M >= tau).tolist()

    # 1. Exterior region via 4-connected BFS (a closed 8-connected membrane ring blocks 4-connected leaks!)
    if not periodic:
        ext_vis = [[False] * n_cols for _ in range(n_rows)]
        q: deque[tuple[int, int]] = deque()
        for r in range(n_rows):
            for c in (0, n_cols - 1):
                if not barrier[r][c] and not ext_vis[r][c]:
                    ext_vis[r][c] = True
                    q.append((r, c))
        for c in range(n_cols):
            for r in (0, n_rows - 1):
                if not barrier[r][c] and not ext_vis[r][c]:
                    ext_vis[r][c] = True
                    q.append((r, c))
        while q:
            r, c = q.popleft()
            for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                nr, nc = r + dr, c + dc
                if 0 <= nr < n_rows and 0 <= nc < n_cols and not ext_vis[nr][nc] and not barrier[nr][nc]:
                    ext_vis[nr][nc] = True
                    q.append((nr, nc))
    else:
        # On a periodic torus, find all 4-connected non-barrier components; the largest is the exterior ocean
        comp_id = [[-1] * n_cols for _ in range(n_rows)]
        sizes: list[int] = []
        cid = 0
        for r in range(n_rows):
            for c in range(n_cols):
                if not barrier[r][c] and comp_id[r][c] == -1:
                    comp_id[r][c] = cid
                    q = deque([(r, c)])
                    sz = 0
                    while q:
                        cr, cc = q.popleft()
                        sz += 1
                        for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                            nr, nc = (cr + dr) % n_rows, (cc + dc) % n_cols
                            if not barrier[nr][nc] and comp_id[nr][nc] == -1:
                                comp_id[nr][nc] = cid
                                q.append((nr, nc))
                    sizes.append(sz)
                    cid += 1
        ext_cid = max(range(len(sizes)), key=lambda i: sizes[i]) if sizes else -1
        ext_vis = [[comp_id[r][c] == ext_cid for c in range(n_cols)] for r in range(n_rows)]

    interior_mask = torch.tensor(
        [[(not ext_vis[r][c]) and (not barrier[r][c]) for c in range(n_cols)] for r in range(n_rows)],
        dtype=torch.bool,
    )
    exterior_mask = torch.tensor(ext_vis, dtype=torch.bool)
    barrier_mask = torch.tensor(barrier, dtype=torch.bool)

    # 2. 8-connected components of membrane barrier pixels
    mem_vis = [[False] * n_cols for _ in range(n_rows)]
    comp_sizes: list[int] = []
    for r in range(n_rows):
        for c in range(n_cols):
            if barrier[r][c] and not mem_vis[r][c]:
                mem_vis[r][c] = True
                cq: deque[tuple[int, int]] = deque([(r, c)])
                sz = 0
                while cq:
                    cr, cc = cq.popleft()
                    sz += 1
                    for dr in (-1, 0, 1):
                        for dc in (-1, 0, 1):
                            if dr == 0 and dc == 0:
                                continue
                            if periodic:
                                nr, nc = (cr + dr) % n_rows, (cc + dc) % n_cols
                            else:
                                nr, nc = cr + dr, cc + dc
                                if not (0 <= nr < n_rows and 0 <= nc < n_cols):
                                    continue
                            if barrier[nr][nc] and not mem_vis[nr][nc]:
                                mem_vis[nr][nc] = True
                                cq.append((nr, nc))
                comp_sizes.append(sz)

    n_bar = int(barrier_mask.sum().item())
    n_int = int(interior_mask.sum().item())
    c_tot = float(C.sum().item())
    c_in = float(C[interior_mask].sum().item()) if (c_tot > 1e-12 and n_int > 0) else 0.0
    c_bar = float(C[barrier_mask].sum().item()) if (c_tot > 1e-12 and n_bar > 0) else 0.0
    c_ext = float(C[exterior_mask].sum().item()) if (c_tot > 1e-12 and exterior_mask.any()) else 0.0
    enclosed_c_frac = c_in / (c_tot + 1e-12) if c_tot > 1e-12 else 0.0
    # Also report interior + inner-rim fraction vs exterior-leaked catalyst
    non_ext_c_frac = (c_in + c_bar) / (c_tot + 1e-12) if c_tot > 1e-12 else 0.0

    t_in = float(T[interior_mask].mean().item()) if (T is not None and n_int > 0) else (float(T.mean().item()) if T is not None else 0.0)
    t_out = float(T[exterior_mask].mean().item()) if (T is not None and exterior_mask.any()) else 0.0

    return {
        "tau": tau,
        "n_barrier_px": n_bar,
        "n_interior_px": n_int,
        "n_mem_components": len(comp_sizes),
        "largest_comp_frac": (max(comp_sizes) / n_bar) if (comp_sizes and n_bar > 0) else 0.0,
        "topologically_closed": (n_int > 0) and (len(comp_sizes) >= 1) and ((max(comp_sizes) / max(1, n_bar)) >= 0.80),
        "enclosed_C_frac": enclosed_c_frac,
        "non_exterior_C_frac": non_ext_c_frac,
        "exterior_C_frac": c_ext / (c_tot + 1e-12) if c_tot > 1e-12 else 0.0,
        "T_in": t_in,
        "T_out": t_out,
    }


def angular_sector_completeness(C: torch.Tensor, M: torch.Tensor, *, tau: float = 0.30) -> float:
    """Legacy 12-sector geometric metric (explicitly contrasted against flood_fill_enclosure in P10-01 controls!)."""
    n = M.shape[0]
    ys = torch.arange(n, dtype=torch.float64)[:, None]
    xs = torch.arange(n, dtype=torch.float64)[None, :]
    ct = float(C.sum().item())
    if ct < 1e-9:
        return 0.0
    cx = float((C * xs).sum().item() / ct)
    cy = float((C * ys).sum().item() / ct)
    dx, dy = xs - cx, ys - cy
    r = torch.sqrt(dx * dx + dy * dy)
    ring = (r >= 2.0) & (r <= 6.5)
    theta = torch.atan2(dy, dx)
    hits = 0
    for k in range(12):
        lo = -math.pi + k * (2.0 * math.pi / 12.0)
        hi = lo + (2.0 * math.pi / 12.0)
        sm = ring & (theta >= lo) & (theta < hi)
        if sm.any() and float(M[sm].max().item()) >= tau:
            hits += 1
    return hits / 12.0


def threshold_sensitivity_sweep(
    C: torch.Tensor,
    M: torch.Tensor,
    T: torch.Tensor | None = None,
    *,
    taus: tuple[float, ...] = (0.15, 0.25, 0.30, 0.40, 0.50),
    periodic: bool = False,
) -> dict[str, dict[str, float | int | bool]]:
    """Evaluate topological enclosure across multiple membrane concentration thresholds `tau`."""
    return {
        f"tau_{t:.2f}": flood_fill_enclosure(C, M, T, tau=t, periodic=periodic)
        for t in taus
    }


def run_synthetic_topology_controls(n: int = 40) -> dict[str, dict[str, float | int | bool]]:
    """Positive & negative synthetic controls proving flood-fill rejects disconnected/open patterns."""
    ys = torch.arange(n, dtype=torch.float64)[:, None]
    xs = torch.arange(n, dtype=torch.float64)[None, :]
    dx, dy = xs - n / 2.0, ys - n / 2.0
    r = torch.sqrt(dx * dx + dy * dy)
    theta = torch.atan2(dy, dx)
    C = 1.25 * (r <= 2.4).to(torch.float64)

    # 1. Positive control: intact closed ring
    M_closed = 1.10 * torch.exp(-((r - 3.6) ** 2) / (2.0 * 0.65 * 0.65))

    # 2. Negative control A: 12 disconnected patches (1 in every 30-deg sector -> fools angular completeness = 1.00!)
    M_patches = torch.zeros((n, n), dtype=torch.float64)
    for k in range(12):
        ang = -math.pi + (k + 0.5) * (2.0 * math.pi / 12.0)
        px = int(round(n / 2.0 + 4.8 * math.cos(ang)))
        py = int(round(n / 2.0 + 4.8 * math.sin(ang)))
        M_patches[py, px] = 1.10

    # 3. Negative control B: open C-shaped arc with 60-deg gap
    M_open_arc = M_closed * (torch.abs(theta) > math.radians(30.0)).to(torch.float64)

    # 4. Negative control C: fragmented random-like dust (checkerboard pixels on annulus)
    M_frag = M_closed * (((xs.long() + ys.long()) % 2 == 0).to(torch.float64)) * (r >= 3.2).to(torch.float64)

    out = {}
    for label, M_test in (
        ("pos_closed_ring", M_closed),
        ("neg_12_disconnected_patches", M_patches),
        ("neg_open_60deg_arc", M_open_arc),
        ("neg_fragmented_dust", M_frag),
    ):
        ff = flood_fill_enclosure(C, M_test, tau=0.30, periodic=False)
        ff["legacy_angular_completeness"] = angular_sector_completeness(C, M_test, tau=0.30)
        out[label] = ff
    return out
