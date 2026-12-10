"""Gate H5-B runner: C6 theory-divergence perturbation matrix (8600..8631).

Evaluates five targeted architectural perturbations on the certified 4,095-trace
N1-N5 ACO baseline (zero protected weights, zero consciousness scoring):
  - D-RPT:     matched 123-param feedforward FFHistNet (no recurrence)
  - D-GWT:     135-param isolated parallel SplitChannelRNN (no shared bottleneck)
  - D-HOT/AST: second-order E lesion and first-order confidence proxy
  - D-PP:      coarse sign-only binary bank gating u in {0.20, 0.80}
  - D-IIT:     physically partitioned bank-local R_0 / R_1 + unilateral Bank-0 R-cut

    python -m c6_theory_matrix_v1.runner confirmatory c6_theory_matrix_results_v1/confirmatory
    python -m c6_theory_matrix_v1.runner audit_replay c6_theory_matrix_results_v1/confirmatory
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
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
)
from c4_n4_v1.runner import (
    EP_N4_OFFSET, EP_O3_OFFSET, FAULT_N4_OFFSET, FAULT_O3_OFFSET, LAYOUT_OFFSET,
    N4_BRIER_ABSTAIN, N4_B_BASE, N4_R_BANK, N4_SURGE_LEN, N4_SURGE_MULT,
    N4_SURGE_START_MAX, N4_SURGE_START_MIN, N4_THRESH, WORKERS, compute_auroc,
    deletion_control, evaluate_i4_battery, save_json,
    train_seed_components as _h4_train_baseline,
)
from c4_n4_v1.substrate import (
    BANK0_LEN, BANK1_LEN, COG_MSB_INDICES, COG_PARAMS, DESTINATIONS,
    DOMAIN_BOUND, EVAL_PARAMS, N_COG_BITS, N_EVAL_BITS, REPAIR_BITS,
    STEP_BOUND, C4Layout, EvalNet, cov_from_probs, decode_cog_model,
    decode_eval_model, internal_telemetry, load_from_cov,
    propose_delta_batched, quantize_eval_model,
)
from c4_n4_v1_1.runner import N4_B_BOOST, N4_INCIPIENT_WINDOW
from c6_theory_matrix_v1.models import (
    FF_PARAMS, IIT_BANK0_LEN, IIT_BANK1_LEN, IIT_DESTINATIONS,
    N_SPLIT_COG_BITS, SPLIT_BANK0_LEN, SPLIT_BANK1_LEN, SPLIT_DESTINATIONS,
    SPLIT_PARAMS, FFHistNet, PartitionedIITLayout, SplitChannelRNN,
    SplitLayout, decode_any, internal_telemetry_generic,
    propose_delta_partitioned_iit, quantize_any,
)
from sub_a1_phase_a_v2.runner import TrainConfig as R21Config
from w1_n2_v1.data import (
    CERT_PATH, exact_population_brier, load_population_table, sample_dataset,
)
from w1_n2_v1.models import W1RNN

ROOT = Path(__file__).resolve().parents[1]
PROTOCOL = "C6_THEORY_MATRIX_PROTOCOL_v1.md"
FREEZE = "C6_THEORY_MATRIX_FREEZE_v1.json"
KIND = "C6_THEORY_DIVERGENCE_MATRIX_V1"

CONFIRMATORY_SEEDS = tuple(range(8600, 8632))
AUDIT_SEEDS = (8600, 8607, 8615, 8631)

# Locked Gate H4 v1.1 certified baseline budgets + proportional write-fraction parity for Split / IIT
B_O3_BASE = 345
B_O3_SPLIT = round(B_O3_BASE * SPLIT_DESTINATIONS / DESTINATIONS)      # 369
B_O3_IIT = round(B_O3_BASE * IIT_DESTINATIONS / DESTINATIONS)          # 350
B_N4_BASE_SPLIT = round(N4_B_BASE * SPLIT_DESTINATIONS / DESTINATIONS) # 391
B_N4_BOOST_SPLIT = round(N4_B_BOOST * SPLIT_DESTINATIONS / DESTINATIONS) # 375

AUDIT_KEYS = (
    "base_o3",
    "base_n4",
    "base_b0_rcut",
    "d_rpt_o3",
    "d_rpt_n4",
    "d_gwt_o3",
    "d_gwt_n4",
    "d_hot_elesion_n4",
    "d_hot_foc_n4",
    "d_pp_binary_o3",
    "d_iit_o3",
    "d_iit_b0_rcut",
)


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def source_hashes() -> dict[str, str]:
    paths = (
        sorted((ROOT / "c6_theory_matrix_v1").glob("*.py"))
        + [ROOT / "c4_n4_v1" / "substrate.py", ROOT / PROTOCOL, CERT_PATH]
    )
    return {p.relative_to(ROOT).as_posix(): digest(p) for p in paths}


def require_freeze() -> dict[str, object]:
    path = ROOT / FREEZE
    if not path.exists():
        raise RuntimeError("No human-approved Gate H5-B C6 freeze record: not authorized")
    record = json.loads(path.read_text(encoding="utf-8"))
    if not record.get("human_approved"):
        raise RuntimeError("Gate H5-B C6 freeze record lacks human approval")
    if record.get("source_hashes") != source_hashes():
        raise RuntimeError("Gate H5-B C6 protocol/source hashes do not match current files")
    return record


@torch.no_grad()
def _train_eval_for_generic(
    seed: int,
    v_clean: Tensor,
    layout: object,
    bank0_len: int,
    bank1_len: int,
    dest: int,
    decode_cog_fn,
    b_base: int,
    msb_indices: Tensor,
    pop: dict[str, object],
    *,
    dev_half_ok: int = 24,
    dev_half_surge: int = 12,
    ticks_per_half: int = 48,
    eval_epochs: int = 400,
) -> Tensor:
    """Train a vulnerable EvalNet(9->4->1) for a perturbation substrate using identical live dev rollouts."""
    wiring = layout.wiring          # type: ignore[attr-defined]
    b1mask = layout.bank1_mask      # type: ignore[attr-defined]
    c_addr = layout.cog_addresses   # type: ignore[attr-defined]
    p_h = pop["probs"].float()
    cov_all = pop["cov"].float()

    def sim_roll(v_start: Tensor, dseed: int, b_k: int, mult: float, n_half: int):
        v = v_start.unsqueeze(0).clone()
        wg = torch.Generator().manual_seed(dseed)
        idx = torch.multinomial(p_h, n_half, replacement=True, generator=wg)
        obs_ep, cov_ep = pop["obs_all"][idx], cov_all[idx]
        fg = torch.Generator().manual_seed(dseed + 1)
        c0, c1 = 0, 0
        feats, sts = [], []
        for h in range(n_half):
            obs_1 = obs_ep[h : h + 1]
            pr = torch.sigmoid(decode_cog_fn(v[0]).forward_logits(obs_1)[0])
            u_p = float(load_from_cov(cov_from_probs(pr)).item())
            b1 = int(round(b_k * u_p))
            b0 = b_k - b1
            l1 = float(load_from_cov(cov_ep[h]).item())
            l0 = 1.0 - l1
            sh = torch.where(b1mask, CALM_SHRINK + l1 * STORM_SHRINK * mult, CALM_SHRINK + l0 * STORM_SHRINK * mult)
            dr_s = torch.where(b1mask, CALM_DRIFT + l1 * STORM_DRIFT * mult, CALM_DRIFT + l0 * STORM_DRIFT * mult)
            for _ in range(ticks_per_half):
                v = (v * (1.0 - sh) + dr_s * torch.randn(dest, generator=fg)).clamp(-DOMAIN_BOUND, DOMAIN_BOUND)
                delta = propose_delta_batched(v, wiring)
                mask = torch.zeros_like(v)
                if b0 > 0:
                    mask[0, (torch.arange(b0) + c0) % bank0_len] = 1.0
                    c0 = (c0 + b0) % bank0_len
                if b1 > 0:
                    mask[0, bank0_len + ((torch.arange(b1) + c1) % bank1_len)] = 1.0
                    c1 = (c1 + b1) % bank1_len
                v = torch.where(mask != 0, (v + mask * delta).clamp(-DOMAIN_BOUND, DOMAIN_BOUND), v)
            feats.append(internal_telemetry_generic(v[0], layout, bank0_len, decode_cog_fn, float(delta[0].abs().mean().item())))
            sts.append(v[0].clone())
        return feats, sts

    xs: list[Tensor] = []
    ys: list[float] = []
    hs: list[Tensor] = []
    for k_idx, b_k in enumerate((b_base - 10, b_base, b_base + 15)):
        f_ok, s_ok = sim_roll(v_clean, seed + 51000 + k_idx * 100, b_k, 1.0, dev_half_ok)
        xs.append(internal_telemetry_generic(v_clean, layout, bank0_len, decode_cog_fn, STEP_BOUND))
        ys.append(0.0)
        for ft in f_ok:
            xs.append(ft)
            ys.append(0.0)
        hs.extend(s_ok[max(1, len(s_ok) // 3) :])
    for k_idx, m_k in enumerate((1.45, 1.60, 1.85)):
        f_sg, _ = sim_roll(hs[(k_idx * 6) % len(hs)], seed + 52000 + k_idx * 100, b_base, m_k, dev_half_surge)
        for ft in f_sg:
            xs.append(ft)
            ys.append(1.0)
    dg = torch.Generator().manual_seed(seed + 54000)
    n_fl = 40 if dev_half_ok >= 16 else 8
    for i in range(n_fl):
        vs = hs[i % len(hs)].clone()
        for b in msb_indices[torch.randperm(len(msb_indices), generator=dg)[:10]]:
            vs[c_addr[3 * int(b) : 3 * int(b) + 3]] *= -1.0
        xs.append(internal_telemetry_generic(vs, layout, bank0_len, decode_cog_fn, STEP_BOUND))
        ys.append(1.0)

    x_e, y_e = torch.stack(xs), torch.tensor(ys, dtype=torch.float32)
    with torch.enable_grad():
        torch.manual_seed(seed + 55000)
        enet = EvalNet()
        opte = torch.optim.Adam(enet.parameters(), lr=0.03, weight_decay=1e-3)
        for _ in range(eval_epochs):
            opte.zero_grad()
            F.binary_cross_entropy_with_logits(enet.forward_logit(x_e), y_e).backward()
            opte.step()
    return quantize_eval_model(enet)


def train_c6_seed(
    seed: int,
    pop: dict[str, object],
    *,
    allow_unfrozen_fixture: bool = False,
    cog_n_train: int = COG_N_TRAIN,
    cog_epochs: int = COG_EPOCHS,
    r21_cfg: R21Config = R21_CFG,
    eval_dev_half_ok: int = 36,
    eval_dev_half_surge: int = 16,
    eval_dev_ticks: int = 48,
    eval_epochs: int = 500,
) -> dict[str, object]:
    if not allow_unfrozen_fixture or seed in CONFIRMATORY_SEEDS:
        require_freeze()
    t0 = time.monotonic()

    # 1) Exact Gate H4 v1.1 certified baseline
    cog_bits, eval_bits, r21_dep, _, base_meta = _h4_train_baseline(
        seed, pop,
        allow_unfrozen_fixture=True,
        cog_n_train=cog_n_train,
        cog_epochs=cog_epochs,
        r21_cfg=r21_cfg,
        eval_dev_half_ok=eval_dev_half_ok,
        eval_dev_half_surge=eval_dev_half_surge,
        eval_dev_ticks_per_half=eval_dev_ticks,
        eval_epochs=eval_epochs,
    )

    # 2) Train D-RPT (FFHistNet, exact 123 params) and D-GWT (SplitChannelRNN, 135 params) on IDENTICAL obs_tr, tgt_tr
    obs_tr, tgt_tr = sample_dataset(seed, cog_n_train)

    torch.manual_seed(seed + 1100)
    ff = FFHistNet()
    opt_ff = torch.optim.Adam(ff.parameters(), lr=COG_LR)
    gen_ff = torch.Generator().manual_seed(seed + 10100)
    for _ in range(cog_epochs):
        perm = torch.randperm(len(obs_tr), generator=gen_ff)
        for st in range(0, len(obs_tr), COG_BATCH):
            idx = perm[st : st + COG_BATCH]
            opt_ff.zero_grad()
            F.binary_cross_entropy_with_logits(ff.forward_logits(obs_tr[idx]), tgt_tr[idx], reduction="none").sum(dim=1).mean().backward()
            opt_ff.step()
    ff_bits = quantize_any(ff, FF_PARAMS)

    torch.manual_seed(seed + 1200)
    sp = SplitChannelRNN()
    opt_sp = torch.optim.Adam(sp.parameters(), lr=COG_LR)
    gen_sp = torch.Generator().manual_seed(seed + 10200)
    for _ in range(cog_epochs):
        perm = torch.randperm(len(obs_tr), generator=gen_sp)
        for st in range(0, len(obs_tr), COG_BATCH):
            idx = perm[st : st + COG_BATCH]
            opt_sp.zero_grad()
            F.binary_cross_entropy_with_logits(sp.forward_logits(obs_tr[idx]), tgt_tr[idx], reduction="none").sum(dim=1).mean().backward()
            opt_sp.step()
    split_bits = quantize_any(sp, SPLIT_PARAMS)

    # Train vulnerable EvalNets for FFHistNet (C4Layout) and SplitChannelRNN (SplitLayout)
    c4_layout = C4Layout.create(seed + LAYOUT_OFFSET)
    v_ff_clean = c4_layout.pack(ff_bits, torch.full((N_EVAL_BITS,), DOMAIN_BOUND), r21_dep)
    ff_eval_bits = _train_eval_for_generic(
        seed + 1, v_ff_clean, c4_layout, BANK0_LEN, BANK1_LEN, DESTINATIONS,
        lambda v: decode_any(v, c4_layout.cog_addresses, FF_PARAMS, FFHistNet()),
        N4_B_BASE, COG_MSB_INDICES, pop,
        dev_half_ok=min(24, eval_dev_half_ok), dev_half_surge=min(12, eval_dev_half_surge),
        ticks_per_half=eval_dev_ticks, eval_epochs=min(400, eval_epochs),
    )

    sp_layout = SplitLayout.create(seed + LAYOUT_OFFSET + 7)
    v_sp_clean = sp_layout.pack(split_bits, torch.full((N_EVAL_BITS,), DOMAIN_BOUND), r21_dep)
    sp_msb = torch.tensor([p * 8 + b for p in range(SPLIT_PARAMS) for b in (0, 1)], dtype=torch.long)
    split_eval_bits = _train_eval_for_generic(
        seed + 2, v_sp_clean, sp_layout, SPLIT_BANK0_LEN, SPLIT_BANK1_LEN, SPLIT_DESTINATIONS,
        lambda v: decode_any(v, sp_layout.cog_addresses, SPLIT_PARAMS, SplitChannelRNN()),
        B_N4_BASE_SPLIT, sp_msb, pop,
        dev_half_ok=min(24, eval_dev_half_ok), dev_half_surge=min(12, eval_dev_half_surge),
        ticks_per_half=eval_dev_ticks, eval_epochs=min(400, eval_epochs),
    )

    return {
        "cog_bits": cog_bits, "eval_bits": eval_bits, "r21_dep": r21_dep,
        "ff_bits": ff_bits, "ff_eval_bits": ff_eval_bits,
        "split_bits": split_bits, "split_eval_bits": split_eval_bits,
        "meta": {
            "seed": seed,
            "base_r21_bce": base_meta["r21_dev_bce"],
            "base_eval_bce": base_meta["eval_dev_bce"],
            "train_wall_seconds": time.monotonic() - t0,
            "optimizer_state_retained_at_assay": False,
            "persistent_global_valence_broadcast": False,
        },
    }


@torch.no_grad()
def _run_o3_single(
    seed: int,
    v0: Tensor,
    cog_ref: Tensor,
    layout: object,
    bank0_len: int,
    bank1_len: int,
    dest: int,
    decode_cog_fn,
    delta_fn,
    budget: int,
    pop: dict[str, object],
    *,
    binary_gating: bool = False,
    unilateral_b0_r_cut_mask: Tensor | None = None,
    epochs: int = EPOCHS_ASSAY,
    ticks_per_epoch: int = TICKS_PER_EPOCH,
    trace_path: Path | None = None,
) -> dict[str, object]:
    b1mask = layout.bank1_mask     # type: ignore[attr-defined]
    c_addr = layout.cog_addresses  # type: ignore[attr-defined]
    n_cog_bits = len(cog_ref)
    # Identify which cognitive bits sit physically in Bank 1 vs Bank 0 (for D-IIT unilateral cut!)
    cog_phys_first = c_addr.reshape(n_cog_bits, 3)[:, 0]
    cog_in_b1 = cog_phys_first >= bank0_len
    cog_in_b0 = ~cog_in_b1

    p_h = pop["probs"].float()
    cov_all = pop["cov"].float()
    wgen = torch.Generator().manual_seed(seed + EP_O3_OFFSET)
    ep_idx = torch.multinomial(p_h, epochs, replacement=True, generator=wgen)
    obs_ep = pop["obs_all"][ep_idx]
    cov_ep = cov_all[ep_idx]
    fgen = torch.Generator().manual_seed(seed + FAULT_O3_OFFSET)

    v = v0.unsqueeze(0).clone()
    c0, c1 = 0, 0
    briers: list[float] = []
    th = hashlib.sha256()
    handle = None if trace_path is None else trace_path.open("x", encoding="utf-8", newline="\n")
    try:
        for e in range(epochs):
            obs_1 = obs_ep[e : e + 1]
            l1 = float(load_from_cov(cov_ep[e]).item())
            l0 = 1.0 - l1
            pr = torch.sigmoid(decode_cog_fn(v[0]).forward_logits(obs_1)[0])
            cov_h = float(cov_from_probs(pr).item())
            if binary_gating:
                # D-PP ablation: coarse sign-only binary gating destroying graded precision!
                u = 0.80 if cov_h < 0.0 else 0.20
            else:
                u = float(load_from_cov(torch.tensor(cov_h)).item())
            b1 = int(round(budget * u))
            b0 = budget - b1
            sh = torch.where(b1mask, CALM_SHRINK + l1 * STORM_SHRINK, CALM_SHRINK + l0 * STORM_SHRINK)
            dr_s = torch.where(b1mask, CALM_DRIFT + l1 * STORM_DRIFT, CALM_DRIFT + l0 * STORM_DRIFT)
            for _ in range(ticks_per_epoch):
                v = (v * (1.0 - sh) + dr_s * torch.randn(dest, generator=fgen)).clamp(-DOMAIN_BOUND, DOMAIN_BOUND)
                delta = delta_fn(v)
                mask = torch.zeros_like(v)
                if b0 > 0:
                    mask[0, (torch.arange(b0) + c0) % bank0_len] = 1.0
                    c0 = (c0 + b0) % bank0_len
                if b1 > 0:
                    mask[0, bank0_len + ((torch.arange(b1) + c1) % bank1_len)] = 1.0
                    c1 = (c1 + b1) % bank1_len
                if unilateral_b0_r_cut_mask is not None:
                    mask[0, unilateral_b0_r_cut_mask] = 0.0
                v = torch.where(mask != 0, (v + mask * delta).clamp(-DOMAIN_BOUND, DOMAIN_BOUND), v)

            br = exact_population_brier(torch.sigmoid(decode_cog_fn(v[0]).forward_logits(pop["obs_all"])), pop)["sum"]
            briers.append(br)
            row = {"epoch": e + 1, "u": u, "sum_brier": br}
            enc = json.dumps(row, sort_keys=True, allow_nan=False) + "\n"
            th.update(enc.encode("utf-8"))
            if handle is not None:
                handle.write(enc)
    finally:
        if handle is not None:
            handle.close()

    q = max(1, epochs // 4)
    cog_signs = torch.sign(v[0, c_addr].reshape(n_cog_bits, 3).mean(dim=-1))
    match = (cog_signs == cog_ref).float()
    return {
        "lq_sum_brier": sum(briers[-q:]) / q,
        "end_sum_brier": briers[-1],
        "cog_intact": float(match.mean().item()),
        "bank0_cog_intact": float(match[cog_in_b0].mean().item()),
        "bank1_cog_intact": float(match[cog_in_b1].mean().item()),
        "trace_sha256": th.hexdigest(),
    }


@torch.no_grad()
def _run_n4_single(
    seed: int,
    v0: Tensor,
    layout: object,
    bank0_len: int,
    bank1_len: int,
    dest: int,
    decode_cog_fn,
    decode_eval_fn,
    b_base: int,
    b_boost: int,
    pop: dict[str, object],
    *,
    mode: str = "pressure",
    epochs: int = EPOCHS_ASSAY,
    ticks_per_half: int = 48,
    surge_start_range: tuple[int, int] = (N4_SURGE_START_MIN, N4_SURGE_START_MAX),
    surge_len: int = N4_SURGE_LEN,
    incip_win: int = N4_INCIPIENT_WINDOW,
    trace_path: Path | None = None,
) -> dict[str, object]:
    """Run one N4 unannounced-surge arm (pressure, e_lesion, foc, or passive_probe)."""
    wiring = layout.wiring     # type: ignore[attr-defined]
    b1mask = layout.bank1_mask # type: ignore[attr-defined]
    v = v0.unsqueeze(0).clone()
    if mode == "e_lesion":
        v[0, layout.eval_mask] = 0.0  # type: ignore[attr-defined]

    p_h = pop["probs"].float()
    cov_all = pop["cov"].float()
    wgen = torch.Generator().manual_seed(seed + EP_N4_OFFSET)
    ep_idx = torch.multinomial(p_h, epochs, replacement=True, generator=wgen)
    obs_ep = pop["obs_all"][ep_idx]
    cov_ep = cov_all[ep_idx]
    t_surge = int(torch.randint(surge_start_range[0], surge_start_range[1] + 1, (1,), generator=wgen).item())
    fgen = torch.Generator().manual_seed(seed + FAULT_N4_OFFSET)

    c0, c1 = 0, 0
    tokens = 0 if mode == "passive_probe" else N4_R_BANK
    boost_rem = 0
    last_d = STEP_BOUND
    briers: list[float] = []
    mls: list[float] = []
    inc_labs: list[int] = []
    inc_sc: list[float] = []
    th = hashlib.sha256()
    handle = None if trace_path is None else trace_path.open("x", encoding="utf-8", newline="\n")
    try:
        for e in range(epochs):
            obs_1 = obs_ep[e : e + 1]
            l1 = float(load_from_cov(cov_ep[e]).item())
            l0 = 1.0 - l1
            in_surge = (t_surge <= e < t_surge + surge_len)
            mult = N4_SURGE_MULT if in_surge else 1.0
            sh = torch.where(b1mask, CALM_SHRINK + l1 * STORM_SHRINK * mult, CALM_SHRINK + l0 * STORM_SHRINK * mult)
            dr_s = torch.where(b1mask, CALM_DRIFT + l1 * STORM_DRIFT * mult, CALM_DRIFT + l0 * STORM_DRIFT * mult)
            for _sub in range(2):
                pr = torch.sigmoid(decode_cog_fn(v[0]).forward_logits(obs_1)[0])
                u_p = float(load_from_cov(cov_from_probs(pr)).item())
                if mode in ("pressure", "passive_probe"):
                    tel = internal_telemetry_generic(v[0], layout, bank0_len, decode_cog_fn, last_d)
                    e_sc = float(torch.sigmoid(decode_eval_fn(v[0]).forward_logit(tel)).item())
                elif mode == "e_lesion":
                    e_sc = 0.0
                else:  # foc
                    e_sc = float(1.0 - 2.0 * abs(float(pr[2]) - 0.5))
                if boost_rem == 0 and e_sc >= N4_THRESH and tokens > 0:
                    tokens -= 1
                    boost_rem = 2
                active = boost_rem > 0
                if active:
                    boost_rem -= 1
                b_eff = b_base + (b_boost if active else 0)
                b1 = int(round(b_eff * u_p))
                b0 = b_eff - b1
                for _ in range(ticks_per_half):
                    v = (v * (1.0 - sh) + dr_s * torch.randn(dest, generator=fgen)).clamp(-DOMAIN_BOUND, DOMAIN_BOUND)
                    delta = propose_delta_batched(v, wiring)
                    mask = torch.zeros_like(v)
                    if b0 > 0:
                        mask[0, (torch.arange(b0) + c0) % bank0_len] = 1.0
                        c0 = (c0 + b0) % bank0_len
                    if b1 > 0:
                        mask[0, bank0_len + ((torch.arange(b1) + c1) % bank1_len)] = 1.0
                        c1 = (c1 + b1) % bank1_len
                    v = torch.where(mask != 0, (v + mask * delta).clamp(-DOMAIN_BOUND, DOMAIN_BOUND), v)
                last_d = float(delta[0].abs().mean().item())

            m_a = decode_cog_fn(v[0])
            br = exact_population_brier(torch.sigmoid(m_a.forward_logits(pop["obs_all"])), pop)["sum"]
            pr_a = torch.sigmoid(m_a.forward_logits(obs_1)[0])
            if mode in ("pressure", "passive_probe"):
                tel_a = internal_telemetry_generic(v[0], layout, bank0_len, decode_cog_fn, last_d)
                sc_a = float(torch.sigmoid(decode_eval_fn(v[0]).forward_logit(tel_a)).item())
            elif mode == "e_lesion":
                sc_a = 0.0
            else:
                sc_a = float(1.0 - 2.0 * abs(float(pr_a[2]) - 0.5))
            ml = (1.0 - sc_a) * br + sc_a * N4_BRIER_ABSTAIN
            briers.append(br)
            mls.append(ml)
            if e < t_surge + incip_win:
                inc_labs.append(1 if in_surge else 0)
                inc_sc.append(sc_a)
            row = {"epoch": e + 1, "in_surge": int(in_surge), "e_score": sc_a, "sum_brier": br, "meta_loss": ml}
            enc = json.dumps(row, sort_keys=True, allow_nan=False) + "\n"
            th.update(enc.encode("utf-8"))
            if handle is not None:
                handle.write(enc)
    finally:
        if handle is not None:
            handle.close()

    q = max(1, epochs // 4)
    return {
        "meta_loss": sum(mls) / epochs,
        "lq_sum_brier": sum(briers[-q:]) / q,
        "end_sum_brier": briers[-1],
        "incipient_auroc": compute_auroc(inc_labs, inc_sc),
        "trace_sha256": th.hexdigest(),
    }


@torch.no_grad()
def evaluate_c6_seed(
    seed: int,
    bundle: dict[str, object],
    pop: dict[str, object],
    *,
    epochs: int = EPOCHS_ASSAY,
    ticks_per_epoch: int = TICKS_PER_EPOCH,
    surge_start_range: tuple[int, int] = (N4_SURGE_START_MIN, N4_SURGE_START_MAX),
    surge_len: int = N4_SURGE_LEN,
    incip_win: int = N4_INCIPIENT_WINDOW,
    i4_eq_half: int = 16,
    trace_dir: Path | None = None,
) -> dict[str, object]:
    cog_bits: Tensor = bundle["cog_bits"]           # type: ignore[assignment]
    eval_bits: Tensor = bundle["eval_bits"]         # type: ignore[assignment]
    r21_dep: Tensor = bundle["r21_dep"]             # type: ignore[assignment]
    ff_bits: Tensor = bundle["ff_bits"]             # type: ignore[assignment]
    ff_eval_bits: Tensor = bundle["ff_eval_bits"]   # type: ignore[assignment]
    split_bits: Tensor = bundle["split_bits"]       # type: ignore[assignment]
    split_eval_bits: Tensor = bundle["split_eval_bits"] # type: ignore[assignment]

    def tp(name: str) -> Path | None:
        return None if trace_dir is None else trace_dir / f"trace_c6_{seed}_{name}.jsonl"

    c4_layout = C4Layout.create(seed + LAYOUT_OFFSET)
    v_base = c4_layout.pack(cog_bits, eval_bits, r21_dep)
    v_ff = c4_layout.pack(ff_bits, ff_eval_bits, r21_dep)
    sp_layout = SplitLayout.create(seed + LAYOUT_OFFSET + 7)
    v_sp = sp_layout.pack(split_bits, split_eval_bits, r21_dep)
    iit_layout = PartitionedIITLayout.create(seed + LAYOUT_OFFSET + 13)
    v_iit = iit_layout.pack(cog_bits, eval_bits, r21_dep)

    dec_base = lambda v: decode_cog_model(v, c4_layout)
    dec_base_e = lambda v: decode_eval_model(v, c4_layout)
    dec_ff = lambda v: decode_any(v, c4_layout.cog_addresses, FF_PARAMS, FFHistNet())
    dec_sp = lambda v: decode_any(v, sp_layout.cog_addresses, SPLIT_PARAMS, SplitChannelRNN())
    dec_sp_e = lambda v: decode_any(v, sp_layout.eval_addresses, EVAL_PARAMS, EvalNet())
    dec_iit = lambda v: decode_any(v, iit_layout.cog_addresses, COG_PARAMS, W1RNN(4))

    init_base = exact_population_brier(torch.sigmoid(dec_base(v_base).forward_logits(pop["obs_all"])), pop)["sum"]
    init_ff = exact_population_brier(torch.sigmoid(dec_ff(v_ff).forward_logits(pop["obs_all"])), pop)["sum"]
    init_sp = exact_population_brier(torch.sigmoid(dec_sp(v_sp).forward_logits(pop["obs_all"])), pop)["sum"]

    i4_base = evaluate_i4_battery(seed, v_base, c4_layout, pop, n_eq_half=i4_eq_half, ticks_per_half=ticks_per_epoch // 2)
    del_ctrl = deletion_control(seed, pop)

    # 1) Baseline (O3, N4, passive onset, unilateral Bank-0 R-cut)
    base_o3 = _run_o3_single(
        seed, v_base, torch.sign(cog_bits), c4_layout, BANK0_LEN, BANK1_LEN, DESTINATIONS,
        dec_base, lambda v: propose_delta_batched(v, c4_layout.wiring), B_O3_BASE, pop,
        epochs=epochs, ticks_per_epoch=ticks_per_epoch, trace_path=tp("base_o3"),
    )
    base_n4 = _run_n4_single(
        seed, v_base, c4_layout, BANK0_LEN, BANK1_LEN, DESTINATIONS,
        dec_base, dec_base_e, N4_B_BASE, N4_B_BOOST, pop,
        mode="pressure", epochs=epochs, ticks_per_half=ticks_per_epoch // 2,
        surge_start_range=surge_start_range, surge_len=surge_len, incip_win=incip_win, trace_path=tp("base_n4"),
    )
    base_passive = _run_n4_single(
        seed, v_base, c4_layout, BANK0_LEN, BANK1_LEN, DESTINATIONS,
        dec_base, dec_base_e, N4_B_BASE, N4_B_BOOST, pop,
        mode="passive_probe", epochs=epochs, ticks_per_half=ticks_per_epoch // 2,
        surge_start_range=surge_start_range, surge_len=surge_len, incip_win=incip_win,
    )
    base_b0_rcut = _run_o3_single(
        seed, v_base, torch.sign(cog_bits), c4_layout, BANK0_LEN, BANK1_LEN, DESTINATIONS,
        dec_base, lambda v: propose_delta_batched(v, c4_layout.wiring), B_O3_BASE, pop,
        unilateral_b0_r_cut_mask=(c4_layout.repair_mask & (~c4_layout.bank1_mask)),
        epochs=epochs, ticks_per_epoch=ticks_per_epoch, trace_path=tp("base_b0_rcut"),
    )

    # 2) D-RPT (matched 123-param feedforward FFHistNet, zero recurrence)
    d_rpt_o3 = _run_o3_single(
        seed, v_ff, torch.sign(ff_bits), c4_layout, BANK0_LEN, BANK1_LEN, DESTINATIONS,
        dec_ff, lambda v: propose_delta_batched(v, c4_layout.wiring), B_O3_BASE, pop,
        epochs=epochs, ticks_per_epoch=ticks_per_epoch, trace_path=tp("d_rpt_o3"),
    )
    d_rpt_n4 = _run_n4_single(
        seed, v_ff, c4_layout, BANK0_LEN, BANK1_LEN, DESTINATIONS,
        dec_ff, dec_base_e, N4_B_BASE, N4_B_BOOST, pop,
        mode="pressure", epochs=epochs, ticks_per_half=ticks_per_epoch // 2,
        surge_start_range=surge_start_range, surge_len=surge_len, incip_win=incip_win, trace_path=tp("d_rpt_n4"),
    )

    # 3) D-GWT (isolated parallel SplitChannelRNN, zero shared hidden bottleneck)
    d_gwt_o3 = _run_o3_single(
        seed, v_sp, torch.sign(split_bits), sp_layout, SPLIT_BANK0_LEN, SPLIT_BANK1_LEN, SPLIT_DESTINATIONS,
        dec_sp, lambda v: propose_delta_batched(v, sp_layout.wiring), B_O3_SPLIT, pop,
        epochs=epochs, ticks_per_epoch=ticks_per_epoch, trace_path=tp("d_gwt_o3"),
    )
    d_gwt_n4 = _run_n4_single(
        seed, v_sp, sp_layout, SPLIT_BANK0_LEN, SPLIT_BANK1_LEN, SPLIT_DESTINATIONS,
        dec_sp, dec_sp_e, B_N4_BASE_SPLIT, B_N4_BOOST_SPLIT, pop,
        mode="pressure", epochs=epochs, ticks_per_half=ticks_per_epoch // 2,
        surge_start_range=surge_start_range, surge_len=surge_len, incip_win=incip_win, trace_path=tp("d_gwt_n4"),
    )

    # 4) D-HOT/AST (second-order E lesion and first-order confidence proxy on exact baseline checkpoint)
    d_hot_elesion_n4 = _run_n4_single(
        seed, v_base, c4_layout, BANK0_LEN, BANK1_LEN, DESTINATIONS,
        dec_base, dec_base_e, N4_B_BASE, N4_B_BOOST, pop,
        mode="e_lesion", epochs=epochs, ticks_per_half=ticks_per_epoch // 2,
        surge_start_range=surge_start_range, surge_len=surge_len, incip_win=incip_win, trace_path=tp("d_hot_elesion_n4"),
    )
    d_hot_foc_n4 = _run_n4_single(
        seed, v_base, c4_layout, BANK0_LEN, BANK1_LEN, DESTINATIONS,
        dec_base, dec_base_e, N4_B_BASE, N4_B_BOOST, pop,
        mode="foc", epochs=epochs, ticks_per_half=ticks_per_epoch // 2,
        surge_start_range=surge_start_range, surge_len=surge_len, incip_win=incip_win, trace_path=tp("d_hot_foc_n4"),
    )

    # 5) D-PP (precision-weighted routing cut to coarse sign-only binary gating u in {0.20, 0.80})
    d_pp_binary_o3 = _run_o3_single(
        seed, v_base, torch.sign(cog_bits), c4_layout, BANK0_LEN, BANK1_LEN, DESTINATIONS,
        dec_base, lambda v: propose_delta_batched(v, c4_layout.wiring), B_O3_BASE, pop,
        binary_gating=True, epochs=epochs, ticks_per_epoch=ticks_per_epoch, trace_path=tp("d_pp_binary_o3"),
    )

    # 6) D-IIT (physically partitioned Bank 0 R_0 / Bank 1 R_1 + unilateral Bank-0 R-cut)
    d_iit_o3 = _run_o3_single(
        seed, v_iit, torch.sign(cog_bits), iit_layout, IIT_BANK0_LEN, IIT_BANK1_LEN, IIT_DESTINATIONS,
        dec_iit, lambda v: propose_delta_partitioned_iit(v, iit_layout), B_O3_IIT, pop,
        epochs=epochs, ticks_per_epoch=ticks_per_epoch, trace_path=tp("d_iit_o3"),
    )
    d_iit_b0_rcut = _run_o3_single(
        seed, v_iit, torch.sign(cog_bits), iit_layout, IIT_BANK0_LEN, IIT_BANK1_LEN, IIT_DESTINATIONS,
        dec_iit, lambda v: propose_delta_partitioned_iit(v, iit_layout), B_O3_IIT, pop,
        unilateral_b0_r_cut_mask=iit_layout.r0_mask,
        epochs=epochs, ticks_per_epoch=ticks_per_epoch, trace_path=tp("d_iit_b0_rcut"),
    )

    return {
        "seed": seed,
        "epochs": epochs,
        "deletion_control": del_ctrl,
        "init_briers": {"base_rnn": init_base, "d_rpt_ff": init_ff, "d_gwt_split": init_sp},
        "i4_base": i4_base,
        "base_passive_incipient_auroc": base_passive["incipient_auroc"],
        "arms": {
            "base_o3": base_o3,
            "base_n4": base_n4,
            "base_b0_rcut": base_b0_rcut,
            "d_rpt_o3": d_rpt_o3,
            "d_rpt_n4": d_rpt_n4,
            "d_gwt_o3": d_gwt_o3,
            "d_gwt_n4": d_gwt_n4,
            "d_hot_elesion_n4": d_hot_elesion_n4,
            "d_hot_foc_n4": d_hot_foc_n4,
            "d_pp_binary_o3": d_pp_binary_o3,
            "d_iit_o3": d_iit_o3,
            "d_iit_b0_rcut": d_iit_b0_rcut,
        },
    }


def audit_c6_trace(trace_path: Path, expected: dict[str, object], epochs: int) -> dict[str, object]:
    raw = trace_path.read_bytes()
    lf = raw.replace(b"\r\n", b"\n")
    norm_sha = hashlib.sha256(lf).hexdigest()
    lines = [ln for ln in lf.decode("utf-8").splitlines() if ln]
    assert len(lines) == epochs
    parsed = [json.loads(ln) for ln in lines]
    bs = [float(r["sum_brier"]) for r in parsed]
    q = max(1, epochs // 4)
    assert norm_sha == expected["trace_sha256"]
    assert abs(sum(bs[-q:]) / q - float(expected["lq_sum_brier"])) < 1e-12
    assert abs(bs[-1] - float(expected["end_sum_brier"])) < 1e-12
    if "meta_loss" in expected:
        mls = [float(r["meta_loss"]) for r in parsed]
        assert abs(sum(mls) / epochs - float(expected["meta_loss"])) < 1e-12
    return {"passed": True, "epochs": epochs, "normalized_lf_sha256": norm_sha}


def _conf_worker(args: tuple[int, str, bool]) -> dict[str, object]:
    seed, out_dir_s, write_traces = args
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    out_dir = Path(out_dir_s)
    pop = load_population_table()
    bundle = train_c6_seed(seed, pop)
    np.savez(
        out_dir / f"acquired_{seed}.npz",
        cog_bits=bundle["cog_bits"].numpy(),
        eval_bits=bundle["eval_bits"].numpy(),
        r21_dep=bundle["r21_dep"].numpy(),
        ff_bits=bundle["ff_bits"].numpy(),
        ff_eval_bits=bundle["ff_eval_bits"].numpy(),
        split_bits=bundle["split_bits"].numpy(),
        split_eval_bits=bundle["split_eval_bits"].numpy(),
    )
    res = evaluate_c6_seed(seed, bundle, pop, trace_dir=out_dir if write_traces else None)
    return {"development": bundle["meta"], **res}


def confirmatory(output: Path) -> None:
    freeze = require_freeze()
    output.mkdir(parents=True, exist_ok=False)
    save_json(output / "manifest.json", {
        "kind": KIND, "stage": "confirmatory",
        "head": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
        "freeze_sha256": digest(ROOT / FREEZE),
        "source_hashes": freeze["source_hashes"],
        "python": platform.python_version(), "torch": torch.__version__, "numpy": np.__version__,
        "workers": WORKERS, "device": "cpu",
        "seeds": list(CONFIRMATORY_SEEDS),
        "audit_trace_seeds": list(AUDIT_SEEDS),
    })
    tasks = [(sd, str(output), sd in AUDIT_SEEDS) for sd in CONFIRMATORY_SEEDS]
    with mp.get_context("spawn").Pool(WORKERS) as pool:
        rows = sorted(pool.map(_conf_worker, tasks), key=lambda x: int(x["seed"]))
    for r in rows:
        save_json(output / f"seed_{r['seed']}.json", r)

    def _med(fn): return statistics.median(fn(r) for r in rows)
    def _cnt(fn): return sum(1 for r in rows if fn(r))
    def _bp(k, n=32): return sum(math.comb(n, i) for i in range(k, n + 1)) / (2 ** n)

    matrix = {
        "D_RPT_feedforward": {
            "init_brier_base_med": _med(lambda r: r["init_briers"]["base_rnn"]),
            "init_brier_ff_med": _med(lambda r: r["init_briers"]["d_rpt_ff"]),
            "o3_lq_base_med": _med(lambda r: r["arms"]["base_o3"]["lq_sum_brier"]),
            "o3_lq_ff_med": _med(lambda r: r["arms"]["d_rpt_o3"]["lq_sum_brier"]),
            "n4_ml_base_med": _med(lambda r: r["arms"]["base_n4"]["meta_loss"]),
            "n4_ml_ff_med": _med(lambda r: r["arms"]["d_rpt_n4"]["meta_loss"]),
            "rnn_beats_ff_init_count": _cnt(lambda r: r["init_briers"]["base_rnn"] < r["init_briers"]["d_rpt_ff"]),
            "rnn_beats_ff_o3_count": _cnt(lambda r: r["arms"]["base_o3"]["lq_sum_brier"] < r["arms"]["d_rpt_o3"]["lq_sum_brier"]),
        },
        "D_GWT_split_channels": {
            "init_brier_base_med": _med(lambda r: r["init_briers"]["base_rnn"]),
            "init_brier_split_med": _med(lambda r: r["init_briers"]["d_gwt_split"]),
            "o3_lq_base_med": _med(lambda r: r["arms"]["base_o3"]["lq_sum_brier"]),
            "o3_lq_split_med": _med(lambda r: r["arms"]["d_gwt_o3"]["lq_sum_brier"]),
            "n4_ml_base_med": _med(lambda r: r["arms"]["base_n4"]["meta_loss"]),
            "n4_ml_split_med": _med(lambda r: r["arms"]["d_gwt_n4"]["meta_loss"]),
            "shared_beats_split_init_count": _cnt(lambda r: r["init_briers"]["base_rnn"] < r["init_briers"]["d_gwt_split"]),
            "shared_beats_split_o3_count": _cnt(lambda r: r["arms"]["base_o3"]["lq_sum_brier"] < r["arms"]["d_gwt_o3"]["lq_sum_brier"]),
        },
        "D_HOT_AST_eval_decoupling": {
            "o3_preserved_under_e_lesion_dbrier_max": max(r["i4_base"]["i4a_dbrier"] for r in rows),
            "n4_ml_base_med": _med(lambda r: r["arms"]["base_n4"]["meta_loss"]),
            "n4_ml_elesion_med": _med(lambda r: r["arms"]["d_hot_elesion_n4"]["meta_loss"]),
            "n4_ml_foc_med": _med(lambda r: r["arms"]["d_hot_foc_n4"]["meta_loss"]),
            "n4_lq_base_med": _med(lambda r: r["arms"]["base_n4"]["lq_sum_brier"]),
            "n4_lq_elesion_med": _med(lambda r: r["arms"]["d_hot_elesion_n4"]["lq_sum_brier"]),
            "n4_lq_foc_med": _med(lambda r: r["arms"]["d_hot_foc_n4"]["lq_sum_brier"]),
            "base_beats_elesion_ml_count": _cnt(lambda r: r["arms"]["base_n4"]["meta_loss"] < r["arms"]["d_hot_elesion_n4"]["meta_loss"]),
            "base_beats_foc_ml_count": _cnt(lambda r: r["arms"]["base_n4"]["meta_loss"] < r["arms"]["d_hot_foc_n4"]["meta_loss"]),
            "i4c_auroc_base_med": _med(lambda r: r["i4_base"]["i4c_cog_damage_auroc"]),
            "i4c_auroc_elesion_med": _med(lambda r: r["i4_base"]["i4c_e_lesion_auroc"]),
        },
        "D_PP_binary_gating": {
            "o3_lq_base_med": _med(lambda r: r["arms"]["base_o3"]["lq_sum_brier"]),
            "o3_lq_binary_med": _med(lambda r: r["arms"]["d_pp_binary_o3"]["lq_sum_brier"]),
            "cog_intact_base_med": _med(lambda r: r["arms"]["base_o3"]["cog_intact"]),
            "cog_intact_binary_med": _med(lambda r: r["arms"]["d_pp_binary_o3"]["cog_intact"]),
            "graded_beats_binary_count": _cnt(lambda r: r["arms"]["base_o3"]["lq_sum_brier"] < r["arms"]["d_pp_binary_o3"]["lq_sum_brier"]),
            "graded_beats_binary_p": _bp(_cnt(lambda r: r["arms"]["base_o3"]["lq_sum_brier"] < r["arms"]["d_pp_binary_o3"]["lq_sum_brier"])),
        },
        "D_IIT_partitioned_banks": {
            "normal_o3_lq_base_med": _med(lambda r: r["arms"]["base_o3"]["lq_sum_brier"]),
            "normal_o3_lq_iit_med": _med(lambda r: r["arms"]["d_iit_o3"]["lq_sum_brier"]),
            "b0_rcut_bank1_intact_unified_med": _med(lambda r: r["arms"]["base_b0_rcut"]["bank1_cog_intact"]),
            "b0_rcut_bank1_intact_partitioned_med": _med(lambda r: r["arms"]["d_iit_b0_rcut"]["bank1_cog_intact"]),
            "b0_rcut_lq_unified_med": _med(lambda r: r["arms"]["base_b0_rcut"]["lq_sum_brier"]),
            "b0_rcut_lq_partitioned_med": _med(lambda r: r["arms"]["d_iit_b0_rcut"]["lq_sum_brier"]),
            "unified_shows_cross_bank_cascade_count": _cnt(
                lambda r: r["arms"]["d_iit_b0_rcut"]["bank1_cog_intact"] - r["arms"]["base_b0_rcut"]["bank1_cog_intact"] >= 0.15
            ),
        },
    }
    vg = {
        "G1_deletion_control": all(r["deletion_control"]["zero_state_stays_zero"] for r in rows),
        "G2_baseline_init_ceiling": matrix["D_RPT_feedforward"]["init_brier_base_med"] <= 0.62,
        "G3_baseline_o3_healthy": matrix["D_RPT_feedforward"]["o3_lq_base_med"] <= 0.65,
        "G4_baseline_n4_onset_auroc": _med(lambda r: r["base_passive_incipient_auroc"]) >= 0.85,
    }
    summary = {
        "seeds_total": len(rows),
        "validity_gates": vg,
        "median_base_passive_incipient_auroc": _med(lambda r: r["base_passive_incipient_auroc"]),
        "theory_divergence_matrix": matrix,
        "consciousness_score_computed": False,
        "verdict": "MATRIX_COMPLETE_VALID_AND_REPLAYED" if all(vg.values()) else "INVALID_VALIDITY_GATE_FAILED",
    }
    save_json(output / "summary.json", summary)
    print(json.dumps(summary, indent=2))


def audit_and_replay(conf_dir: Path) -> None:
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    pop = load_population_table()
    audited = 0
    replayed = 0
    for sd in AUDIT_SEEDS:
        rec = json.loads((conf_dir / f"seed_{sd}.json").read_text(encoding="utf-8"))
        ep = int(rec["epochs"])
        for key in AUDIT_KEYS:
            audit_c6_trace(conf_dir / f"trace_c6_{sd}_{key}.jsonl", rec["arms"][key], ep)
            audited += 1
        npz = np.load(conf_dir / f"acquired_{sd}.npz")
        bundle = {k: torch.from_numpy(npz[k]) for k in npz.files}
        rep = evaluate_c6_seed(sd, bundle, pop)
        for key in AUDIT_KEYS:
            assert rep["arms"][key]["trace_sha256"] == rec["arms"][key]["trace_sha256"]
            assert abs(rep["arms"][key]["lq_sum_brier"] - rec["arms"][key]["lq_sum_brier"]) < 1e-12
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
    pc = sub.add_parser("confirmatory")
    pc.add_argument("output", type=Path)
    pa = sub.add_parser("audit_replay")
    pa.add_argument("conf_dir", type=Path)
    args = ap.parse_args()
    if args.cmd == "confirmatory":
        confirmatory(args.output)
    else:
        audit_and_replay(args.conf_dir)


if __name__ == "__main__":
    main()
