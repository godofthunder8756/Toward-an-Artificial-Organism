"""Self-contained 2D topological enclosure analysis for `embodied_predictive_field_v1`."""
from __future__ import annotations

from collections import deque
import torch


def flood_fill_enclosure(
    C: torch.Tensor,
    M: torch.Tensor,
    T: torch.Tensor | None = None,
    *,
    tau: float = 0.30,
) -> dict[str, float | int | bool]:
    """4-connected exterior BFS flood-fill + 8-connected membrane component analysis."""
    n_rows, n_cols = int(M.shape[0]), int(M.shape[1])
    barrier = (M >= tau).tolist()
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

    interior_mask = torch.tensor(
        [[(not ext_vis[r][c]) and (not barrier[r][c]) for c in range(n_cols)] for r in range(n_rows)],
        dtype=torch.bool,
    )
    exterior_mask = torch.tensor(ext_vis, dtype=torch.bool)
    barrier_mask = torch.tensor(barrier, dtype=torch.bool)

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
                            nr, nc = cr + dr, cc + dc
                            if 0 <= nr < n_rows and 0 <= nc < n_cols and barrier[nr][nc] and not mem_vis[nr][nc]:
                                mem_vis[nr][nc] = True
                                cq.append((nr, nc))
                comp_sizes.append(sz)

    n_bar = int(barrier_mask.sum().item())
    n_int = int(interior_mask.sum().item())
    c_tot = float(C.sum().item())
    c_in = float(C[interior_mask].sum().item()) if (c_tot > 1e-12 and n_int > 0) else 0.0
    c_ext = float(C[exterior_mask].sum().item()) if (c_tot > 1e-12 and exterior_mask.any()) else 0.0
    enclosed_c_frac = c_in / (c_tot + 1e-12) if c_tot > 1e-12 else 0.0
    t_in = float(T[interior_mask].mean().item()) if (T is not None and n_int > 0) else (float(T.mean().item()) if T is not None else 0.0)
    t_out = float(T[exterior_mask].mean().item()) if (T is not None and exterior_mask.any()) else 0.0

    return {
        "tau": float(tau),
        "n_barrier_px": n_bar,
        "n_interior_px": n_int,
        "n_mem_components": len(comp_sizes),
        "largest_comp_frac": (max(comp_sizes) / n_bar) if (comp_sizes and n_bar > 0) else 0.0,
        "topologically_closed": (n_int > 0) and (len(comp_sizes) >= 1) and ((max(comp_sizes) / max(1, n_bar)) >= 0.80),
        "enclosed_C_frac": enclosed_c_frac,
        "exterior_C_frac": c_ext / (c_tot + 1e-12) if c_tot > 1e-12 else 0.0,
        "T_in": t_in,
        "T_out": t_out,
    }
