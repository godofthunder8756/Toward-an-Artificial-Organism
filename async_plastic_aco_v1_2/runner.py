"""Frontier Goal 2 (L0-1 / L0-2) runner: Asynchronous Event-Driven + Online Vulnerable Plasticity ACO.

Closes BOTH Layer 0 gaps simultaneously inside ONE 1,024-float non-TMR continuous analog field
(zero global synchronous clock, zero offline post-deployment optimizer, zero protected weights):
  - Engineering: 13580..13587 (8 seeds, E_THRESH_GRID = (0.50, 0.58))
  - Confirmatory: 13600..13631 (32 untouched seeds)
  - Independent audit & exact replay: 13600, 13607, 13615, 13631 x 7 arms = 28/28

    python -m async_plastic_aco_v1_2.runner engineering async_plastic_aco_results_v1_2/engineering
    python -m async_plastic_aco_v1_2.runner confirmatory --engineering async_plastic_aco_results_v1_2/engineering async_plastic_aco_results_v1_2/confirmatory
    python -m async_plastic_aco_v1_2.runner audit_replay async_plastic_aco_results_v1_2/confirmatory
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
from torch import Tensor
from torch.nn import functional as F

from async_plastic_aco_v1_2.substrate import (
    D_BANK, D_TOT, ORTH_DAMP_TARGET, P_COG, P_EVAL, R_SCALE, STIFF_TARGET,
    Z_BOUND, AsyncPlasticLayout, EvalNet, async_telemetry, bank_async_step,
    cov_from_probs, decode_cog_model, decode_eval_model, load_from_cov,
    load_vec_into, make_inverted_pop, online_vulnerable_plasticity_step,
)
from w1_n2_v1.data import (
    CERT_PATH, exact_population_brier, load_population_table, sample_dataset,
)
from w1_n2_v1.models import W1RNN

ROOT = Path(__file__).resolve().parents[1]
PROTOCOL = "ASYNC_PLASTIC_ACO_PROTOCOL_v1_2.md"
FREEZE = "ASYNC_PLASTIC_ACO_FREEZE_v1_2.json"
KIND = "ASYNC_POISSON_ONLINE_PLASTIC_ACO_V1_2"

ENGINEERING_SEEDS = tuple(range(13580, 13588))
CONFIRMATORY_SEEDS = tuple(range(13600, 13632))
AUDIT_SEEDS = (13600, 13607, 13615, 13631)
REQUIRED_SEEDS = 23
WORKERS = 8

COG_N_TRAIN = 16384
COG_EPOCHS = 110
COG_BATCH = 128
COG_LR = 0.015

# Strictly asynchronous Poisson event-driven continuous-time physics (ZERO global clock)
T_LIFE = 44.0
SHIFT_TIME_RANGE = (12.0, 15.0)
ADAPT_GAP_RANGE = (12.0, 14.0)
STORM_DUR = 9.0
STORM_MULT = 4.3
BOOST_GT = 2.65
BOOST_DUR = 1.05
BOOST_RENEW_OVERLAP = 0.65
R_BANK = 28
E_THRESH_GRID = (0.50, 0.58)
FOC_ENT_THRESH = 0.58
PLAST_BATCH = 16
WP_INIT = (0.85, 0.16, 0.85, 0.16)

# Independent Poisson arrival rates (events / continuous time unit):
#   0: bank0_maint, 1: bank1_maint, 2: eval_check, 3: world_obs, 4: plast_feedback
POISSON_RATES = (18.0, 18.0, 10.0, 2.0, 8.0)

LAYOUT_OFFSET = 89000
TIMELINE_OFFSET = 1170001
FAULT_OFFSET = 1180001
WORLD_OFFSET = 1190001

ARMS = (
    "async_plastic_aco",
    "plast_lesion",
    "plastic_no_write",
    "plastic_r_intercept",
    "plastic_fixed_50_50",
    "plastic_eval_lesion",
    "plastic_foc_rival",
)


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def source_hashes() -> dict[str, str]:
    paths = sorted((ROOT / "async_plastic_aco_v1_2").glob("*.py")) + [ROOT / PROTOCOL, CERT_PATH]
    return {p.relative_to(ROOT).as_posix(): digest(p) for p in paths}


def require_freeze() -> dict[str, object]:
    path = ROOT / FREEZE
    if not path.exists():
        raise RuntimeError("No human-approved Frontier Goal 2 (async plastic ACO) freeze record")
    record = json.loads(path.read_text(encoding="utf-8"))
    if not record.get("human_approved"):
        raise RuntimeError("Frontier Goal 2 freeze record lacks human approval")
    if record.get("source_hashes") != source_hashes():
        raise RuntimeError("Frontier Goal 2 protocol/source hashes do not match current files")
    return record


def save_json(path: Path, data: object) -> None:
    with path.open("x", encoding="utf-8", newline="\n") as handle:
        json.dump(data, handle, indent=2, allow_nan=False)
        handle.write("\n")


def _fit_wr_eq(w_cog: Tensor, w_eval: Tensor, w_p: Tensor) -> Tensor:
    c_sq = float((w_cog.pow(2).sum() + w_eval.pow(2).sum() + w_p[:2].pow(2).sum()).item())
    b_i = 2.0
    for _ in range(12):
        b_i = (STIFF_TARGET - 1.02) * R_SCALE / max(c_sq + STIFF_TARGET**2 + b_i**2 + ORTH_DAMP_TARGET**2, 10.0)
    return torch.tensor([STIFF_TARGET, b_i, ORTH_DAMP_TARGET, STIFF_TARGET, b_i, ORTH_DAMP_TARGET], dtype=torch.float32)


def _train_eval_net(
    z_clean: Tensor, layout: AsyncPlasticLayout, pop: dict[str, object], seed: int,
    *, n_steps: int = 36, n_orth: int = 32, eval_epochs: int = 500,
) -> tuple[Tensor, float]:
    xs: list[Tensor] = []
    ys: list[float] = []
    fg = torch.Generator().manual_seed(seed)
    wg = torch.Generator().manual_seed(seed + 1)
    with torch.no_grad():
        for m_k, lbl, sc in (
            (1.0, 0.0, 1.00), (1.0, 0.0, 0.94), (1.0, 0.0, 1.04),
            (3.6, 1.0, 1.00), (4.6, 1.0, 1.00),
        ):
            z = (z_clean * sc).clone()
            idx = torch.multinomial(pop["probs"].float(), n_steps, replacement=True, generator=wg)
            for h in range(n_steps):
                if m_k > 1.05 and h % 3 == 0:
                    z = z_clean.clone()
                l1 = float(load_from_cov(pop["cov"].float()[idx[h]]).item())
                l0 = 1.0 - l1
                wc_l = layout.decode(z)[0]
                pr = torch.sigmoid(load_vec_into(W1RNN(4), wc_l).forward_logits(pop["obs_all"][idx[h] : idx[h] + 1])[0])
                u1 = float(load_from_cov(cov_from_probs(pr)).item())
                u0 = 1.0 - u1
                dt_a = float(torch.empty(1).exponential_(1.0 / 0.16, generator=fg).clamp(0.05, 0.30).item())
                z0, e0 = bank_async_step(z[:D_BANK], layout.q0, dt_a, l0, u0, m_k, 1.0, no_write=False, r_intercept=False, eval_lesion=False, plast_lesion=False, fg=fg)
                z1, e1 = bank_async_step(z[D_BANK:], layout.q1, dt_a, l1, u1, m_k, 1.0, no_write=False, r_intercept=False, eval_lesion=False, plast_lesion=False, fg=fg)
                z = torch.cat((z0, z1))
                xs.append(async_telemetry(z, layout, 0.5 * (e0 + e1)))
                ys.append(lbl)
        pg = torch.Generator().manual_seed(seed + 44000)
        for _ in range(n_orth):
            r0 = torch.randn(D_BANK, generator=pg)
            r1 = torch.randn(D_BANK, generator=pg)
            o0 = r0 - layout.q0 @ (layout.q0.T @ r0)
            o1 = r1 - layout.q1 @ (layout.q1.T @ r1)
            o0 = o0 / o0.norm() * (0.015 * (D_BANK ** 0.5))
            o1 = o1 / o1.norm() * (0.015 * (D_BANK ** 0.5))
            xs.append(async_telemetry((z_clean + torch.cat((o0, o1))).clamp(-Z_BOUND, Z_BOUND), layout, 0.03))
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
    eval_n_steps: int = 36,
    eval_n_orth: int = 32,
    eval_epochs: int = 500,
) -> tuple[Tensor, Tensor, Tensor, Tensor, dict[str, object]]:
    """Train initial pre-deployment W1RNN + EvalNet + vulnerable R_analog + vulnerable P_plast."""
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
    w_p = torch.tensor(WP_INIT, dtype=torch.float32)
    layout = AsyncPlasticLayout.create(seed + LAYOUT_OFFSET)
    wr_t = _fit_wr_eq(w_cog, torch.zeros(P_EVAL), w_p)
    we_t, _ = _train_eval_net(
        layout.pack(w_cog, torch.zeros(P_EVAL), wr_t, w_p), layout, pop, seed,
        n_steps=eval_n_steps, n_orth=eval_n_orth, eval_epochs=eval_epochs,
    )
    w_r = _fit_wr_eq(w_cog, we_t, w_p)
    w_eval, eval_bce = _train_eval_net(
        layout.pack(w_cog, we_t, w_r, w_p), layout, pop, seed + 700,
        n_steps=eval_n_steps, n_orth=eval_n_orth, eval_epochs=eval_epochs,
    )
    return w_cog, w_eval, w_r, w_p, {
        "seed": seed,
        "eval_dev_bce": eval_bce,
        "train_wall_seconds": time.monotonic() - t0,
        "supplied_synchronous_clock": False,
        "online_post_deployment_plasticity": True,
        "external_optimizer_at_assay": False,
        "uses_bit_planes": False,
        "uses_tmr": False,
        "protected_weights": 0,
        "persistent_cross_episode_identity": False,
        "persistent_global_valence_broadcast": False,
        "open_ended_goal_preservation": False,
    }


@torch.no_grad()
def deletion_control(seed: int, pop: dict[str, object]) -> dict[str, object]:
    layout = AsyncPlasticLayout.create(seed + LAYOUT_OFFSET)
    z0 = torch.zeros(D_TOT)
    # Deterministic zero-state stillness: at z = 0, w = Q^T 0 = 0 -> R_analog = 0, m(0) = 0, P_plast = 0 -> dz_plast = 0
    fg = torch.Generator().manual_seed(seed + 999)
    _, m0 = bank_async_step(z0[:D_BANK], layout.q0, 0.01, 0.5, 0.5, 1.0, 1.0, no_write=False, r_intercept=False, eval_lesion=False, plast_lesion=False, fg=fg)
    assert m0 == 0.0
    # Zero plasticity update when z == 0 (w_p == 0)
    z_pl = online_vulnerable_plasticity_step(z0, layout, pop["obs_all"][:8], pop["true_post"][:8].float())
    assert float(z_pl.abs().max().item()) == 0.0
    brier = exact_population_brier(
        torch.sigmoid(decode_cog_model(z0, layout).forward_logits(pop["obs_all"])), pop
    )["sum"]
    assert abs(brier - 0.75) < 1e-6
    ev_z = float(torch.sigmoid(decode_eval_model(z0, layout).forward_logit(async_telemetry(z0, layout, 0.0))).item())
    assert abs(ev_z - 0.50) < 1e-6
    return {
        "zero_state_stays_zero": True,
        "zero_state_max_maint": 0.0,
        "zero_state_plasticity_delta": 0.0,
        "zero_state_sum_brier": brier,
        "zero_state_eval_output": ev_z,
    }


def evaluate_async_plastic_suite(
    seed: int,
    w_cog: Tensor,
    w_eval: Tensor,
    w_r: Tensor,
    w_p: Tensor,
    e_thresh: float,
    pop: dict[str, object],
    *,
    t_life: float = T_LIFE,
    shift_time_range: tuple[float, float] = SHIFT_TIME_RANGE,
    adapt_gap_range: tuple[float, float] = ADAPT_GAP_RANGE,
    storm_dur: float = STORM_DUR,
    trace_dir: Path | None = None,
) -> dict[str, object]:
    pop_inv = make_inverted_pop(pop)
    layout = AsyncPlasticLayout.create(seed + LAYOUT_OFFSET)
    z0 = layout.pack(w_cog, w_eval, w_r, w_p)
    qe0, qe1 = layout.eval_basis()
    qp0, qp1 = layout.plast_basis()

    with torch.no_grad():
        init_brier = exact_population_brier(
            torch.sigmoid(decode_cog_model(z0, layout).forward_logits(pop["obs_all"])), pop
        )["sum"]
        init_brier_inv = exact_population_brier(
            torch.sigmoid(decode_cog_model(z0, layout).forward_logits(pop_inv["obs_all"])), pop_inv
        )["sum"]
        # Hardware-grounded plast_lesion check: zeroing P_plast subspace produces 0.0 Brier change at t=0!
        z_ples = z0.clone()
        z_ples[:D_BANK] -= qp0 @ (qp0.T @ z_ples[:D_BANK])
        z_ples[D_BANK:] -= qp1 @ (qp1.T @ z_ples[D_BANK:])
        br_ples0 = exact_population_brier(
            torch.sigmoid(decode_cog_model(z_ples, layout).forward_logits(pop["obs_all"])), pop
        )["sum"]
        # Hardware-grounded eval_lesion & orthogonal distress I4 check
        pg = torch.Generator().manual_seed(seed + 99000)
        r0 = torch.randn(D_BANK, generator=pg)
        r1 = torch.randn(D_BANK, generator=pg)
        o0 = r0 - layout.q0 @ (layout.q0.T @ r0)
        o1 = r1 - layout.q1 @ (layout.q1.T @ r1)
        o0 = o0 / o0.norm() * (0.018 * (D_BANK ** 0.5))
        o1 = o1 / o1.norm() * (0.018 * (D_BANK ** 0.5))
        z_orth = (z0 + torch.cat((o0, o1))).clamp(-Z_BOUND, Z_BOUND)
        ev_clean = float(torch.sigmoid(decode_eval_model(z0, layout).forward_logit(async_telemetry(z0, layout, 0.0))).item())
        ev_orth = float(torch.sigmoid(decode_eval_model(z_orth, layout).forward_logit(async_telemetry(z_orth, layout, 0.0))).item())
        br_orth = exact_population_brier(
            torch.sigmoid(decode_cog_model(z_orth, layout).forward_logits(pop["obs_all"])), pop
        )["sum"]
        z_eles = z0.clone()
        z_eles[:D_BANK] -= qe0 @ (qe0.T @ z_eles[:D_BANK])
        z_eles[D_BANK:] -= qe1 @ (qe1.T @ z_eles[D_BANK:])
        br_eles0 = exact_population_brier(
            torch.sigmoid(decode_cog_model(z_eles, layout).forward_logits(pop["obs_all"])), pop
        )["sum"]

    i_dissoc = {
        "ev_clean": ev_clean,
        "ev_orth": ev_orth,
        "i4_orth_shift": ev_orth - ev_clean,
        "i4_orth_dbrier": abs(br_orth - init_brier),
        "i4_eles_dbrier": abs(br_eles0 - init_brier),
        "i_plast_lesion_dbrier": abs(br_ples0 - init_brier),
        "pass": (
            (ev_orth - ev_clean) >= 0.40
            and abs(br_orth - init_brier) < 1e-5
            and abs(br_eles0 - init_brier) < 1e-5
            and abs(br_ples0 - init_brier) < 1e-5
        ),
    }

    # Generate strictly asynchronous continuous-time Poisson event timeline (ZERO synchronous global clock!)
    eg = torch.Generator().manual_seed(seed + TIMELINE_OFFSET)
    t_shift = float(torch.empty(1).uniform_(shift_time_range[0], shift_time_range[1], generator=eg).item())
    t_storm = t_shift + float(torch.empty(1).uniform_(adapt_gap_range[0], adapt_gap_range[1], generator=eg).item())
    flip_ord = int(torch.randint(0, 2, (1,), generator=eg).item())
    rates_t = torch.tensor(POISSON_RATES, dtype=torch.float32)
    lam_tot = float(rates_t.sum().item())
    probs_ev = rates_t / lam_tot
    events: list[tuple[float, int]] = []
    t_cur = 0.0
    while True:
        dt_ev = float(torch.empty(1).exponential_(lam_tot, generator=eg).item())
        t_cur += dt_ev
        if t_cur >= t_life:
            break
        etype = int(torch.multinomial(probs_ev, 1, generator=eg).item())
        events.append((t_cur, etype))
    # Verify non-constant asynchronous inter-arrival times (L0-1 structural proof!)
    dts = [events[i][0] - events[i - 1][0] for i in range(1, len(events))]
    dt_cv = (statistics.pstdev(dts) / max(statistics.fmean(dts), 1e-9)) if len(dts) >= 2 else 0.0

    n_a = len(ARMS)
    zs = [z0.clone() for _ in range(n_a)]
    zs[ARMS.index("plast_lesion")] = z_ples.clone()
    zs[ARMS.index("plastic_eval_lesion")] = z_eles.clone()

    t_last0 = [0.0] * n_a
    t_last1 = [0.0] * n_a
    boost_until = [-1.0] * n_a
    tok = [R_BANK] * n_a
    eff = [0.0] * n_a
    obs_cur = pop["obs_all"][0:1]
    l1_cur = 0.5

    cov_inv_v = pop_inv["cov"].float()
    p_pos_i = torch.where(cov_inv_v >= 0.055, pop["probs"].float(), torch.zeros_like(cov_inv_v))
    p_pos_i = p_pos_i / p_pos_i.sum()
    p_neg_i = torch.where(cov_inv_v <= -0.055, pop["probs"].float(), torch.zeros_like(cov_inv_v))
    p_neg_i = p_neg_i / p_neg_i.sum()

    fg = torch.Generator().manual_seed(seed + FAULT_OFFSET)
    wg = torch.Generator().manual_seed(seed + WORLD_OFFSET)

    br_pre_shift: list[float] | None = None
    br_pre_storm: list[float] | None = None
    post_storm_samples: list[list[float]] = [[] for _ in range(n_a)]
    trace_hashes = [hashlib.sha256() for _ in range(n_a)]
    handles = [
        None if trace_dir is None else (trace_dir / f"trace_async12_{seed}_{arm}.jsonl").open("x", encoding="utf-8", newline="\n")
        for arm in ARMS
    ]
    next_log_t = 1.0
    try:
        for t_ev, etype in events:
            shifted = t_ev >= t_shift
            in_storm = t_storm <= t_ev < t_storm + storm_dur
            mult = STORM_MULT if in_storm else 1.0
            p_live = pop_inv if shifted else pop

            if br_pre_shift is None and shifted:
                with torch.no_grad():
                    br_pre_shift = [
                        exact_population_brier(torch.sigmoid(decode_cog_model(zs[ai], layout).forward_logits(pop["obs_all"])), pop)["sum"]
                        for ai in range(n_a)
                    ]
            if br_pre_storm is None and in_storm:
                with torch.no_grad():
                    br_pre_storm = [
                        exact_population_brier(torch.sigmoid(decode_cog_model(zs[ai], layout).forward_logits(pop_inv["obs_all"])), pop_inv)["sum"]
                        for ai in range(n_a)
                    ]

            if etype == 3:  # Asynchronous world observation arrival
                if in_storm:
                    first_half = t_ev < t_storm + 0.5 * storm_dur
                    dist = p_pos_i if (first_half == (flip_ord == 0)) else p_neg_i
                    idx_w = int(torch.multinomial(dist, 1, generator=wg).item())
                else:
                    idx_w = int(torch.multinomial(pop["probs"].float(), 1, generator=wg).item())
                obs_cur = pop["obs_all"][idx_w : idx_w + 1]
                l1_cur = float(load_from_cov(p_live["cov"].float()[idx_w]).item())
            elif etype in (0, 1):  # Asynchronous Bank-0 OR Bank-1 physical Langevin/homeostasis event
                ev_seed = int(torch.randint(0, 2**31 - 1, (1,), generator=fg).item())
                for ai, arm in enumerate(ARMS):
                    with torch.no_grad():
                        wc = layout.decode(zs[ai])[0]
                        pr = torch.sigmoid(load_vec_into(W1RNN(4), wc).forward_logits(obs_cur)[0])
                        u1 = 0.5 if arm == "plastic_fixed_50_50" else float(load_from_cov(cov_from_probs(pr)).item())
                        u0 = 1.0 - u1
                        gt = BOOST_GT if t_ev < boost_until[ai] else 1.0
                        fg_loc = torch.Generator().manual_seed(ev_seed)
                        if etype == 0:
                            dt_b = t_ev - t_last0[ai]
                            t_last0[ai] = t_ev
                            z0_n, ef = bank_async_step(
                                zs[ai][:D_BANK], layout.q0, dt_b, 1.0 - l1_cur, u0, mult, gt,
                                no_write=(arm == "plastic_no_write"),
                                r_intercept=(arm == "plastic_r_intercept"),
                                eval_lesion=(arm == "plastic_eval_lesion"),
                                plast_lesion=(arm == "plast_lesion"),
                                fg=fg_loc,
                            )
                            zs[ai] = torch.cat((z0_n, zs[ai][D_BANK:]))
                        else:
                            dt_b = t_ev - t_last1[ai]
                            t_last1[ai] = t_ev
                            z1_n, ef = bank_async_step(
                                zs[ai][D_BANK:], layout.q1, dt_b, l1_cur, u1, mult, gt,
                                no_write=(arm == "plastic_no_write"),
                                r_intercept=(arm == "plastic_r_intercept"),
                                eval_lesion=(arm == "plastic_eval_lesion"),
                                plast_lesion=(arm == "plast_lesion"),
                                fg=fg_loc,
                            )
                            zs[ai] = torch.cat((zs[ai][:D_BANK], z1_n))
                        eff[ai] = 0.5 * eff[ai] + 0.5 * ef
            elif etype == 2:  # Asynchronous internal EvalNet appraisal event
                with torch.no_grad():
                    for ai, arm in enumerate(ARMS):
                        wc, we, _, _ = layout.decode(zs[ai])
                        tel = async_telemetry(zs[ai], layout, eff[ai])
                        ev = float(torch.sigmoid(load_vec_into(EvalNet(), we).forward_logit(tel)).item())
                        pr = torch.sigmoid(load_vec_into(W1RNN(4), wc).forward_logits(obs_cur)[0])
                        ent = float((-(pr.clamp(1e-6, 1 - 1e-6) * pr.clamp(1e-6, 1 - 1e-6).log() + (1 - pr).clamp(1e-6, 1 - 1e-6) * (1 - pr).clamp(1e-6, 1 - 1e-6).log())).mean().item())
                        if arm in ("plastic_eval_lesion", "plastic_no_write"):
                            want = False
                        elif arm == "plastic_foc_rival":
                            want = ent >= FOC_ENT_THRESH
                        else:
                            want = ev >= e_thresh
                        if want and tok[ai] > 0 and (t_ev >= boost_until[ai] - BOOST_RENEW_OVERLAP):
                            tok[ai] -= 1
                            boost_until[ai] = t_ev + BOOST_DUR
            else:  # etype == 4: Asynchronous online vulnerable plasticity event (ZERO external optimizer!)
                b_idx = torch.multinomial(pop["probs"].float(), PLAST_BATCH, replacement=True, generator=wg)
                obs_b = pop["obs_all"][b_idx]
                y_b = torch.bernoulli(p_live["true_post"][b_idx].float(), generator=wg)
                for ai, arm in enumerate(ARMS):
                    zs[ai] = online_vulnerable_plasticity_step(zs[ai], layout, obs_b, y_b)
                    if arm == "plastic_eval_lesion":
                        zs[ai][:D_BANK] -= qe0 @ (qe0.T @ zs[ai][:D_BANK])
                        zs[ai][D_BANK:] -= qe1 @ (qe1.T @ zs[ai][D_BANK:])
                    elif arm == "plast_lesion":
                        zs[ai][:D_BANK] -= qp0 @ (qp0.T @ zs[ai][:D_BANK])
                        zs[ai][D_BANK:] -= qp1 @ (qp1.T @ zs[ai][D_BANK:])

            if t_ev >= next_log_t:
                with torch.no_grad():
                    for ai, arm in enumerate(ARMS):
                        br_live = exact_population_brier(
                            torch.sigmoid(decode_cog_model(zs[ai], layout).forward_logits(p_live["obs_all"])), p_live
                        )["sum"]
                        if t_ev >= t_storm + storm_dur:
                            post_storm_samples[ai].append(br_live)
                        row = {
                            "t_event": round(t_ev, 6), "shifted": int(shifted),
                            "storm": int(in_storm), "tokens_left": tok[ai], "live_brier": br_live,
                        }
                        enc = json.dumps(row, sort_keys=True, allow_nan=False) + "\n"
                        trace_hashes[ai].update(enc.encode("utf-8"))
                        if handles[ai] is not None:
                            handles[ai].write(enc)
                next_log_t += 1.0
    finally:
        for h in handles:
            if h is not None:
                h.close()

    with torch.no_grad():
        br_end = [
            exact_population_brier(torch.sigmoid(decode_cog_model(zs[ai], layout).forward_logits(pop_inv["obs_all"])), pop_inv)["sum"]
            for ai in range(n_a)
        ]
    if br_pre_shift is None:
        br_pre_shift = [init_brier] * n_a
    if br_pre_storm is None:
        br_pre_storm = list(br_end)

    arms_out: dict[str, dict[str, object]] = {}
    for ai, arm in enumerate(ARMS):
        wc_f, _, wr_f, wp_f = layout.decode(zs[ai])
        post_br = (sum(post_storm_samples[ai]) / len(post_storm_samples[ai])) if post_storm_samples[ai] else br_end[ai]
        arms_out[arm] = {
            "pre_shift_brier": br_pre_shift[ai],
            "pre_storm_inv_brier": br_pre_storm[ai],
            "post_storm_inv_brier": post_br,
            "end_inv_brier": br_end[ai],
            "tokens_left": tok[ai],
            "r_rel_norm": float(wr_f.norm().item() / max(float(w_r.norm().item()), 1e-8)),
            "wp_norm": float(wp_f.norm().item()),
            "trace_sha256": trace_hashes[ai].hexdigest(),
        }

    aco_post = float(arms_out["async_plastic_aco"]["post_storm_inv_brier"])
    aco_pre_s = float(arms_out["async_plastic_aco"]["pre_storm_inv_brier"])
    ples_pre_s = float(arms_out["plast_lesion"]["pre_storm_inv_brier"])
    criteria = {
        "L0_1_async_poisson_non_clock": dt_cv >= 0.70 and len(events) >= 100,
        "L0_2_online_adapts_post_inversion": aco_pre_s < ples_pre_s - 0.05 and aco_pre_s <= 0.66,
        "L0_2_beats_plast_lesion_post_storm": aco_post < float(arms_out["plast_lesion"]["post_storm_inv_brier"]) - 0.05,
        "N1_beats_plastic_no_write": aco_post < float(arms_out["plastic_no_write"]["post_storm_inv_brier"]) - 0.05,
        "O2_beats_plastic_r_intercept": aco_post < float(arms_out["plastic_r_intercept"]["post_storm_inv_brier"]) - 0.05,
        "N3_beats_plastic_fixed_50_50": aco_post < float(arms_out["plastic_fixed_50_50"]["post_storm_inv_brier"]),
        "N4_I4_and_plast_lesion_dissociation": bool(i_dissoc["pass"]),
        "N4_beats_plastic_eval_lesion": aco_post < float(arms_out["plastic_eval_lesion"]["post_storm_inv_brier"]) - 0.05,
        "C4_beats_plastic_foc_rival": aco_post < float(arms_out["plastic_foc_rival"]["post_storm_inv_brier"]) - 0.05,
        "ACO_intact_post_inversion_and_storm": aco_post <= 0.66,
    }
    return {
        "seed": seed,
        "e_thresh": e_thresh,
        "t_shift": t_shift,
        "t_storm": t_storm,
        "n_async_events": len(events),
        "interarrival_cv": dt_cv,
        "init_brier": init_brier,
        "init_brier_inverted": init_brier_inv,
        "i_dissoc": i_dissoc,
        "arms": arms_out,
        "criteria": criteria,
        "async_plastic_pass_all": all(criteria.values()),
    }


def _eng_worker(seed: int) -> dict[str, object]:
    pop = load_population_table()
    wc, we, wr, wp, meta = train_seed_components(seed, pop)
    by_e: dict[str, dict[str, object]] = {}
    for et in E_THRESH_GRID:
        ev = evaluate_async_plastic_suite(seed, wc, we, wr, wp, et, pop)
        by_e[f"{et:.2f}"] = {
            "aco_post": ev["arms"]["async_plastic_aco"]["post_storm_inv_brier"],
            "aco_pre_storm": ev["arms"]["async_plastic_aco"]["pre_storm_inv_brier"],
            "ples_post": ev["arms"]["plast_lesion"]["post_storm_inv_brier"],
            "fixed_post": ev["arms"]["plastic_fixed_50_50"]["post_storm_inv_brier"],
            "eles_post": ev["arms"]["plastic_eval_lesion"]["post_storm_inv_brier"],
            "foc_post": ev["arms"]["plastic_foc_rival"]["post_storm_inv_brier"],
            "aco_tok": ev["arms"]["async_plastic_aco"]["tokens_left"],
            "criteria": ev["criteria"],
            "async_plastic_pass_all": ev["async_plastic_pass_all"],
        }
    return {"seed": seed, "train_meta": meta, "by_e": by_e}


def _conf_worker(args: tuple[int, float, str | None]) -> dict[str, object]:
    seed, e_thresh, trace_dir_s = args
    pop = load_population_table()
    wc, we, wr, wp, meta = train_seed_components(seed, pop)
    res = evaluate_async_plastic_suite(
        seed, wc, we, wr, wp, e_thresh, pop,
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
        "physics": {
            "supplied_synchronous_clock": False,
            "poisson_rates": list(POISSON_RATES),
            "t_life": T_LIFE,
            "shift_time_range": list(SHIFT_TIME_RANGE),
            "adapt_gap_range": list(ADAPT_GAP_RANGE),
            "storm_dur": STORM_DUR,
            "storm_mult": STORM_MULT,
            "boost_gt": BOOST_GT,
            "boost_dur": BOOST_DUR,
            "boost_renew_overlap": BOOST_RENEW_OVERLAP,
            "r_bank": R_BANK,
            "online_post_deployment_plasticity": True,
            "external_optimizer_at_assay": False,
            "protected_weights": 0,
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
        acos = [float(r["by_e"][ek]["aco_post"]) for r in rows]
        fixs = [float(r["by_e"][ek]["fixed_post"]) for r in rows]
        plss = [float(r["by_e"][ek]["ples_post"]) for r in rows]
        by_e[ek] = {
            "median_aco_post": statistics.median(acos),
            "median_fixed_post": statistics.median(fixs),
            "median_ples_post": statistics.median(plss),
            "seeds_pass_all": sum(1 for r in rows if r["by_e"][ek]["async_plastic_pass_all"]),
            "n3_fixed_wins": sum(1 for r in rows if r["by_e"][ek]["criteria"]["N3_beats_plastic_fixed_50_50"]),
        }
    best_e = max(E_THRESH_GRID, key=lambda et: (by_e[f"{et:.2f}"]["seeds_pass_all"], -by_e[f"{et:.2f}"]["median_aco_post"]))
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
    pass_all = sum(1 for r in rows if r["async_plastic_pass_all"])
    arm_medians = {
        arm: {
            "pre_shift_brier": statistics.median(r["arms"][arm]["pre_shift_brier"] for r in rows),
            "pre_storm_inv_brier": statistics.median(r["arms"][arm]["pre_storm_inv_brier"] for r in rows),
            "post_storm_inv_brier": statistics.median(r["arms"][arm]["post_storm_inv_brier"] for r in rows),
            "end_inv_brier": statistics.median(r["arms"][arm]["end_inv_brier"] for r in rows),
            "tokens_left": statistics.median(r["arms"][arm]["tokens_left"] for r in rows),
            "r_rel_norm": statistics.median(r["arms"][arm]["r_rel_norm"] for r in rows),
            "wp_norm": statistics.median(r["arms"][arm]["wp_norm"] for r in rows),
        }
        for arm in ARMS
    }
    init_med = statistics.median(r["init_brier"] for r in rows)
    gates = {
        "G1_world_inversion_invalidates_frozen": arm_medians["plast_lesion"]["pre_storm_inv_brier"] >= 0.70,
        "G2_eval_lesion_storm_collapse": arm_medians["plastic_eval_lesion"]["post_storm_inv_brier"] >= 0.72,
        "G3_init_ceiling": init_med <= 0.60,
        "G4_deletion_control": all(r["deletion_control"]["zero_state_stays_zero"] for r in rows),
    }
    if not all(gates.values()):
        verdict = "INVALID_STOP"
    elif pass_all >= REQUIRED_SEEDS:
        verdict = "POSITIVE_ASYNC_CONTINUOUS_TIME_AND_ONLINE_PLASTIC_ACO_ACQUIRED"
    else:
        verdict = "NEGATIVE_ASYNC_PLASTIC_ACO_V1_2_FAILED"

    summary = {
        "verdict": verdict,
        "e_thresh": e_thresh,
        "n_seeds": len(rows),
        "required_seeds": REQUIRED_SEEDS,
        "async_plastic_pass_all_count": pass_all,
        "criterion_counts": crit_counts,
        "median_async_events": statistics.median(r["n_async_events"] for r in rows),
        "median_interarrival_cv": statistics.median(r["interarrival_cv"] for r in rows),
        "median_i4_orth_shift": statistics.median(r["i_dissoc"]["i4_orth_shift"] for r in rows),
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
        wc, we, wr, wp, _ = train_seed_components(seed, pop)
        rep = evaluate_async_plastic_suite(seed, wc, we, wr, wp, e_thresh, pop)
        for arm in ARMS:
            p = conf_dir / "audit_traces" / f"trace_async12_{seed}_{arm}.jsonl"
            txt = p.read_text(encoding="utf-8")
            h = hashlib.sha256(txt.encode("utf-8")).hexdigest()
            audits.append({
                "seed": seed, "arm": arm, "n_rows": len(txt.splitlines()),
                "hash_match": h == saved["arms"][arm]["trace_sha256"],
                "passed": len(txt.splitlines()) >= 40 and h == saved["arms"][arm]["trace_sha256"],
            })
            replays.append({
                "seed": seed, "arm": arm,
                "max_brier_diff": abs(rep["arms"][arm]["post_storm_inv_brier"] - saved["arms"][arm]["post_storm_inv_brier"]),
                "hash_match": rep["arms"][arm]["trace_sha256"] == saved["arms"][arm]["trace_sha256"],
                "passed": (
                    abs(rep["arms"][arm]["post_storm_inv_brier"] - saved["arms"][arm]["post_storm_inv_brier"]) < 1e-12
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
        raise RuntimeError("Frontier Goal 2 async plastic ACO audit/replay mismatch")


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
