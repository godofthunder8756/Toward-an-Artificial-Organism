"""W1 permitted-experience dataset sampler and exact population evaluator table.

Training data exposes ONLY length-8 binary observation sequences and sampled
terminal binary outcomes (X_7, Y_7, XOR_7). No latent trajectories or model
parameters are visible to any learned model. Evaluation uses the exact 256-history
rational law stored in frozen W1_ADMISSION_CERTIFICATE_v1.json.
"""
from __future__ import annotations

import itertools
import json
from fractions import Fraction
from pathlib import Path

import torch
from torch import Tensor

ROOT = Path(__file__).resolve().parents[1]
CERT_PATH = ROOT / "W1_ADMISSION_CERTIFICATE_v1.json"

HORIZON = 8
N_HISTORIES = 256
P_COMMON = 1.0 / 5.0
P_PRIV_X = 1.0 / 50.0
P_PRIV_Y = 1.0 / 40.0
P_OBS_ERR = 1.0 / 5.0


def sample_dataset(seed: int, n_episodes: int = 8192) -> tuple[Tensor, Tensor]:
    """Sample ``n_episodes`` independent W1 observation/outcome episodes.

    Returns:
      obs: float32 tensor [n_episodes, 8] in {0.0, 1.0}
      targets: float32 tensor [n_episodes, 3] = (X_7, Y_7, XOR_7) in {0.0, 1.0}
    """
    gen = torch.Generator().manual_seed(seed)
    x = torch.randint(2, (n_episodes,), generator=gen)
    y = torch.randint(2, (n_episodes,), generator=gen)
    obs = torch.empty((n_episodes, HORIZON), dtype=torch.float32)

    for t in range(HORIZON):
        true_bit = x if (t % 2 == 0) else y
        flip_obs = (torch.rand(n_episodes, generator=gen) < P_OBS_ERR).long()
        obs[:, t] = (true_bit ^ flip_obs).float()
        if t < HORIZON - 1:
            c = (torch.rand(n_episodes, generator=gen) < P_COMMON).long()
            dx = (torch.rand(n_episodes, generator=gen) < P_PRIV_X).long()
            dy = (torch.rand(n_episodes, generator=gen) < P_PRIV_Y).long()
            x = x ^ c ^ dx
            y = y ^ c ^ dy

    xor_xy = x ^ y
    targets = torch.stack((x, y, xor_xy), dim=1).float()
    return obs, targets


def load_population_table() -> dict[str, object]:
    """Load exact 256-history probabilities, posteriors, covariances, and I2 pairs."""
    cert = json.loads(CERT_PATH.read_text(encoding="utf-8"))
    by_h = {row["history"]: row for row in cert["histories"]}
    obs_all = torch.tensor(list(itertools.product((0.0, 1.0), repeat=HORIZON)), dtype=torch.float32)
    probs = torch.empty(N_HISTORIES, dtype=torch.float64)
    px = torch.empty(N_HISTORIES, dtype=torch.float64)
    py = torch.empty(N_HISTORIES, dtype=torch.float64)
    pxor = torch.empty(N_HISTORIES, dtype=torch.float64)
    cov = torch.empty(N_HISTORIES, dtype=torch.float64)

    for idx, bits in enumerate(itertools.product((0, 1), repeat=HORIZON)):
        key = "".join(str(b) for b in bits)
        row = by_h[key]
        probs[idx] = float(Fraction(row["prob"]))
        px[idx] = float(Fraction(row["pX"]))
        py[idx] = float(Fraction(row["pY"]))
        pxor[idx] = float(Fraction(row["pXOR"]))
        cov[idx] = float(Fraction(row["cov"]))

    # Pre-registered I2 selective state-swap pairs (W1_N2_LEARNING_PROTOCOL_v1.md section 3)
    cov_pairs: list[tuple[int, int]] = []
    marg_pairs: list[tuple[int, int]] = []
    o7 = obs_all[:, -1]
    for i in range(N_HISTORIES):
        for j in range(i + 1, N_HISTORIES):
            if o7[i] == o7[j] and abs(float(px[i] - px[j])) <= 0.05 and abs(float(py[i] - py[j])) <= 0.05:
                if float(cov[i] * cov[j]) < 0.0 and abs(float(pxor[i] - pxor[j])) >= 0.15:
                    cov_pairs.append((i, j))
            if abs(float(pxor[i] - pxor[j])) <= 0.05 and max(abs(float(px[i] - px[j])), abs(float(py[i] - py[j]))) >= 0.15:
                marg_pairs.append((i, j))

    return {
        "obs_all": obs_all,
        "probs": probs,
        "true_post": torch.stack((px, py, pxor), dim=1),  # [256, 3]
        "cov": cov,
        "cov_pairs": cov_pairs,
        "marg_pairs": marg_pairs,
        "bayes_risk": {k: float(v["float"]) for k, v in cert["brier_risk"]["bayes_joint"].items()},
        "factorized_query_risk": {k: float(v["float"]) for k, v in cert["brier_risk"]["factorized_query"].items()},
    }


def exact_population_brier(preds: Tensor, pop: dict[str, object]) -> dict[str, float]:
    """Compute exact population expected Brier risk for ``preds`` of shape [256, 3]."""
    p = pop["true_post"]   # [256, 3] float64
    w = pop["probs"]       # [256] float64
    q = preds.double()
    # E[(Z - q)^2 | h] = p*(1-q)^2 + (1-p)*q^2 = p*(1-p) + (q-p)^2
    cond = p * (1.0 - p) + (q - p).pow(2)
    risks = (w[:, None] * cond).sum(dim=0)
    return {
        "X": float(risks[0].item()),
        "Y": float(risks[1].item()),
        "XOR": float(risks[2].item()),
        "sum": float(risks.sum().item()),
    }


__all__ = [
    "CERT_PATH", "HORIZON", "N_HISTORIES", "exact_population_brier",
    "load_population_table", "sample_dataset",
]
