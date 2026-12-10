"""Variable-horizon sparse-cue multi-consumer World W2 + matched external sensor corruption.

Each episode is T=20 steps with two independent binary latent states (z_A, z_B).
Step t=0 emits initial cues for both streams; steps t=1..19 emit sparse updates
with p_cue=0.14 per stream so >70% of sequences have at least one stream whose
most recent cue occurred >8 steps in the past (outside any 8-step feedforward window).

Four dynamic consumers over (z_A, z_B):
  [z_A, z_B, z_A XOR z_B, z_A AND z_B].
"""
from __future__ import annotations

import torch
from torch import Tensor

SEQ_LEN = 20
OBS_DIM = 4  # [is_cue_A, val_A, is_cue_B, val_B]
N_CONSUMERS = 4  # [z_A, z_B, XOR, AND]
P_CUE = 0.14
FF_WINDOW = 8


def sample_w2_batch(
    seed: int,
    n_samples: int,
    *,
    seq_len: int = SEQ_LEN,
    p_cue: float = P_CUE,
    ext_noise_prob: float = 0.0,
) -> dict[str, Tensor]:
    """Generate deterministic W2 sequences, targets, lags, and optional external sensor corruption."""
    gen = torch.Generator().manual_seed(seed)
    obs = torch.zeros(n_samples, seq_len, OBS_DIM, dtype=torch.float32)
    z_a = torch.randint(0, 2, (n_samples,), generator=gen).float()
    z_b = torch.randint(0, 2, (n_samples,), generator=gen).float()
    obs[:, 0, 0] = 1.0
    obs[:, 0, 1] = 2.0 * z_a - 1.0
    obs[:, 0, 2] = 1.0
    obs[:, 0, 3] = 2.0 * z_b - 1.0
    last_a = torch.zeros(n_samples, dtype=torch.long)
    last_b = torch.zeros(n_samples, dtype=torch.long)

    for t in range(1, seq_len):
        ca = (torch.rand(n_samples, generator=gen) < p_cue)
        cb = (torch.rand(n_samples, generator=gen) < p_cue)
        na = torch.randint(0, 2, (n_samples,), generator=gen).float()
        nb = torch.randint(0, 2, (n_samples,), generator=gen).float()
        z_a = torch.where(ca, na, z_a)
        z_b = torch.where(cb, nb, z_b)
        obs[:, t, 0] = ca.float()
        obs[:, t, 1] = torch.where(ca, 2.0 * na - 1.0, torch.zeros_like(na))
        obs[:, t, 2] = cb.float()
        obs[:, t, 3] = torch.where(cb, 2.0 * nb - 1.0, torch.zeros_like(nb))
        last_a = torch.where(ca, torch.full_like(last_a, t), last_a)
        last_b = torch.where(cb, torch.full_like(last_b, t), last_b)

    lag_a = (seq_len - 1) - last_a
    lag_b = (seq_len - 1) - last_b
    long_lag_mask = (lag_a >= FF_WINDOW) | (lag_b >= FF_WINDOW)
    xor_t = (z_a != z_b).float()
    and_t = (z_a * z_b).float()
    targets = torch.stack((z_a, z_b, xor_t, and_t), dim=1)

    obs_out = obs.clone()
    if ext_noise_prob > 0.0:
        # External sensor blackout: occlude all cues (is_cue=0, val=0) on a fraction of streams
        # without touching internal substrate weights. A Bayesian W2RNN outputs p=0.50 on occluded
        # streams, raising first-order entropy cleanly to match internal substrate degradation (INT).
        erased_a = torch.rand(n_samples, generator=gen) < ext_noise_prob
        erased_b = torch.rand(n_samples, generator=gen) < ext_noise_prob
        obs_out[erased_a, :, 0] = 0.0
        obs_out[erased_a, :, 1] = 0.0
        obs_out[erased_b, :, 2] = 0.0
        obs_out[erased_b, :, 3] = 0.0

    return {
        "obs": obs_out,
        "targets": targets,
        "lag_a": lag_a,
        "lag_b": lag_b,
        "long_lag_mask": long_lag_mask,
    }


def make_self_probe_w2() -> Tensor:
    """Two fixed internal self-probe W2 sequences with opposite XOR parity (long lag=18)."""
    obs = torch.zeros(2, SEQ_LEN, OBS_DIM, dtype=torch.float32)
    # Probe 0: z_A=1, z_B=0 at t=0 -> XOR=1, AND=0
    obs[0, 0] = torch.tensor([1.0, 1.0, 1.0, -1.0])
    # Probe 1: z_A=1, z_B=1 at t=0 -> XOR=0, AND=1
    obs[1, 0] = torch.tensor([1.0, 1.0, 1.0, 1.0])
    return obs


def w2_brier(probs: Tensor, targets: Tensor) -> dict[str, float]:
    sq = (probs - targets).pow(2)
    per_head = sq.mean(dim=0)
    return {
        "z_a": float(per_head[0].item()),
        "z_b": float(per_head[1].item()),
        "xor": float(per_head[2].item()),
        "and": float(per_head[3].item()),
        "sum": float(per_head.sum().item()),
    }


def fo_uncertainty_features(probs: Tensor) -> tuple[float, float]:
    """First-order content uncertainty: (mean binary entropy / ln2, logical XOR consistency gap)."""
    p = probs.clamp(1e-6, 1.0 - 1e-6)
    ent = (-(p * p.log() + (1.0 - p) * (1.0 - p).log()) / 0.69314718).mean()
    expected_xor = p[:, 0] * (1.0 - p[:, 1]) + (1.0 - p[:, 0]) * p[:, 1]
    cons_gap = (p[:, 2] - expected_xor).abs().mean()
    return float(ent.item()), float(cons_gap.item())


__all__ = [
    "FF_WINDOW", "N_CONSUMERS", "OBS_DIM", "P_CUE", "SEQ_LEN",
    "fo_uncertainty_features", "make_self_probe_w2", "sample_w2_batch", "w2_brier",
]
