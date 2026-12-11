"""Exact Interventional (`do`-Operator) Gaussian Effective Information (Phi_MIP^do) over 4 Circuit Subsystems.

Eliminates common-cause exogenous forcing and non-stationary collapse-transient confounds by computing
the exact 4x4 localized interventional Jacobian J_{i, j} = d X_i(t + dt) / d do(X_j(t)) across the
4 physical KCL subsystems {0: Bank0, 1: Bank1, 2: Eval_C4, 3: Valence_Bus} at the live operating state.
"""
from __future__ import annotations

import math

import torch
from torch import Tensor

BIPARTITIONS_4: tuple[tuple[tuple[int, ...], tuple[int, ...]], ...] = (
    ((0,), (1, 2, 3)),
    ((1,), (0, 2, 3)),
    ((2,), (0, 1, 3)),
    ((3,), (0, 1, 2)),
    ((0, 1), (2, 3)),
    ((0, 2), (1, 3)),
    ((0, 3), (1, 2)),
)


def compute_interventional_phi_mip(jac: Tensor, *, sigma_n: float = 0.05) -> dict[str, object]:
    """Compute exact interventional Effective Information Phi_MIP^do (nats & bits) from 4x4 Jacobian J."""
    if jac.shape != (4, 4):
        raise ValueError("jac must have shape (4, 4)")
    j = jac.double()
    inv_var = 1.0 / (sigma_n * sigma_n)

    part_bidir: dict[str, float] = {}
    part_sum: dict[str, float] = {}
    min_bidir = float("inf")
    mip_cut = ""
    for m1, m2 in BIPARTITIONS_4:
        i1 = list(m1)
        i2 = list(m2)
        j21 = j[i2][:, i1]
        j12 = j[i1][:, i2]
        ei_1_to_2 = 0.5 * float(torch.linalg.slogdet(torch.eye(len(i2), dtype=torch.float64) + inv_var * (j21 @ j21.T))[1].item())
        ei_2_to_1 = 0.5 * float(torch.linalg.slogdet(torch.eye(len(i1), dtype=torch.float64) + inv_var * (j12 @ j12.T))[1].item())
        bidir = min(max(0.0, ei_1_to_2), max(0.0, ei_2_to_1))
        key = f"{m1}|{m2}"
        part_bidir[key] = bidir
        part_sum[key] = max(0.0, ei_1_to_2) + max(0.0, ei_2_to_1)
        if bidir < min_bidir:
            min_bidir = bidir
            mip_cut = key

    total_ei = 0.5 * float(torch.linalg.slogdet(torch.eye(4, dtype=torch.float64) + inv_var * (j @ j.T))[1].item())
    return {
        "phi_do_mip_nats": min_bidir,
        "phi_do_mip_bits": min_bidir / math.log(2.0),
        "mip_cut": mip_cut,
        "total_ei_nats": total_ei,
        "partition_bidir": part_bidir,
        "partition_sum": part_sum,
    }


__all__ = ["BIPARTITIONS_4", "compute_interventional_phi_mip"]
