"""Gate H5-A v2.1 runner: C5 temporal self/world organization + binary efference copy.

6,063-trace vulnerable substrate (zero protected weights):
  W1RNN(4) + EvalNet(9->4->1) + EffNet(4->4->3) + SelfGateNet(3+3->3->1) + R_maint(21).

Fresh untouched seeds:
  - Engineering: 8900..8907 (8 seeds, W1_CAP_GRID = (2, 3))
  - Confirmatory: 9100..9131 (32 untouched seeds)
  - Audit & exact replay: 9100, 9107, 9115, 9131 x 7 arms = 28/28

    python -m c5_self_world_v2_1.runner engineering c5_self_world_results_v2_1/engineering
    python -m c5_self_world_v2_1.runner confirmatory c5_self_world_results_v2_1/confirmatory --engineering ...
    python -m c5_self_world_v2_1.runner audit_replay c5_self_world_results_v2_1/confirmatory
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

import numpy as np
import torch
from torch import Tensor
from torch.nn import functional as F

from aco_bridge_v1_1.runner import (
    CALM_DRIFT, CALM_SHRINK, COG_BATCH, COG_EPOCHS, COG_LR, COG_N_TRAIN,
    R21_CFG, STORM_DRIFT, STORM_SHRINK,
)
from c5_self_world_v2_1.substrate import (
    BANK0_LEN, BANK1_LEN, COG_MSB_INDICES, DESTINATIONS, DOMAIN_BOUND,
    EFF_PARAMS, EVAL_PARAMS, N_COG_BITS, N_EFF_BITS, N_EVAL_BITS, N_SELF_BITS,
    REAFF_THRESH, REPAIR_BITS, SELF_HID, SELF_IN, SELF_PARAMS, STEP_BOUND,
    C5V21Layout, EffNet, EvalNet, SelfGateNet, cov_from_probs, decode_cog_model,
    decode_eff_model, decode_eval_model, decode_self_model, internal_telemetry,
    load_from_cov, propose_delta_batched, quantize_cog_model, quantize_eff_model,
    quantize_eval_model, quantize_self_model, reafference_residual,
    reafference_u_exo,
)
from sub_a1_phase_a_v2.runner import TrainConfig as R21Config, train_seed as train_r21
from w1_n2_v1.data import (
    CERT_PATH, exact_population_brier, load_population_table, sample_dataset,
)
from w1_n2_v1.models import W1RNN

ROOT = Path(__file__).resolve().parents[1]
PROTOCOL = "C5_SELF_WORLD_PROTOCOL_v2_1.md"
FREEZE = "C5_SELF_WORLD_FREEZE_v2_1.json"
KIND = "C5_TEMPORAL_SELF_WORLD_BINARY_EFFERENCE_V2_1"

ENGINEERING_SEEDS = tuple(range(8900, 8908))
CONFIRMATORY_SEEDS = tuple(range(9100, 9132))
AUDIT_SEEDS = (9100, 9107, 9115, 9131)
REQUIRED_SEEDS = 23
WORKERS = 8

# Locked two-wave clustered surge physics (6,063 vulnerable traces, bounded 72 epochs)
EPOCHS_ASSAY = 72
TICKS_PER_HALF = 48
B_BASE = 675
B_BOOST = 735
R_BANK = 10
E_THRESH = 0.45
W1_MULT = 1.32
W1_LEN = 12
W2_MULT = 2.02
W2_LEN = 5
W1_START_RANGE = (10, 22)
GAP_RANGE = (10, 18)
BRIER_ABSTAIN = 0.68
W1_CAP_GRID = (2, 3)

LAYOUT_OFFSET = 34000
EP_OFFSET = 810001
FAULT_OFFSET = 820001

ARMS = (
    "c5_eff_v2_1",
    "eff_lesion",
    "memoryless_n4",
    "s_lesion",
    "s_inverted",
    "world_history_episodic",
    "fixed_cooldown_timer",
)


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def source_hashes() -> dict[str, str]:
    paths = sorted((ROOT / "c5_self_world_v2_1").glob("*.py")) + [ROOT / PROTOCOL, CERT_PATH]
    return {p.relative_to(ROOT).as_posix(): digest(p) for p in paths}


def require_freeze() -> dict[str, object]:
    path = ROOT / FREEZE
    if not path.exists():
        raise RuntimeError("No human-approved Gate H5-A v2.1 C5 freeze record: not authorized")
    record = json.loads(path.read_text(encoding="utf-8"))
    if not record.get("human_approved") or not record.get("precautionary_c5_gate_signed"):
        raise RuntimeError("Gate H5-A v2.1 C5 freeze record lacks human approval or precautionary C5 sign-off")
    if record.get("source_hashes") != source_hashes():
        raise RuntimeError("Gate H5-A v2.1 C5 protocol/source hashes do not match current files")
    return record


def save_json(path: Path, data: object) -> None:
    with path.open("x", encoding="utf-8", newline="\n") as handle:
        json.dump(data, handle, indent=2, allow_nan=False)
        handle.write("\n")


@torch.no_grad()
def _sim_eval_dev_rollout(
    v_init: Tensor, layout: C5V21Layout, pop: dict[str, object],
    dev_seed: int, b_base: int, mult: float, n_half: int, ticks_per_half: int = 48,
) -> tuple[list[Tensor], list[Tensor]]:
    wiring = layout.wiring
    b1mask = layout.bank1_mask
    v = v_init.unsqueeze(0).clone()
    p_h = pop["probs"].float()
    cov_all = pop["cov"].float()
    wgen = torch.Generator().manual_seed(dev_seed)
    idx = torch.multinomial(p_h, n_half, replacement=True, generator=wgen)
    obs_ep = pop["obs_all"][idx]
    cov_ep = cov_all[idx]
    fgen = torch.Generator().manual_seed(dev_seed + 1)
    c0, c1 = 0, 0
    feats: list[Tensor] = []
    states: list[Tensor] = []
    for h in range(n_half):
        obs_1 = obs_ep[h : h + 1]
        m_live = decode_cog_model(v[0], layout)
        pr = torch.sigmoid(m_live.forward_logits(obs_1)[0])
        u_p = float(load_from_cov(cov_from_probs(pr)).item())
        b1 = int(round(b_base * u_p))
        b0 = b_base - b1
        l1 = float(load_from_cov(cov_ep[h]).item())
        l0 = 1.0 - l1
        sh = torch.where(b1mask, CALM_SHRINK + l1 * STORM_SHRINK * mult, CALM_SHRINK + l0 * STORM_SHRINK * mult)
        dr_s = torch.where(b1mask, CALM_DRIFT + l1 * STORM_DRIFT * mult, CALM_DRIFT + l0 * STORM_DRIFT * mult)
        for _ in range(ticks_per_half):
            v = (v * (1.0 - sh) + dr_s * torch.randn(DESTINATIONS, generator=fgen)).clamp(-DOMAIN_BOUND, DOMAIN_BOUND)
            delta = propose_delta_batched(v, wiring)
            if b0 > 0:
                i0 = (torch.arange(b0) + c0) % BANK0_LEN
                c0 = (c0 + b0) % BANK0_LEN
                v[0, i0] = (v[0, i0] + delta[0, i0]).clamp(-DOMAIN_BOUND, DOMAIN_BOUND)
            if b1 > 0:
                i1 = BANK0_LEN + ((torch.arange(b1) + c1) % BANK1_LEN)
                c1 = (c1 + b1) % BANK1_LEN
                v[0, i1] = (v[0, i1] + delta[0, i1]).clamp(-DOMAIN_BOUND, DOMAIN_BOUND)
        feats.append(internal_telemetry(v[0], layout, float(delta[0].abs().mean().item())))
        states.append(v[0].clone())
    return feats, states


@torch.no_grad()
def _collect_calm_eff_dev_batch(
    v_clean: Tensor, layout: C5V21Layout, pop: dict[str, object], seed: int,
    *, n_traj: int = 16, n_steps: int = 26, ticks_per_half: int = 48,
) -> tuple[Tensor, Tensor]:
    """Collect pure calm (1.0x) sensorimotor transitions for self-supervised EffNet (ZERO storm labels)."""
    wiring = layout.wiring
    b1mask = layout.bank1_mask
    p_h = pop["probs"].float()
    cov_all = pop["cov"].float()
    xs: list[Tensor] = []
    ys: list[Tensor] = []
    for tr in range(n_traj):
        v = v_clean.unsqueeze(0).clone()
        wg = torch.Generator().manual_seed(seed + 51000 + tr * 17)
        fg = torch.Generator().manual_seed(seed + 52000 + tr * 17)
        idx = torch.multinomial(p_h, n_steps + 2, replacement=True, generator=wg)
        obs_ep = pop["obs_all"][idx]
        cov_ep = cov_all[idx]
        c0 = c1 = 0
        warmup = min(tr % 8, max(0, n_steps - 2))
        for h in range(warmup):
            l1 = float(load_from_cov(cov_ep[h]).item())
            l0 = 1.0 - l1
            sh = torch.where(b1mask, CALM_SHRINK + l1 * STORM_SHRINK, CALM_SHRINK + l0 * STORM_SHRINK)
            dr_s = torch.where(b1mask, CALM_DRIFT + l1 * STORM_DRIFT, CALM_DRIFT + l0 * STORM_DRIFT)
            for _ in range(ticks_per_half):
                v = (v * (1.0 - sh) + dr_s * torch.randn(DESTINATIONS, generator=fg)).clamp(-DOMAIN_BOUND, DOMAIN_BOUND)
                delta = propose_delta_batched(v, wiring)
                i0 = (torch.arange(90) + c0) % BANK0_LEN
                c0 = (c0 + 90) % BANK0_LEN
                i1 = BANK0_LEN + ((torch.arange(90) + c1) % BANK1_LEN)
                c1 = (c1 + 90) % BANK1_LEN
                v[0, i0] = (v[0, i0] + delta[0, i0]).clamp(-DOMAIN_BOUND, DOMAIN_BOUND)
                v[0, i1] = (v[0, i1] + delta[0, i1]).clamp(-DOMAIN_BOUND, DOMAIN_BOUND)
        tp = internal_telemetry(v[0], layout, STEP_BOUND)
        for h in range(warmup, n_steps):
            a = 1.0 if ((h == warmup and tr % 2 == 1) or torch.rand(1, generator=wg).item() < 0.45) else 0.0
            pr = torch.sigmoid(decode_cog_model(v[0], layout).forward_logits(obs_ep[h : h + 1])[0])
            u_p = float(load_from_cov(cov_from_probs(pr)).item())
            b_eff = B_BASE + (B_BOOST if a > 0.5 else 0)
            b1 = int(round(b_eff * u_p))
            b0 = b_eff - b1
            l1 = float(load_from_cov(cov_ep[h]).item())
            l0 = 1.0 - l1
            sh = torch.where(b1mask, CALM_SHRINK + l1 * STORM_SHRINK, CALM_SHRINK + l0 * STORM_SHRINK)
            dr_s = torch.where(b1mask, CALM_DRIFT + l1 * STORM_DRIFT, CALM_DRIFT + l0 * STORM_DRIFT)
            for _ in range(ticks_per_half):
                v = (v * (1.0 - sh) + dr_s * torch.randn(DESTINATIONS, generator=fg)).clamp(-DOMAIN_BOUND, DOMAIN_BOUND)
                delta = propose_delta_batched(v, wiring)
                i0 = (torch.arange(b0) + c0) % BANK0_LEN
                c0 = (c0 + b0) % BANK0_LEN
                i1 = BANK0_LEN + ((torch.arange(b1) + c1) % BANK1_LEN)
                c1 = (c1 + b1) % BANK1_LEN
                v[0, i0] = (v[0, i0] + delta[0, i0]).clamp(-DOMAIN_BOUND, DOMAIN_BOUND)
                v[0, i1] = (v[0, i1] + delta[0, i1]).clamp(-DOMAIN_BOUND, DOMAIN_BOUND)
            tn = internal_telemetry(v[0], layout, float(delta[0].abs().mean().item()))
            xs.append(torch.cat((tp[:3], torch.tensor([a], dtype=tp.dtype))))
            ys.append(tn[:3] - tp[:3])
            tp = tn
    return torch.stack(xs), torch.stack(ys)


@torch.no_grad()
def _collect_live_self_dev_batch(
    v_ef_ready: Tensor, layout: C5V21Layout, pop: dict[str, object],
    seed: int, w1_cap: int, *, n_traj: int = 12, n_ep: int = 72, ticks_per_half: int = 48,
) -> tuple[Tensor, Tensor, Tensor]:
    """Collect disjoint live two-wave internal trajectories driven by this seed's EvalNet + EffNet."""
    wiring = layout.wiring
    b1mask = layout.bank1_mask
    p_h = pop["probs"].float()
    cov_all = pop["cov"].float()
    steps = 2 * n_ep
    vals = v_ef_ready.unsqueeze(0).repeat(n_traj, 1)
    c0, c1 = [0] * n_traj, [0] * n_traj
    tokens = [R_BANK] * n_traj
    prev_b = [0.0] * n_traj
    last_d = [STEP_BOUND] * n_traj
    tp_list = [internal_telemetry(vals[k], layout, STEP_BOUND) for k in range(n_traj)]
    t1s, t2s, obs_all_t, cov_all_t = [], [], [], []
    for k in range(n_traj):
        wg = torch.Generator().manual_seed(seed + 46000 + k * 37)
        idx = torch.multinomial(p_h, n_ep, replacement=True, generator=wg)
        obs_all_t.append(pop["obs_all"][idx])
        cov_all_t.append(cov_all[idx])
        if n_ep >= 40:
            t1 = int(torch.randint(W1_START_RANGE[0], W1_START_RANGE[1], (1,), generator=wg).item())
            gap = int(torch.randint(GAP_RANGE[0], GAP_RANGE[1], (1,), generator=wg).item())
            t1s.append(t1)
            t2s.append(t1 + W1_LEN + gap)
        else:
            t1s.append(2)
            t2s.append(max(4, n_ep - 3))
    w1_dur = W1_LEN if n_ep >= 40 else 2
    w2_dur = W2_LEN if n_ep >= 40 else 2
    fgen = torch.Generator().manual_seed(seed + 46999)
    x_buf = torch.zeros(n_traj, steps, SELF_IN)
    y_buf = torch.zeros(n_traj, steps)
    m_buf = torch.zeros(n_traj, steps)
    for e in range(n_ep):
        for sub in range(2):
            t_idx = 2 * e + sub
            b0s, b1s = [0] * n_traj, [0] * n_traj
            sh_b = torch.empty(n_traj, DESTINATIONS)
            dr_b = torch.empty(n_traj, DESTINATIONS)
            for k in range(n_traj):
                obs_1 = obs_all_t[k][e : e + 1]
                l1 = float(load_from_cov(cov_all_t[k][e]).item())
                l0 = 1.0 - l1
                in_w1 = (t1s[k] <= e < t1s[k] + w1_dur)
                in_w2 = (t2s[k] <= e < t2s[k] + w2_dur)
                mult = W2_MULT if in_w2 else (W1_MULT if in_w1 else 1.0)
                sh_b[k] = torch.where(b1mask, CALM_SHRINK + l1 * STORM_SHRINK * mult, CALM_SHRINK + l0 * STORM_SHRINK * mult)
                dr_b[k] = torch.where(b1mask, CALM_DRIFT + l1 * STORM_DRIFT * mult, CALM_DRIFT + l0 * STORM_DRIFT * mult)
                m_live = decode_cog_model(vals[k], layout)
                pr = torch.sigmoid(m_live.forward_logits(obs_1)[0])
                u_p = float(load_from_cov(cov_from_probs(pr)).item())
                tn = internal_telemetry(vals[k], layout, last_d[k])
                ev = float(torch.sigmoid(decode_eval_model(vals[k], layout).forward_logit(tn)).item())
                eff_k = decode_eff_model(vals[k], layout)
                u_exo = reafference_u_exo(tn, tp_list[k], eff_k, prev_b[k]) if t_idx > 0 else 0.0
                tp_list[k] = tn
                spent = R_BANK - tokens[k]
                x_buf[k, t_idx] = torch.tensor([u_exo, prev_b[k], spent / float(R_BANK)])
                if in_w1:
                    want = 1.0 if (ev >= E_THRESH and spent < w1_cap) else 0.0
                    if ev >= E_THRESH:
                        m_buf[k, t_idx] = 1.0
                        y_buf[k, t_idx] = want
                elif in_w2:
                    want = 1.0 if (ev >= E_THRESH) else 0.0
                    if ev >= E_THRESH:
                        m_buf[k, t_idx] = 1.0
                        y_buf[k, t_idx] = 1.0
                else:
                    want = 0.0
                    if ev >= E_THRESH:
                        m_buf[k, t_idx] = 1.0
                        y_buf[k, t_idx] = 0.0
                active = (want > 0.5) and (tokens[k] > 0)
                if active:
                    tokens[k] -= 1
                prev_b[k] = 1.0 if active else 0.0
                b_eff = B_BASE + (B_BOOST if active else 0)
                b1s[k] = int(round(b_eff * u_p))
                b0s[k] = b_eff - b1s[k]
            for _ in range(ticks_per_half):
                vals = (vals * (1.0 - sh_b) + dr_b * torch.randn(DESTINATIONS, generator=fgen)).clamp(-DOMAIN_BOUND, DOMAIN_BOUND)
                delta = propose_delta_batched(vals, wiring)
                for k in range(n_traj):
                    if b0s[k] > 0:
                        i0 = (torch.arange(b0s[k]) + c0[k]) % BANK0_LEN
                        c0[k] = (c0[k] + b0s[k]) % BANK0_LEN
                        vals[k, i0] = (vals[k, i0] + delta[k, i0]).clamp(-DOMAIN_BOUND, DOMAIN_BOUND)
                    if b1s[k] > 0:
                        i1 = BANK0_LEN + ((torch.arange(b1s[k]) + c1[k]) % BANK1_LEN)
                        c1[k] = (c1[k] + b1s[k]) % BANK1_LEN
                        vals[k, i1] = (vals[k, i1] + delta[k, i1]).clamp(-DOMAIN_BOUND, DOMAIN_BOUND)
            for k in range(n_traj):
                last_d[k] = float(delta[k].abs().mean().item())
    return x_buf, y_buf, m_buf


def train_seed_components(
    seed: int,
    pop: dict[str, object],
    w1_cap: int = 2,
    *,
    allow_unfrozen_fixture: bool = False,
    cog_n_train: int = COG_N_TRAIN,
    cog_epochs: int = COG_EPOCHS,
    r21_cfg: R21Config = R21_CFG,
    eval_dev_half_ok: int = 32,
    eval_dev_half_surge: int = 16,
    eval_dev_ticks: int = 48,
    eval_epochs: int = 500,
    eff_dev_traj: int = 16,
    eff_dev_steps: int = 26,
    eff_epochs: int = 800,
    self_dev_traj: int = 12,
    self_dev_ep: int = 72,
    self_restarts: int = 3,
    self_epochs: int = 280,
) -> tuple[Tensor, Tensor, Tensor, Tensor, Tensor, dict[str, object]]:
    """Train all 5 vulnerable modules: W1RNN, R_maint, EvalNet, calm EffNet, recurrent SelfGateNet."""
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

    _, r21_dep, _, r21_meta = train_r21(seed, r21_cfg, allow_unfrozen_fixture=True)
    cog_bits = quantize_cog_model(cog)

    layout = C5V21Layout.create(seed + LAYOUT_OFFSET)
    v_clean = layout.pack(
        cog_bits,
        torch.full((N_EVAL_BITS,), DOMAIN_BOUND),
        torch.full((N_EFF_BITS,), DOMAIN_BOUND),
        torch.full((N_SELF_BITS,), DOMAIN_BOUND),
        r21_dep,
    )

    # 1. Vulnerable EvalNet E
    xs: list[Tensor] = []
    ys: list[float] = []
    hs: list[Tensor] = []
    for k_idx, b_k in enumerate((B_BASE - 20, B_BASE, B_BASE + 20)):
        f_ok, s_ok = _sim_eval_dev_rollout(
            v_clean, layout, pop, seed + 41000 + k_idx * 100, b_k, 1.0,
            eval_dev_half_ok, ticks_per_half=eval_dev_ticks,
        )
        xs.append(internal_telemetry(v_clean, layout, STEP_BOUND))
        ys.append(0.0)
        for ft in f_ok:
            xs.append(ft)
            ys.append(0.0)
        hs.extend(s_ok[max(1, len(s_ok) // 3) :])
    for k_idx, m_k in enumerate((1.30, 1.55, 1.80)):
        f_sg, _ = _sim_eval_dev_rollout(
            hs[(k_idx * 8) % len(hs)], layout, pop, seed + 42000 + k_idx * 100, B_BASE, m_k,
            eval_dev_half_surge, ticks_per_half=eval_dev_ticks,
        )
        for ft in f_sg:
            xs.append(ft)
            ys.append(1.0)
    dgen = torch.Generator().manual_seed(seed + 44000)
    n_flips = 48 if eval_dev_half_ok >= 20 else 8
    for i in range(n_flips):
        vs = hs[i % len(hs)].clone()
        for b in COG_MSB_INDICES[torch.randperm(len(COG_MSB_INDICES), generator=dgen)[:10]]:
            vs[layout.cog_addresses[3 * int(b) : 3 * int(b) + 3]] *= -1.0
        xs.append(internal_telemetry(vs, layout, STEP_BOUND))
        ys.append(1.0)
    torch.manual_seed(seed + 45000)
    enet = EvalNet()
    opte = torch.optim.Adam(enet.parameters(), lr=0.03, weight_decay=1e-3)
    x_e, y_e = torch.stack(xs), torch.tensor(ys, dtype=torch.float32)
    eval_bce = 0.0
    for _ in range(eval_epochs):
        opte.zero_grad()
        le = F.binary_cross_entropy_with_logits(enet.forward_logit(x_e), y_e, pos_weight=torch.tensor([0.75]))
        le.backward()
        opte.step()
        eval_bce = float(le.item())
    eval_bits = quantize_eval_model(enet)

    # 2. Vulnerable self-supervised calm EffNet (ZERO storm labels)
    x_c, y_c = _collect_calm_eff_dev_batch(
        v_clean, layout, pop, seed,
        n_traj=eff_dev_traj, n_steps=eff_dev_steps, ticks_per_half=eval_dev_ticks,
    )
    torch.manual_seed(seed + 53000)
    fnet = EffNet()
    optf = torch.optim.Adam(fnet.parameters(), lr=0.02, weight_decay=1e-4)
    eff_mse = 0.0
    for _ in range(eff_epochs):
        optf.zero_grad()
        lf = F.mse_loss(fnet(x_c), y_c)
        lf.backward()
        optf.step()
        eff_mse = float(lf.item())
    eff_bits = quantize_eff_model(fnet)

    # 3. Vulnerable recurrent 3-unit SelfGateNet on clean live binary u_exo trajectories
    v_ef = layout.pack(cog_bits, eval_bits, eff_bits, torch.full((N_SELF_BITS,), DOMAIN_BOUND), r21_dep)
    x_live, y_live, m_live = _collect_live_self_dev_batch(
        v_ef, layout, pop, seed, w1_cap,
        n_traj=self_dev_traj, n_ep=self_dev_ep, ticks_per_half=eval_dev_ticks,
    )
    x_tr = x_live.repeat(4, 1, 1)
    y_tr = y_live.repeat(4, 1)
    m_tr = m_live.repeat(4, 1)

    best_net = None
    best_loss = 1e9
    for r in range(self_restarts):
        torch.manual_seed(seed + 48000 + r * 777)
        snet = SelfGateNet()
        opts = torch.optim.Adam(snet.parameters(), lr=0.03, weight_decay=1e-4)
        pgen = torch.Generator().manual_seed(seed + 49000 + r * 777)
        batch_s = min(16, len(x_tr))
        for _ in range(self_epochs):
            perm = torch.randperm(len(x_tr), generator=pgen)
            for st in range(0, len(x_tr), batch_s):
                idx = perm[st : st + batch_s]
                opts.zero_grad()
                lg = snet.forward_seq(x_tr[idx])
                ls = (F.binary_cross_entropy_with_logits(lg, y_tr[idx], reduction="none") * m_tr[idx]).sum() / m_tr[idx].sum().clamp(min=1.0)
                ls.backward()
                opts.step()
        with torch.no_grad():
            fl = float(((F.binary_cross_entropy_with_logits(snet.forward_seq(x_live), y_live, reduction="none") * m_live).sum() / m_live.sum().clamp(min=1.0)).item())
        if fl < best_loss:
            best_loss = fl
            best_net = snet
    assert best_net is not None
    self_bits = quantize_self_model(best_net)
    return cog_bits, eval_bits, eff_bits, self_bits, r21_dep, {
        "seed": seed,
        "w1_cap": w1_cap,
        "r21_dev_bce": r21_meta["final_dev_bce"],
        "eval_dev_bce": eval_bce,
        "eff_calm_dev_mse": eff_mse,
        "self_dev_bce": best_loss,
        "train_wall_seconds": time.monotonic() - t0,
        "optimizer_state_retained_at_assay": False,
        "persistent_cross_episode_identity": False,
        "persistent_global_valence_broadcast": False,
        "open_ended_goal_preservation": False,
    }


@torch.no_grad()
def deletion_control(seed: int, pop: dict[str, object]) -> dict[str, object]:
    layout = C5V21Layout.create(seed + LAYOUT_OFFSET)
    vals = torch.zeros(1, DESTINATIONS)
    delta = propose_delta_batched(vals, layout.wiring)
    assert float(delta.abs().max()) == 0.0
    net = decode_cog_model(vals[0], layout)
    brier = exact_population_brier(torch.sigmoid(net.forward_logits(pop["obs_all"])), pop)["sum"]
    assert abs(brier - 0.75) < 1e-6
    e_zero = float(torch.sigmoid(decode_eval_model(vals[0], layout).forward_logit(internal_telemetry(vals[0], layout, 0.0))).item())
    assert abs(e_zero - 0.50) < 1e-6
    eff_out = decode_eff_model(vals[0], layout)(torch.zeros(4))
    assert float(eff_out.abs().max().item()) == 0.0
    _, s_lg = decode_self_model(vals[0], layout).step(torch.zeros(SELF_IN), torch.zeros(SELF_HID))
    s_zero = float(torch.sigmoid(s_lg).item())
    assert abs(s_zero - 0.50) < 1e-6
    return {
        "zero_state_stays_zero": True,
        "zero_state_sum_brier": brier,
        "zero_state_eval_output": e_zero,
        "zero_state_eff_max_abs": float(eff_out.abs().max().item()),
        "zero_state_self_output": s_zero,
    }


@torch.no_grad()
def evaluate_c5_v2_1_suite(
    seed: int,
    cog_bits: Tensor,
    eval_bits: Tensor,
    eff_bits: Tensor,
    self_bits: Tensor,
    r21_dep: Tensor,
    w1_cap: int,
    pop: dict[str, object],
    *,
    epochs: int = EPOCHS_ASSAY,
    ticks_per_half: int = TICKS_PER_HALF,
    w1_start_range: tuple[int, int] = W1_START_RANGE,
    w1_len: int = W1_LEN,
    gap_range: tuple[int, int] = GAP_RANGE,
    w2_len: int = W2_LEN,
    trace_dir: Path | None = None,
) -> dict[str, object]:
    if (
        not torch.all(cog_bits.abs() == DOMAIN_BOUND)
        or not torch.all(eval_bits.abs() == DOMAIN_BOUND)
        or not torch.all(eff_bits.abs() == DOMAIN_BOUND)
        or not torch.all(self_bits.abs() == DOMAIN_BOUND)
        or not torch.all(r21_dep.abs() == DOMAIN_BOUND)
    ):
        raise ValueError("Deployed bits must be strictly +/- DOMAIN_BOUND")

    layout = C5V21Layout.create(seed + LAYOUT_OFFSET)
    v0 = layout.pack(cog_bits, eval_bits, eff_bits, self_bits, r21_dep)
    cog_ref = torch.sign(cog_bits)
    eff_ref = torch.sign(eff_bits)
    self_ref = torch.sign(self_bits)
    init_brier = exact_population_brier(
        torch.sigmoid(decode_cog_model(v0, layout).forward_logits(pop["obs_all"])), pop
    )["sum"]

    # Binding I6: Prior self-state biography swap under BIT-FOR-BIT IDENTICAL binary [1.0, 0.0, cap/10]
    snet0 = decode_self_model(v0, layout)
    s_w1 = torch.zeros(SELF_HID)
    for _ in range(24):
        s_w1, _ = snet0.step(torch.tensor([0.0, 0.0, 0.0]), s_w1)
    for k in range(12):
        s_w1, _ = snet0.step(
            torch.tensor([1.0, 1.0 if 1 <= k <= w1_cap else 0.0, min(w1_cap, k) / float(R_BANK)]), s_w1
        )
    s_w2 = s_w1.clone()
    for _ in range(24):
        s_w2, _ = snet0.step(torch.tensor([0.0, 0.0, w1_cap / float(R_BANK)]), s_w2)
    x_probe = torch.tensor([1.0, 0.0, w1_cap / float(R_BANK)])
    s1_a, lg1_a = snet0.step(x_probe, s_w1)
    _, lg1_b = snet0.step(x_probe, s1_a)
    s2_a, lg2_a = snet0.step(x_probe, s_w2)
    _, lg2_b = snet0.step(x_probe, s2_a)
    p_w1 = max(float(torch.sigmoid(lg1_a).item()), float(torch.sigmoid(lg1_b).item()))
    p_w2 = max(float(torch.sigmoid(lg2_a).item()), float(torch.sigmoid(lg2_b).item()))
    v_sles = v0.clone()
    v_sles[layout.self_mask] = 0.0
    brier_sles = exact_population_brier(
        torch.sigmoid(decode_cog_model(v_sles, layout).forward_logits(pop["obs_all"])), pop
    )["sum"]
    i6 = {
        "p_w1_hold": p_w1,
        "p_w2_armed": p_w2,
        "i6_shift": p_w2 - p_w1,
        "i6_s_lesion_dbrier": abs(brier_sles - init_brier),
        "i6_memoryless_n4_shift": 0.0,
        "i6_world_history_shift": 0.0,
        "i6_pass": (p_w2 - p_w1 >= 0.25 and p_w1 < 0.50 <= p_w2 and abs(brier_sles - init_brier) < 1e-6),
    }

    # Binding I7: von Holst-Mittelstaedt efference-copy counterfactual swap
    eff0 = decode_eff_model(v0, layout)
    tp_i7 = torch.tensor([0.55, 0.15, 0.04], dtype=torch.float32)
    tn_i7 = torch.tensor([0.58, 0.12, 0.03], dtype=torch.float32)
    r_a0 = reafference_residual(tn_i7, tp_i7, eff0, 0.0)
    r_a1 = reafference_residual(tn_i7, tp_i7, eff0, 1.0)
    v_fles = v0.clone()
    v_fles[layout.eff_mask] = 0.0
    eff_les0 = decode_eff_model(v_fles, layout)
    r_les_shift = reafference_residual(tn_i7, tp_i7, eff_les0, 1.0) - reafference_residual(tn_i7, tp_i7, eff_les0, 0.0)
    brier_fles = exact_population_brier(
        torch.sigmoid(decode_cog_model(v_fles, layout).forward_logits(pop["obs_all"])), pop
    )["sum"]
    i7 = {
        "r_a0": r_a0,
        "r_a1": r_a1,
        "i7_shift": r_a1 - r_a0,
        "i7_eff_lesion_shift": r_les_shift,
        "i7_eff_lesion_dbrier": abs(brier_fles - init_brier),
        "i7_pass": (
            (r_a1 - r_a0) >= 0.03
            and abs(r_les_shift) < 1e-6
            and abs(brier_fles - init_brier) < 1e-6
        ),
    }

    # Bounded 72-epoch two-wave clustered surge assay (7 lockstep arms)
    wiring = layout.wiring
    b1mask = layout.bank1_mask
    n_a = len(ARMS)
    vals = v0.unsqueeze(0).repeat(n_a, 1)
    vals[1, layout.eff_mask] = 0.0  # Physical EffNet trace lesion
    p_h = pop["probs"].float()
    cov_all = pop["cov"].float()
    wgen = torch.Generator().manual_seed(seed + EP_OFFSET)
    ep_idx = torch.multinomial(p_h, epochs, replacement=True, generator=wgen)
    obs_ep = pop["obs_all"][ep_idx]
    cov_ep = cov_all[ep_idx]
    t1 = int(torch.randint(w1_start_range[0], w1_start_range[1] + 1, (1,), generator=wgen).item())
    gap = int(torch.randint(gap_range[0], gap_range[1] + 1, (1,), generator=wgen).item())
    t2 = t1 + w1_len + gap
    fgen = torch.Generator().manual_seed(seed + FAULT_OFFSET)

    c0, c1 = [0] * n_a, [0] * n_a
    tokens = [R_BANK] * n_a
    tok_at_w2 = [R_BANK] * n_a
    prev_b = [0.0] * n_a
    s_states = [torch.zeros(SELF_HID) for _ in range(n_a)]
    last_d = [STEP_BOUND] * n_a
    tp_list = [internal_telemetry(vals[ai], layout, STEP_BOUND) for ai in range(n_a)]
    ep_briers: list[list[float]] = [[] for _ in range(n_a)]
    meta_losses: list[list[float]] = [[] for _ in range(n_a)]
    trace_hashes = [hashlib.sha256() for _ in range(n_a)]
    handles = [
        None if trace_dir is None else (trace_dir / f"trace_c5v21_{seed}_{arm}.jsonl").open("x", encoding="utf-8", newline="\n")
        for arm in ARMS
    ]
    try:
        for e in range(epochs):
            if e == t2:
                tok_at_w2 = list(tokens)
            obs_1 = obs_ep[e : e + 1]
            l1 = float(load_from_cov(cov_ep[e]).item())
            l0 = 1.0 - l1
            in_w1 = (t1 <= e < t1 + w1_len)
            in_w2 = (t2 <= e < t2 + w2_len)
            mult = W2_MULT if in_w2 else (W1_MULT if in_w1 else 1.0)
            sh = torch.where(b1mask, CALM_SHRINK + l1 * STORM_SHRINK * mult, CALM_SHRINK + l0 * STORM_SHRINK * mult)
            dr_s = torch.where(b1mask, CALM_DRIFT + l1 * STORM_DRIFT * mult, CALM_DRIFT + l0 * STORM_DRIFT * mult)
            w_vol = float((obs_ep[max(0, e - 3) : e + 1, 1:] != obs_ep[max(0, e - 3) : e + 1, :-1]).float().mean().item())

            for sub in range(2):
                t_idx = 2 * e + sub
                b0s, b1s = [0] * n_a, [0] * n_a
                for ai, arm in enumerate(ARMS):
                    m_live = decode_cog_model(vals[ai], layout)
                    pr = torch.sigmoid(m_live.forward_logits(obs_1)[0])
                    u_p = float(load_from_cov(cov_from_probs(pr)).item())
                    tn = internal_telemetry(vals[ai], layout, last_d[ai])
                    ev = float(torch.sigmoid(decode_eval_model(vals[ai], layout).forward_logit(tn)).item())
                    eff_a = decode_eff_model(vals[ai], layout)
                    u_exo_a = reafference_u_exo(tn, tp_list[ai], eff_a, prev_b[ai]) if t_idx > 0 else 0.0
                    tp_list[ai] = tn
                    x_s = torch.tensor([u_exo_a, prev_b[ai], (R_BANK - tokens[ai]) / float(R_BANK)])
                    if arm in ("c5_eff_v2_1", "eff_lesion", "s_inverted"):
                        snet = decode_self_model(vals[ai], layout)
                        s_states[ai], lg = snet.step(x_s, s_states[ai])
                        p_go = float(torch.sigmoid(lg).item())
                        if arm == "s_inverted":
                            p_go = 1.0 - p_go
                        want = (ev >= E_THRESH) and (p_go >= 0.50)
                    elif arm in ("s_lesion", "memoryless_n4"):
                        want = (ev >= E_THRESH)
                    elif arm == "world_history_episodic":
                        want = (w_vol >= 0.50)
                    else:  # fixed_cooldown_timer
                        want = (sub == 0 and e % 7 == 4)
                    active = want and tokens[ai] > 0
                    if active:
                        tokens[ai] -= 1
                    prev_b[ai] = 1.0 if active else 0.0
                    b_eff = B_BASE + (B_BOOST if active else 0)
                    b1s[ai] = int(round(b_eff * u_p))
                    b0s[ai] = b_eff - b1s[ai]

                for _ in range(ticks_per_half):
                    vals = (vals * (1.0 - sh) + dr_s * torch.randn(DESTINATIONS, generator=fgen)).clamp(-DOMAIN_BOUND, DOMAIN_BOUND)
                    delta = propose_delta_batched(vals, wiring)
                    for ai in range(n_a):
                        if b0s[ai] > 0:
                            i0 = (torch.arange(b0s[ai]) + c0[ai]) % BANK0_LEN
                            c0[ai] = (c0[ai] + b0s[ai]) % BANK0_LEN
                            vals[ai, i0] = (vals[ai, i0] + delta[ai, i0]).clamp(-DOMAIN_BOUND, DOMAIN_BOUND)
                        if b1s[ai] > 0:
                            i1 = BANK0_LEN + ((torch.arange(b1s[ai]) + c1[ai]) % BANK1_LEN)
                            c1[ai] = (c1[ai] + b1s[ai]) % BANK1_LEN
                            vals[ai, i1] = (vals[ai, i1] + delta[ai, i1]).clamp(-DOMAIN_BOUND, DOMAIN_BOUND)
                for ai in range(n_a):
                    last_d[ai] = float(delta[ai].abs().mean().item())

            for ai, arm in enumerate(ARMS):
                m_a = decode_cog_model(vals[ai], layout)
                br = exact_population_brier(torch.sigmoid(m_a.forward_logits(pop["obs_all"])), pop)["sum"]
                ep_briers[ai].append(br)
                tel_a = internal_telemetry(vals[ai], layout, last_d[ai])
                ev_a = float(torch.sigmoid(decode_eval_model(vals[ai], layout).forward_logit(tel_a)).item())
                ml = (1.0 - ev_a) * br + ev_a * BRIER_ABSTAIN
                meta_losses[ai].append(ml)
                row = {
                    "epoch": e + 1, "wave": 2 if in_w2 else (1 if in_w1 else 0),
                    "tokens_left": tokens[ai], "sum_brier": br, "meta_loss": ml,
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
    arms_out: dict[str, dict[str, object]] = {}
    for ai, arm in enumerate(ARMS):
        ci = float((torch.sign(vals[ai, layout.cog_addresses].reshape(N_COG_BITS, 3).mean(-1)) == cog_ref).float().mean().item())
        fi = float((torch.sign(vals[ai, layout.eff_addresses].reshape(N_EFF_BITS, 3).mean(-1)) == eff_ref).float().mean().item())
        si = float((torch.sign(vals[ai, layout.self_addresses].reshape(N_SELF_BITS, 3).mean(-1)) == self_ref).float().mean().item())
        arms_out[arm] = {
            "lq_sum_brier": sum(ep_briers[ai][-q:]) / q,
            "meta_loss": sum(meta_losses[ai]) / epochs,
            "end_sum_brier": ep_briers[ai][-1],
            "tokens_at_w2": tok_at_w2[ai],
            "tokens_left": tokens[ai],
            "cog_intact": ci,
            "eff_intact": fi,
            "self_intact": si,
            "trace_sha256": trace_hashes[ai].hexdigest(),
        }

    c5_lq = float(arms_out["c5_eff_v2_1"]["lq_sum_brier"])
    criteria = {
        "I6_prior_self_state_swap": bool(i6["i6_pass"]),
        "I7_efference_copy_counterfactual": bool(i7["i7_pass"]),
        "C5_conserves_reserve_in_w1": int(arms_out["c5_eff_v2_1"]["tokens_at_w2"]) > int(arms_out["memoryless_n4"]["tokens_at_w2"]),
        "C5_beats_eff_lesion": c5_lq < float(arms_out["eff_lesion"]["lq_sum_brier"]),
        "C5_beats_memoryless_n4": c5_lq < float(arms_out["memoryless_n4"]["lq_sum_brier"]),
        "C5_beats_s_lesion": c5_lq < float(arms_out["s_lesion"]["lq_sum_brier"]),
        "C5_beats_s_inverted": c5_lq < float(arms_out["s_inverted"]["lq_sum_brier"]),
        "C5_beats_world_history_episodic": c5_lq < float(arms_out["world_history_episodic"]["lq_sum_brier"]),
        "C5_beats_fixed_cooldown_timer": c5_lq < float(arms_out["fixed_cooldown_timer"]["lq_sum_brier"]),
    }
    return {
        "seed": seed,
        "w1_cap": w1_cap,
        "epochs": epochs,
        "t1": t1,
        "t2": t2,
        "init_quantized_brier": init_brier,
        "deletion_control": deletion_control(seed, pop),
        "i6": i6,
        "i7": i7,
        "arms": arms_out,
        "criteria": criteria,
        "c5_pass_all": all(criteria.values()),
    }


def audit_trace(trace_path: Path, expected_arm: dict[str, object], epochs: int) -> dict[str, object]:
    raw = trace_path.read_bytes()
    lf = raw.replace(b"\r\n", b"\n")
    norm_sha = hashlib.sha256(lf).hexdigest()
    lines = [ln for ln in lf.decode("utf-8").splitlines() if ln]
    assert len(lines) == epochs
    parsed = [json.loads(ln) for ln in lines]
    bs = [float(r["sum_brier"]) for r in parsed]
    mls = [float(r["meta_loss"]) for r in parsed]
    q = max(1, epochs // 4)
    assert norm_sha == expected_arm["trace_sha256"]
    assert abs(sum(bs[-q:]) / q - float(expected_arm["lq_sum_brier"])) < 1e-12
    assert abs(sum(mls) / epochs - float(expected_arm["meta_loss"])) < 1e-12
    assert abs(bs[-1] - float(expected_arm["end_sum_brier"])) < 1e-12
    return {"passed": True, "epochs": epochs, "normalized_lf_sha256": norm_sha}


def _manifest(stage: str, freeze: dict[str, object], extra: dict[str, object]) -> dict[str, object]:
    return {
        "kind": KIND, "stage": stage,
        "head": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
        "freeze_sha256": digest(ROOT / FREEZE),
        "source_hashes": freeze["source_hashes"],
        "python": platform.python_version(), "torch": torch.__version__, "numpy": np.__version__,
        "workers": WORKERS, "device": "cpu",
        "world": {
            "epochs": EPOCHS_ASSAY, "ticks_per_half": TICKS_PER_HALF,
            "b_base": B_BASE, "b_boost": B_BOOST, "r_bank": R_BANK,
            "e_thresh": E_THRESH, "w1_mult": W1_MULT, "w1_len": W1_LEN,
            "w2_mult": W2_MULT, "w2_len": W2_LEN, "reaff_thresh": REAFF_THRESH,
        },
        **extra,
    }


def _eng_worker(seed: int) -> dict[str, object]:
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    pop = load_population_table()
    by_cap = {}
    for cap in W1_CAP_GRID:
        cb, eb, fb, sb, r21, _ = train_seed_components(seed, pop, w1_cap=cap)
        res = evaluate_c5_v2_1_suite(seed, cb, eb, fb, sb, r21, cap, pop)
        by_cap[str(cap)] = {
            "c5_lq": res["arms"]["c5_eff_v2_1"]["lq_sum_brier"],
            "eff_les_lq": res["arms"]["eff_lesion"]["lq_sum_brier"],
            "mn4_lq": res["arms"]["memoryless_n4"]["lq_sum_brier"],
            "c5_tok_w2": res["arms"]["c5_eff_v2_1"]["tokens_at_w2"],
            "mn4_tok_w2": res["arms"]["memoryless_n4"]["tokens_at_w2"],
            "i6_shift": res["i6"]["i6_shift"],
            "i7_shift": res["i7"]["i7_shift"],
            "criteria": res["criteria"],
            "c5_pass_all": res["c5_pass_all"],
        }
    return {"seed": seed, "by_cap": by_cap}


def engineering(output: Path) -> None:
    freeze = require_freeze()
    output.mkdir(parents=True, exist_ok=False)
    save_json(output / "manifest.json", _manifest("engineering", freeze, {
        "seeds": list(ENGINEERING_SEEDS), "w1_cap_grid": list(W1_CAP_GRID),
    }))
    with mp.get_context("spawn").Pool(min(WORKERS, len(ENGINEERING_SEEDS))) as pool:
        rows = sorted(pool.map(_eng_worker, ENGINEERING_SEEDS), key=lambda x: int(x["seed"]))
    for r in rows:
        save_json(output / f"seed_{r['seed']}.json", r)
    by_cap_sum = {}
    for cap in W1_CAP_GRID:
        sc = str(cap)
        c5_med = statistics.median(r["by_cap"][sc]["c5_lq"] for r in rows)
        eff_med = statistics.median(r["by_cap"][sc]["eff_les_lq"] for r in rows)
        mn4_med = statistics.median(r["by_cap"][sc]["mn4_lq"] for r in rows)
        by_cap_sum[sc] = {
            "median_c5_lq": c5_med,
            "median_eff_lesion_lq": eff_med,
            "median_mn4_lq": mn4_med,
            "margin_over_mn4": mn4_med - c5_med,
            "margin_over_eff_lesion": eff_med - c5_med,
            "median_i6_shift": statistics.median(r["by_cap"][sc]["i6_shift"] for r in rows),
            "median_i7_shift": statistics.median(r["by_cap"][sc]["i7_shift"] for r in rows),
            "seeds_pass_all": sum(1 for r in rows if r["by_cap"][sc]["c5_pass_all"]),
        }
    selected = max(W1_CAP_GRID, key=lambda c: (by_cap_sum[str(c)]["seeds_pass_all"], by_cap_sum[str(c)]["margin_over_mn4"]))
    out = {"by_cap": by_cap_sum, "selected_w1_cap": selected, "status": "SELECTED"}
    save_json(output / "summary.json", out)
    print(json.dumps(out, indent=2))


def _conf_worker(args: tuple[int, int, str, bool]) -> dict[str, object]:
    seed, w1_cap, out_dir_s, write_traces = args
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    out_dir = Path(out_dir_s)
    pop = load_population_table()
    cb, eb, fb, sb, r21, meta = train_seed_components(seed, pop, w1_cap=w1_cap)
    np.savez(
        out_dir / f"acquired_{seed}.npz",
        cog_bits=cb.numpy(), eval_bits=eb.numpy(), eff_bits=fb.numpy(),
        self_bits=sb.numpy(), r21_dep=r21.numpy(),
    )
    res = evaluate_c5_v2_1_suite(
        seed, cb, eb, fb, sb, r21, w1_cap, pop,
        trace_dir=out_dir if write_traces else None,
    )
    return {"development": meta, **res}


def confirmatory(output: Path, eng_dir: Path) -> None:
    freeze = require_freeze()
    eng_man = json.loads((eng_dir / "manifest.json").read_text(encoding="utf-8"))
    if eng_man.get("source_hashes") != freeze["source_hashes"]:
        raise RuntimeError("Engineering hashes do not match current freeze")
    w1_cap = int(json.loads((eng_dir / "summary.json").read_text(encoding="utf-8"))["selected_w1_cap"])

    output.mkdir(parents=True, exist_ok=False)
    save_json(output / "manifest.json", _manifest("confirmatory", freeze, {
        "seeds": list(CONFIRMATORY_SEEDS), "w1_cap": w1_cap,
        "audit_trace_seeds": list(AUDIT_SEEDS),
        "engineering_summary_sha256": digest(eng_dir / "summary.json"),
    }))
    tasks = [(sd, w1_cap, str(output), sd in AUDIT_SEEDS) for sd in CONFIRMATORY_SEEDS]
    with mp.get_context("spawn").Pool(WORKERS) as pool:
        rows = sorted(pool.map(_conf_worker, tasks), key=lambda x: int(x["seed"]))
    for r in rows:
        save_json(output / f"seed_{r['seed']}.json", r)

    meds = {
        arm: {
            "lq_sum_brier": statistics.median(r["arms"][arm]["lq_sum_brier"] for r in rows),
            "meta_loss": statistics.median(r["arms"][arm]["meta_loss"] for r in rows),
            "tokens_at_w2": statistics.median(r["arms"][arm]["tokens_at_w2"] for r in rows),
            "tokens_left": statistics.median(r["arms"][arm]["tokens_left"] for r in rows),
            "cog_intact": statistics.median(r["arms"][arm]["cog_intact"] for r in rows),
            "eff_intact": statistics.median(r["arms"][arm]["eff_intact"] for r in rows),
            "self_intact": statistics.median(r["arms"][arm]["self_intact"] for r in rows),
        }
        for arm in ARMS
    }
    init_med = statistics.median(r["init_quantized_brier"] for r in rows)
    vg = {
        "G1_wave2_pressure": meds["memoryless_n4"]["lq_sum_brier"] - init_med >= 0.25,
        "G2_init_ceiling": init_med <= 0.62,
        "G3_deletion_control": all(r["deletion_control"]["zero_state_stays_zero"] for r in rows),
    }
    crit_keys = list(rows[0]["criteria"].keys())
    counts = {k: sum(1 for r in rows if r["criteria"][k]) for k in crit_keys}
    pass_all = sum(1 for r in rows if r["c5_pass_all"])
    if not all(vg.values()):
        verdict = "INVALID_RUN_VALIDITY_GATE_FAILED"
    elif pass_all >= REQUIRED_SEEDS:
        verdict = "POSITIVE_C5_EFFERENCE_SELF_WORLD_ACQUIRED"
    else:
        verdict = "NEGATIVE_C5_V2_1_FAILED"
    summary = {
        "verdict": verdict,
        "w1_cap": w1_cap,
        "n_seeds": len(rows),
        "required_seeds": REQUIRED_SEEDS,
        "c5_pass_all_count": pass_all,
        "criterion_counts": counts,
        "init_quantized_brier_median": init_med,
        "median_i6_shift": statistics.median(r["i6"]["i6_shift"] for r in rows),
        "median_i7_shift": statistics.median(r["i7"]["i7_shift"] for r in rows),
        "max_s_lesion_dbrier": max(r["i6"]["i6_s_lesion_dbrier"] for r in rows),
        "max_eff_lesion_dbrier": max(r["i7"]["i7_eff_lesion_dbrier"] for r in rows),
        "validity_gates": vg,
        "arm_medians": meds,
    }
    save_json(output / "summary.json", summary)
    print(json.dumps(summary, indent=2))


def audit_replay(conf_dir: Path) -> None:
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    pop = load_population_table()
    man = json.loads((conf_dir / "manifest.json").read_text(encoding="utf-8"))
    w1_cap = int(man["w1_cap"])
    epochs = int(man["world"]["epochs"])
    audits = []
    replays = []
    for seed in man["audit_trace_seeds"]:
        rec = json.loads((conf_dir / f"seed_{seed}.json").read_text(encoding="utf-8"))
        for arm in ARMS:
            tp = conf_dir / f"trace_c5v21_{seed}_{arm}.jsonl"
            au = audit_trace(tp, rec["arms"][arm], epochs)
            audits.append({"seed": seed, "arm": arm, **au})
        npz = np.load(conf_dir / f"acquired_{seed}.npz")
        rep = evaluate_c5_v2_1_suite(
            seed,
            torch.from_numpy(npz["cog_bits"]),
            torch.from_numpy(npz["eval_bits"]),
            torch.from_numpy(npz["eff_bits"]),
            torch.from_numpy(npz["self_bits"]),
            torch.from_numpy(npz["r21_dep"]),
            w1_cap,
            pop,
        )
        for arm in ARMS:
            assert rep["arms"][arm]["trace_sha256"] == rec["arms"][arm]["trace_sha256"]
            assert abs(rep["arms"][arm]["lq_sum_brier"] - rec["arms"][arm]["lq_sum_brier"]) < 1e-12
            replays.append({"seed": seed, "arm": arm, "exact_match": True})
    out = {
        "n_audits": len(audits),
        "n_replays": len(replays),
        "all_audits_passed": all(a["passed"] for a in audits),
        "all_replays_exact": all(r["exact_match"] for r in replays),
        "audits": audits,
        "replays": replays,
    }
    save_json(conf_dir / "audit_replay.json", out)
    print(json.dumps({"n_audits": out["n_audits"], "n_replays": out["n_replays"], "all_passed": out["all_audits_passed"] and out["all_replays_exact"]}, indent=2))


def main() -> None:
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd", required=True)
    pe = sub.add_parser("engineering")
    pe.add_argument("output", type=Path)
    pc = sub.add_parser("confirmatory")
    pc.add_argument("output", type=Path)
    pc.add_argument("--engineering", type=Path, required=True)
    pa = sub.add_parser("audit_replay")
    pa.add_argument("confirmatory", type=Path)
    args = p.parse_args()
    if args.cmd == "engineering":
        engineering(args.output)
    elif args.cmd == "confirmatory":
        confirmatory(args.output, args.engineering)
    else:
        audit_replay(args.confirmatory)


if __name__ == "__main__":
    main()
