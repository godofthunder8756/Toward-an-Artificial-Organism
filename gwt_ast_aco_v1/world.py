"""Multi-Modal 4-Stream Variable-Horizon World W3 with Dynamic Pair Queries and Salience Distractors.

Each episode runs T = 14 steps with 4 independent binary streams (S0, S1, S2, S3):
  - Step t=0 emits initial cues on all 4 streams; t=1..13 emit sparse updates (p_cue=0.16) so
    >70% of episodes require retaining at least one queried stream beyond FF_WINDOW = 6 steps.
  - A dynamic context query q = (i, j) (6 unordered pairs, encoded as 4-bit q_mask with two 1s)
    selects ANY two streams for nonlinear cross-modal binding:
      * Task marginal targets: [S_i, S_j] (ordered i < j)
      * Relational targets:    [S_i XOR S_j, S_i AND S_j]
  - On distractor-capture trials, a high-salience distractor flash hits ONE non-queried stream
    k not in {i, j} (d_salience one-hot on k), hijacking raw bottom-up attention unless counteracted
    by the organism's explicit Attention Schema (`ASTNet`).
"""
from __future__ import annotations

import torch
from torch import Tensor

N_STREAMS = 4
SEQ_LEN = 14
OBS_PER_STREAM = 2  # [is_cue, signed_val]
P_CUE = 0.16
FF_WINDOW = 6
PAIRS = ((0, 1), (0, 2), (0, 3), (1, 2), (1, 3), (2, 3))


def sample_w3_batch(
    seed: int,
    n_samples: int,
    *,
    distractor_prob: float = 0.50,
    ext_noise_prob: float = 0.0,
    force_xor: int | None = None,
) -> dict[str, Tensor]:
    gen = torch.Generator().manual_seed(seed)
    obs = torch.zeros(n_samples, SEQ_LEN, N_STREAMS, OBS_PER_STREAM, dtype=torch.float32)
    z = torch.randint(0, 2, (n_samples, N_STREAMS), generator=gen).float()
    obs[:, 0, :, 0] = 1.0
    obs[:, 0, :, 1] = 2.0 * z - 1.0
    last_t = torch.zeros(n_samples, N_STREAMS, dtype=torch.long)

    for t in range(1, SEQ_LEN):
        c = torch.rand(n_samples, N_STREAMS, generator=gen) < P_CUE
        nv = torch.randint(0, 2, (n_samples, N_STREAMS), generator=gen).float()
        z = torch.where(c, nv, z)
        obs[:, t, :, 0] = c.float()
        obs[:, t, :, 1] = torch.where(c, 2.0 * nv - 1.0, torch.zeros_like(nv))
        last_t = torch.where(c, torch.full_like(last_t, t), last_t)

    pair_idx = torch.randint(0, len(PAIRS), (n_samples,), generator=gen)
    q_mask = torch.zeros(n_samples, N_STREAMS, dtype=torch.float32)
    idx_i = torch.zeros(n_samples, dtype=torch.long)
    idx_j = torch.zeros(n_samples, dtype=torch.long)
    for pi, (a, b) in enumerate(PAIRS):
        m = pair_idx == pi
        q_mask[m, a] = 1.0
        q_mask[m, b] = 1.0
        idx_i[m] = a
        idx_j[m] = b

    ar = torch.arange(n_samples)
    s_i = z[ar, idx_i]
    s_j = z[ar, idx_j]

    if force_xor is not None:
        want = float(force_xor)
        cur_xor = (s_i != s_j).float()
        need_flip = cur_xor != want
        for n in torch.nonzero(need_flip, as_tuple=False).flatten().tolist():
            j = int(idx_j[n].item())
            tj = int(last_t[n, j].item())
            z[n, j] = 1.0 - z[n, j]
            obs[n, tj, j, 1] = 2.0 * z[n, j] - 1.0
        s_j = z[ar, idx_j]

    xor_t = (s_i != s_j).float()
    and_t = (s_i * s_j).float()
    task_targets = torch.stack((s_i, s_j), dim=1)
    rel_targets = torch.stack((xor_t, and_t), dim=1)

    lag_i = (SEQ_LEN - 1) - last_t[ar, idx_i]
    lag_j = (SEQ_LEN - 1) - last_t[ar, idx_j]
    long_lag_mask = (lag_i >= FF_WINDOW) | (lag_j >= FF_WINDOW)

    d_sal = torch.zeros(n_samples, N_STREAMS, dtype=torch.float32)
    has_dist = torch.rand(n_samples, generator=gen) < distractor_prob
    pick_alt = torch.randint(0, 2, (n_samples,), generator=gen)
    for pi, (a, b) in enumerate(PAIRS):
        others = [s for s in range(N_STREAMS) if s not in (a, b)]
        m = (pair_idx == pi) & has_dist
        m0 = m & (pick_alt == 0)
        m1 = m & (pick_alt == 1)
        d_sal[m0, others[0]] = 1.0
        d_sal[m1, others[1]] = 1.0

    obs_out = obs.clone()
    if ext_noise_prob > 0.0:
        erased = torch.rand(n_samples, N_STREAMS, generator=gen) < ext_noise_prob
        for s in range(N_STREAMS):
            obs_out[erased[:, s], :, s, :] = 0.0

    return {
        "obs": obs_out,
        "q_mask": q_mask,
        "d_sal": d_sal,
        "has_dist": has_dist.float(),
        "task_targets": task_targets,
        "rel_targets": rel_targets,
        "long_lag_mask": long_lag_mask,
    }


def make_self_probe_w3() -> tuple[Tensor, Tensor]:
    obs = torch.zeros(2, SEQ_LEN, N_STREAMS, OBS_PER_STREAM, dtype=torch.float32)
    obs[0, 0, :, 0] = 1.0
    obs[0, 0, :, 1] = torch.tensor([1.0, -1.0, 1.0, -1.0])
    obs[1, 0, :, 0] = 1.0
    obs[1, 0, :, 1] = torch.tensor([1.0, 1.0, -1.0, 1.0])
    q = torch.tensor([[1.0, 1.0, 0.0, 0.0], [1.0, 1.0, 0.0, 0.0]], dtype=torch.float32)
    return obs, q


def w3_brier(p_task: Tensor, p_rel: Tensor, t_task: Tensor, t_rel: Tensor) -> dict[str, float]:
    bt = (p_task - t_task).pow(2).mean(dim=0)
    br = (p_rel - t_rel).pow(2).mean(dim=0)
    return {
        "s_i": float(bt[0].item()),
        "s_j": float(bt[1].item()),
        "xor": float(br[0].item()),
        "and": float(br[1].item()),
        "sum": float((bt.sum() + br.sum()).item()),
    }


__all__ = [
    "FF_WINDOW", "N_STREAMS", "OBS_PER_STREAM", "PAIRS", "P_CUE", "SEQ_LEN",
    "make_self_probe_w3", "sample_w3_batch", "w3_brier",
]
