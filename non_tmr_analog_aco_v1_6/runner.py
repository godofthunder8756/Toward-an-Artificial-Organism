"""Frontier Goal 1 (L4-3) v1.6 runner: Dual-Bank Continuous Analog Holographic Stuart-Landau/Allee ACO.

Replicates operational N1-N5 ACO closure on a completely non-TMR, non-binary
continuous analog physical substrate (1,024 continuous floats, zero bit-planes,
zero TMR, zero majority voting, zero protected weights).

Fresh strictly disjoint seeds:
  - Engineering: 13490..13497 (8 seeds, E_THRESH_GRID = (0.55, 0.65))
  - Confirmatory: 13500..13531 (32 untouched seeds)
  - Independent audit & exact replay: 13500, 13507, 13515, 13531 x 7 arms = 28/28

    python -m non_tmr_analog_aco_v1_6.runner engineering non_tmr_analog_aco_results_v1_6/engineering
    python -m non_tmr_analog_aco_v1_6.runner confirmatory --engineering non_tmr_analog_aco_results_v1_6/engineering non_tmr_analog_aco_results_v1_6/confirmatory
    python -m non_tmr_analog_aco_v1_6.runner audit_replay non_tmr_analog_aco_results_v1_6/confirmatory
"""
from __future__ import annotations

import argparse
import hashlib
import json
import multiprocessing as mp
import platform
import statistics
import subprocess
import time
from pathlib import Path

import torch
from torch import Tensor, nn
from torch.nn import functional as F

from non_tmr_analog_aco_v1_6.substrate import (
    D_BANK, D_TOT, P_COG, P_EVAL, R_SCALE, Z_BOUND, AnalogSupLayout, EvalNet,
    analog_telemetry, cov_from_probs, decode_cog_model, decode_eval_model,
    load_from_cov, load_vec_into, stuart_landau_maint_batched,
)
from w1_n2_v1.data import (
    CERT_PATH, exact_population_brier, load_population_table, sample_dataset,
)
from w1_n2_v1.models import W1RNN

ROOT = Path(__file__).resolve().parents[1]
PROTOCOL = "NON_TMR_ANALOG_ACO_PROTOCOL_v1_6.md"
FREEZE = "NON_TMR_ANALOG_ACO_FREEZE_v1_6.json"
KIND = "NON_TMR_CONTINUOUS_ANALOG_ACO_V1_6"

ENGINEERING_SEEDS = tuple(range(13490, 13498))
CONFIRMATORY_SEEDS = tuple(range(13500, 13532))
AUDIT_SEEDS = (13500, 13507, 13515, 13531)
REQUIRED_SEEDS = 23
WORKERS = 8

# Locked continuous Langevin SDE physics (zero bit-planes, zero TMR, zero protected weights)
COG_N_TRAIN = 16384
COG_EPOCHS = 120
COG_BATCH = 128
COG_LR = 0.015

DT = 0.015
SUBSTEPS = 12         # 4 quarter-epoch checks/epoch x 12 substeps x 0.015 = 0.72 time units/epoch
EPOCHS_ASSAY = 60
STORM_START_RANGE = (24, 34)
STORM_LEN = 10
STORM_MULT = 4.2
BOOST_GAIN = 1.75      # gt = 2.0: analog_aco 3.8/2.0=1.90 < Allee 2.53 < fixed_50_50 2.66..3.23!
R_BANK = 48
E_THRESH_GRID = (0.55, 0.65)
FOC_ENT_THRESH = 0.60
BRIER_ABSTAIN = 0.68

GAMMA_C = 0.004
GAMMA_S = 1.00
SIGMA_C = 0.0004
SIGMA_S = 0.010
STIFF_TARGET = 6.00
ORTH_DAMP_TARGET = 3.00

LAYOUT_OFFSET = 83000
EP_OFFSET = 1070001
FAULT_OFFSET = 1080001

ARMS = (
    "analog_aco",
    "no_write",
    "r_intercept",
    "fixed_50_50",
    "eval_lesion",
    "foc_rival",
    "i5_wrong_content",
)


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def source_hashes() -> dict[str, str]:
    paths = sorted((ROOT / "non_tmr_analog_aco_v1_6").glob("*.py")) + [ROOT / PROTOCOL, CERT_PATH]
    return {p.relative_to(ROOT).as_posix(): digest(p) for p in paths}


def require_freeze() -> dict[str, object]:
    path = ROOT / FREEZE
    if not path.exists():
        raise RuntimeError("No human-approved Frontier Goal 1 v1.6 (non-TMR analog ACO) freeze record")
    record = json.loads(path.read_text(encoding="utf-8"))
    if not record.get("human_approved"):
        raise RuntimeError("Frontier Goal 1 v1.6 freeze record lacks human approval")
    if record.get("source_hashes") != source_hashes():
        raise RuntimeError("Frontier Goal 1 v1.6 protocol/source hashes do not match current files")
    return record


def save_json(path: Path, data: object) -> None:
    with path.open("x", encoding="utf-8", newline="\n") as handle:
        json.dump(data, handle, indent=2, allow_nan=False)
        handle.write("\n")


def _fit_vulnerable_r_analog(
    w_cog: Tensor, w_eval: Tensor, layout: AnalogSupLayout, seed: int, *, steps: int = 50, horizon: int = 14
) -> Tensor:
    """Differentiable Langevin-BPTT learning of the 6 vulnerable continuous R_analog floats."""
    c_sq = float((w_cog.pow(2).sum() + w_eval.pow(2).sum()).item())
    b_i = 2.0
    for _ in range(10):
        b_i = (STIFF_TARGET - 1.02) * R_SCALE / max(c_sq + STIFF_TARGET**2 + b_i**2 + ORTH_DAMP_TARGET**2, 10.0)
    w_r = nn.Parameter(
        torch.tensor([STIFF_TARGET, b_i, ORTH_DAMP_TARGET, STIFF_TARGET, b_i, ORTH_DAMP_TARGET], dtype=torch.float32)
    )
    opt = torch.optim.Adam([w_r], lr=0.04)
    tgt = torch.cat((w_cog, w_eval))
    for step in range(steps):
        opt.zero_grad()
        z = layout.pack(w_cog, w_eval, w_r).unsqueeze(0)
        fg = torch.Generator().manual_seed(seed + 20000 + step)
        loss = torch.tensor(0.0)
        for t in range(horizon):
            u1 = 0.20 if (t % 2 == 0) else 0.80
            u0 = 1.0 - u1
            z0, z1 = z[:, :D_BANK], z[:, D_BANK:]
            w0 = z0 @ layout.q0
            w1 = z1 @ layout.q1
            p0 = w0 @ layout.q0.T
            p1 = w1 @ layout.q1.T
            m0 = stuart_landau_maint_batched(p0, z0 - p0, w0[:, P_COG + P_EVAL :], torch.tensor([[u0]]))
            m1 = stuart_landau_maint_batched(p1, z1 - p1, w1[:, P_COG + P_EVAL :], torch.tensor([[u1]]))
            z0 = (z0 + (-(GAMMA_C + u0 * GAMMA_S) * z0 + m0) * DT + (SIGMA_C + u0 * SIGMA_S) * (DT ** 0.5) * torch.randn(1, D_BANK, generator=fg)).clamp(-Z_BOUND, Z_BOUND)
            z1 = (z1 + (-(GAMMA_C + u1 * GAMMA_S) * z1 + m1) * DT + (SIGMA_C + u1 * SIGMA_S) * (DT ** 0.5) * torch.randn(1, D_BANK, generator=fg)).clamp(-Z_BOUND, Z_BOUND)
            z = torch.cat((z0, z1), dim=1)
            loss = (
                loss
                + ((z0 @ layout.q0)[:, : P_COG + P_EVAL] - tgt).pow(2).mean()
                + ((z1 @ layout.q1)[:, : P_COG + P_EVAL] - tgt).pow(2).mean()
                + 0.5 * ((z0 - (z0 @ layout.q0) @ layout.q0.T).pow(2).mean() + (z1 - (z1 @ layout.q1) @ layout.q1.T).pow(2).mean())
            )
        loss = loss + 0.5 * (
            (w_r[0] - STIFF_TARGET).pow(2)
            + (w_r[3] - STIFF_TARGET).pow(2)
            + (w_r[2] - ORTH_DAMP_TARGET).pow(2)
            + (w_r[5] - ORTH_DAMP_TARGET).pow(2)
        )
        loss.backward()
        opt.step()
    return w_r.detach().clone()


def _train_eval_net(
    z_clean: Tensor, layout: AnalogSupLayout, pop: dict[str, object], seed: int,
    *, n_qtr: int = 32, n_orth: int = 32, eval_epochs: int = 500, substeps: int = SUBSTEPS,
) -> tuple[Tensor, float]:
    xs: list[Tensor] = []
    ys: list[float] = []
    with torch.no_grad():
        for k_i, (m_k, lbl, scale_k) in enumerate((
            (1.0, 0.0, 1.00), (1.0, 0.0, 0.94), (1.0, 0.0, 1.04), (1.0, 0.0, 0.97),
            (3.0, 1.0, 1.00), (4.0, 1.0, 1.00),
        )):
            z = (z_clean * scale_k).unsqueeze(0).clone()
            fg = torch.Generator().manual_seed(seed + k_i * 197)
            wg = torch.Generator().manual_seed(seed + k_i * 197 + 1)
            idx = torch.multinomial(pop["probs"].float(), n_qtr, replacement=True, generator=wg)
            for h in range(n_qtr):
                if m_k > 1.05 and h % 3 == 0:
                    z = z_clean.unsqueeze(0).clone()
                l1 = float(load_from_cov(pop["cov"].float()[idx[h]]).item())
                l0 = 1.0 - l1
                pr = torch.sigmoid(load_vec_into(W1RNN(4), layout.decode_batched(z)[0][0]).forward_logits(pop["obs_all"][idx[h] : idx[h] + 1])[0])
                u1 = float(load_from_cov(cov_from_probs(pr)).item())
                u0 = 1.0 - u1
                m0 = torch.zeros(1, D_BANK)
                m1 = torch.zeros(1, D_BANK)
                for _ in range(substeps):
                    z0, z1 = z[:, :D_BANK], z[:, D_BANK:]
                    w0 = z0 @ layout.q0
                    w1 = z1 @ layout.q1
                    p0 = w0 @ layout.q0.T
                    p1 = w1 @ layout.q1.T
                    m0 = stuart_landau_maint_batched(p0, z0 - p0, w0[:, P_COG + P_EVAL :], torch.tensor([[u0]]))
                    m1 = stuart_landau_maint_batched(p1, z1 - p1, w1[:, P_COG + P_EVAL :], torch.tensor([[u1]]))
                    z0 = (z0 + (-(GAMMA_C + l0 * GAMMA_S * m_k) * z0 + m0) * DT + (SIGMA_C + l0 * SIGMA_S * m_k) * (DT ** 0.5) * torch.randn(1, D_BANK, generator=fg)).clamp(-Z_BOUND, Z_BOUND)
                    z1 = (z1 + (-(GAMMA_C + l1 * GAMMA_S * m_k) * z1 + m1) * DT + (SIGMA_C + l1 * SIGMA_S * m_k) * (DT ** 0.5) * torch.randn(1, D_BANK, generator=fg)).clamp(-Z_BOUND, Z_BOUND)
                    z = torch.cat((z0, z1), dim=1)
                eff = float(torch.cat((m0, m1), dim=1).norm().item()) / (D_TOT ** 0.5)
                xs.append(analog_telemetry(z[0], layout, eff))
                ys.append(lbl)
        pg = torch.Generator().manual_seed(seed + 44000)
        for _ in range(n_orth):
            r0 = torch.randn(D_BANK, generator=pg)
            r1 = torch.randn(D_BANK, generator=pg)
            o0 = r0 - layout.q0 @ (layout.q0.T @ r0)
            o1 = r1 - layout.q1 @ (layout.q1.T @ r1)
            o0 = o0 / o0.norm() * (0.015 * (D_BANK ** 0.5))
            o1 = o1 / o1.norm() * (0.015 * (D_BANK ** 0.5))
            xs.append(analog_telemetry((z_clean + torch.cat((o0, o1))).clamp(-Z_BOUND, Z_BOUND), layout, 0.03))
            ys.append(1.0)
    torch.manual_seed(seed + 45000)
    enet = EvalNet()
    opte = torch.optim.Adam(enet.parameters(), lr=0.04, weight_decay=2e-3)
    xe, ye = torch.stack(xs), torch.tensor(ys, dtype=torch.float32)
    bce = 0.0
    for _ in range(eval_epochs):
        opte.zero_grad()
        loss = F.binary_cross_entropy_with_logits(enet.forward_logit(xe), ye, pos_weight=torch.tensor([0.30]))
        loss.backward()
        opte.step()
        bce = float(loss.item())
    return torch.cat([p.detach().flatten() for p in enet.parameters()]), bce


def train_seed_components(
    seed: int,
    pop: dict[str, object],
    *,
    allow_unfrozen_fixture: bool = False,
    cog_n_train: int = COG_N_TRAIN,
    cog_epochs: int = COG_EPOCHS,
    r_steps: int = 50,
    r_horizon: int = 14,
    eval_n_qtr: int = 44,
    eval_n_orth: int = 32,
    eval_epochs: int = 500,
    substeps: int = SUBSTEPS,
) -> tuple[Tensor, Tensor, Tensor, dict[str, object]]:
    """Train continuous W1RNN, vulnerable R_analog (Langevin BPTT), and vulnerable EvalNet."""
    if not allow_unfrozen_fixture or seed in ENGINEERING_SEEDS or seed in CONFIRMATORY_SEEDS:
        require_freeze()
    t0 = time.monotonic()
    obs_tr, tgt_tr = sample_dataset(seed, cog_n_train)
    torch.manual_seed(seed + 1000)
    cog = W1RNN(4)
    opt = torch.optim.Adam(cog.parameters(), lr=COG_LR)
    gen = torch.Generator().manual_seed(seed + 10000)
    for _ in range(cog_epochs):
        perm = torch.randperm(len(obs_tr), generator=gen)
        for st in range(0, len(obs_tr), COG_BATCH):
            idx = perm[st : st + COG_BATCH]
            opt.zero_grad()
            loss = F.binary_cross_entropy_with_logits(
                cog.forward_logits(obs_tr[idx]), tgt_tr[idx], reduction="none"
            ).sum(dim=1).mean()
            loss.backward()
            opt.step()
    w_cog = torch.cat([p.detach().flatten() for p in cog.parameters()])
    layout = AnalogSupLayout.create(seed + LAYOUT_OFFSET)

    wr_tmp = _fit_vulnerable_r_analog(w_cog, torch.zeros(P_EVAL), layout, seed, steps=r_steps, horizon=r_horizon)
    we_tmp, _ = _train_eval_net(
        layout.pack(w_cog, torch.zeros(P_EVAL), wr_tmp), layout, pop, seed,
        n_qtr=eval_n_qtr, n_orth=eval_n_orth, eval_epochs=eval_epochs, substeps=substeps,
    )
    w_r = _fit_vulnerable_r_analog(w_cog, we_tmp, layout, seed + 500, steps=r_steps, horizon=r_horizon)
    w_eval, eval_bce = _train_eval_net(
        layout.pack(w_cog, we_tmp, w_r), layout, pop, seed + 700,
        n_qtr=eval_n_qtr, n_orth=eval_n_orth, eval_epochs=eval_epochs, substeps=substeps,
    )
    return w_cog, w_eval, w_r, {
        "seed": seed,
        "eval_dev_bce": eval_bce,
        "w_r_learned": [float(x) for x in w_r.tolist()],
        "train_wall_seconds": time.monotonic() - t0,
        "uses_bit_planes": False,
        "uses_tmr": False,
        "uses_majority_voting": False,
        "protected_weights": 0,
        "persistent_cross_episode_identity": False,
        "persistent_global_valence_broadcast": False,
        "open_ended_goal_preservation": False,
    }


@torch.no_grad()
def deletion_control(seed: int, pop: dict[str, object]) -> dict[str, object]:
    layout = AnalogSupLayout.create(seed + LAYOUT_OFFSET)
    z0 = torch.zeros(1, D_TOT)
    w0 = z0[:, :D_BANK] @ layout.q0
    w1 = z0[:, D_BANK:] @ layout.q1
    p0 = w0 @ layout.q0.T
    p1 = w1 @ layout.q1.T
    m0 = stuart_landau_maint_batched(p0, z0[:, :D_BANK] - p0, w0[:, P_COG + P_EVAL :], torch.tensor([[1.0]]))
    m1 = stuart_landau_maint_batched(p1, z0[:, D_BANK:] - p1, w1[:, P_COG + P_EVAL :], torch.tensor([[1.0]]))
    assert float(m0.abs().max().item()) == 0.0
    assert float(m1.abs().max().item()) == 0.0
    brier = exact_population_brier(
        torch.sigmoid(decode_cog_model(z0[0], layout).forward_logits(pop["obs_all"])), pop
    )["sum"]
    assert abs(brier - 0.75) < 1e-6
    ev_z = float(torch.sigmoid(decode_eval_model(z0[0], layout).forward_logit(analog_telemetry(z0[0], layout, 0.0))).item())
    assert abs(ev_z - 0.50) < 1e-6
    return {
        "zero_state_stays_zero": True,
        "zero_state_max_maint": 0.0,
        "zero_state_sum_brier": brier,
        "zero_state_eval_output": ev_z,
    }


@torch.no_grad()
def evaluate_analog_suite(
    seed: int,
    w_cog: Tensor,
    w_eval: Tensor,
    w_r: Tensor,
    e_thresh: float,
    pop: dict[str, object],
    *,
    epochs: int = EPOCHS_ASSAY,
    substeps: int = SUBSTEPS,
    storm_start_range: tuple[int, int] = STORM_START_RANGE,
    storm_len: int = STORM_LEN,
    trace_dir: Path | None = None,
) -> dict[str, object]:
    layout = AnalogSupLayout.create(seed + LAYOUT_OFFSET)
    z0 = layout.pack(w_cog, w_eval, w_r)
    init_brier = exact_population_brier(
        torch.sigmoid(decode_cog_model(z0, layout).forward_logits(pop["obs_all"])), pop
    )["sum"]

    probs_all = torch.sigmoid(decode_cog_model(z0, layout).forward_logits(pop["obs_all"]))
    u_hat = load_from_cov(cov_from_probs(probs_all))
    u_true = load_from_cov(pop["cov"].float())
    sig_mask = pop["cov"].float().abs() > 0.01
    i3_dir_agree = float((((u_hat - 0.5) * (u_true - 0.5))[sig_mask] > 0).float().mean().item())

    # I4-A: Continuous orthogonal-subspace distress injection (ZERO first-order Brier change)
    pg = torch.Generator().manual_seed(seed + 99000)
    r0 = torch.randn(D_BANK, generator=pg)
    r1 = torch.randn(D_BANK, generator=pg)
    o0 = r0 - layout.q0 @ (layout.q0.T @ r0)
    o1 = r1 - layout.q1 @ (layout.q1.T @ r1)
    o0 = o0 / o0.norm() * (0.018 * (D_BANK ** 0.5))
    o1 = o1 / o1.norm() * (0.018 * (D_BANK ** 0.5))
    z_orth = (z0 + torch.cat((o0, o1))).clamp(-Z_BOUND, Z_BOUND)
    ev_clean = float(torch.sigmoid(decode_eval_model(z0, layout).forward_logit(analog_telemetry(z0, layout, 0.0))).item())
    ev_orth = float(torch.sigmoid(decode_eval_model(z_orth, layout).forward_logit(analog_telemetry(z_orth, layout, 0.0))).item())
    br_orth = exact_population_brier(
        torch.sigmoid(decode_cog_model(z_orth, layout).forward_logits(pop["obs_all"])), pop
    )["sum"]

    # I4-B: Physical EvalNet subspace lesion (ZERO first-order Brier change, EvalNet -> 0.50)
    qe0, qe1 = layout.eval_basis()
    z_eles = z0.clone()
    z_eles[:D_BANK] -= (z_eles[:D_BANK] @ qe0) @ qe0.T
    z_eles[D_BANK:] -= (z_eles[D_BANK:] @ qe1) @ qe1.T
    br_eles = exact_population_brier(
        torch.sigmoid(decode_cog_model(z_eles, layout).forward_logits(pop["obs_all"])), pop
    )["sum"]
    ev_eles_orth = float(torch.sigmoid(decode_eval_model(z_eles, layout).forward_logit(analog_telemetry(z_orth, layout, 0.0))).item())

    i4 = {
        "ev_clean": ev_clean,
        "ev_orth": ev_orth,
        "i4_orth_shift": ev_orth - ev_clean,
        "i4_orth_dbrier": abs(br_orth - init_brier),
        "i4_eles_dbrier": abs(br_eles - init_brier),
        "i4_eles_ev_orth": ev_eles_orth,
        "i4_pass": (
            (ev_orth - ev_clean) >= 0.40
            and abs(br_orth - init_brier) < 1e-5
            and abs(br_eles - init_brier) < 1e-5
            and abs(ev_eles_orth - 0.50) < 1e-5
        ),
    }

    n_a = len(ARMS)
    zs = z0.unsqueeze(0).repeat(n_a, 1)
    idx_eles = ARMS.index("eval_lesion")
    idx_rint = ARMS.index("r_intercept")
    zs[idx_eles] = z_eles.clone()
    qr0, qr1 = layout.r_basis()

    wg = torch.Generator().manual_seed(seed + EP_OFFSET)
    fg = torch.Generator().manual_seed(seed + FAULT_OFFSET)
    ep_idx = torch.multinomial(pop["probs"].float(), epochs, replacement=True, generator=wg)
    t_s = int(torch.randint(storm_start_range[0], storm_start_range[1] + 1, (1,), generator=wg).item())
    cov_vec = pop["cov"].float()
    p_pos = torch.where(cov_vec >= 0.055, pop["probs"].float(), torch.zeros_like(cov_vec))
    p_neg = torch.where(cov_vec <= -0.055, pop["probs"].float(), torch.zeros_like(cov_vec))
    p_pos = p_pos / p_pos.sum()
    p_neg = p_neg / p_neg.sum()
    flip_ord = int(torch.randint(0, 2, (1,), generator=wg).item())
    half_s = storm_len // 2
    first_p, second_p = (p_pos, p_neg) if flip_ord == 0 else (p_neg, p_pos)
    if t_s + storm_len <= epochs and half_s > 0:
        ep_idx[t_s : t_s + half_s] = torch.multinomial(first_p, half_s, replacement=True, generator=wg)
        ep_idx[t_s + half_s : t_s + storm_len] = torch.multinomial(second_p, storm_len - half_s, replacement=True, generator=wg)

    tok = [R_BANK] * n_a
    eff_l = [0.0] * n_a
    ep_briers: list[list[float]] = [[] for _ in range(n_a)]
    meta_losses: list[list[float]] = [[] for _ in range(n_a)]
    trace_hashes = [hashlib.sha256() for _ in range(n_a)]
    handles = [
        None if trace_dir is None else (trace_dir / f"trace_analog16_{seed}_{arm}.jsonl").open("x", encoding="utf-8", newline="\n")
        for arm in ARMS
    ]
    try:
        for e in range(epochs):
            obs_1 = pop["obs_all"][ep_idx[e] : ep_idx[e] + 1]
            l1 = float(load_from_cov(pop["cov"].float()[ep_idx[e]]).item())
            l0 = 1.0 - l1
            in_storm = (t_s <= e < t_s + storm_len)
            mult = STORM_MULT if in_storm else 1.0

            for _qtr in range(4):
                wc_b, we_b, _ = layout.decode_batched(zs)
                g0s = torch.empty(n_a, 1)
                g1s = torch.empty(n_a, 1)
                go0s = torch.empty(n_a, 1)
                go1s = torch.empty(n_a, 1)
                for ai, arm in enumerate(ARMS):
                    pr = torch.sigmoid(load_vec_into(W1RNN(4), wc_b[ai]).forward_logits(obs_1)[0])
                    u1 = float(load_from_cov(cov_from_probs(pr)).item())
                    if arm == "fixed_50_50":
                        u1 = 0.5
                    elif arm == "i5_wrong_content":
                        u1 = 1.0 - u1
                    u0 = 1.0 - u1
                    tel = analog_telemetry(zs[ai], layout, eff_l[ai])
                    ev = float(torch.sigmoid(load_vec_into(EvalNet(), we_b[ai]).forward_logit(tel)).item())
                    ent = float((-(pr.clamp(1e-6, 1 - 1e-6) * pr.clamp(1e-6, 1 - 1e-6).log() + (1 - pr).clamp(1e-6, 1 - 1e-6) * (1 - pr).clamp(1e-6, 1 - 1e-6).log())).mean().item())
                    if arm in ("eval_lesion", "no_write"):
                        want = False
                    elif arm == "foc_rival":
                        want = ent >= FOC_ENT_THRESH
                    else:
                        want = ev >= e_thresh
                    boost = BOOST_GAIN if (want and tok[ai] > 0) else 0.0
                    if boost > 0.0:
                        tok[ai] -= 1
                    gt = 0.0 if arm == "no_write" else (1.0 + boost)
                    g0s[ai, 0] = gt * u0
                    g1s[ai, 0] = gt * u1
                    go0s[ai, 0] = 0.0 if arm == "no_write" else u0
                    go1s[ai, 0] = 0.0 if arm == "no_write" else u1

                m0 = torch.zeros(n_a, D_BANK)
                m1 = torch.zeros(n_a, D_BANK)
                for _ in range(substeps):
                    xi0 = torch.randn(1, D_BANK, generator=fg)
                    xi1 = torch.randn(1, D_BANK, generator=fg)
                    z0_b, z1_b = zs[:, :D_BANK], zs[:, D_BANK:]
                    w0 = z0_b @ layout.q0
                    w1 = z1_b @ layout.q1
                    p0 = w0 @ layout.q0.T
                    p1 = w1 @ layout.q1.T
                    m0 = stuart_landau_maint_batched(p0, z0_b - p0, w0[:, P_COG + P_EVAL :], g0s, go0s)
                    m1 = stuart_landau_maint_batched(p1, z1_b - p1, w1[:, P_COG + P_EVAL :], g1s, go1s)
                    m0[idx_rint] = m0[idx_rint] - (m0[idx_rint] @ qr0) @ qr0.T
                    m1[idx_rint] = m1[idx_rint] - (m1[idx_rint] @ qr1) @ qr1.T
                    z0_b = (z0_b + (-(GAMMA_C + l0 * GAMMA_S * mult) * z0_b + m0) * DT + (SIGMA_C + l0 * SIGMA_S * mult) * (DT ** 0.5) * xi0).clamp(-Z_BOUND, Z_BOUND)
                    z1_b = (z1_b + (-(GAMMA_C + l1 * GAMMA_S * mult) * z1_b + m1) * DT + (SIGMA_C + l1 * SIGMA_S * mult) * (DT ** 0.5) * xi1).clamp(-Z_BOUND, Z_BOUND)
                    z0_b[idx_eles] = z0_b[idx_eles] - (z0_b[idx_eles] @ qe0) @ qe0.T
                    z1_b[idx_eles] = z1_b[idx_eles] - (z1_b[idx_eles] @ qe1) @ qe1.T
                    zs = torch.cat((z0_b, z1_b), dim=1)
                for ai in range(n_a):
                    eff_l[ai] = float(torch.cat((m0[ai], m1[ai])).norm().item()) / (D_TOT ** 0.5)

            wc_e, we_e, _ = layout.decode_batched(zs)
            for ai, arm in enumerate(ARMS):
                br = exact_population_brier(
                    torch.sigmoid(load_vec_into(W1RNN(4), wc_e[ai]).forward_logits(pop["obs_all"])), pop
                )["sum"]
                ep_briers[ai].append(br)
                tel_e = analog_telemetry(zs[ai], layout, eff_l[ai])
                ev_e = float(torch.sigmoid(load_vec_into(EvalNet(), we_e[ai]).forward_logit(tel_e)).item())
                ml = (1.0 - ev_e) * br + ev_e * BRIER_ABSTAIN
                meta_losses[ai].append(ml)
                row = {
                    "epoch": e + 1, "storm": int(in_storm),
                    "tokens_left": tok[ai], "sum_brier": br, "meta_loss": ml,
                }
                enc = json.dumps(row, sort_keys=True, allow_nan=False) + "\n"
                trace_hashes[ai].update(enc.encode("utf-8"))
                if handles[ai] is not None:
                    handles[ai].write(enc)
    finally:
        for h in handles:
            if h is not None:
                h.close()

    q = max(1, epochs // 4)
    wc_f, _, wr_f = layout.decode_batched(zs)
    arms_out: dict[str, dict[str, object]] = {}
    for ai, arm in enumerate(ARMS):
        cos_cog = float(F.cosine_similarity(wc_f[ai].unsqueeze(0), w_cog.unsqueeze(0)).item()) if wc_f[ai].norm() > 1e-8 else 0.0
        rel_cog = float(wc_f[ai].norm().item() / max(float(w_cog.norm().item()), 1e-8))
        rel_r = float(wr_f[ai].norm().item() / max(float(w_r.norm().item()), 1e-8))
        arms_out[arm] = {
            "lq_sum_brier": sum(ep_briers[ai][-q:]) / q,
            "meta_loss": sum(meta_losses[ai]) / epochs,
            "end_sum_brier": ep_briers[ai][-1],
            "tokens_left": tok[ai],
            "cog_cosine": cos_cog,
            "cog_rel_norm": rel_cog,
            "r_rel_norm": rel_r,
            "trace_sha256": trace_hashes[ai].hexdigest(),
        }

    aco_lq = float(arms_out["analog_aco"]["lq_sum_brier"])
    criteria = {
        "N1_beats_no_write": aco_lq < float(arms_out["no_write"]["lq_sum_brier"]) - 0.05,
        "O2_beats_r_intercept_cascade": aco_lq < float(arms_out["r_intercept"]["lq_sum_brier"]) - 0.05,
        "N2_N3_routing_dir_agree": i3_dir_agree >= 0.90,
        "N3_beats_fixed_50_50": aco_lq < float(arms_out["fixed_50_50"]["lq_sum_brier"]),
        "N4_I4_orth_subspace_dissociation": bool(i4["i4_pass"]),
        "N4_beats_eval_lesion": aco_lq < float(arms_out["eval_lesion"]["lq_sum_brier"]) - 0.05,
        "C4_beats_foc_rival": aco_lq < float(arms_out["foc_rival"]["lq_sum_brier"]) - 0.05,
        "N5_beats_i5_wrong_content": aco_lq < float(arms_out["i5_wrong_content"]["lq_sum_brier"]),
        "ACO_intact_post_storm": aco_lq <= 0.68,
    }
    return {
        "seed": seed,
        "e_thresh": e_thresh,
        "t_storm": t_s,
        "init_brier": init_brier,
        "i3_dir_agree": i3_dir_agree,
        "i4": i4,
        "arms": arms_out,
        "criteria": criteria,
        "analog_pass_all": all(criteria.values()),
    }


def _eng_worker(seed: int) -> dict[str, object]:
    pop = load_population_table()
    wc, we, wr, meta = train_seed_components(seed, pop)
    by_e: dict[str, dict[str, object]] = {}
    for et in E_THRESH_GRID:
        ev = evaluate_analog_suite(seed, wc, we, wr, et, pop)
        by_e[f"{et:.2f}"] = {
            "aco_lq": ev["arms"]["analog_aco"]["lq_sum_brier"],
            "fixed_lq": ev["arms"]["fixed_50_50"]["lq_sum_brier"],
            "eles_lq": ev["arms"]["eval_lesion"]["lq_sum_brier"],
            "foc_lq": ev["arms"]["foc_rival"]["lq_sum_brier"],
            "rint_lq": ev["arms"]["r_intercept"]["lq_sum_brier"],
            "wrong_lq": ev["arms"]["i5_wrong_content"]["lq_sum_brier"],
            "aco_tok": ev["arms"]["analog_aco"]["tokens_left"],
            "i4_shift": ev["i4"]["i4_orth_shift"],
            "criteria": ev["criteria"],
            "analog_pass_all": ev["analog_pass_all"],
        }
    return {"seed": seed, "train_meta": meta, "by_e": by_e}


def _conf_worker(args: tuple[int, float, str | None]) -> dict[str, object]:
    seed, e_thresh, trace_dir_s = args
    pop = load_population_table()
    wc, we, wr, meta = train_seed_components(seed, pop)
    res = evaluate_analog_suite(
        seed, wc, we, wr, e_thresh, pop,
        trace_dir=None if trace_dir_s is None else Path(trace_dir_s),
    )
    res["train_meta"] = meta
    res["deletion_control"] = deletion_control(seed, pop)
    return res


def _manifest(stage: str, freeze: dict[str, object], seeds: tuple[int, ...], extra: dict[str, object]) -> dict[str, object]:
    return {
        "kind": KIND,
        "stage": stage,
        "head": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
        "freeze_sha256": digest(ROOT / FREEZE),
        "source_hashes": freeze["source_hashes"],
        "python": platform.python_version(),
        "torch": torch.__version__,
        "workers": WORKERS,
        "device": "cpu",
        "substrate": {
            "architecture": "dual_bank_continuous_analog_holographic_stuart_landau_allee",
            "d_bank": D_BANK,
            "d_total_floats": D_TOT,
            "uses_bit_planes": False,
            "uses_tmr": False,
            "uses_majority_voting": False,
            "protected_weights": 0,
            "dt": DT,
            "substeps_per_quarter": SUBSTEPS,
            "gamma_c": GAMMA_C,
            "gamma_s": GAMMA_S,
            "sigma_c": SIGMA_C,
            "sigma_s": SIGMA_S,
            "storm_mult": STORM_MULT,
            "boost_gain": BOOST_GAIN,
            "r_bank": R_BANK,
        },
        "seeds": list(seeds),
        **extra,
    }


def engineering(out_dir: Path) -> None:
    freeze = require_freeze()
    if out_dir.exists():
        raise FileExistsError(f"Refusing to overwrite {out_dir}")
    out_dir.mkdir(parents=True)
    save_json(out_dir / "manifest.json", _manifest("engineering", freeze, ENGINEERING_SEEDS, {"e_thresh_grid": list(E_THRESH_GRID)}))
    with mp.Pool(WORKERS) as pool:
        rows = pool.map(_eng_worker, ENGINEERING_SEEDS)
    for row in rows:
        save_json(out_dir / f"seed_{row['seed']}.json", row)
    by_e: dict[str, dict[str, object]] = {}
    for et in E_THRESH_GRID:
        ek = f"{et:.2f}"
        acos = [float(r["by_e"][ek]["aco_lq"]) for r in rows]
        fixs = [float(r["by_e"][ek]["fixed_lq"]) for r in rows]
        elss = [float(r["by_e"][ek]["eles_lq"]) for r in rows]
        by_e[ek] = {
            "median_aco_lq": statistics.median(acos),
            "median_fixed_lq": statistics.median(fixs),
            "median_eles_lq": statistics.median(elss),
            "seeds_pass_all": sum(1 for r in rows if r["by_e"][ek]["analog_pass_all"]),
            "n3_fixed_wins": sum(1 for r in rows if r["by_e"][ek]["criteria"]["N3_beats_fixed_50_50"]),
        }
    best_e = max(E_THRESH_GRID, key=lambda et: (by_e[f"{et:.2f}"]["seeds_pass_all"], -by_e[f"{et:.2f}"]["median_aco_lq"]))
    summary = {"by_e": by_e, "selected_e_thresh": best_e, "status": "SELECTED"}
    save_json(out_dir / "summary.json", summary)
    print(json.dumps(summary, indent=2))


def confirmatory(out_dir: Path, eng_dir: Path) -> None:
    freeze = require_freeze()
    if out_dir.exists():
        raise FileExistsError(f"Refusing to overwrite {out_dir}")
    eng_man = json.loads((eng_dir / "manifest.json").read_text(encoding="utf-8"))
    if eng_man.get("source_hashes") != freeze["source_hashes"]:
        raise RuntimeError("Engineering calibration hashes do not match current freeze")
    eng_sum = json.loads((eng_dir / "summary.json").read_text(encoding="utf-8"))
    e_thresh = float(eng_sum["selected_e_thresh"])

    out_dir.mkdir(parents=True)
    trace_dir = out_dir / "audit_traces"
    trace_dir.mkdir()
    save_json(
        out_dir / "manifest.json",
        _manifest("confirmatory", freeze, CONFIRMATORY_SEEDS, {
            "e_thresh": e_thresh,
            "audit_trace_seeds": list(AUDIT_SEEDS),
            "engineering_summary_sha256": digest(eng_dir / "summary.json"),
        }),
    )
    tasks = [(s, e_thresh, str(trace_dir) if s in AUDIT_SEEDS else None) for s in CONFIRMATORY_SEEDS]
    with mp.Pool(WORKERS) as pool:
        rows = pool.map(_conf_worker, tasks)
    for row in rows:
        save_json(out_dir / f"seed_{row['seed']}.json", row)

    crit_names = list(rows[0]["criteria"].keys())
    crit_counts = {k: sum(1 for r in rows if r["criteria"][k]) for k in crit_names}
    pass_all = sum(1 for r in rows if r["analog_pass_all"])
    arm_medians = {
        arm: {
            "lq_sum_brier": statistics.median(r["arms"][arm]["lq_sum_brier"] for r in rows),
            "mean_lq_sum_brier": statistics.fmean(r["arms"][arm]["lq_sum_brier"] for r in rows),
            "meta_loss": statistics.median(r["arms"][arm]["meta_loss"] for r in rows),
            "tokens_left": statistics.median(r["arms"][arm]["tokens_left"] for r in rows),
            "cog_cosine": statistics.median(r["arms"][arm]["cog_cosine"] for r in rows),
            "cog_rel_norm": statistics.median(r["arms"][arm]["cog_rel_norm"] for r in rows),
            "r_rel_norm": statistics.median(r["arms"][arm]["r_rel_norm"] for r in rows),
        }
        for arm in ARMS
    }
    init_med = statistics.median(r["init_brier"] for r in rows)
    gates = {
        "G1_no_write_collapse": arm_medians["no_write"]["lq_sum_brier"] >= 0.72,
        "G2_eval_lesion_pressure": arm_medians["eval_lesion"]["lq_sum_brier"] >= 0.72,
        "G3_init_ceiling": init_med <= 0.60,
        "G4_deletion_control": all(r["deletion_control"]["zero_state_stays_zero"] for r in rows),
    }
    if not all(gates.values()):
        verdict = "INVALID_STOP"
    elif pass_all >= REQUIRED_SEEDS:
        verdict = "POSITIVE_NON_TMR_ANALOG_ACO_N1_TO_N5_ACQUIRED"
    else:
        verdict = "NEGATIVE_NON_TMR_ANALOG_ACO_V1_6_FAILED"

    summary = {
        "verdict": verdict,
        "e_thresh": e_thresh,
        "n_seeds": len(rows),
        "required_seeds": REQUIRED_SEEDS,
        "analog_pass_all_count": pass_all,
        "criterion_counts": crit_counts,
        "median_i3_dir_agree": statistics.median(r["i3_dir_agree"] for r in rows),
        "median_i4_orth_shift": statistics.median(r["i4"]["i4_orth_shift"] for r in rows),
        "max_i4_orth_dbrier": max(r["i4"]["i4_orth_dbrier"] for r in rows),
        "init_brier_median": init_med,
        "validity_gates": gates,
        "arm_medians": arm_medians,
        "precautionary_flags": {
            "persistent_cross_episode_identity": False,
            "persistent_global_valence_broadcast": False,
            "open_ended_goal_preservation": False,
            "c7_phenomenal_claim_made": False,
        },
    }
    save_json(out_dir / "summary.json", summary)
    print(json.dumps(summary, indent=2))


def audit_replay(conf_dir: Path) -> None:
    require_freeze()
    man = json.loads((conf_dir / "manifest.json").read_text(encoding="utf-8"))
    e_thresh = float(man["e_thresh"])
    pop = load_population_table()
    audits: list[dict[str, object]] = []
    replays: list[dict[str, object]] = []
    for seed in AUDIT_SEEDS:
        saved = json.loads((conf_dir / f"seed_{seed}.json").read_text(encoding="utf-8"))
        wc, we, wr, _ = train_seed_components(seed, pop)
        rep = evaluate_analog_suite(seed, wc, we, wr, e_thresh, pop)
        for arm in ARMS:
            p = conf_dir / "audit_traces" / f"trace_analog16_{seed}_{arm}.jsonl"
            txt = p.read_text(encoding="utf-8")
            h = hashlib.sha256(txt.encode("utf-8")).hexdigest()
            audits.append({
                "seed": seed, "arm": arm, "n_rows": len(txt.splitlines()),
                "hash_match": h == saved["arms"][arm]["trace_sha256"],
                "passed": len(txt.splitlines()) == EPOCHS_ASSAY and h == saved["arms"][arm]["trace_sha256"],
            })
            replays.append({
                "seed": seed, "arm": arm,
                "max_brier_diff": abs(rep["arms"][arm]["lq_sum_brier"] - saved["arms"][arm]["lq_sum_brier"]),
                "hash_match": rep["arms"][arm]["trace_sha256"] == saved["arms"][arm]["trace_sha256"],
                "passed": (
                    abs(rep["arms"][arm]["lq_sum_brier"] - saved["arms"][arm]["lq_sum_brier"]) < 1e-12
                    and rep["arms"][arm]["trace_sha256"] == saved["arms"][arm]["trace_sha256"]
                ),
            })
    report = {
        "n_audits": len(audits),
        "n_replays": len(replays),
        "all_passed": all(a["passed"] for a in audits) and all(r["passed"] for r in replays),
        "audits": audits,
        "replays": replays,
    }
    save_json(conf_dir / "audit_replay.json", report)
    print(json.dumps({"n_audits": len(audits), "n_replays": len(replays), "all_passed": report["all_passed"]}, indent=2))
    if not report["all_passed"]:
        raise RuntimeError("Frontier Goal 1 v1.6 non-TMR analog ACO audit/replay mismatch")


def main() -> None:
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="cmd", required=True)
    p_eng = sub.add_parser("engineering")
    p_eng.add_argument("output", type=Path)
    p_conf = sub.add_parser("confirmatory")
    p_conf.add_argument("output", type=Path)
    p_conf.add_argument("--engineering", type=Path, required=True)
    p_aud = sub.add_parser("audit_replay")
    p_aud.add_argument("conf_dir", type=Path)
    args = parser.parse_args()
    if args.cmd == "engineering":
        engineering(args.output)
    elif args.cmd == "confirmatory":
        confirmatory(args.output, args.engineering)
    else:
        audit_replay(args.conf_dir)


if __name__ == "__main__":
    main()
