"""Gate H5-A v2.2 runner: C5 temporal self/world organization + scaled binary efference copy.

6,039-trace vulnerable substrate (zero protected weights):
  W1RNN(4) + EvalNet(9->4->1) + EffNet(4->4->3, 0.25-scaled) + SelfGateNet(3+3->3->1, pure s_next) + R_maint(21).

Fresh untouched seeds (strictly disjoint from all prior studies and fixture probes):
  - Engineering: 11800..11807 (8 seeds, B_BASE_GRID = (675, 685))
  - Confirmatory: 11900..11931 (32 untouched seeds)
  - Audit & exact replay: 11900, 11907, 11915, 11931 x 8 arms = 32/32

    python -m c5_self_world_v2_2.runner engineering c5_self_world_results_v2_2/engineering
    python -m c5_self_world_v2_2.runner confirmatory c5_self_world_results_v2_2/confirmatory --engineering c5_self_world_results_v2_2/engineering
    python -m c5_self_world_v2_2.runner audit_replay c5_self_world_results_v2_2/confirmatory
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

from aco_bridge_v1_1.runner import (
    CALM_DRIFT, CALM_SHRINK, COG_BATCH, COG_EPOCHS, COG_LR, COG_N_TRAIN,
    R21_CFG, STORM_DRIFT, STORM_SHRINK,
)
from c5_self_world_v2_2.substrate import (
    BANK0_LEN, BANK1_LEN, COG_MSB_INDICES, DESTINATIONS, DOMAIN_BOUND,
    EFF_PARAMS, EVAL_PARAMS, N_COG_BITS, N_EFF_BITS, N_EVAL_BITS, N_SELF_BITS,
    REAFF_THRESH, REPAIR_BITS, SELF_HID, SELF_IN, SELF_PARAMS, STEP_BOUND,
    C5V22Layout, EffNet, EvalNet, SelfGateNet, cov_from_probs, decode_cog_model,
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
PROTOCOL = "C5_SELF_WORLD_PROTOCOL_v2_2.md"
FREEZE = "C5_SELF_WORLD_FREEZE_v2_2.json"
KIND = "C5_TEMPORAL_SELF_WORLD_EFFERENCE_COPY_V2_2"

ENGINEERING_SEEDS = tuple(range(11800, 11808))
CONFIRMATORY_SEEDS = tuple(range(11900, 11932))
AUDIT_SEEDS = (11900, 11907, 11915, 11931)
REQUIRED_SEEDS = 23
WORKERS = 8

# Locked two-wave clustered surge physics (6,039 vulnerable traces, bounded 72 epochs)
EPOCHS_ASSAY = 72
TICKS_PER_HALF = 48
B_BASE_GRID = (675, 685)
B_BOOST = 735
R_BANK = 10
W1_CAP = 2
E_THRESH = 0.45
W1_MULT = 1.32
W1_LEN = 12
W2_MULT = 2.02
W2_LEN = 4
W1_START_RANGE = (10, 22)
GAP_RANGE = (10, 18)
BRIER_ABSTAIN = 0.68

LAYOUT_OFFSET = 36000
EP_OFFSET = 830001
FAULT_OFFSET = 840001

ARMS = (
    "c5_eff_v2_2",
    "no_eff_ev_v1",
    "eff_hw_lesion",
    "memoryless_n4",
    "s_lesion",
    "s_inverted",
    "world_history_episodic",
    "fixed_cooldown_timer",
)


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def source_hashes() -> dict[str, str]:
    paths = sorted((ROOT / "c5_self_world_v2_2").glob("*.py")) + [ROOT / PROTOCOL, CERT_PATH]
    return {p.relative_to(ROOT).as_posix(): digest(p) for p in paths}


def require_freeze() -> dict[str, object]:
    path = ROOT / FREEZE
    if not path.exists():
        raise RuntimeError("No human-approved Gate H5-A v2.2 C5 freeze record: not authorized")
    record = json.loads(path.read_text(encoding="utf-8"))
    if not record.get("human_approved") or not record.get("precautionary_c5_gate_signed"):
        raise RuntimeError("Gate H5-A v2.2 C5 freeze record lacks human approval or precautionary C5 sign-off")
    if record.get("source_hashes") != source_hashes():
        raise RuntimeError("Gate H5-A v2.2 C5 protocol/source hashes do not match current files")
    return record


def save_json(path: Path, data: object) -> None:
    with path.open("x", encoding="utf-8", newline="\n") as handle:
        json.dump(data, handle, indent=2, allow_nan=False)
        handle.write("\n")


@torch.no_grad()
def _sim_eval_dev_rollout(
    v_init: Tensor, layout: C5V22Layout, pop: dict[str, object],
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
    v_clean: Tensor, layout: C5V22Layout, pop: dict[str, object], seed: int, b_base: int,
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
            b_eff = b_base + (B_BOOST if a > 0.5 else 0)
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


def _generate_binary_self_dev_batch(
    seed: int, *, n_seq: int = 128, steps: int = 144, w1_cap: int = W1_CAP,
) -> tuple[Tensor, Tensor, Tensor]:
    """Generate disjoint binary reafference-sequence trajectories for vulnerable SelfGateNet."""
    g = torch.Generator().manual_seed(seed + 60000)
    x_tr = torch.zeros(n_seq, steps, SELF_IN)
    y_tr = torch.zeros(n_seq, steps)
    m_tr = torch.zeros(n_seq, steps)
    for k in range(n_seq):
        t1 = int(torch.randint(14, 48, (1,), generator=g).item())
        w1l = int(torch.randint(18, 28, (1,), generator=g).item())
        gap = int(torch.randint(14, 40, (1,), generator=g).item())
        t2 = t1 + w1l + gap
        w2l = int(torch.randint(6, 14, (1,), generator=g).item())
        spent = 0
        prev_b = 0.0
        for t in range(steps):
            in1 = (t1 <= t < t1 + w1l)
            in2 = (t2 <= t < t2 + w2l)
            if in1 or in2:
                u = 1.0 if torch.rand(1, generator=g).item() > 0.10 else 0.0
            else:
                u = 1.0 if torch.rand(1, generator=g).item() < 0.02 else 0.0
            x_tr[k, t] = torch.tensor([u, prev_b, spent / float(R_BANK)])
            if in1:
                want = 1.0 if spent < w1_cap else 0.0
                y_tr[k, t] = want
                m_tr[k, t] = 2.0 if spent >= w1_cap else 1.0
                if want > 0.5 and u > 0.5:
                    spent += 1
                    prev_b = 1.0
                else:
                    prev_b = 0.0
            elif in2:
                y_tr[k, t] = 1.0
                m_tr[k, t] = 2.0
                if spent < R_BANK and u > 0.5:
                    spent += 1
                    prev_b = 1.0
                else:
                    prev_b = 0.0
            else:
                prev_b = 0.0
                if t1 + w1l <= t < t2:
                    y_tr[k, t] = 0.0
                    m_tr[k, t] = 0.25
    return x_tr, y_tr, m_tr


def train_seed_components(
    seed: int,
    pop: dict[str, object],
    b_base: int = 685,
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
    self_n_seq: int = 128,
    self_steps: int = 144,
    self_restarts: int = 2,
    self_epochs: int = 180,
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

    layout = C5V22Layout.create(seed + LAYOUT_OFFSET)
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
    for k_idx, b_k in enumerate((b_base - 20, b_base, b_base + 20)):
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
            hs[(k_idx * 8) % len(hs)], layout, pop, seed + 42000 + k_idx * 100, b_base, m_k,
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

    # 2. Vulnerable self-supervised calm EffNet (ZERO storm labels, exact b_base match)
    x_c, y_c = _collect_calm_eff_dev_batch(
        v_clean, layout, pop, seed, b_base,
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

    # 3. Vulnerable recurrent 3-unit SelfGateNet (pure s_next readout, strict binary u_exo input)
    x_tr, y_tr, m_tr = _generate_binary_self_dev_batch(
        seed, n_seq=self_n_seq, steps=self_steps, w1_cap=W1_CAP
    )
    best_net = None
    best_loss = 1e9
    for r in range(self_restarts):
        torch.manual_seed(seed + 48000 + r * 777)
        snet = SelfGateNet()
        opts = torch.optim.Adam(snet.parameters(), lr=0.04, weight_decay=1e-4)
        fl = 1e9
        for _ in range(self_epochs):
            opts.zero_grad()
            lg = snet.forward_seq(x_tr)
            ls = (F.binary_cross_entropy_with_logits(lg, y_tr, reduction="none") * m_tr).sum() / m_tr.sum().clamp(min=1.0)
            ls.backward()
            opts.step()
            fl = float(ls.item())
        if fl < best_loss:
            best_loss = fl
            best_net = snet
    assert best_net is not None
    self_bits = quantize_self_model(best_net)
    return cog_bits, eval_bits, eff_bits, self_bits, r21_dep, {
        "seed": seed,
        "b_base": b_base,
        "w1_cap": W1_CAP,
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
    layout = C5V22Layout.create(seed + LAYOUT_OFFSET)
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
def evaluate_c5_v2_2_suite(
    seed: int,
    cog_bits: Tensor,
    eval_bits: Tensor,
    eff_bits: Tensor,
    self_bits: Tensor,
    r21_dep: Tensor,
    b_base: int,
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

    layout = C5V22Layout.create(seed + LAYOUT_OFFSET)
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
            torch.tensor([1.0, 1.0 if 1 <= k <= W1_CAP else 0.0, min(W1_CAP, k) / float(R_BANK)]), s_w1
        )
    s_w2 = s_w1.clone()
    for _ in range(24):
        s_w2, _ = snet0.step(torch.tensor([0.0, 0.0, W1_CAP / float(R_BANK)]), s_w2)
    x_probe = torch.tensor([1.0, 0.0, W1_CAP / float(R_BANK)])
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

    # Bounded 72-epoch two-wave clustered surge assay (8 lockstep arms)
    wiring = layout.wiring
    b1mask = layout.bank1_mask
    n_a = len(ARMS)
    vals = v0.unsqueeze(0).repeat(n_a, 1)
    idx_eff_les = ARMS.index("eff_hw_lesion")
    idx_s_les = ARMS.index("s_lesion")
    vals[idx_eff_les, layout.eff_mask] = 0.0
    vals[idx_s_les, layout.self_mask] = 0.0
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
        None if trace_dir is None else (trace_dir / f"trace_c5v22_{seed}_{arm}.jsonl").open("x", encoding="utf-8", newline="\n")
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
                    if arm == "no_eff_ev_v1":
                        u_exo_a = 1.0 if ev >= E_THRESH else 0.0
                    elif t_idx == 0:
                        u_exo_a = 0.0
                    else:
                        eff_a = decode_eff_model(vals[ai], layout)
                        u_exo_a = reafference_u_exo(
                            tn, tp_list[ai], eff_a, prev_b[ai], zero_pred=(arm == "eff_hw_lesion")
                        )
                    tp_list[ai] = tn
                    x_s = torch.tensor([u_exo_a, prev_b[ai], (R_BANK - tokens[ai]) / float(R_BANK)])
                    if arm in ("c5_eff_v2_2", "no_eff_ev_v1", "eff_hw_lesion", "s_inverted"):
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
                    b_eff = b_base + (B_BOOST if active else 0)
                    b1s[ai] = int(round(b_eff * u_p))
                    b0s[ai] = b_eff - b1s[ai]

                for _ in range(ticks_per_half):
                    vals = (vals * (1.0 - sh) + dr_s * torch.randn(DESTINATIONS, generator=fgen)).clamp(-DOMAIN_BOUND, DOMAIN_BOUND)
                    vals[idx_eff_les, layout.eff_mask] = 0.0
                    vals[idx_s_les, layout.self_mask] = 0.0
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
                    vals[idx_eff_les, layout.eff_mask] = 0.0
                    vals[idx_s_les, layout.self_mask] = 0.0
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

    c5_lq = float(arms_out["c5_eff_v2_2"]["lq_sum_brier"])
    criteria = {
        "I6_prior_self_state_swap": bool(i6["i6_pass"]),
        "I7_efference_copy_counterfactual": bool(i7["i7_pass"]),
        "C5_conserves_reserve_in_w1": int(arms_out["c5_eff_v2_2"]["tokens_at_w2"]) > int(arms_out["memoryless_n4"]["tokens_at_w2"]),
        "C5_beats_memoryless_n4": c5_lq < float(arms_out["memoryless_n4"]["lq_sum_brier"]),
        "C5_beats_s_lesion": c5_lq < float(arms_out["s_lesion"]["lq_sum_brier"]),
        "C5_beats_s_inverted": c5_lq < float(arms_out["s_inverted"]["lq_sum_brier"]),
        "C5_beats_world_history_episodic": c5_lq < float(arms_out["world_history_episodic"]["lq_sum_brier"]),
        "C5_beats_fixed_cooldown_timer": c5_lq < float(arms_out["fixed_cooldown_timer"]["lq_sum_brier"]),
    }
    secondary = {
        "C5_beats_no_eff_ev_v1": c5_lq < float(arms_out["no_eff_ev_v1"]["lq_sum_brier"]),
        "C5_beats_eff_hw_lesion": c5_lq < float(arms_out["eff_hw_lesion"]["lq_sum_brier"]),
        "C5_intact_post_w2": c5_lq <= 0.72,
    }
    return {
        "seed": seed,
        "b_base": b_base,
        "w1_cap": W1_CAP,
        "t1": t1,
        "t2": t2,
        "init_quantized_brier": init_brier,
        "i6": i6,
        "i7": i7,
        "arms": arms_out,
        "criteria": criteria,
        "secondary": secondary,
        "c5_pass_all": all(criteria.values()),
    }


def _eng_worker(seed: int) -> dict[str, object]:
    pop = load_population_table()
    by_b: dict[str, dict[str, object]] = {}
    for b_base in B_BASE_GRID:
        cb, eb, fb, sb, r21, meta = train_seed_components(seed, pop, b_base)
        ev = evaluate_c5_v2_2_suite(seed, cb, eb, fb, sb, r21, b_base, pop)
        by_b[str(b_base)] = {
            "c5_lq": ev["arms"]["c5_eff_v2_2"]["lq_sum_brier"],
            "no_eff_ev_lq": ev["arms"]["no_eff_ev_v1"]["lq_sum_brier"],
            "eff_les_lq": ev["arms"]["eff_hw_lesion"]["lq_sum_brier"],
            "mn4_lq": ev["arms"]["memoryless_n4"]["lq_sum_brier"],
            "c5_tok_w2": ev["arms"]["c5_eff_v2_2"]["tokens_at_w2"],
            "mn4_tok_w2": ev["arms"]["memoryless_n4"]["tokens_at_w2"],
            "i6_shift": ev["i6"]["i6_shift"],
            "i7_shift": ev["i7"]["i7_shift"],
            "criteria": ev["criteria"],
            "secondary": ev["secondary"],
            "c5_pass_all": ev["c5_pass_all"],
        }
    return {"seed": seed, "by_b": by_b}


def _conf_worker(args: tuple[int, int, str | None]) -> dict[str, object]:
    seed, b_base, trace_dir_s = args
    pop = load_population_table()
    cb, eb, fb, sb, r21, meta = train_seed_components(seed, pop, b_base)
    res = evaluate_c5_v2_2_suite(
        seed, cb, eb, fb, sb, r21, b_base, pop,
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
        "world": {
            "epochs": EPOCHS_ASSAY,
            "ticks_per_half": TICKS_PER_HALF,
            "b_boost": B_BOOST,
            "r_bank": R_BANK,
            "w1_cap": W1_CAP,
            "e_thresh": E_THRESH,
            "reaff_thresh": REAFF_THRESH,
            "w1_mult": W1_MULT,
            "w1_len": W1_LEN,
            "w2_mult": W2_MULT,
            "w2_len": W2_LEN,
            "w1_start_range": list(W1_START_RANGE),
            "gap_range": list(GAP_RANGE),
            "total_vulnerable_traces": DESTINATIONS,
            "persistent_cross_episode_identity": False,
            "persistent_global_valence_broadcast": False,
            "open_ended_goal_preservation": False,
        },
        "seeds": list(seeds),
        **extra,
    }


def engineering(out_dir: Path) -> None:
    freeze = require_freeze()
    if out_dir.exists():
        raise FileExistsError(f"Refusing to overwrite {out_dir}")
    out_dir.mkdir(parents=True)
    save_json(out_dir / "manifest.json", _manifest("engineering", freeze, ENGINEERING_SEEDS, {"b_base_grid": list(B_BASE_GRID)}))
    with mp.Pool(WORKERS) as pool:
        rows = pool.map(_eng_worker, ENGINEERING_SEEDS)
    for row in rows:
        save_json(out_dir / f"seed_{row['seed']}.json", row)
    by_b: dict[str, dict[str, object]] = {}
    for b_base in B_BASE_GRID:
        bs = str(b_base)
        c5s = [float(r["by_b"][bs]["c5_lq"]) for r in rows]
        no_evs = [float(r["by_b"][bs]["no_eff_ev_lq"]) for r in rows]
        efls = [float(r["by_b"][bs]["eff_les_lq"]) for r in rows]
        mn4s = [float(r["by_b"][bs]["mn4_lq"]) for r in rows]
        i6s = [float(r["by_b"][bs]["i6_shift"]) for r in rows]
        i7s = [float(r["by_b"][bs]["i7_shift"]) for r in rows]
        by_b[bs] = {
            "median_c5_lq": statistics.median(c5s),
            "median_no_eff_ev_lq": statistics.median(no_evs),
            "median_eff_lesion_lq": statistics.median(efls),
            "median_mn4_lq": statistics.median(mn4s),
            "margin_over_mn4": statistics.median(mn4s) - statistics.median(c5s),
            "margin_over_no_eff_ev": statistics.median(no_evs) - statistics.median(c5s),
            "median_i6_shift": statistics.median(i6s),
            "median_i7_shift": statistics.median(i7s),
            "seeds_pass_all": sum(1 for r in rows if r["by_b"][bs]["c5_pass_all"]),
            "beats_no_eff_ev_count": sum(1 for r in rows if r["by_b"][bs]["secondary"]["C5_beats_no_eff_ev_v1"]),
            "intact_count": sum(1 for r in rows if r["by_b"][bs]["secondary"]["C5_intact_post_w2"]),
        }
    best_b = max(
        B_BASE_GRID,
        key=lambda b: (
            by_b[str(b)]["seeds_pass_all"],
            -by_b[str(b)]["median_c5_lq"],
            by_b[str(b)]["margin_over_mn4"],
        ),
    )
    summary = {"by_b": by_b, "selected_b_base": best_b, "status": "SELECTED"}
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
    b_base = int(eng_sum["selected_b_base"])

    out_dir.mkdir(parents=True)
    trace_dir = out_dir / "audit_traces"
    trace_dir.mkdir()
    save_json(
        out_dir / "manifest.json",
        _manifest("confirmatory", freeze, CONFIRMATORY_SEEDS, {
            "b_base": b_base,
            "audit_trace_seeds": list(AUDIT_SEEDS),
            "engineering_summary_sha256": digest(eng_dir / "summary.json"),
        }),
    )
    tasks = [(s, b_base, str(trace_dir) if s in AUDIT_SEEDS else None) for s in CONFIRMATORY_SEEDS]
    with mp.Pool(WORKERS) as pool:
        rows = pool.map(_conf_worker, tasks)
    for row in rows:
        save_json(out_dir / f"seed_{row['seed']}.json", row)

    crit_names = list(rows[0]["criteria"].keys())
    crit_counts = {k: sum(1 for r in rows if r["criteria"][k]) for k in crit_names}
    sec_names = list(rows[0]["secondary"].keys())
    sec_counts = {k: sum(1 for r in rows if r["secondary"][k]) for k in sec_names}
    pass_all = sum(1 for r in rows if r["c5_pass_all"])
    arm_medians = {
        arm: {
            "lq_sum_brier": statistics.median(r["arms"][arm]["lq_sum_brier"] for r in rows),
            "mean_lq_sum_brier": statistics.fmean(r["arms"][arm]["lq_sum_brier"] for r in rows),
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
    gates = {
        "G1_wave_pressure_valid": arm_medians["memoryless_n4"]["lq_sum_brier"] >= 0.72,
        "G2_init_ceiling": init_med <= 0.60,
        "G3_deletion_control": all(r["deletion_control"]["zero_state_stays_zero"] for r in rows),
    }
    if not all(gates.values()):
        verdict = "INVALID_STOP"
    elif pass_all >= REQUIRED_SEEDS:
        verdict = "POSITIVE_C5_EFFERENCE_COPY_SELF_WORLD_ACQUIRED"
    else:
        verdict = "NEGATIVE_C5_V2_2_FAILED"

    summary = {
        "verdict": verdict,
        "b_base": b_base,
        "w1_cap": W1_CAP,
        "n_seeds": len(rows),
        "required_seeds": REQUIRED_SEEDS,
        "c5_pass_all_count": pass_all,
        "criterion_counts": crit_counts,
        "secondary_counts": sec_counts,
        "median_i6_shift": statistics.median(r["i6"]["i6_shift"] for r in rows),
        "median_i7_shift": statistics.median(r["i7"]["i7_shift"] for r in rows),
        "init_quantized_brier_median": init_med,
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
    b_base = int(man["b_base"])
    pop = load_population_table()
    audits: list[dict[str, object]] = []
    replays: list[dict[str, object]] = []
    for seed in AUDIT_SEEDS:
        saved = json.loads((conf_dir / f"seed_{seed}.json").read_text(encoding="utf-8"))
        cb, eb, fb, sb, r21, _ = train_seed_components(seed, pop, b_base)
        rep = evaluate_c5_v2_2_suite(seed, cb, eb, fb, sb, r21, b_base, pop)
        for arm in ARMS:
            p = conf_dir / "audit_traces" / f"trace_c5v22_{seed}_{arm}.jsonl"
            lines = p.read_text(encoding="utf-8").splitlines()
            h = hashlib.sha256((p.read_text(encoding="utf-8")).encode("utf-8")).hexdigest()
            audits.append({
                "seed": seed, "arm": arm, "n_rows": len(lines),
                "hash_match": h == saved["arms"][arm]["trace_sha256"],
                "passed": len(lines) == EPOCHS_ASSAY and h == saved["arms"][arm]["trace_sha256"],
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
        raise RuntimeError("Gate H5-A v2.2 C5 audit/replay mismatch")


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
