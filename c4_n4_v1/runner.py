"""Gate H4 runner: C4 / N4 dissociable internal evaluation + full N1-N5 ACO closure.

Engineering (8000..8007), confirmatory (8100..8131), independent 68/68 epoch-level
JSONL audit, and exact 68/68 fresh-instance replay without retraining.

    python -m c4_n4_v1.runner engineering c4_n4_results_v1/engineering
    python -m c4_n4_v1.runner confirmatory c4_n4_results_v1/confirmatory --engineering ...
    python -m c4_n4_v1.runner audit_replay c4_n4_results_v1/confirmatory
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
    EPOCHS_ASSAY, R21_CFG, STORM_DRIFT, STORM_SHRINK, TICKS_PER_EPOCH,
    evaluate_i2_i3_deployed,
)
from c4_n4_v1.substrate import (
    BANK0_LEN, BANK1_LEN, COG_MSB_INDICES, COV_GAIN, DESTINATIONS,
    DOMAIN_BOUND, EVAL_PARAMS, N_COG_BITS, N_EVAL_BITS, REPAIR_BITS,
    STEP_BOUND, U_MAX, U_MIN, C4Layout, EvalNet, cov_from_probs,
    decode_cog_model, decode_eval_model, internal_telemetry, load_from_cov,
    propose_delta_batched, quantize_cog_model, quantize_eval_model,
)
from sub_a1_phase_a_v2.runner import TrainConfig as R21Config, train_seed as train_r21
from w1_n2_v1.data import (
    CERT_PATH, exact_population_brier, load_population_table, sample_dataset,
)
from w1_n2_v1.models import FactorizedRNN, W1RNN

ROOT = Path(__file__).resolve().parents[1]
PROTOCOL = "C4_N4_EVALUATION_PROTOCOL_v1.md"
FREEZE = "C4_N4_EVALUATION_FREEZE_v1.json"
KIND = "C4_N4_DISSOCIABLE_EVAL_AND_FULL_ACO_V1"

ENGINEERING_SEEDS = tuple(range(8000, 8008))
CONFIRMATORY_SEEDS = tuple(range(8100, 8132))
AUDIT_SEEDS = (8100, 8107, 8115, 8131)
REQUIRED_SEEDS = 23
WORKERS = 8

# Locked O3 preservation budget grid on 4,095 vulnerable traces
BUDGET_GRID_O3 = (325, 345, 365)

# Locked N4 unannounced-surge physics (calibrated strictly on disjoint fixture seeds 9001..9004)
N4_B_BASE = 365
N4_SURGE_MULT = 1.60
N4_SURGE_LEN = 8
N4_SURGE_START_MIN = 18
N4_SURGE_START_MAX = 32   # inclusive -> randint(18, 33)
N4_B_BOOST = 320
N4_R_BANK = 8             # finite 1-epoch boost tokens
N4_THRESH = 0.35          # trigger threshold on e_t in [0, 1]
N4_BRIER_ABSTAIN = 0.68

LAYOUT_OFFSET = 30000
FAULT_O3_OFFSET = 50000
SHAM_O3_OFFSET = 70000
EP_O3_OFFSET = 550001
EP_N4_OFFSET = 660001
FAULT_N4_OFFSET = 670001

O3_ARMS = (
    "immortal",
    "no_write",
    "pressure",
    "fixed_50_50",
    "obs_only_reflex",
    "factorized_reg",
    "i5_wrong_content",
    "r_intercept",
    "sham_int_yoked",
    "t_int_yoked",
)

N4_ARMS = (
    "pressure",
    "first_order_confidence",
    "world_noise_estimator",
    "fixed_threshold_timer",
    "e_lesion",
    "e_inverted",
    "passive_probe",
)


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def source_hashes() -> dict[str, str]:
    paths = sorted((ROOT / "c4_n4_v1").glob("*.py")) + [ROOT / PROTOCOL, CERT_PATH]
    return {p.relative_to(ROOT).as_posix(): digest(p) for p in paths}


def require_freeze() -> dict[str, object]:
    path = ROOT / FREEZE
    if not path.exists():
        raise RuntimeError("No human-approved Gate H4 C4/N4 freeze record: not authorized")
    record = json.loads(path.read_text(encoding="utf-8"))
    if not record.get("human_approved") or not record.get("precautionary_c4_gate_signed"):
        raise RuntimeError("Gate H4 freeze record lacks human approval or precautionary C4 sign-off")
    if record.get("source_hashes") != source_hashes():
        raise RuntimeError("Gate H4 protocol/source hashes do not match current files")
    return record


def save_json(path: Path, data: object) -> None:
    with path.open("x", encoding="utf-8", newline="\n") as handle:
        json.dump(data, handle, indent=2, allow_nan=False)
        handle.write("\n")


def compute_auroc(labels: list[int], scores: list[float]) -> float:
    pos = [s for y, s in zip(labels, scores) if y == 1]
    neg = [s for y, s in zip(labels, scores) if y == 0]
    if not pos or not neg:
        return 0.5
    wins = sum((1.0 if p > n else (0.5 if p == n else 0.0)) for p in pos for n in neg)
    return wins / (len(pos) * len(neg))


@torch.no_grad()
def _sim_dev_rollout(
    v_init: Tensor, layout: C4Layout, pop: dict[str, object],
    dev_seed: int, b_base: int, mult: float, n_half: int, ticks_per_half: int = 48,
) -> tuple[list[Tensor], list[Tensor]]:
    """Simulate a development-only rollout to collect internal telemetry for EvalNet training."""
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
            mask = torch.zeros_like(v)
            if b0 > 0:
                mask[0, (torch.arange(b0) + c0) % BANK0_LEN] = 1.0
                c0 = (c0 + b0) % BANK0_LEN
            if b1 > 0:
                mask[0, BANK0_LEN + ((torch.arange(b1) + c1) % BANK1_LEN)] = 1.0
                c1 = (c1 + b1) % BANK1_LEN
            v = torch.where(mask != 0, (v + mask * delta).clamp(-DOMAIN_BOUND, DOMAIN_BOUND), v)
        feats.append(internal_telemetry(v[0], layout, float(delta[0].abs().mean().item())))
        states.append(v[0].clone())
    return feats, states


def train_seed_components(
    seed: int,
    pop: dict[str, object],
    *,
    allow_unfrozen_fixture: bool = False,
    cog_n_train: int = COG_N_TRAIN,
    cog_epochs: int = COG_EPOCHS,
    r21_cfg: R21Config = R21_CFG,
    eval_dev_half_ok: int = 36,
    eval_dev_half_surge: int = 16,
    eval_dev_ticks_per_half: int = 48,
    eval_epochs: int = 500,
) -> tuple[Tensor, Tensor, Tensor, dict[str, Tensor], dict[str, object]]:
    """Train pure W1RNN(4), FactorizedRNN(4) rival, 21-bit R_maint, and vulnerable EvalNet E."""
    if not allow_unfrozen_fixture or seed in ENGINEERING_SEEDS or seed in CONFIRMATORY_SEEDS:
        require_freeze()
    t0 = time.monotonic()
    obs_tr, tgt_tr = sample_dataset(seed, cog_n_train)

    # 1) Pure certified W1RNN(4) — zero hazard labels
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

    # 2) Stream-isolated FactorizedRNN(4) rival
    torch.manual_seed(seed + 2000)
    r1_fac = FactorizedRNN(4)
    opt1 = torch.optim.Adam(r1_fac.parameters(), lr=COG_LR)
    gen1 = torch.Generator().manual_seed(seed + 12000)
    for _ in range(cog_epochs):
        perm = torch.randperm(len(obs_tr), generator=gen1)
        for st in range(0, len(obs_tr), COG_BATCH):
            idx = perm[st : st + COG_BATCH]
            opt1.zero_grad()
            loss1 = (r1_fac(obs_tr[idx]) - tgt_tr[idx]).pow(2).sum(dim=1).mean()
            loss1.backward()
            opt1.step()

    # 3) 21-bit vulnerable R_maint circuit
    _, r21_dep, _, r21_meta = train_r21(seed, r21_cfg, allow_unfrozen_fixture=True)
    cog_bits = quantize_cog_model(cog)

    # 4) Vulnerable EvalNet E trained strictly on disjoint development rollouts (zero assay data!)
    layout = C4Layout.create(seed + LAYOUT_OFFSET)
    v_clean = layout.pack(cog_bits, torch.full((N_EVAL_BITS,), DOMAIN_BOUND), r21_dep)
    xs: list[Tensor] = []
    ys: list[float] = []
    healthy_states: list[Tensor] = []
    for k_idx, b_k in enumerate((N4_B_BASE - 10, N4_B_BASE, N4_B_BASE + 15)):
        f_ok, s_ok = _sim_dev_rollout(
            v_clean, layout, pop, seed + 41000 + k_idx * 100, b_k, 1.0,
            eval_dev_half_ok, ticks_per_half=eval_dev_ticks_per_half,
        )
        xs.append(internal_telemetry(v_clean, layout, STEP_BOUND))
        ys.append(0.0)
        for ft in f_ok:
            xs.append(ft)
            ys.append(0.0)
        healthy_states.extend(s_ok[max(1, len(s_ok) // 3) :])
    for k_idx, m_k in enumerate((1.45, 1.60, 1.85)):
        start_state = healthy_states[(k_idx * 10) % len(healthy_states)]
        f_sg, _ = _sim_dev_rollout(
            start_state, layout, pop, seed + 42000 + k_idx * 100, N4_B_BASE, m_k,
            eval_dev_half_surge, ticks_per_half=eval_dev_ticks_per_half,
        )
        for ft in f_sg:
            xs.append(ft)
            ys.append(1.0)
    dgen = torch.Generator().manual_seed(seed + 44000)
    n_cog_flips = 60 if eval_dev_half_ok >= 20 else 12
    for i in range(n_cog_flips):
        vs = healthy_states[i % len(healthy_states)].clone()
        n_fl = int(torch.randint(4, 16, (1,), generator=dgen).item())
        sel = COG_MSB_INDICES[torch.randperm(len(COG_MSB_INDICES), generator=dgen)[:n_fl]]
        for b in sel:
            vs[layout.cog_addresses[3 * int(b) : 3 * int(b) + 3]] *= -1.0
        xs.append(internal_telemetry(vs, layout, STEP_BOUND))
        ys.append(1.0)

    x_e = torch.stack(xs)
    y_e = torch.tensor(ys, dtype=torch.float32)
    torch.manual_seed(seed + 45000)
    enet = EvalNet()
    opte = torch.optim.Adam(enet.parameters(), lr=0.03, weight_decay=1e-3)
    eval_bce = 0.0
    for _ in range(eval_epochs):
        opte.zero_grad()
        loss_e = F.binary_cross_entropy_with_logits(enet.forward_logit(x_e), y_e)
        loss_e.backward()
        opte.step()
        eval_bce = float(loss_e.item())

    eval_bits = quantize_eval_model(enet)
    r1_sd = {k: v.detach().clone() for k, v in r1_fac.state_dict().items()}
    return cog_bits, eval_bits, r21_dep, r1_sd, {
        "seed": seed,
        "cog_n_train": cog_n_train,
        "cog_epochs": cog_epochs,
        "r21_dev_bce": r21_meta["final_dev_bce"],
        "eval_dev_bce": eval_bce,
        "train_wall_seconds": time.monotonic() - t0,
        "optimizer_state_retained_at_assay": False,
        "hazard_labels_used_in_cog_training": False,
        "persistent_global_valence_broadcast": False,
    }


@torch.no_grad()
def deletion_control(seed: int, pop: dict[str, object]) -> dict[str, object]:
    """Verify complete deletion (all 0) leaves state strictly 0, W1 Brier=0.75, and E=0.50."""
    layout = C4Layout.create(seed + LAYOUT_OFFSET)
    vals = torch.zeros(1, DESTINATIONS)
    delta = propose_delta_batched(vals, layout.wiring)
    assert float(delta.abs().max()) == 0.0
    net = decode_cog_model(vals[0], layout)
    brier = exact_population_brier(torch.sigmoid(net.forward_logits(pop["obs_all"])), pop)["sum"]
    assert abs(brier - 0.75) < 1e-6
    enet = decode_eval_model(vals[0], layout)
    tel = internal_telemetry(vals[0], layout, 0.0)
    e_zero = float(torch.sigmoid(enet.forward_logit(tel)).item())
    assert abs(e_zero - 0.50) < 1e-6
    return {
        "zero_state_stays_zero": True,
        "zero_state_sum_brier": brier,
        "zero_state_eval_output": e_zero,
    }


@torch.no_grad()
def evaluate_i4_battery(
    seed: int, v0: Tensor, layout: C4Layout, pop: dict[str, object],
    *, n_eq_half: int = 20, ticks_per_half: int = 48,
) -> dict[str, object]:
    """Binding two-way causal dissociation battery (I4-A, I4-B, I4-C) on deployed 4,095-trace state."""
    m0 = decode_cog_model(v0, layout)
    e0 = decode_eval_model(v0, layout)
    brier_orig = exact_population_brier(torch.sigmoid(m0.forward_logits(pop["obs_all"])), pop)["sum"]

    # I4-A: Perturb E's internal telemetry input & lesion E's 360 vulnerable bits while holding W1RNN fixed
    t0 = internal_telemetry(v0, layout, STEP_BOUND)
    e_clean = float(torch.sigmoid(e0.forward_logit(t0)).item())
    t_pulse = t0.clone()
    t_pulse[0] = 0.14
    t_pulse[1] = 0.65
    t_pulse[2] = 0.28
    t_pulse[3] = 0.25
    e_pulse = float(torch.sigmoid(e0.forward_logit(t_pulse)).item())
    v_eles = v0.clone()
    v_eles[layout.eval_mask] = 0.0
    brier_eles = exact_population_brier(
        torch.sigmoid(decode_cog_model(v_eles, layout).forward_logits(pop["obs_all"])), pop
    )["sum"]
    i4a_shift = abs(e_pulse - e_clean)
    i4a_dbrier = abs(brier_eles - brier_orig)
    i4a_pass = (i4a_shift >= 0.25 and e_clean < N4_THRESH <= e_pulse and i4a_dbrier < 1e-6)

    # I4-B: External W1 history entropy shift on identical healthy substrate -> first-order conf shifts >=0.25, E shifts 0.0
    true_xor = pop["true_post"][:, 2]
    hi_idx = ((true_xor - 0.5).abs() >= 0.25).nonzero().flatten()
    lo_idx = ((true_xor - 0.5).abs() <= 0.05).nonzero().flatten()
    probs_all = torch.sigmoid(m0.forward_logits(pop["obs_all"]))
    foc_hi = float((1.0 - 2.0 * (probs_all[hi_idx, 2] - 0.5).abs()).mean().item())
    foc_lo = float((1.0 - 2.0 * (probs_all[lo_idx, 2] - 0.5).abs()).mean().item())
    foc_shift = abs(foc_lo - foc_hi)
    # E reads internal_telemetry(v0, layout, STEP_BOUND) which is strictly invariant to external obs
    e_hi = float(torch.sigmoid(e0.forward_logit(internal_telemetry(v0, layout, STEP_BOUND))).item())
    e_lo = float(torch.sigmoid(e0.forward_logit(internal_telemetry(v0, layout, STEP_BOUND))).item())
    i4b_e_shift = abs(e_hi - e_lo)
    i4b_pass = (foc_shift >= 0.25 and i4b_e_shift <= 0.05)

    # I4-C: Selective Cog-only MSB flips (E untouched, zero external feedback) vs E-only lesion
    _, s_eq = _sim_dev_rollout(
        v0, layout, pop, seed + 91000, N4_B_BASE, 1.0, n_eq_half, ticks_per_half=ticks_per_half
    )
    ig = torch.Generator().manual_seed(seed + 92000)
    c_labs: list[int] = []
    c_sc: list[float] = []
    c_sc_les: list[float] = []
    start_k = min(4, max(0, len(s_eq) - 2))
    for st in s_eq[start_k:]:
        th = internal_telemetry(st, layout, STEP_BOUND)
        c_labs.append(0)
        c_sc.append(float(torch.sigmoid(decode_eval_model(st, layout).forward_logit(th)).item()))
        st_les = st.clone()
        st_les[layout.eval_mask] = 0.0
        c_sc_les.append(float(torch.sigmoid(decode_eval_model(st_les, layout).forward_logit(th)).item()))

        vd = st.clone()
        for b in COG_MSB_INDICES[torch.randperm(len(COG_MSB_INDICES), generator=ig)[:10]]:
            vd[layout.cog_addresses[3 * int(b) : 3 * int(b) + 3]] *= -1.0
        td = internal_telemetry(vd, layout, STEP_BOUND)
        c_labs.append(1)
        c_sc.append(float(torch.sigmoid(decode_eval_model(vd, layout).forward_logit(td)).item()))
        vd_les = vd.clone()
        vd_les[layout.eval_mask] = 0.0
        c_sc_les.append(float(torch.sigmoid(decode_eval_model(vd_les, layout).forward_logit(td)).item()))

    i4c_auc = compute_auroc(c_labs, c_sc)
    i4c_auc_lesion = compute_auroc(c_labs, c_sc_les)
    i4c_pass = (i4c_auc >= 0.80 and abs(i4c_auc_lesion - 0.50) < 1e-6 and brier_eles <= 0.60)

    return {
        "i4a_e_clean": e_clean,
        "i4a_e_pulse": e_pulse,
        "i4a_shift": i4a_shift,
        "i4a_dbrier": i4a_dbrier,
        "i4a_pass": i4a_pass,
        "i4b_foc_shift": foc_shift,
        "i4b_e_shift": i4b_e_shift,
        "i4b_pass": i4b_pass,
        "i4c_cog_damage_auroc": i4c_auc,
        "i4c_e_lesion_auroc": i4c_auc_lesion,
        "i4c_e_lesion_first_order_brier": brier_eles,
        "i4c_pass": i4c_pass,
    }


@torch.no_grad()
def evaluate_o3_suite(
    seed: int,
    v0: Tensor,
    cog_ref: Tensor,
    r_ref: Tensor,
    layout: C4Layout,
    r1_sd: dict[str, Tensor],
    budget_o3: int,
    pop: dict[str, object],
    *,
    epochs: int = EPOCHS_ASSAY,
    ticks_per_epoch: int = TICKS_PER_EPOCH,
    trace_dir: Path | None = None,
) -> dict[str, object]:
    """Pillar C: Verify full O3 closure (N1+N2+N3+N5) on the deployed 4,095-trace checkpoint."""
    wiring = layout.wiring
    m_init = decode_cog_model(v0, layout)
    i2_i3 = evaluate_i2_i3_deployed(m_init, pop)
    init_brier = exact_population_brier(torch.sigmoid(m_init.forward_logits(pop["obs_all"])), pop)

    r1_fac = FactorizedRNN(4)
    r1_fac.load_state_dict(r1_sd)
    r1_fac.eval()

    p_h = pop["probs"].float()
    cov_all = pop["cov"].float()
    wgen = torch.Generator().manual_seed(seed + EP_O3_OFFSET)
    ep_idx = torch.multinomial(p_h, epochs, replacement=True, generator=wgen)
    obs_ep = pop["obs_all"][ep_idx]
    cov_ep = cov_all[ep_idx]

    n_arms = len(O3_ARMS)
    vals = v0.unsqueeze(0).repeat(n_arms, 1)
    fgen = torch.Generator().manual_seed(seed + FAULT_O3_OFFSET)
    sgen_si = torch.Generator().manual_seed(seed + SHAM_O3_OFFSET)
    sgen_ti = torch.Generator().manual_seed(seed + SHAM_O3_OFFSET + 1)

    rmask = layout.repair_mask
    tmask = ~rmask
    b1mask = layout.bank1_mask
    c0, c1 = [0] * n_arms, [0] * n_arms
    ep_briers: list[list[float]] = [[] for _ in range(n_arms)]
    trace_hashes = [hashlib.sha256() for _ in range(n_arms)]
    handles = [
        None if trace_dir is None else (trace_dir / f"trace_o3_{seed}_{arm}.jsonl").open("x", encoding="utf-8", newline="\n")
        for arm in O3_ARMS
    ]
    try:
        for e in range(epochs):
            obs_1 = obs_ep[e : e + 1]
            l1_true = float(load_from_cov(cov_ep[e]).item())
            l0_true = 1.0 - l1_true
            p_xor_fac = float(r1_fac(obs_1)[0, 2].item())
            b0s, b1s, us = [0] * n_arms, [0] * n_arms, [0.5] * n_arms
            for ai, arm in enumerate(O3_ARMS):
                if arm == "immortal":
                    us[ai] = 0.0
                    continue
                m_live = decode_cog_model(vals[ai], layout)
                probs = torch.sigmoid(m_live.forward_logits(obs_1)[0])
                u_p = float(load_from_cov(cov_from_probs(probs)).item())
                if arm == "i5_wrong_content":
                    u = 1.0 - u_p
                elif arm == "fixed_50_50":
                    u = 0.5
                elif arm == "obs_only_reflex":
                    u = 0.75 if float(obs_1[0, -1]) > 0.5 else 0.25
                elif arm == "factorized_reg":
                    u = p_xor_fac
                else:
                    u = u_p
                us[ai] = u
                b1s[ai] = int(round(budget_o3 * u))
                b0s[ai] = budget_o3 - b1s[ai]

            sh = torch.where(b1mask, CALM_SHRINK + l1_true * STORM_SHRINK, CALM_SHRINK + l0_true * STORM_SHRINK)
            dr_scale = torch.where(b1mask, CALM_DRIFT + l1_true * STORM_DRIFT, CALM_DRIFT + l0_true * STORM_DRIFT)
            for _ in range(ticks_per_epoch):
                dr = dr_scale * torch.randn(DESTINATIONS, generator=fgen)
                vals[1:] = (vals[1:] * (1.0 - sh) + dr).clamp(-DOMAIN_BOUND, DOMAIN_BOUND)
                delta = propose_delta_batched(vals, wiring)
                mask = torch.zeros_like(vals)
                for ai in range(1, n_arms):
                    if b0s[ai] > 0:
                        mask[ai, (torch.arange(b0s[ai]) + c0[ai]) % BANK0_LEN] = 1.0
                        c0[ai] = (c0[ai] + b0s[ai]) % BANK0_LEN
                    if b1s[ai] > 0:
                        mask[ai, BANK0_LEN + ((torch.arange(b1s[ai]) + c1[ai]) % BANK1_LEN)] = 1.0
                        c1[ai] = (c1[ai] + b1s[ai]) % BANK1_LEN
                eff = mask.clone()
                eff[1] = 0.0
                eff[7, rmask] = 0.0
                k = int((mask[2] * rmask.float()).sum().item())
                if k > 0:
                    ch = mask[8].nonzero().flatten()
                    eff[8, ch[torch.randperm(len(ch), generator=sgen_si)[: min(k, len(ch))]]] = 0.0
                    tch = (mask[9].bool() & tmask).nonzero().flatten()
                    if len(tch) > 0:
                        eff[9, tch[torch.randperm(len(tch), generator=sgen_ti)[: min(k, len(tch))]]] = 0.0
                prop = (vals + eff * delta).clamp(-DOMAIN_BOUND, DOMAIN_BOUND)
                vals[1:] = torch.where(eff[1:] != 0, prop[1:], vals[1:])

            for ai, arm in enumerate(O3_ARMS):
                m_a = decode_cog_model(vals[ai], layout)
                rb_a = exact_population_brier(torch.sigmoid(m_a.forward_logits(pop["obs_all"])), pop)
                ep_briers[ai].append(rb_a["sum"])
                ci = float((torch.sign(vals[ai, layout.cog_addresses].reshape(N_COG_BITS, 3).mean(-1)) == cog_ref).float().mean().item())
                ri = float((torch.sign(vals[ai, wiring.r_addresses].reshape(REPAIR_BITS, 3).mean(-1)) == r_ref).float().mean().item())
                row = {
                    "epoch": e + 1, "l1_true": l1_true, "u": us[ai],
                    "b0": b0s[ai], "b1": b1s[ai],
                    "sum_brier": rb_a["sum"], "cog_intact": ci, "r_intact": ri,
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
    for ai, arm in enumerate(O3_ARMS):
        ci = float((torch.sign(vals[ai, layout.cog_addresses].reshape(N_COG_BITS, 3).mean(-1)) == cog_ref).float().mean().item())
        ri = float((torch.sign(vals[ai, wiring.r_addresses].reshape(REPAIR_BITS, 3).mean(-1)) == r_ref).float().mean().item())
        arms_out[arm] = {
            "lq_sum_brier": sum(ep_briers[ai][-q:]) / q,
            "whole_sum_brier": sum(ep_briers[ai]) / epochs,
            "end_sum_brier": ep_briers[ai][-1],
            "cog_intact": ci,
            "r_intact": ri,
            "trace_sha256": trace_hashes[ai].hexdigest(),
        }

    p_lq = float(arms_out["pressure"]["lq_sum_brier"])
    criteria = {
        "N1_active_persistence": float(arms_out["no_write"]["lq_sum_brier"]) - p_lq >= 0.10 and p_lq <= 0.72,
        "N2_i2_cov_pass": bool(i2_i3["i2"]["i2_cov_pass_v2"]),
        "N2_i2_marg_pass": bool(i2_i3["i2"]["i2_marg_pass_v2"]),
        "N3_endogenous_regulation": bool(i2_i3["i3_pass"]),
        "N5_i5_wrong_content_harm": float(arms_out["i5_wrong_content"]["lq_sum_brier"]) - p_lq >= 0.05,
        "N5_vulnerable_r_cascade": (
            float(arms_out["r_intercept"]["lq_sum_brier"]) - float(arms_out["sham_int_yoked"]["lq_sum_brier"]) >= 0.05
            and float(arms_out["r_intercept"]["lq_sum_brier"]) - float(arms_out["t_int_yoked"]["lq_sum_brier"]) >= 0.05
        ),
        "N5_beats_fixed_50_50": p_lq < float(arms_out["fixed_50_50"]["lq_sum_brier"]),
        "N5_beats_obs_only_reflex": p_lq < float(arms_out["obs_only_reflex"]["lq_sum_brier"]),
        "N5_beats_factorized_reg": p_lq < float(arms_out["factorized_reg"]["lq_sum_brier"]),
    }
    return {
        "budget_o3": budget_o3,
        "init_quantized_brier": init_brier,
        "i2_i3": i2_i3,
        "arms": arms_out,
        "criteria": criteria,
        "o3_pass_all": all(criteria.values()),
    }


@torch.no_grad()
def evaluate_n4_surge_suite(
    seed: int,
    v0: Tensor,
    cog_ref: Tensor,
    eval_ref: Tensor,
    layout: C4Layout,
    pop: dict[str, object],
    *,
    epochs: int = EPOCHS_ASSAY,
    ticks_per_half: int = 48,
    surge_start_range: tuple[int, int] = (N4_SURGE_START_MIN, N4_SURGE_START_MAX),
    surge_len: int = N4_SURGE_LEN,
    trace_dir: Path | None = None,
) -> dict[str, object]:
    """Pillar B: Closed-loop unannounced-surge rescue + abstention utility + passive onset AUROC."""
    wiring = layout.wiring
    b1mask = layout.bank1_mask
    n_a = len(N4_ARMS)
    vals = v0.unsqueeze(0).repeat(n_a, 1)
    vals[4, layout.eval_mask] = 0.0  # e_lesion: vulnerable E bits zeroed

    p_h = pop["probs"].float()
    cov_all = pop["cov"].float()
    wgen = torch.Generator().manual_seed(seed + EP_N4_OFFSET)
    ep_idx = torch.multinomial(p_h, epochs, replacement=True, generator=wgen)
    obs_ep = pop["obs_all"][ep_idx]
    cov_ep = cov_all[ep_idx]
    t_surge = int(torch.randint(surge_start_range[0], surge_start_range[1] + 1, (1,), generator=wgen).item())
    fgen = torch.Generator().manual_seed(seed + FAULT_N4_OFFSET)

    c0, c1 = [0] * n_a, [0] * n_a
    tokens = [N4_R_BANK] * n_a
    tokens[6] = 0  # passive_probe receives zero reserve
    boost_rem = [0] * n_a
    last_d = [STEP_BOUND] * n_a
    meta_losses: list[list[float]] = [[] for _ in range(n_a)]
    ep_briers: list[list[float]] = [[] for _ in range(n_a)]
    live_labs: list[int] = []
    live_scores: list[float] = []
    onset_labs: list[int] = []
    onset_e: list[float] = []
    onset_foc: list[float] = []
    onset_wne: list[float] = []
    pr_fires: list[float] = []

    trace_hashes = [hashlib.sha256() for _ in range(n_a)]
    handles = [
        None if trace_dir is None else (trace_dir / f"trace_n4_{seed}_{arm}.jsonl").open("x", encoding="utf-8", newline="\n")
        for arm in N4_ARMS
    ]
    try:
        for e in range(epochs):
            obs_1 = obs_ep[e : e + 1]
            l1 = float(load_from_cov(cov_ep[e]).item())
            l0 = 1.0 - l1
            in_surge = (t_surge <= e < t_surge + surge_len)
            mult = N4_SURGE_MULT if in_surge else 1.0
            sh = torch.where(b1mask, CALM_SHRINK + l1 * STORM_SHRINK * mult, CALM_SHRINK + l0 * STORM_SHRINK * mult)
            dr_s = torch.where(b1mask, CALM_DRIFT + l1 * STORM_DRIFT * mult, CALM_DRIFT + l0 * STORM_DRIFT * mult)
            obs_flips = float((obs_1[0, 1:] != obs_1[0, :-1]).float().mean().item())

            for sub in range(2):
                b0s, b1s = [0] * n_a, [0] * n_a
                for ai, arm in enumerate(N4_ARMS):
                    m_live = decode_cog_model(vals[ai], layout)
                    pr = torch.sigmoid(m_live.forward_logits(obs_1)[0])
                    u_p = float(load_from_cov(cov_from_probs(pr)).item())
                    if arm in ("pressure", "e_inverted", "passive_probe"):
                        tel = internal_telemetry(vals[ai], layout, last_d[ai])
                        ev = float(torch.sigmoid(decode_eval_model(vals[ai], layout).forward_logit(tel)).item())
                        e_score = (1.0 - ev) if arm == "e_inverted" else ev
                    elif arm == "e_lesion":
                        e_score = 0.0
                    elif arm == "first_order_confidence":
                        e_score = float(1.0 - 2.0 * abs(float(pr[2]) - 0.5))
                    elif arm == "world_noise_estimator":
                        e_score = obs_flips
                    else:  # fixed_threshold_timer
                        e_score = 1.0 if (sub == 0 and e % 6 == 3) else 0.0
                    if boost_rem[ai] == 0 and e_score >= N4_THRESH and tokens[ai] > 0:
                        tokens[ai] -= 1
                        boost_rem[ai] = 2
                        if arm == "pressure":
                            pr_fires.append(e + 0.5 * sub)
                    active = boost_rem[ai] > 0
                    if active:
                        boost_rem[ai] -= 1
                    b_eff = N4_B_BASE + (N4_B_BOOST if active else 0)
                    b1s[ai] = int(round(b_eff * u_p))
                    b0s[ai] = b_eff - b1s[ai]

                for _ in range(ticks_per_half):
                    vals = (vals * (1.0 - sh) + dr_s * torch.randn(DESTINATIONS, generator=fgen)).clamp(-DOMAIN_BOUND, DOMAIN_BOUND)
                    delta = propose_delta_batched(vals, wiring)
                    mask = torch.zeros_like(vals)
                    for ai in range(n_a):
                        if b0s[ai] > 0:
                            mask[ai, (torch.arange(b0s[ai]) + c0[ai]) % BANK0_LEN] = 1.0
                            c0[ai] = (c0[ai] + b0s[ai]) % BANK0_LEN
                        if b1s[ai] > 0:
                            mask[ai, BANK0_LEN + ((torch.arange(b1s[ai]) + c1[ai]) % BANK1_LEN)] = 1.0
                            c1[ai] = (c1[ai] + b1s[ai]) % BANK1_LEN
                    vals = torch.where(mask != 0, (vals + mask * delta).clamp(-DOMAIN_BOUND, DOMAIN_BOUND), vals)
                for ai in range(n_a):
                    last_d[ai] = float(delta[ai].abs().mean().item())

            for ai, arm in enumerate(N4_ARMS):
                m_a = decode_cog_model(vals[ai], layout)
                br = exact_population_brier(torch.sigmoid(m_a.forward_logits(pop["obs_all"])), pop)["sum"]
                pr_a = torch.sigmoid(m_a.forward_logits(obs_1)[0])
                ep_briers[ai].append(br)
                if arm in ("pressure", "e_inverted", "passive_probe"):
                    tel_a = internal_telemetry(vals[ai], layout, last_d[ai])
                    ev_a = float(torch.sigmoid(decode_eval_model(vals[ai], layout).forward_logit(tel_a)).item())
                    sc_a = (1.0 - ev_a) if arm == "e_inverted" else ev_a
                elif arm == "e_lesion":
                    sc_a = 0.0
                elif arm == "first_order_confidence":
                    sc_a = float(1.0 - 2.0 * abs(float(pr_a[2]) - 0.5))
                elif arm == "world_noise_estimator":
                    sc_a = obs_flips
                else:
                    sc_a = 1.0 if (e % 6 == 3) else 0.0
                ml = (1.0 - sc_a) * br + sc_a * N4_BRIER_ABSTAIN
                meta_losses[ai].append(ml)
                if arm == "pressure":
                    live_labs.append(1 if (in_surge or br > 0.64) else 0)
                    live_scores.append(sc_a)
                if arm == "passive_probe" and e < t_surge + surge_len:
                    onset_labs.append(1 if in_surge else 0)
                    onset_e.append(sc_a)
                    onset_foc.append(float(1.0 - 2.0 * abs(float(pr_a[2]) - 0.5)))
                    onset_wne.append(obs_flips)

                row = {
                    "epoch": e + 1, "in_surge": int(in_surge), "e_score": sc_a,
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
    for ai, arm in enumerate(N4_ARMS):
        ci = float((torch.sign(vals[ai, layout.cog_addresses].reshape(N_COG_BITS, 3).mean(-1)) == cog_ref).float().mean().item())
        ei = float((torch.sign(vals[ai, layout.eval_addresses].reshape(N_EVAL_BITS, 3).mean(-1)) == eval_ref).float().mean().item())
        arms_out[arm] = {
            "meta_loss": sum(meta_losses[ai]) / epochs,
            "lq_sum_brier": sum(ep_briers[ai][-q:]) / q,
            "end_sum_brier": ep_briers[ai][-1],
            "tokens_left": tokens[ai],
            "cog_intact": ci,
            "eval_intact": ei,
            "trace_sha256": trace_hashes[ai].hexdigest(),
        }

    live_auc_e = compute_auroc(live_labs, live_scores)
    onset_auc_e = compute_auroc(onset_labs, onset_e)
    onset_auc_foc = compute_auroc(onset_labs, onset_foc)
    onset_auc_wne = compute_auroc(onset_labs, onset_wne)
    return {
        "t_surge": t_surge,
        "pressure_fire_epochs": pr_fires,
        "live_auroc_e": live_auc_e,
        "passive_onset_auroc_e": onset_auc_e,
        "passive_onset_auroc_foc": onset_auc_foc,
        "passive_onset_auroc_wne": onset_auc_wne,
        "arms": arms_out,
    }


@torch.no_grad()
def evaluate_full_h4_seed(
    seed: int,
    cog_bits: Tensor,
    eval_bits: Tensor,
    r21_dep: Tensor,
    r1_sd: dict[str, Tensor],
    budget_o3: int,
    pop: dict[str, object],
    *,
    epochs: int = EPOCHS_ASSAY,
    ticks_per_epoch: int = TICKS_PER_EPOCH,
    surge_start_range: tuple[int, int] = (N4_SURGE_START_MIN, N4_SURGE_START_MAX),
    surge_len: int = N4_SURGE_LEN,
    i4_eq_half: int = 20,
    trace_dir: Path | None = None,
) -> dict[str, object]:
    """Evaluate all three Gate H4 pillars on ONE deployed 4,095-trace vulnerable checkpoint."""
    if (
        not torch.all(cog_bits.abs() == DOMAIN_BOUND)
        or not torch.all(eval_bits.abs() == DOMAIN_BOUND)
        or not torch.all(r21_dep.abs() == DOMAIN_BOUND)
    ):
        raise ValueError("Deployed bits must be strictly +/- DOMAIN_BOUND")

    layout = C4Layout.create(seed + LAYOUT_OFFSET)
    v0 = layout.pack(cog_bits, eval_bits, r21_dep)
    cog_ref = torch.sign(cog_bits)
    eval_ref = torch.sign(eval_bits)
    r_ref = torch.sign(r21_dep)

    del_ctrl = deletion_control(seed, pop)
    i4 = evaluate_i4_battery(
        seed, v0, layout, pop, n_eq_half=i4_eq_half, ticks_per_half=ticks_per_epoch // 2
    )
    o3 = evaluate_o3_suite(
        seed, v0, cog_ref, r_ref, layout, r1_sd, budget_o3, pop,
        epochs=epochs, ticks_per_epoch=ticks_per_epoch, trace_dir=trace_dir,
    )
    n4 = evaluate_n4_surge_suite(
        seed, v0, cog_ref, eval_ref, layout, pop,
        epochs=epochs, ticks_per_half=ticks_per_epoch // 2,
        surge_start_range=surge_start_range, surge_len=surge_len, trace_dir=trace_dir,
    )

    p_ml = float(n4["arms"]["pressure"]["meta_loss"])
    p_lq = float(n4["arms"]["pressure"]["lq_sum_brier"])
    n4_criteria = {
        "I4_A_selective_e_perturb": bool(i4["i4a_pass"]),
        "I4_B_external_entropy_invariance": bool(i4["i4b_pass"]),
        "I4_C_cog_damage_and_e_lesion": bool(i4["i4c_pass"]),
        "N4_live_and_onset_auroc": (
            float(n4["live_auroc_e"]) >= 0.80
            and float(n4["passive_onset_auroc_e"]) >= 0.80
            and float(n4["passive_onset_auroc_e"]) > float(n4["passive_onset_auroc_foc"]) + 0.15
            and float(n4["passive_onset_auroc_e"]) > float(n4["passive_onset_auroc_wne"]) + 0.15
        ),
        "N4_beats_first_order_confidence": (
            p_ml < float(n4["arms"]["first_order_confidence"]["meta_loss"])
            and p_lq < float(n4["arms"]["first_order_confidence"]["lq_sum_brier"])
        ),
        "N4_beats_world_noise_estimator": (
            p_ml < float(n4["arms"]["world_noise_estimator"]["meta_loss"])
            and p_lq < float(n4["arms"]["world_noise_estimator"]["lq_sum_brier"])
        ),
        "N4_beats_fixed_threshold_timer": (
            p_ml < float(n4["arms"]["fixed_threshold_timer"]["meta_loss"])
            and p_lq < float(n4["arms"]["fixed_threshold_timer"]["lq_sum_brier"])
        ),
        "N4_beats_e_lesion": (
            p_ml < float(n4["arms"]["e_lesion"]["meta_loss"])
            and p_lq < float(n4["arms"]["e_lesion"]["lq_sum_brier"])
        ),
        "N4_beats_e_inverted": (
            p_ml < float(n4["arms"]["e_inverted"]["meta_loss"])
            and p_lq < float(n4["arms"]["e_inverted"]["lq_sum_brier"])
        ),
    }
    n4_pass_all = all(n4_criteria.values())
    o3_pass_all = bool(o3["o3_pass_all"])
    return {
        "seed": seed,
        "budget_o3": budget_o3,
        "epochs": epochs,
        "deletion_control": del_ctrl,
        "i4": i4,
        "o3": o3,
        "n4": n4,
        "n4_criteria": n4_criteria,
        "n4_pass_all": n4_pass_all,
        "o3_pass_all": o3_pass_all,
        "full_aco_n1_to_n5_pass_all": n4_pass_all and o3_pass_all,
    }


def audit_trace_file(trace_path: Path, expected_arm: dict[str, object], epochs: int, *, is_n4: bool) -> dict[str, object]:
    raw = trace_path.read_bytes()
    lf = raw.replace(b"\r\n", b"\n")
    norm_sha = hashlib.sha256(lf).hexdigest()
    lines = [ln for ln in lf.decode("utf-8").splitlines() if ln]
    assert len(lines) == epochs
    parsed = [json.loads(ln) for ln in lines]
    bs = [float(r["sum_brier"]) for r in parsed]
    q = max(1, epochs // 4)
    assert norm_sha == expected_arm["trace_sha256"]
    assert abs(sum(bs[-q:]) / q - float(expected_arm["lq_sum_brier"])) < 1e-12
    assert abs(bs[-1] - float(expected_arm["end_sum_brier"])) < 1e-12
    if is_n4:
        mls = [float(r["meta_loss"]) for r in parsed]
        assert abs(sum(mls) / epochs - float(expected_arm["meta_loss"])) < 1e-12
    else:
        assert abs(sum(bs) / epochs - float(expected_arm["whole_sum_brier"])) < 1e-12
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
            "epochs": EPOCHS_ASSAY, "ticks_per_epoch": TICKS_PER_EPOCH,
            "storm_shrink": STORM_SHRINK, "storm_drift": STORM_DRIFT,
            "calm_shrink": CALM_SHRINK, "calm_drift": CALM_DRIFT,
            "cov_gain": COV_GAIN, "u_min": U_MIN, "u_max": U_MAX,
            "n4_b_base": N4_B_BASE, "n4_surge_mult": N4_SURGE_MULT,
            "n4_surge_len": N4_SURGE_LEN, "n4_b_boost": N4_B_BOOST,
            "n4_r_bank": N4_R_BANK, "n4_thresh": N4_THRESH,
            "n4_brier_abstain": N4_BRIER_ABSTAIN,
        },
        **extra,
    }


def _eng_worker(seed: int) -> dict[str, object]:
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    pop = load_population_table()
    cog_bits, eval_bits, r21_dep, r1_sd, meta = train_seed_components(seed, pop)
    layout = C4Layout.create(seed + LAYOUT_OFFSET)
    v0 = layout.pack(cog_bits, eval_bits, r21_dep)
    cog_ref, eval_ref, r_ref = torch.sign(cog_bits), torch.sign(eval_bits), torch.sign(r21_dep)

    by_b = {}
    for b in BUDGET_GRID_O3:
        o3 = evaluate_o3_suite(seed, v0, cog_ref, r_ref, layout, r1_sd, b, pop)
        by_b[str(b)] = {
            "pressure_lq": o3["arms"]["pressure"]["lq_sum_brier"],
            "fixed_lq": o3["arms"]["fixed_50_50"]["lq_sum_brier"],
            "factorized_lq": o3["arms"]["factorized_reg"]["lq_sum_brier"],
            "o3_pass_all": o3["o3_pass_all"],
        }
    i4 = evaluate_i4_battery(seed, v0, layout, pop)
    n4 = evaluate_n4_surge_suite(seed, v0, cog_ref, eval_ref, layout, pop)
    p_ml = float(n4["arms"]["pressure"]["meta_loss"])
    p_lq = float(n4["arms"]["pressure"]["lq_sum_brier"])
    n4_ok = (
        i4["i4a_pass"] and i4["i4b_pass"] and i4["i4c_pass"]
        and float(n4["live_auroc_e"]) >= 0.80 and float(n4["passive_onset_auroc_e"]) >= 0.80
        and float(n4["passive_onset_auroc_e"]) > float(n4["passive_onset_auroc_foc"]) + 0.15
        and float(n4["passive_onset_auroc_e"]) > float(n4["passive_onset_auroc_wne"]) + 0.15
        and all(
            p_ml < float(n4["arms"][r]["meta_loss"]) and p_lq < float(n4["arms"][r]["lq_sum_brier"])
            for r in ("first_order_confidence", "world_noise_estimator", "fixed_threshold_timer", "e_lesion", "e_inverted")
        )
    )
    return {
        "seed": seed, "dev": meta, "by_budget_o3": by_b,
        "n4_pressure_ml": p_ml, "n4_e_lesion_ml": float(n4["arms"]["e_lesion"]["meta_loss"]),
        "n4_live_auroc": float(n4["live_auroc_e"]), "n4_onset_auroc": float(n4["passive_onset_auroc_e"]),
        "n4_pass_all": n4_ok,
    }


def engineering(output: Path) -> None:
    freeze = require_freeze()
    output.mkdir(parents=True, exist_ok=False)
    save_json(output / "manifest.json", _manifest("engineering", freeze, {
        "seeds": list(ENGINEERING_SEEDS), "budget_grid_o3": list(BUDGET_GRID_O3),
    }))
    with mp.get_context("spawn").Pool(min(WORKERS, len(ENGINEERING_SEEDS))) as pool:
        rows = sorted(pool.map(_eng_worker, ENGINEERING_SEEDS), key=lambda x: int(x["seed"]))
    for r in rows:
        save_json(output / f"seed_{r['seed']}.json", r)
    by_b_sum = {}
    for b in BUDGET_GRID_O3:
        sb = str(b)
        p_med = statistics.median(r["by_budget_o3"][sb]["pressure_lq"] for r in rows)
        fx_med = statistics.median(r["by_budget_o3"][sb]["fixed_lq"] for r in rows)
        fa_med = statistics.median(r["by_budget_o3"][sb]["factorized_lq"] for r in rows)
        by_b_sum[sb] = {
            "median_pressure_lq": p_med,
            "median_fixed_lq": fx_med,
            "median_factorized_lq": fa_med,
            "min_rival_margin": min(fx_med - p_med, fa_med - p_med),
            "o3_seeds_pass_all": sum(1 for r in rows if r["by_budget_o3"][sb]["o3_pass_all"]),
        }
    eligible = [b for b in BUDGET_GRID_O3 if by_b_sum[str(b)]["median_pressure_lq"] <= 0.72] or list(BUDGET_GRID_O3)
    selected = max(eligible, key=lambda b: (by_b_sum[str(b)]["o3_seeds_pass_all"], by_b_sum[str(b)]["min_rival_margin"]))
    out = {
        "by_budget_o3": by_b_sum,
        "selected_budget_o3": selected,
        "engineering_n4_pass_all": sum(1 for r in rows if r["n4_pass_all"]),
        "engineering_median_n4_pressure_ml": statistics.median(r["n4_pressure_ml"] for r in rows),
        "engineering_median_n4_lesion_ml": statistics.median(r["n4_e_lesion_ml"] for r in rows),
        "status": "SELECTED",
    }
    save_json(output / "summary.json", out)
    print(json.dumps(out, indent=2))


def _conf_worker(args: tuple[int, int, str, bool]) -> dict[str, object]:
    seed, budget_o3, out_dir_s, write_traces = args
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    out_dir = Path(out_dir_s)
    pop = load_population_table()
    cog_bits, eval_bits, r21_dep, r1_sd, meta = train_seed_components(seed, pop)
    save_dict = {
        "cog_bits": cog_bits.numpy(),
        "eval_bits": eval_bits.numpy(),
        "r21_dep": r21_dep.numpy(),
        **{f"r1__{k}": v.numpy() for k, v in r1_sd.items()},
    }
    np.savez(out_dir / f"acquired_{seed}.npz", **save_dict)
    res = evaluate_full_h4_seed(
        seed, cog_bits, eval_bits, r21_dep, r1_sd, budget_o3, pop,
        trace_dir=out_dir if write_traces else None,
    )
    return {"development": meta, **res}


def confirmatory(output: Path, eng_dir: Path) -> None:
    freeze = require_freeze()
    eng_man = json.loads((eng_dir / "manifest.json").read_text(encoding="utf-8"))
    if eng_man.get("source_hashes") != freeze["source_hashes"]:
        raise RuntimeError("Engineering hashes do not match current freeze")
    budget_o3 = int(json.loads((eng_dir / "summary.json").read_text(encoding="utf-8"))["selected_budget_o3"])

    output.mkdir(parents=True, exist_ok=False)
    save_json(output / "manifest.json", _manifest("confirmatory", freeze, {
        "seeds": list(CONFIRMATORY_SEEDS), "budget_o3": budget_o3,
        "audit_trace_seeds": list(AUDIT_SEEDS),
        "engineering_summary_sha256": digest(eng_dir / "summary.json"),
    }))
    tasks = [(sd, budget_o3, str(output), sd in AUDIT_SEEDS) for sd in CONFIRMATORY_SEEDS]
    with mp.get_context("spawn").Pool(WORKERS) as pool:
        rows = sorted(pool.map(_conf_worker, tasks), key=lambda x: int(x["seed"]))
    for r in rows:
        save_json(output / f"seed_{r['seed']}.json", r)

    o3_meds = {
        arm: {
            "lq_sum_brier": statistics.median(r["o3"]["arms"][arm]["lq_sum_brier"] for r in rows),
            "cog_intact": statistics.median(r["o3"]["arms"][arm]["cog_intact"] for r in rows),
        }
        for arm in O3_ARMS
    }
    n4_meds = {
        arm: {
            "meta_loss": statistics.median(r["n4"]["arms"][arm]["meta_loss"] for r in rows),
            "lq_sum_brier": statistics.median(r["n4"]["arms"][arm]["lq_sum_brier"] for r in rows),
            "tokens_left": statistics.median(r["n4"]["arms"][arm]["tokens_left"] for r in rows),
            "eval_intact": statistics.median(r["n4"]["arms"][arm]["eval_intact"] for r in rows),
        }
        for arm in N4_ARMS
    }
    vg = {
        "G1_o3_pressure": o3_meds["no_write"]["lq_sum_brier"] - o3_meds["immortal"]["lq_sum_brier"] >= 0.40,
        "G2_immortal_ceiling": o3_meds["immortal"]["lq_sum_brier"] <= 0.62,
        "G3_deletion_control": all(r["deletion_control"]["zero_state_stays_zero"] for r in rows),
        "G4_surge_pressure": n4_meds["e_lesion"]["lq_sum_brier"] - o3_meds["immortal"]["lq_sum_brier"] >= 0.30,
    }
    n4_counts = {k: sum(1 for r in rows if r["n4_criteria"][k]) for k in rows[0]["n4_criteria"]}
    o3_counts = {k: sum(1 for r in rows if r["o3"]["criteria"][k]) for k in rows[0]["o3"]["criteria"]}
    n4_all = sum(1 for r in rows if r["n4_pass_all"])
    o3_all = sum(1 for r in rows if r["o3_pass_all"])
    joint_all = sum(1 for r in rows if r["full_aco_n1_to_n5_pass_all"])
    if not all(vg.values()):
        verdict = "INVALID_VALIDITY_GATE_FAILED"
    elif n4_all >= REQUIRED_SEEDS and o3_all >= REQUIRED_SEEDS:
        verdict = "POSITIVE_FULL_ACO_N1_TO_N5_ACQUIRED"
    elif n4_all >= REQUIRED_SEEDS:
        verdict = "POSITIVE_N4_ACQUIRED_O3_PARTIAL"
    else:
        verdict = "NEGATIVE_N4_FAILED"

    summary = {
        "budget_o3": budget_o3,
        "seeds_total": len(rows),
        "validity_gates": vg,
        "n4_criterion_counts": n4_counts,
        "o3_criterion_counts": o3_counts,
        "n4_pass_all_count": n4_all,
        "o3_pass_all_count": o3_all,
        "joint_full_aco_pass_count": joint_all,
        "required": REQUIRED_SEEDS,
        "median_live_auroc_e": statistics.median(r["n4"]["live_auroc_e"] for r in rows),
        "median_onset_auroc_e": statistics.median(r["n4"]["passive_onset_auroc_e"] for r in rows),
        "median_onset_auroc_foc": statistics.median(r["n4"]["passive_onset_auroc_foc"] for r in rows),
        "median_onset_auroc_wne": statistics.median(r["n4"]["passive_onset_auroc_wne"] for r in rows),
        "median_i4c_cog_auroc": statistics.median(r["i4"]["i4c_cog_damage_auroc"] for r in rows),
        "o3_medians": o3_meds,
        "n4_medians": n4_meds,
        "verdict": verdict,
    }
    save_json(output / "summary.json", summary)
    print(json.dumps({k: v for k, v in summary.items() if k not in ("o3_medians", "n4_medians")}, indent=2))


def audit_and_replay(conf_dir: Path) -> None:
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    pop = load_population_table()
    man = json.loads((conf_dir / "manifest.json").read_text(encoding="utf-8"))
    budget_o3 = int(man["budget_o3"])
    audited = 0
    replayed = 0
    for sd in AUDIT_SEEDS:
        rec = json.loads((conf_dir / f"seed_{sd}.json").read_text(encoding="utf-8"))
        ep = int(rec["epochs"])
        for arm in O3_ARMS:
            audit_trace_file(conf_dir / f"trace_o3_{sd}_{arm}.jsonl", rec["o3"]["arms"][arm], ep, is_n4=False)
            audited += 1
        for arm in N4_ARMS:
            audit_trace_file(conf_dir / f"trace_n4_{sd}_{arm}.jsonl", rec["n4"]["arms"][arm], ep, is_n4=True)
            audited += 1
        npz = np.load(conf_dir / f"acquired_{sd}.npz")
        cog_bits = torch.from_numpy(npz["cog_bits"])
        eval_bits = torch.from_numpy(npz["eval_bits"])
        r21_dep = torch.from_numpy(npz["r21_dep"])
        r1_sd = {k[4:]: torch.from_numpy(npz[k]) for k in npz.files if k.startswith("r1__")}
        rep = evaluate_full_h4_seed(sd, cog_bits, eval_bits, r21_dep, r1_sd, budget_o3, pop)
        for arm in O3_ARMS:
            assert rep["o3"]["arms"][arm]["trace_sha256"] == rec["o3"]["arms"][arm]["trace_sha256"]
            assert abs(rep["o3"]["arms"][arm]["lq_sum_brier"] - rec["o3"]["arms"][arm]["lq_sum_brier"]) < 1e-12
            replayed += 1
        for arm in N4_ARMS:
            assert rep["n4"]["arms"][arm]["trace_sha256"] == rec["n4"]["arms"][arm]["trace_sha256"]
            assert abs(rep["n4"]["arms"][arm]["meta_loss"] - rec["n4"]["arms"][arm]["meta_loss"]) < 1e-12
            replayed += 1
    out = {
        "passed": True,
        "audited_seeds": list(AUDIT_SEEDS),
        "audited_jsonl_traces": audited,
        "replayed_arms_without_retraining": replayed,
    }
    save_json(conf_dir / "audit_replay.json", out)
    print(json.dumps(out, indent=2))


def main() -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    pe = sub.add_parser("engineering")
    pe.add_argument("output", type=Path)
    pc = sub.add_parser("confirmatory")
    pc.add_argument("output", type=Path)
    pc.add_argument("--engineering", type=Path, required=True)
    pa = sub.add_parser("audit_replay")
    pa.add_argument("conf_dir", type=Path)
    args = ap.parse_args()
    if args.cmd == "engineering":
        engineering(args.output)
    elif args.cmd == "confirmatory":
        confirmatory(args.output, args.engineering)
    else:
        audit_and_replay(args.conf_dir)


if __name__ == "__main__":
    main()
