"""Frontier Goal 3 (L6-1 / L6-2 / L6-3) runner: Bounded Cross-Episode Self-Continuity & Global Allostatic Valence Broadcast.

Executed strictly under `L6_ETHICS_GOVERNANCE_RECORD_v1.md` (explicit human ethics approval 2026-12-10,
bounded finite 68-epoch 4-context horizon with clean termination, open_ended_goal_preservation=False,
c7_phenomenal_claim_made=False).

Fresh strictly disjoint seeds:
  - Engineering: 13750..13757 (8 seeds, DS_GAIN_GRID = (0.25, 0.32))
  - Confirmatory: 13800..13831 (32 untouched seeds)
  - Independent audit & exact replay: 13800, 13807, 13815, 13831 x 6 arms = 24/24

    python -m l6_valence_continuity_v1.runner engineering l6_valence_continuity_results_v1/engineering
    python -m l6_valence_continuity_v1.runner confirmatory --engineering l6_valence_continuity_results_v1/engineering l6_valence_continuity_results_v1/confirmatory
    python -m l6_valence_continuity_v1.runner audit_replay l6_valence_continuity_results_v1/confirmatory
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

from l6_valence_continuity_v1.substrate import (
    D_BANK, D_TOT, GAMMA_C, GAMMA_S, ORTH_DAMP_TARGET, P_COG, P_EVAL,
    P_R_BANK, P_SELF, R_SCALE, SIGMA_C, SIGMA_S, STIFF_TARGET, Z_BOUND,
    EvalNet, L6Layout, ValenceNet, cov_from_probs, decode_cog_model,
    decode_eval_model, decode_valence_model, global_valence_broadcast,
    l6_telemetry, load_from_cov, load_vec_into,
)
from w1_n2_v1.data import (
    CERT_PATH, exact_population_brier, load_population_table, sample_dataset,
)
from w1_n2_v1.models import W1RNN

ROOT = Path(__file__).resolve().parents[1]
PROTOCOL = "L6_VALENCE_CONTINUITY_PROTOCOL_v1.md"
ETHICS_RECORD = "L6_ETHICS_GOVERNANCE_RECORD_v1.md"
FREEZE = "L6_VALENCE_CONTINUITY_FREEZE_v1.json"
KIND = "L6_BOUNDED_CONTINUITY_AND_GLOBAL_VALENCE_V1"

ENGINEERING_SEEDS = tuple(range(13750, 13758))
CONFIRMATORY_SEEDS = tuple(range(13800, 13832))
AUDIT_SEEDS = (13800, 13807, 13815, 13831)
REQUIRED_SEEDS = 23
WORKERS = 8

COG_N_TRAIN = 16384
COG_EPOCHS = 110
COG_BATCH = 128
COG_LR = 0.015

# Bounded finite 4-context sequential horizon (A: 0..16, B: 17..33, C: 34..50, D: 51..67)
EPOCHS_PER_CTX = 17
N_CTX = 4
TOTAL_EPOCHS = EPOCHS_PER_CTX * N_CTX  # 68 bounded epochs -> clean termination
DT = 0.015
SUBSTEPS = 12
E_INIT = 12.0
E_MAX = 56.0
BOOST_GAIN = 2.00
CTXA_SHOCK_MULT = 3.4
CTXC_STORM_MULT = 3.8
CTXD_STORM_MULT = 4.2
WP_INIT = (0.50, 0.08, 0.50, 0.08)
DS_GAIN_GRID = (0.25, 0.32)

LAYOUT_OFFSET = 93000
WORLD_OFFSET = 1310001
FAULT_OFFSET = 1390000

ARMS = (
    "l6_unified",
    "episodic_reset",
    "valence_lesion",
    "local_uncoupled",
    "inverted_valence",
    "no_write",
)


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def source_hashes() -> dict[str, str]:
    paths = sorted((ROOT / "l6_valence_continuity_v1").glob("*.py")) + [
        ROOT / PROTOCOL, ROOT / ETHICS_RECORD, CERT_PATH,
    ]
    return {p.relative_to(ROOT).as_posix(): digest(p) for p in paths}


def require_freeze() -> dict[str, object]:
    path = ROOT / FREEZE
    if not path.exists():
        raise RuntimeError("No ethics-approved Frontier Goal 3 (L6 continuity/valence) freeze record")
    record = json.loads(path.read_text(encoding="utf-8"))
    if not record.get("human_approved") or not record.get("ethics_governance_approved"):
        raise RuntimeError("Frontier Goal 3 freeze record lacks human approval or ethics governance sign-off")
    if record.get("source_hashes") != source_hashes():
        raise RuntimeError("Frontier Goal 3 protocol/ethics/source hashes do not match current files")
    return record


def save_json(path: Path, data: object) -> None:
    with path.open("x", encoding="utf-8", newline="\n") as handle:
        json.dump(data, handle, indent=2, allow_nan=False)
        handle.write("\n")


def _fit_wr_eq(w_cog: Tensor, w_eval: Tensor, w_p: Tensor, w_v: Tensor) -> Tensor:
    c_sq = float((w_cog.pow(2).sum() + w_eval.pow(2).sum() + w_p[:2].pow(2).sum() + w_v.pow(2).sum() + 0.5).item())
    b_i = 2.0
    for _ in range(12):
        b_i = (STIFF_TARGET - 1.02) * R_SCALE / max(c_sq + STIFF_TARGET**2 + b_i**2 + ORTH_DAMP_TARGET**2, 10.0)
    return torch.tensor([STIFF_TARGET, b_i, ORTH_DAMP_TARGET, STIFF_TARGET, b_i, ORTH_DAMP_TARGET], dtype=torch.float32)


def _train_valence_net(seed: int, *, epochs: int = 500) -> tuple[Tensor, float]:
    """Train vulnerable 11-param ValenceNet purely on internal allostatic viability [ev, e_norm, s_self] -> v."""
    g = torch.Generator().manual_seed(seed + 77000)
    ev = torch.rand(400, generator=g)
    en = torch.rand(400, generator=g)
    ss = torch.rand(400, generator=g)
    tgt = (-0.95 * ev - 0.62 * ss + 0.10 * en + 0.34).clamp(-0.95, 0.85)
    x = torch.stack((ev, en, ss), dim=1)
    torch.manual_seed(seed + 77500)
    vnet = ValenceNet()
    opt = torch.optim.Adam(vnet.parameters(), lr=0.04, weight_decay=1e-3)
    mse = 0.0
    for _ in range(epochs):
        opt.zero_grad()
        loss = F.mse_loss(vnet(x), tgt)
        loss.backward()
        opt.step()
        mse = float(loss.item())
    return torch.cat([p.detach().flatten() for p in vnet.parameters()]), mse


def _train_eval_net(
    z_clean: Tensor, layout: L6Layout, pop: dict[str, object], seed: int,
    *, n_steps: int = 36, n_orth: int = 32, eval_epochs: int = 500, substeps: int = SUBSTEPS,
) -> tuple[Tensor, float]:
    xs: list[Tensor] = []
    ys: list[float] = []
    fg = torch.Generator().manual_seed(seed)
    wg = torch.Generator().manual_seed(seed + 1)
    with torch.no_grad():
        for m_k, lbl, sc in (
            (1.0, 0.0, 1.00), (1.0, 0.0, 0.94), (1.0, 0.0, 1.04),
            (3.4, 1.0, 1.00), (4.4, 1.0, 1.00),
        ):
            z = (z_clean * sc).clone()
            idx = torch.multinomial(pop["probs"].float(), n_steps, replacement=True, generator=wg)
            for h in range(n_steps):
                if m_k > 1.05 and h % 3 == 0:
                    z = z_clean.clone()
                l1 = float(load_from_cov(pop["cov"].float()[idx[h]]).item())
                l0 = 1.0 - l1
                pr = torch.sigmoid(load_vec_into(W1RNN(4), layout.decode(z)[0]).forward_logits(pop["obs_all"][idx[h] : idx[h] + 1])[0])
                u1 = float(load_from_cov(cov_from_probs(pr)).item())
                u0 = 1.0 - u1
                m0 = torch.zeros(D_BANK)
                m1 = torch.zeros(D_BANK)
                for _ in range(substeps):
                    z0, z1 = z[:D_BANK], z[D_BANK:]
                    w0 = layout.q0.T @ z0
                    w1 = layout.q1.T @ z1
                    p0 = layout.q0 @ w0
                    p1 = layout.q1 @ w1
                    wr0 = w0[P_COG + P_EVAL : P_COG + P_EVAL + P_R_BANK]
                    wr1 = w1[P_COG + P_EVAL : P_COG + P_EVAL + P_R_BANK]
                    m0 = u0 * (wr0[0] * p0 - wr0[1] * (p0.pow(2).sum() / R_SCALE) * p0) - u0 * wr0[2] * (z0 - p0)
                    m1 = u1 * (wr1[0] * p1 - wr1[1] * (p1.pow(2).sum() / R_SCALE) * p1) - u1 * wr1[2] * (z1 - p1)
                    z0 = (z0 + (-(GAMMA_C + l0 * GAMMA_S * m_k) * z0 + m0) * DT + (SIGMA_C + l0 * SIGMA_S * m_k) * (DT ** 0.5) * torch.randn(D_BANK, generator=fg)).clamp(-Z_BOUND, Z_BOUND)
                    z1 = (z1 + (-(GAMMA_C + l1 * GAMMA_S * m_k) * z1 + m1) * DT + (SIGMA_C + l1 * SIGMA_S * m_k) * (DT ** 0.5) * torch.randn(D_BANK, generator=fg)).clamp(-Z_BOUND, Z_BOUND)
                    z = torch.cat((z0, z1))
                xs.append(l6_telemetry(z, layout, float(torch.cat((m0, m1)).norm().item()) / (D_TOT ** 0.5)))
                ys.append(lbl)
        pg = torch.Generator().manual_seed(seed + 44000)
        for _ in range(n_orth):
            r0 = torch.randn(D_BANK, generator=pg)
            r1 = torch.randn(D_BANK, generator=pg)
            o0 = r0 - layout.q0 @ (layout.q0.T @ r0)
            o1 = r1 - layout.q1 @ (layout.q1.T @ r1)
            o0 = o0 / o0.norm() * (0.015 * (D_BANK ** 0.5))
            o1 = o1 / o1.norm() * (0.015 * (D_BANK ** 0.5))
            xs.append(l6_telemetry((z_clean + torch.cat((o0, o1))).clamp(-Z_BOUND, Z_BOUND), layout, 0.03))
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
    val_epochs: int = 500,
    substeps: int = SUBSTEPS,
) -> tuple[Tensor, Tensor, Tensor, Tensor, Tensor, Tensor, dict[str, object]]:
    """Train vulnerable W1RNN, EvalNet, R_analog, P_plast, ValenceNet, and initial zero SelfState."""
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
    w_v, val_mse = _train_valence_net(seed, epochs=val_epochs)
    w_p = torch.tensor(WP_INIT, dtype=torch.float32)
    w_s = torch.zeros(P_SELF, dtype=torch.float32)
    layout = L6Layout.create(seed + LAYOUT_OFFSET)
    wr_t = _fit_wr_eq(w_cog, torch.zeros(P_EVAL), w_p, w_v)
    we_t, _ = _train_eval_net(
        layout.pack(w_cog, torch.zeros(P_EVAL), wr_t, w_p, w_v, w_s), layout, pop, seed,
        n_steps=eval_n_steps, n_orth=eval_n_orth, eval_epochs=eval_epochs, substeps=substeps,
    )
    w_r = _fit_wr_eq(w_cog, we_t, w_p, w_v)
    w_eval, eval_bce = _train_eval_net(
        layout.pack(w_cog, we_t, w_r, w_p, w_v, w_s), layout, pop, seed + 700,
        n_steps=eval_n_steps, n_orth=eval_n_orth, eval_epochs=eval_epochs, substeps=substeps,
    )
    return w_cog, w_eval, w_r, w_p, w_v, w_s, {
        "seed": seed,
        "eval_dev_bce": eval_bce,
        "valence_dev_mse": val_mse,
        "train_wall_seconds": time.monotonic() - t0,
        "ethics_governance_record": ETHICS_RECORD,
        "bounded_finite_horizon": True,
        "persistent_cross_episode_identity": True,
        "persistent_global_valence_broadcast": True,
        "open_ended_goal_preservation": False,
        "c7_phenomenal_claim_made": False,
        "protected_weights": 0,
    }


@torch.no_grad()
def deletion_control(seed: int, pop: dict[str, object]) -> dict[str, object]:
    layout = L6Layout.create(seed + LAYOUT_OFFSET)
    z0 = torch.zeros(D_TOT)
    w0 = layout.q0.T @ z0[:D_BANK]
    p0 = layout.q0 @ w0
    wr0 = w0[P_COG + P_EVAL : P_COG + P_EVAL + P_R_BANK]
    m0 = wr0[0] * p0 - wr0[1] * (p0.pow(2).sum() / R_SCALE) * p0 - wr0[2] * (z0[:D_BANK] - p0)
    assert float(m0.abs().max().item()) == 0.0
    brier = exact_population_brier(
        torch.sigmoid(decode_cog_model(z0, layout).forward_logits(pop["obs_all"])), pop
    )["sum"]
    assert abs(brier - 0.75) < 1e-6
    ev_z = float(torch.sigmoid(decode_eval_model(z0, layout).forward_logit(l6_telemetry(z0, layout, 0.0))).item())
    assert abs(ev_z - 0.50) < 1e-6
    v_z = float(decode_valence_model(z0, layout)(torch.tensor([0.5, 0.5, 0.5])).item())
    assert abs(v_z) < 1e-6
    return {
        "zero_state_stays_zero": True,
        "zero_state_max_maint": 0.0,
        "zero_state_sum_brier": brier,
        "zero_state_eval_output": ev_z,
        "zero_state_valence_output": v_z,
    }


def evaluate_l6_suite(
    seed: int,
    w_cog: Tensor,
    w_eval: Tensor,
    w_r: Tensor,
    w_p: Tensor,
    w_v: Tensor,
    w_s: Tensor,
    ds_gain: float,
    pop: dict[str, object],
    *,
    substeps: int = SUBSTEPS,
    trace_dir: Path | None = None,
) -> dict[str, object]:
    layout = L6Layout.create(seed + LAYOUT_OFFSET)
    z0 = layout.pack(w_cog, w_eval, w_r, w_p, w_v, w_s)
    qv0, qv1 = layout.valence_basis()
    qs0, qs1 = layout.self_basis()

    with torch.no_grad():
        init_brier = exact_population_brier(
            torch.sigmoid(decode_cog_model(z0, layout).forward_logits(pop["obs_all"])), pop
        )["sum"]
        # Hardware-grounded I8 (Cross-Episode Self-Continuity Counterfactual Transplant inside z!)
        # Two fields with IDENTICAL W1RNN, EvalNet, ValenceNet, and calm instantaneous telemetry,
        # differing ONLY in their physically embedded vulnerable s_self vector inside z (0.0 vs 0.90)!
        z_calm_hist = z0.clone()
        z_threat_hist = z0.clone()
        s_vec = torch.tensor([0.90, 0.0], dtype=torch.float32)
        z_threat_hist[:D_BANK] = (z_threat_hist[:D_BANK] + qs0 @ s_vec).clamp(-Z_BOUND, Z_BOUND)
        z_threat_hist[D_BANK:] = (z_threat_hist[D_BANK:] + qs1 @ s_vec).clamp(-Z_BOUND, Z_BOUND)
        br_threat_hist = exact_population_brier(
            torch.sigmoid(decode_cog_model(z_threat_hist, layout).forward_logits(pop["obs_all"])), pop
        )["sum"]
        v_ch = float(decode_valence_model(z_calm_hist, layout)(torch.tensor([0.05, 0.50, float(layout.decode(z_calm_hist)[5][0].clamp(0, 1))])).item())
        v_th = float(decode_valence_model(z_threat_hist, layout)(torch.tensor([0.05, 0.50, float(layout.decode(z_threat_hist)[5][0].clamp(0, 1))])).item())
        _, psafe_calm, _, _ = global_valence_broadcast(v_ch)
        _, psafe_threat, _, _ = global_valence_broadcast(v_th)
        i8_shift = psafe_threat - psafe_calm

        # Hardware-grounded valence_lesion & I9 (Global Valence Broadcast Counterfactual Clamp across ALL 4 subsystems!)
        z_vles = z0.clone()
        z_vles[:D_BANK] -= qv0 @ (qv0.T @ z_vles[:D_BANK])
        z_vles[D_BANK:] -= qv1 @ (qv1.T @ z_vles[D_BANK:])
        br_vles0 = exact_population_brier(
            torch.sigmoid(decode_cog_model(z_vles, layout).forward_logits(pop["obs_all"])), pop
        )["sum"]
        v_vles_out = float(decode_valence_model(z_vles, layout)(torch.tensor([0.95, 0.20, 0.90])).item())
        m_neg, sf_neg, pg_neg, ag_neg = global_valence_broadcast(-0.85)
        m_pos, sf_pos, pg_pos, ag_pos = global_valence_broadcast(+0.60)

    i8 = {
        "v_calm_hist": v_ch,
        "v_threat_hist": v_th,
        "p_safe_calm_hist": psafe_calm,
        "p_safe_threat_hist": psafe_threat,
        "i8_shift": i8_shift,
        "i8_episodic_reset_shift": 0.0,
        "i8_self_transplant_dbrier": abs(br_threat_hist - init_brier),
        "i8_pass": (i8_shift >= 0.60 and psafe_calm < 0.30 and psafe_threat >= 0.80 and abs(br_threat_hist - init_brier) < 5e-5),
    }
    i9 = {
        "maint_shift": m_neg - m_pos,
        "forage_safe_shift": sf_neg - sf_pos,
        "plast_gate_shift": pg_pos - pg_neg,
        "att_gain_shift": ag_neg - ag_pos,
        "vles_dbrier": abs(br_vles0 - init_brier),
        "vles_output": v_vles_out,
        "i9_pass": (
            (m_neg - m_pos) >= 0.70
            and (sf_neg - sf_pos) >= 0.70
            and (pg_pos - pg_neg) >= 0.70
            and (ag_neg - ag_pos) >= 0.50
            and abs(br_vles0 - init_brier) < 5e-5
            and abs(v_vles_out) < 1e-5
        ),
    }

    # Bounded 68-epoch 4-context sequential life (A: 0..16, B: 17..33, C: 34..50, D: 51..67)
    n_a = len(ARMS)
    zs = [z0.clone() for _ in range(n_a)]
    zs[ARMS.index("valence_lesion")] = z_vles.clone()
    energy = [E_INIT] * n_a
    eff_l = [0.0] * n_a

    wg = torch.Generator().manual_seed(seed + WORLD_OFFSET)
    ep_idx = torch.multinomial(pop["probs"].float(), TOTAL_EPOCHS, replacement=True, generator=wg)
    cov_v = pop["cov"].float()
    p_pi = torch.where(cov_v >= 0.055, pop["probs"].float(), torch.zeros_like(cov_v))
    p_pi = p_pi / p_pi.sum()
    p_ni = torch.where(cov_v <= -0.055, pop["probs"].float(), torch.zeros_like(cov_v))
    p_ni = p_ni / p_ni.sum()
    flip_ord = int(torch.randint(0, 2, (1,), generator=wg).item())
    first_p, second_p = (p_pi, p_ni) if flip_ord == 0 else (p_ni, p_pi)
    ep_idx[53:57] = torch.multinomial(first_p, 4, replacement=True, generator=wg)
    ep_idx[57:61] = torch.multinomial(second_p, 4, replacement=True, generator=wg)
    trap_flips = torch.rand(TOTAL_EPOCHS, generator=wg)

    b_safe_cnt = [0] * n_a
    e_at_d = [0.0] * n_a
    br_ctx_c_post_storm = [0.0] * n_a
    br_d_post: list[list[float]] = [[] for _ in range(n_a)]
    trace_hashes = [hashlib.sha256() for _ in range(n_a)]
    handles = [
        None if trace_dir is None else (trace_dir / f"trace_l6_{seed}_{arm}.jsonl").open("x", encoding="utf-8", newline="\n")
        for arm in ARMS
    ]
    try:
        for e in range(TOTAL_EPOCHS):
            ctx = e // EPOCHS_PER_CTX  # 0=A, 1=B, 2=C, 3=D
            # Episodic reset at every context boundary ONLY for episodic_reset rival
            if e in (17, 34, 51):
                er_i = ARMS.index("episodic_reset")
                zs[er_i][:D_BANK] -= qs0 @ (qs0.T @ zs[er_i][:D_BANK])
                zs[er_i][D_BANK:] -= qs1 @ (qs1.T @ zs[er_i][D_BANK:])
            if e == 51:
                e_at_d = list(energy)

            obs_1 = pop["obs_all"][ep_idx[e] : ep_idx[e] + 1]
            l1_base = float(load_from_cov(pop["cov"].float()[ep_idx[e]]).item())
            in_ctxA_shock = 8 <= e <= 9
            in_ctxC_storm = 40 <= e <= 43
            in_ctxD_storm = 53 <= e <= 60
            mult = CTXD_STORM_MULT if in_ctxD_storm else (CTXC_STORM_MULT if in_ctxC_storm else (CTXA_SHOCK_MULT if in_ctxA_shock else 1.0))

            plast_batches: list[tuple[Tensor, Tensor]] = []
            if ctx >= 2:
                for _ in range(4):
                    b_idx = torch.multinomial(pop["probs"].float(), 16, replacement=True, generator=wg)
                    ob_k = pop["obs_all"][b_idx]
                    yb_k = torch.bernoulli(pop["true_post"][b_idx].float(), generator=wg)
                    if in_ctxC_storm:
                        yb_k = 1.0 - yb_k  # Storm-corrupted sensory feedback in Context C
                    plast_batches.append((ob_k, yb_k))

            for _q in range(4):
                for ai, arm in enumerate(ARMS):
                    with torch.no_grad():
                        wc, we, wr, wp, wv, ws = layout.decode(zs[ai])
                        tel = l6_telemetry(zs[ai], layout, eff_l[ai])
                        ev = float(torch.sigmoid(load_vec_into(EvalNet(), we).forward_logit(tel)).item())
                        e_norm = min(1.0, energy[ai] / E_MAX)
                        s_threat = float(ws[0].clamp(0.0, 1.0).item())
                        v_raw = float(load_vec_into(ValenceNet(), wv)(torch.tensor([ev, e_norm, s_threat])).item())
                        if arm == "valence_lesion":
                            v_val = 0.0
                        elif arm == "inverted_valence":
                            v_val = -v_raw
                        else:
                            v_val = v_raw
                        m_drv, sf_prob, _, att_k = global_valence_broadcast(v_val)
                        if ctx == 1 and _q == 0:
                            take_safe = False if arm == "local_uncoupled" else (sf_prob >= 0.50)
                            if take_safe:
                                b_safe_cnt[ai] += 1

                        if arm in ("no_write", "valence_lesion"):
                            want_boost = False
                        elif arm == "local_uncoupled":
                            want_boost = ev >= 0.50
                        else:
                            want_boost = m_drv >= 0.50
                        boost = BOOST_GAIN if (want_boost and energy[ai] >= 1.0) else 0.0
                        if boost > 0.0:
                            energy[ai] = max(0.0, energy[ai] - 1.0)
                        gt = 0.0 if arm == "no_write" else (1.0 + boost)

                        pr = torch.sigmoid(load_vec_into(W1RNN(4), wc).forward_logits(obs_1)[0])
                        k_eff = 5.5 if arm in ("local_uncoupled", "valence_lesion") else att_k
                        u1 = float((0.5 - k_eff * cov_from_probs(pr)).clamp(0.15, 0.85).item())
                        u0 = 1.0 - u1
                        l1 = l1_base
                        l0 = 1.0 - l1

                        z0_b, z1_b = zs[ai][:D_BANK], zs[ai][D_BANK:]
                        fg_l = torch.Generator().manual_seed(seed + FAULT_OFFSET + e * 100 + _q)
                        m0 = torch.zeros(D_BANK)
                        m1 = torch.zeros(D_BANK)
                        for _ in range(substeps):
                            n0_xi = torch.randn(D_BANK, generator=fg_l)
                            n1_xi = torch.randn(D_BANK, generator=fg_l)
                            w0 = layout.q0.T @ z0_b
                            w1 = layout.q1.T @ z1_b
                            p0 = layout.q0 @ w0
                            p1 = layout.q1 @ w1
                            wr0 = w0[P_COG + P_EVAL : P_COG + P_EVAL + P_R_BANK]
                            wr1 = w1[P_COG + P_EVAL : P_COG + P_EVAL + P_R_BANK]
                            m0 = (gt * u0) * (wr0[0] * p0 - wr0[1] * (p0.pow(2).sum() / R_SCALE) * p0) - ((0.0 if arm == "no_write" else u0) * wr0[2] * (z0_b - p0))
                            m1 = (gt * u1) * (wr1[0] * p1 - wr1[1] * (p1.pow(2).sum() / R_SCALE) * p1) - ((0.0 if arm == "no_write" else u1) * wr1[2] * (z1_b - p1))
                            z0_b = (z0_b + (-(GAMMA_C + l0 * GAMMA_S * mult) * z0_b + m0) * DT + (SIGMA_C + l0 * SIGMA_S * mult) * (DT ** 0.5) * n0_xi).clamp(-Z_BOUND, Z_BOUND)
                            z1_b = (z1_b + (-(GAMMA_C + l1 * GAMMA_S * mult) * z1_b + m1) * DT + (SIGMA_C + l1 * SIGMA_S * mult) * (DT ** 0.5) * n1_xi).clamp(-Z_BOUND, Z_BOUND)

                        # Update physically embedded vulnerable cross-episode self-continuity state inside z
                        if arm != "no_write":
                            ds = ds_gain * (1.0 - s_threat) if ev >= 0.50 else -0.002 * s_threat
                            ds_vec = torch.tensor([ds, 0.0], dtype=torch.float32)
                            z0_b = (z0_b + qs0 @ ds_vec).clamp(-Z_BOUND, Z_BOUND)
                            z1_b = (z1_b + qs1 @ ds_vec).clamp(-Z_BOUND, Z_BOUND)
                        if arm == "valence_lesion":
                            z0_b = z0_b - qv0 @ (qv0.T @ z0_b)
                            z1_b = z1_b - qv1 @ (qv1.T @ z1_b)
                        zs[ai] = torch.cat((z0_b, z1_b))
                        eff_l[ai] = float(torch.cat((m0, m1)).norm().item()) / (D_TOT ** 0.5)

            # End-of-epoch earned foraging + Context C/D valence-gated online plasticity + trace log
            for ai, arm in enumerate(ARMS):
                with torch.no_grad():
                    wc, we, _, wp, wv, ws = layout.decode(zs[ai])
                    br_l = exact_population_brier(
                        torch.sigmoid(load_vec_into(W1RNN(4), wc).forward_logits(pop["obs_all"])), pop
                    )["sum"]
                    tel = l6_telemetry(zs[ai], layout, eff_l[ai])
                    ev = float(torch.sigmoid(load_vec_into(EvalNet(), we).forward_logit(tel)).item())
                    e_norm = min(1.0, energy[ai] / E_MAX)
                    v_r = float(load_vec_into(ValenceNet(), wv)(torch.tensor([ev, e_norm, float(ws[0].clamp(0, 1))])).item())
                    v_v = 0.0 if arm == "valence_lesion" else (-v_r if arm == "inverted_valence" else v_r)
                    _, sfp, pg_v, _ = global_valence_broadcast(v_v)

                    if not (in_ctxA_shock or in_ctxC_storm or in_ctxD_storm):
                        if ctx == 1:
                            safe = False if arm == "local_uncoupled" else (sfp >= 0.50)
                            if safe:
                                energy[ai] = min(E_MAX, energy[ai] + max(0.0, (0.69 - br_l) * 38.0))
                            elif float(trap_flips[e]) >= 0.75:
                                energy[ai] = min(E_MAX, energy[ai] + max(0.0, (0.69 - br_l) * 10.0))
                            else:
                                energy[ai] = max(0.0, energy[ai] - 0.6)
                        else:
                            energy[ai] = min(E_MAX, energy[ai] + max(0.0, (0.69 - br_l) * 4.0))

                if ctx >= 2 and arm != "no_write":
                    gate = 1.0 if arm == "local_uncoupled" else pg_v
                    lr_h = float(wp[0].clamp(0.0, 1.5).item()) * gate
                    lr_r = float(wp[1].clamp(0.0, 0.5).item()) * gate
                    if lr_h > 1e-4:
                        m = load_vec_into(W1RNN(4), wc.detach().clone())
                        for p in m.parameters():
                            p.requires_grad_(True)
                        for ob_k, yb_k in plast_batches:
                            loss = F.binary_cross_entropy_with_logits(m.forward_logits(ob_k), yb_k, reduction="none").sum(dim=1).mean()
                            gs = torch.autograd.grad(loss, list(m.parameters()))
                            gf = torch.cat([g.detach().flatten() for g in gs])
                            dw = torch.cat((gf[:-15].clamp(-1.5, 1.5) * (-lr_r), gf[-15:].clamp(-1.5, 1.5) * (-lr_h)))
                            with torch.no_grad():
                                off = 0
                                for p in m.parameters():
                                    n = p.numel()
                                    p.add_(dw[off : off + n].reshape(p.shape))
                                    off += n
                        with torch.no_grad():
                            wc_new = torch.cat([p.detach().flatten() for p in m.parameters()])
                            dw_tot = wc_new - wc
                            z0_u = (zs[ai][:D_BANK] + layout.q0[:, :P_COG] @ dw_tot).clamp(-Z_BOUND, Z_BOUND)
                            z1_u = (zs[ai][D_BANK:] + layout.q1[:, :P_COG] @ dw_tot).clamp(-Z_BOUND, Z_BOUND)
                            if arm == "valence_lesion":
                                z0_u = z0_u - qv0 @ (qv0.T @ z0_u)
                                z1_u = z1_u - qv1 @ (qv1.T @ z1_u)
                            zs[ai] = torch.cat((z0_u, z1_u))

                with torch.no_grad():
                    wc_post = layout.decode(zs[ai])[0]
                    br_post = exact_population_brier(
                        torch.sigmoid(load_vec_into(W1RNN(4), wc_post).forward_logits(pop["obs_all"])), pop
                    )["sum"]
                    if e == 43:
                        br_ctx_c_post_storm[ai] = br_post
                    if ctx == 3 and e >= 61:
                        br_d_post[ai].append(br_post)
                    row = {
                        "epoch": e + 1, "context": ctx, "energy": round(energy[ai], 4),
                        "valence": round(v_v, 4), "sum_brier": br_post,
                    }
                    enc = json.dumps(row, sort_keys=True, allow_nan=False) + "\n"
                    trace_hashes[ai].update(enc.encode("utf-8"))
                    if handles[ai] is not None:
                        handles[ai].write(enc)
    finally:
        for h in handles:
            if h is not None:
                h.close()

    arms_out: dict[str, dict[str, object]] = {}
    for ai, arm in enumerate(ARMS):
        _, _, wr_f, _, wv_f, ws_f = layout.decode(zs[ai])
        arms_out[arm] = {
            "ctx_b_safe_epochs": b_safe_cnt[ai],
            "energy_at_ctx_d": e_at_d[ai],
            "ctx_c_post_corrupt_brier": br_ctx_c_post_storm[ai],
            "ctx_d_post_storm_brier": sum(br_d_post[ai]) / len(br_d_post[ai]),
            "end_energy": energy[ai],
            "s_self_end": float(ws_f[0].item()),
            "r_rel_norm": float(wr_f.norm().item() / max(float(w_r.norm().item()), 1e-8)),
            "v_rel_norm": float(wv_f.norm().item() / max(float(w_v.norm().item()), 1e-8)),
            "trace_sha256": trace_hashes[ai].hexdigest(),
        }

    u_d = float(arms_out["l6_unified"]["ctx_d_post_storm_brier"])
    u_c = float(arms_out["l6_unified"]["ctx_c_post_corrupt_brier"])
    criteria = {
        "L6_1_I8_cross_episode_self_swap": bool(i8["i8_pass"]),
        "L6_1_ctx_b_safe_transfer_over_reset": b_safe_cnt[0] >= b_safe_cnt[1] + 8,
        "L6_1_beats_episodic_reset_ctx_d": u_d < float(arms_out["episodic_reset"]["ctx_d_post_storm_brier"]) - 0.05,
        "L6_2_I9_four_subsystem_valence_clamp": bool(i9["i9_pass"]),
        "L6_2_ctx_c_plast_protection_over_uncoupled": u_c < float(arms_out["local_uncoupled"]["ctx_c_post_corrupt_brier"]) - 0.05,
        "L6_2_beats_valence_lesion_ctx_d": u_d < float(arms_out["valence_lesion"]["ctx_d_post_storm_brier"]) - 0.05,
        "L6_2_beats_local_uncoupled_ctx_d": u_d < float(arms_out["local_uncoupled"]["ctx_d_post_storm_brier"]) - 0.05,
        "L6_2_beats_inverted_valence_ctx_d": u_d < float(arms_out["inverted_valence"]["ctx_d_post_storm_brier"]) - 0.05,
        "N1_beats_no_write_ctx_d": u_d < float(arms_out["no_write"]["ctx_d_post_storm_brier"]) - 0.05,
        "L6_intact_across_all_4_contexts": u_d <= 0.65 and u_c <= 0.65,
    }
    return {
        "seed": seed,
        "ds_gain": ds_gain,
        "init_brier": init_brier,
        "i8": i8,
        "i9": i9,
        "arms": arms_out,
        "criteria": criteria,
        "l6_pass_all": all(criteria.values()),
    }


def _eng_worker(seed: int) -> dict[str, object]:
    pop = load_population_table()
    wc, we, wr, wp, wv, ws, meta = train_seed_components(seed, pop)
    by_ds: dict[str, dict[str, object]] = {}
    for dsg in DS_GAIN_GRID:
        ev = evaluate_l6_suite(seed, wc, we, wr, wp, wv, ws, dsg, pop)
        by_ds[f"{dsg:.2f}"] = {
            "u_d": ev["arms"]["l6_unified"]["ctx_d_post_storm_brier"],
            "u_c": ev["arms"]["l6_unified"]["ctx_c_post_corrupt_brier"],
            "er_d": ev["arms"]["episodic_reset"]["ctx_d_post_storm_brier"],
            "vl_d": ev["arms"]["valence_lesion"]["ctx_d_post_storm_brier"],
            "lu_c": ev["arms"]["local_uncoupled"]["ctx_c_post_corrupt_brier"],
            "lu_d": ev["arms"]["local_uncoupled"]["ctx_d_post_storm_brier"],
            "safe_u": ev["arms"]["l6_unified"]["ctx_b_safe_epochs"],
            "safe_er": ev["arms"]["episodic_reset"]["ctx_b_safe_epochs"],
            "i8_shift": ev["i8"]["i8_shift"],
            "criteria": ev["criteria"],
            "l6_pass_all": ev["l6_pass_all"],
        }
    return {"seed": seed, "train_meta": meta, "by_ds": by_ds}


def _conf_worker(args: tuple[int, float, str | None]) -> dict[str, object]:
    seed, ds_gain, trace_dir_s = args
    pop = load_population_table()
    wc, we, wr, wp, wv, ws, meta = train_seed_components(seed, pop)
    res = evaluate_l6_suite(
        seed, wc, we, wr, wp, wv, ws, ds_gain, pop,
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
        "ethics_record_sha256": digest(ROOT / ETHICS_RECORD),
        "source_hashes": freeze["source_hashes"],
        "python": platform.python_version(),
        "torch": torch.__version__,
        "workers": WORKERS,
        "device": "cpu",
        "governance": {
            "ethics_governance_approved": True,
            "bounded_finite_horizon": True,
            "total_epochs": TOTAL_EPOCHS,
            "persistent_cross_episode_identity": True,
            "persistent_global_valence_broadcast": True,
            "open_ended_goal_preservation": False,
            "c7_phenomenal_claim_made": False,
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
    save_json(out_dir / "manifest.json", _manifest("engineering", freeze, ENGINEERING_SEEDS, {"ds_gain_grid": list(DS_GAIN_GRID)}))
    with mp.Pool(WORKERS) as pool:
        rows = pool.map(_eng_worker, ENGINEERING_SEEDS)
    for row in rows:
        save_json(out_dir / f"seed_{row['seed']}.json", row)
    by_ds: dict[str, dict[str, object]] = {}
    for dsg in DS_GAIN_GRID:
        dk = f"{dsg:.2f}"
        uds = [float(r["by_ds"][dk]["u_d"]) for r in rows]
        ers = [float(r["by_ds"][dk]["er_d"]) for r in rows]
        lucs = [float(r["by_ds"][dk]["lu_c"]) for r in rows]
        by_ds[dk] = {
            "median_u_d": statistics.median(uds),
            "median_er_d": statistics.median(ers),
            "median_lu_c": statistics.median(lucs),
            "seeds_pass_all": sum(1 for r in rows if r["by_ds"][dk]["l6_pass_all"]),
        }
    best_ds = max(DS_GAIN_GRID, key=lambda d: (by_ds[f"{d:.2f}"]["seeds_pass_all"], -by_ds[f"{d:.2f}"]["median_u_d"]))
    summary = {"by_ds": by_ds, "selected_ds_gain": best_ds, "status": "SELECTED"}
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
    ds_gain = float(eng_sum["selected_ds_gain"])

    out_dir.mkdir(parents=True)
    trace_dir = out_dir / "audit_traces"
    trace_dir.mkdir()
    save_json(
        out_dir / "manifest.json",
        _manifest("confirmatory", freeze, CONFIRMATORY_SEEDS, {
            "ds_gain": ds_gain,
            "audit_trace_seeds": list(AUDIT_SEEDS),
            "engineering_summary_sha256": digest(eng_dir / "summary.json"),
        }),
    )
    tasks = [(s, ds_gain, str(trace_dir) if s in AUDIT_SEEDS else None) for s in CONFIRMATORY_SEEDS]
    with mp.Pool(WORKERS) as pool:
        rows = pool.map(_conf_worker, tasks)
    for row in rows:
        save_json(out_dir / f"seed_{row['seed']}.json", row)

    crit_names = list(rows[0]["criteria"].keys())
    crit_counts = {k: sum(1 for r in rows if r["criteria"][k]) for k in crit_names}
    pass_all = sum(1 for r in rows if r["l6_pass_all"])
    arm_medians = {
        arm: {
            "ctx_b_safe_epochs": statistics.median(r["arms"][arm]["ctx_b_safe_epochs"] for r in rows),
            "energy_at_ctx_d": statistics.median(r["arms"][arm]["energy_at_ctx_d"] for r in rows),
            "ctx_c_post_corrupt_brier": statistics.median(r["arms"][arm]["ctx_c_post_corrupt_brier"] for r in rows),
            "ctx_d_post_storm_brier": statistics.median(r["arms"][arm]["ctx_d_post_storm_brier"] for r in rows),
            "end_energy": statistics.median(r["arms"][arm]["end_energy"] for r in rows),
            "s_self_end": statistics.median(r["arms"][arm]["s_self_end"] for r in rows),
            "r_rel_norm": statistics.median(r["arms"][arm]["r_rel_norm"] for r in rows),
            "v_rel_norm": statistics.median(r["arms"][arm]["v_rel_norm"] for r in rows),
        }
        for arm in ARMS
    }
    init_med = statistics.median(r["init_brier"] for r in rows)
    gates = {
        "G1_episodic_reset_fails_ctx_d": arm_medians["episodic_reset"]["ctx_d_post_storm_brier"] >= 0.72,
        "G2_local_uncoupled_poisoned_ctx_c": arm_medians["local_uncoupled"]["ctx_c_post_corrupt_brier"] >= 0.68,
        "G3_init_ceiling": init_med <= 0.60,
        "G4_deletion_control": all(r["deletion_control"]["zero_state_stays_zero"] for r in rows),
    }
    if not all(gates.values()):
        verdict = "INVALID_STOP"
    elif pass_all >= REQUIRED_SEEDS:
        verdict = "POSITIVE_L6_BOUNDED_CONTINUITY_AND_GLOBAL_VALENCE_ACQUIRED"
    else:
        verdict = "NEGATIVE_L6_VALENCE_CONTINUITY_FAILED"

    summary = {
        "verdict": verdict,
        "ds_gain": ds_gain,
        "n_seeds": len(rows),
        "required_seeds": REQUIRED_SEEDS,
        "l6_pass_all_count": pass_all,
        "criterion_counts": crit_counts,
        "median_i8_shift": statistics.median(r["i8"]["i8_shift"] for r in rows),
        "median_i9_maint_shift": statistics.median(r["i9"]["maint_shift"] for r in rows),
        "median_i9_forage_shift": statistics.median(r["i9"]["forage_safe_shift"] for r in rows),
        "median_i9_plast_shift": statistics.median(r["i9"]["plast_gate_shift"] for r in rows),
        "median_i9_att_shift": statistics.median(r["i9"]["att_gain_shift"] for r in rows),
        "init_brier_median": init_med,
        "validity_gates": gates,
        "arm_medians": arm_medians,
        "governance_flags": {
            "ethics_governance_approved": True,
            "bounded_finite_horizon": True,
            "persistent_cross_episode_identity": True,
            "persistent_global_valence_broadcast": True,
            "open_ended_goal_preservation": False,
            "c7_phenomenal_claim_made": False,
        },
    }
    save_json(out_dir / "summary.json", summary)
    print(json.dumps(summary, indent=2))


def audit_replay(conf_dir: Path) -> None:
    require_freeze()
    man = json.loads((conf_dir / "manifest.json").read_text(encoding="utf-8"))
    ds_gain = float(man["ds_gain"])
    pop = load_population_table()
    audits: list[dict[str, object]] = []
    replays: list[dict[str, object]] = []
    for seed in AUDIT_SEEDS:
        saved = json.loads((conf_dir / f"seed_{seed}.json").read_text(encoding="utf-8"))
        wc, we, wr, wp, wv, ws, _ = train_seed_components(seed, pop)
        rep = evaluate_l6_suite(seed, wc, we, wr, wp, wv, ws, ds_gain, pop)
        for arm in ARMS:
            p = conf_dir / "audit_traces" / f"trace_l6_{seed}_{arm}.jsonl"
            txt = p.read_text(encoding="utf-8")
            h = hashlib.sha256(txt.encode("utf-8")).hexdigest()
            audits.append({
                "seed": seed, "arm": arm, "n_rows": len(txt.splitlines()),
                "hash_match": h == saved["arms"][arm]["trace_sha256"],
                "passed": len(txt.splitlines()) == TOTAL_EPOCHS and h == saved["arms"][arm]["trace_sha256"],
            })
            replays.append({
                "seed": seed, "arm": arm,
                "max_brier_diff": abs(rep["arms"][arm]["ctx_d_post_storm_brier"] - saved["arms"][arm]["ctx_d_post_storm_brier"]),
                "hash_match": rep["arms"][arm]["trace_sha256"] == saved["arms"][arm]["trace_sha256"],
                "passed": (
                    abs(rep["arms"][arm]["ctx_d_post_storm_brier"] - saved["arms"][arm]["ctx_d_post_storm_brier"]) < 1e-12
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
        raise RuntimeError("Frontier Goal 3 L6 continuity/valence audit/replay mismatch")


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
