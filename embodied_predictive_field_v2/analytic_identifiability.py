"""Analytic check: what a prediction-error precision rule can and cannot identify (Phase 12A v2).

Linear-Gaussian reduction of the organism's two-channel learning problem. True features x ~ N(0, S),
value v = w.x. Channel 1 sees x. A faulty channel sees A x, with A the organism's corruption map
restricted to the 3 monomers: (A x)_k = -0.75 x_k - 0.65 x_{k+1}.

Proposition 1 (independent channel models carry no fault evidence). If each channel fits its own
linear model, the fits converge to w (clean) and A^{-T} w (faulty). Both reach zero error, so the
asymptotic error advantage that drives precision is exactly 0 for every invertible A. A fault that is
an invertible remapping is invisible to own-error comparison; only the transient at fault onset
carries evidence.

Proposition 2 (a shared anchored model aliases world change as sensor fault). If one model W, fitted
while both channels were clean (W = w), is compared across channels after the world changes to w',
the error advantage of the faulty channel over the clean one is
    adv = ||A^T w - w'||_S^2 - ||w - w'||_S^2.
The shared rule detects a pure fault (w' = w gives adv = ||(A^T - I) w||_S^2 > 0) but, after a world
change, it blames the CLEAN channel whenever adv < 0, i.e. whenever the corruption happens to imitate
the change: ||A^T w - w'||_S < ||w - w'||_S.

Run: python -m embodied_predictive_field_v2.analytic_identifiability
"""
from __future__ import annotations

import json

import numpy as np


def corruption_matrix() -> np.ndarray:
    A = np.zeros((3, 3))
    for k in range(3):
        A[k, k] = -0.75
        A[k, (k + 1) % 3] = -0.65
    return A


def shared_advantage(A: np.ndarray, w: np.ndarray, w_new: np.ndarray, S: np.ndarray) -> float:
    d_fault = A.T @ w - w_new
    d_clean = w - w_new
    return float(d_fault @ S @ d_fault - d_clean @ S @ d_clean)


def simulate_independent(A: np.ndarray, w: np.ndarray, S: np.ndarray, steps: int = 20000, lr: float = 0.02, seed: int = 0) -> dict[str, float]:
    """Delta-rule learners per channel; returns the late mean error advantage (faulty minus clean)."""
    rng = np.random.default_rng(seed)
    L = np.linalg.cholesky(S)
    w1 = np.zeros(3)
    w2 = np.zeros(3)
    adv = []
    for t in range(steps):
        x = L @ rng.standard_normal(3)
        y = A @ x
        v = w @ x
        e1 = v - w1 @ x
        e2 = v - w2 @ y
        w1 += lr * e1 * x
        w2 += lr * e2 * y
        if t >= steps // 2:
            adv.append(e2 * e2 - e1 * e1)
    return {
        "late_mean_error_advantage": float(np.mean(adv)),
        "w_clean_err": float(np.linalg.norm(w1 - w)),
        "w_faulty_err_vs_A_invT_w": float(np.linalg.norm(w2 - np.linalg.inv(A).T @ w)),
    }


def main() -> int:
    A = corruption_matrix()
    S = np.eye(3)
    out: dict[str, object] = {"A": A.tolist(), "A_singular_values": np.linalg.svd(A, compute_uv=False).tolist()}
    cases = {}
    for mod in range(3):
        for pol in (+1.0, -1.0):
            w = np.zeros(3)
            w[mod] = pol
            cases[f"mod{mod}_pol{int(pol):+d}"] = {
                # F1-like: fault, no world change. Positive = shared rule blames the faulty channel (correct).
                "pure_fault_adv": shared_advantage(A, w, w, S),
                # F5-like: world reversal w -> -w with the fault present. Negative = blames the clean channel.
                "reversal_with_fault_adv": shared_advantage(A, w, -w, S),
            }
    out["shared_anchor_cases"] = cases
    out["independent_simulation"] = simulate_independent(A, np.array([0.0, 1.0, 0.0]), S)
    print(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
