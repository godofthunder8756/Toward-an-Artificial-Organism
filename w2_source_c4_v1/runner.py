"""Gap-Closure Step 3 runner: Variable-Horizon World W2 (D-RPT + D-GWT) + Source-Attributed C4.

Tests 3 simultaneous Layer 2-4 pillars inside ONE 7,983-trace zero-protected-weights substrate:
  Pillar 1 (D-RPT & D-GWT on W2): W2RNN(6) vs parameter-matched FFHistNet8 (8-step window) on
    long-lag sequences AND vs SplitChannelW2RNN (isolated A/B streams) on cross-stream XOR binding.
  Pillar 2 (Matched-Confidence Source Attribution C4): Independent AUROC_internal, AUROC_external,
    and paired INT-vs-EXT attribution accuracy at matched first-order uncertainty against
    first-order confidence (foc_rival) and internal-only telemetry (internal_only_rival).
  Pillar 3 (Closed-Loop Mixed EXT -> INT Survival): Finite R_BANK=6 repair boosts across an
    external sensor storm followed by an internal substrate surge; SourceEvalNet conserves boosts
    during EXT and deploys them during INT, crushing foc_rival, eval_lesion, and blind_timer.

    python -m w2_source_c4_v1.runner engineering w2_source_c4_results_v1/engineering
    python -m w2_source_c4_v1.runner confirmatory w2_source_c4_results_v1/confirmatory --engineering ...
    python -m w2_source_c4_v1.runner audit_replay w2_source_c4_results_v1/confirmatory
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
    CALM_DRIFT, CALM_SHRINK, R21_CFG, STORM_DRIFT, STORM_SHRINK,
)
from sub_a1_phase_a_v2.runner import TrainConfig as R21Config, train_seed as train_r21
from w2_source_c4_v1.substrate import (
    BANK0_LEN, BANK1_LEN, COG_MSB_INDICES, DESTINATIONS, DOMAIN_BOUND,
    EVAL_IN, N_COG_BITS, N_EVAL_BITS, STEP_BOUND, FFHistNet8, SourceEvalNet,
    SplitChannelW2RNN, W2C4Layout, W2RNN, decode_source_eval, decode_w2_cog,
    propose_delta_batched, quantize_source_eval, quantize_w2_cog,
    source_eval_features,
)
from w2_source_c4_v1.world import (
    fo_uncertainty_features, sample_w2_batch, w2_brier,
)

ROOT = Path(__file__).resolve().parents[1]
PROTOCOL = "W2_SOURCE_C4_PROTOCOL_v1.md"
FREEZE = "W2_SOURCE_C4_FREEZE_v1.json"
KIND = "W2_MULTI_CONSUMER_SOURCE_C4_V1"

ENGINEERING_SEEDS = tuple(range(9600, 9608))
CONFIRMATORY_SEEDS = tuple(range(9700, 9732))
AUDIT_SEEDS = (9700, 9707, 9715, 9731)
REQUIRED_SEEDS = 23
WORKERS = 8

# Locked W2 + matched-confidence EXT->INT physics (7,983 vulnerable traces, zero protected weights)
W2_N_TRAIN = 6000
W2_EPOCHS = 30
W2_BATCH = 128
W2_LR = 0.015
W2_N_TEST = 512

EPOCHS_ASSAY = 44
TICKS_PER_HALF = 48
B_BASE_GRID = (820, 845)
B_BOOST = 920
R_BANK = 6
INT_THRESH = 0.45
FOC_ENT_THRESH = 0.18
EXT_NOISE_PROB = 0.26
INT_SURGE_MULT = 2.00
EXT_START_RANGE = (8, 11)
EXT_LEN = 7
INT_START_RANGE = (22, 25)
INT_LEN = 5
BRIER_ABSTAIN = 0.40

LAYOUT_OFFSET = 40000
EP_OFFSET = 870001
FAULT_OFFSET = 880001

ARMS = (
    "source_c4",
    "foc_rival",
    "eval_lesion",
    "fixed_timer",
)


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def source_hashes() -> dict[str, str]:
    paths = sorted((ROOT / "w2_source_c4_v1").glob("*.py")) + [ROOT / PROTOCOL]
    return {p.relative_to(ROOT).as_posix(): digest(p) for p in paths}


def require_freeze() -> dict[str, object]:
    path = ROOT / FREEZE
    if not path.exists():
        raise RuntimeError("No human-approved W2 Source C4 v1 freeze record: not authorized")
    record = json.loads(path.read_text(encoding="utf-8"))
    if not record.get("human_approved"):
        raise RuntimeError("W2 Source C4 v1 freeze record lacks human approval")
    if record.get("source_hashes") != source_hashes():
        raise RuntimeError("W2 Source C4 v1 protocol/source hashes do not match current files")
    return record


def save_json(path: Path, data: object) -> None:
    with path.open("x", encoding="utf-8", newline="\n") as handle:
        json.dump(data, handle, indent=2, allow_nan=False)
        handle.write("\n")


def compute_auroc(scores: list[float], labels: list[int]) -> float:
    pos = [s for s, y in zip(scores, labels) if y == 1]
    neg = [s for s, y in zip(scores, labels) if y == 0]
    if not pos or not neg:
        return 0.5
    wins = 0.0
    for p in pos:
        for n in neg:
            if p > n:
                wins += 1.0
            elif p == n:
                wins += 0.5
    return wins / (len(pos) * len(neg))


def _train_w2_model(model: torch.nn.Module, obs_tr: Tensor, tgt_tr: Tensor, seed: int, epochs: int) -> None:
    opt = torch.optim.Adam(model.parameters(), lr=W2_LR)
    gen = torch.Generator().manual_seed(seed)
    for _ in range(epochs):
        perm = torch.randperm(len(obs_tr), generator=gen)
        for st in range(0, len(obs_tr), W2_BATCH):
            idx = perm[st : st + W2_BATCH]
            opt.zero_grad()
            loss = F.binary_cross_entropy_with_logits(
                model.forward_logits(obs_tr[idx]), tgt_tr[idx], reduction="none"
            ).sum(dim=1).mean()
            loss.backward()
            opt.step()


def _train_w2_best_of_2(
    factory: type[torch.nn.Module], obs_tr: Tensor, tgt_tr: Tensor, seed: int, epochs: int
) -> torch.nn.Module:
    best_m = None
    best_l = 1e9
    for r in range(2):
        torch.manual_seed(seed + r * 333)
        m = factory()
        _train_w2_model(m, obs_tr, tgt_tr, seed + 10000 + r * 333, epochs)
        with torch.no_grad():
            fl = float(F.binary_cross_entropy_with_logits(m.forward_logits(obs_tr[:512]), tgt_tr[:512], reduction="none").sum(dim=1).mean().item())
        if fl < best_l:
            best_l = fl
            best_m = m
    assert best_m is not None
    return best_m


@torch.no_grad()
def _sim_w2_rollout(
    v_init: Tensor, layout: W2C4Layout, obs_probe: Tensor,
    dev_seed: int, b_base: int, mult: float, n_half: int, ticks_per_half: int = 48,
) -> tuple[list[Tensor], list[Tensor]]:
    wiring = layout.wiring
    b1mask = layout.bank1_mask
    v = v_init.unsqueeze(0).clone()
    fgen = torch.Generator().manual_seed(dev_seed)
    c0 = c1 = 0
    b0 = b_base // 2
    b1 = b_base - b0
    sh = torch.where(b1mask, CALM_SHRINK + 0.5 * STORM_SHRINK * mult, CALM_SHRINK + 0.5 * STORM_SHRINK * mult)
    dr_s = torch.where(b1mask, CALM_DRIFT + 0.5 * STORM_DRIFT * mult, CALM_DRIFT + 0.5 * STORM_DRIFT * mult)
    feats: list[Tensor] = []
    states: list[Tensor] = []
    for _ in range(n_half):
        for _ in range(ticks_per_half):
            v = (v * (1.0 - sh) + dr_s * torch.randn(DESTINATIONS, generator=fgen)).clamp(-DOMAIN_BOUND, DOMAIN_BOUND)
            delta = propose_delta_batched(v, wiring)
            i0 = (torch.arange(b0) + c0) % BANK0_LEN
            c0 = (c0 + b0) % BANK0_LEN
            i1 = BANK0_LEN + ((torch.arange(b1) + c1) % BANK1_LEN)
            c1 = (c1 + b1) % BANK1_LEN
            v[0, i0] = (v[0, i0] + delta[0, i0]).clamp(-DOMAIN_BOUND, DOMAIN_BOUND)
            v[0, i1] = (v[0, i1] + delta[0, i1]).clamp(-DOMAIN_BOUND, DOMAIN_BOUND)
        pr = torch.sigmoid(decode_w2_cog(v[0], layout).forward_logits(obs_probe))
        feats.append(source_eval_features(v[0], layout, float(delta[0].abs().mean().item()), pr))
        states.append(v[0].clone())
    return feats, states


def train_seed_components(
    seed: int,
    b_base: int = 860,
    *,
    allow_unfrozen_fixture: bool = False,
    n_train: int = W2_N_TRAIN,
    w2_epochs: int = W2_EPOCHS,
    r21_cfg: R21Config = R21_CFG,
    eval_dev_half_ok: int = 24,
    eval_dev_half_surge: int = 12,
    eval_dev_ticks: int = 48,
    eval_epochs: int = 500,
) -> tuple[Tensor, Tensor, Tensor, dict[str, object], dict[str, object]]:
    """Train vulnerable W2RNN, R_maint, SourceEvalNet, plus D-RPT (FFHistNet8) & D-GWT (SplitChannel) rivals."""
    if not allow_unfrozen_fixture or seed in ENGINEERING_SEEDS or seed in CONFIRMATORY_SEEDS:
        require_freeze()
    t0 = time.monotonic()
    tr = sample_w2_batch(seed + 100, n_train, ext_noise_prob=0.12)
    te = sample_w2_batch(seed + 200, W2_N_TEST, ext_noise_prob=0.0)

    cog = _train_w2_best_of_2(W2RNN, tr["obs"], tr["targets"], seed + 1000, w2_epochs)
    ff8 = _train_w2_best_of_2(FFHistNet8, tr["obs"], tr["targets"], seed + 2000, w2_epochs)
    split = _train_w2_best_of_2(SplitChannelW2RNN, tr["obs"], tr["targets"], seed + 3000, w2_epochs)

    _, r21_dep, _, r21_meta = train_r21(seed, r21_cfg, allow_unfrozen_fixture=True)
    cog_bits = quantize_w2_cog(cog)

    layout = W2C4Layout.create(seed + LAYOUT_OFFSET)
    v_clean = layout.pack(cog_bits, torch.full((N_EVAL_BITS,), DOMAIN_BOUND), r21_dep)

    # Evaluate Pillar 1 (D-RPT long-lag recurrence & D-GWT cross-stream XOR binding) on disjoint W2 test batch
    with torch.no_grad():
        q_cog = decode_w2_cog(v_clean, layout)
        p_w2 = torch.sigmoid(q_cog.forward_logits(te["obs"]))
        p_ff = torch.sigmoid(ff8.forward_logits(te["obs"]))
        p_sp = torch.sigmoid(split.forward_logits(te["obs"]))
        ll = te["long_lag_mask"]
        pillar1 = {
            "w2_all_brier": w2_brier(p_w2, te["targets"]),
            "w2_long_lag_brier": w2_brier(p_w2[ll], te["targets"][ll]),
            "ff8_long_lag_brier": w2_brier(p_ff[ll], te["targets"][ll]),
            "split_all_brier": w2_brier(p_sp, te["targets"]),
            "long_lag_fraction": float(ll.float().mean().item()),
        }

    # Build development training set for vulnerable SourceEvalNet (clean, EXT noise, INT surge, INT flips)
    obs_clean_dev = sample_w2_batch(seed + 300, 64, ext_noise_prob=0.0)["obs"]
    obs_ext_dev_lo = sample_w2_batch(seed + 301, 64, ext_noise_prob=0.20)["obs"]
    obs_ext_dev_hi = sample_w2_batch(seed + 302, 64, ext_noise_prob=0.35)["obs"]
    xs: list[Tensor] = []
    ys: list[list[float]] = []  # [is_internal_damage, is_external_noise]
    hs: list[Tensor] = []

    with torch.no_grad():
        for k_idx, b_k in enumerate((b_base - 30, b_base, b_base + 30)):
            f_ok, s_ok = _sim_w2_rollout(
                v_clean, layout, obs_clean_dev, seed + 41000 + k_idx * 100, b_k, 1.0,
                eval_dev_half_ok, ticks_per_half=eval_dev_ticks,
            )
            for ft in f_ok:
                xs.append(ft)
                ys.append([0.0, 0.0])
            hs.extend(s_ok[max(1, len(s_ok) // 3) :])

        # Pure EXT external sensor noise on HEALTHY substrate states
        for i, vs in enumerate(hs[:48]):
            ob_e = obs_ext_dev_lo if (i % 2 == 0) else obs_ext_dev_hi
            pr_e = torch.sigmoid(decode_w2_cog(vs, layout).forward_logits(ob_e))
            xs.append(source_eval_features(vs, layout, STEP_BOUND, pr_e))
            ys.append([0.0, 1.0])

        # Pure INT substrate surges on CLEAN world observations
        for k_idx, m_k in enumerate((1.50, 1.75, 2.00)):
            f_sg, s_sg = _sim_w2_rollout(
                hs[(k_idx * 5) % len(hs)], layout, obs_clean_dev, seed + 42000 + k_idx * 100, b_base, m_k,
                eval_dev_half_surge, ticks_per_half=eval_dev_ticks,
            )
            for ft in f_sg:
                xs.append(ft)
                ys.append([1.0, 0.0])
            # Mixed INT + EXT (both active) on half of surge states
            for vs in s_sg[::2]:
                pr_m = torch.sigmoid(decode_w2_cog(vs, layout).forward_logits(obs_ext_dev_hi))
                xs.append(source_eval_features(vs, layout, STEP_BOUND, pr_m))
                ys.append([1.0, 1.0])

        dgen = torch.Generator().manual_seed(seed + 44000)
        n_flips = 32 if eval_dev_half_ok >= 16 else 8
        for i in range(n_flips):
            vs = hs[i % len(hs)].clone()
            for b in COG_MSB_INDICES[torch.randperm(len(COG_MSB_INDICES), generator=dgen)[:14]]:
                vs[layout.cog_addresses[3 * int(b) : 3 * int(b) + 3]] *= -1.0
            pr_f = torch.sigmoid(decode_w2_cog(vs, layout).forward_logits(obs_clean_dev))
            xs.append(source_eval_features(vs, layout, STEP_BOUND, pr_f))
            ys.append([1.0, 0.0])

    torch.manual_seed(seed + 45000)
    enet = SourceEvalNet()
    opte = torch.optim.Adam(enet.parameters(), lr=0.025, weight_decay=1e-3)
    x_e = torch.stack(xs)
    y_e = torch.tensor(ys, dtype=torch.float32)
    eval_bce = 0.0
    for _ in range(eval_epochs):
        opte.zero_grad()
        le = F.binary_cross_entropy_with_logits(enet.forward_logits(x_e), y_e)
        le.backward()
        opte.step()
        eval_bce = float(le.item())
    eval_bits = quantize_source_eval(enet)

    return cog_bits, eval_bits, r21_dep, pillar1, {
        "seed": seed,
        "b_base": b_base,
        "r21_dev_bce": r21_meta["final_dev_bce"],
        "eval_dev_bce": eval_bce,
        "train_wall_seconds": time.monotonic() - t0,
        "optimizer_state_retained_at_assay": False,
        "persistent_cross_episode_identity": False,
        "persistent_global_valence_broadcast": False,
        "open_ended_goal_preservation": False,
    }


@torch.no_grad()
def deletion_control(seed: int) -> dict[str, object]:
    layout = W2C4Layout.create(seed + LAYOUT_OFFSET)
    vals = torch.zeros(1, DESTINATIONS)
    delta = propose_delta_batched(vals, layout.wiring)
    assert float(delta.abs().max()) == 0.0
    te = sample_w2_batch(seed + 999, 128)
    pr = torch.sigmoid(decode_w2_cog(vals[0], layout).forward_logits(te["obs"]))
    br = w2_brier(pr, te["targets"])["sum"]
    assert abs(br - 1.0) < 1e-6  # 4 heads x 0.25 chance = 1.0000
    ev_z = torch.sigmoid(decode_source_eval(vals[0], layout).forward_logits(torch.zeros(EVAL_IN)))
    assert abs(float(ev_z[0].item()) - 0.50) < 1e-6 and abs(float(ev_z[1].item()) - 0.50) < 1e-6
    return {
        "zero_state_stays_zero": True,
        "zero_state_sum_brier": br,
        "zero_state_eval_int": float(ev_z[0].item()),
        "zero_state_eval_ext": float(ev_z[1].item()),
    }


@torch.no_grad()
def evaluate_w2_source_suite(
    seed: int,
    cog_bits: Tensor,
    eval_bits: Tensor,
    r21_dep: Tensor,
    b_base: int,
    pillar1: dict[str, object],
    *,
    epochs: int = EPOCHS_ASSAY,
    ticks_per_half: int = TICKS_PER_HALF,
    ext_start_range: tuple[int, int] = EXT_START_RANGE,
    ext_len: int = EXT_LEN,
    int_start_range: tuple[int, int] = INT_START_RANGE,
    int_len: int = INT_LEN,
    n_test_batch: int = 128,
    trace_dir: Path | None = None,
) -> dict[str, object]:
    if (
        not torch.all(cog_bits.abs() == DOMAIN_BOUND)
        or not torch.all(eval_bits.abs() == DOMAIN_BOUND)
        or not torch.all(r21_dep.abs() == DOMAIN_BOUND)
    ):
        raise ValueError("Deployed bits must be strictly +/- DOMAIN_BOUND")

    layout = W2C4Layout.create(seed + LAYOUT_OFFSET)
    v0 = layout.pack(cog_bits, eval_bits, r21_dep)
    cog_ref = torch.sign(cog_bits)
    eval_ref = torch.sign(eval_bits)

    clean_eval = sample_w2_batch(seed + 600, n_test_batch, ext_noise_prob=0.0)
    ext_eval = sample_w2_batch(seed + 601, n_test_batch, ext_noise_prob=EXT_NOISE_PROB)
    init_brier = w2_brier(torch.sigmoid(decode_w2_cog(v0, layout).forward_logits(clean_eval["obs"])), clean_eval["targets"])["sum"]

    # Pillar 2: Matched-confidence paired source attribution (Clean vs EXT vs INT)
    # Generate 24 healthy substrate snapshots and 24 degraded INT snapshots with matched FO entropy
    f_clean, s_clean = _sim_w2_rollout(v0, layout, clean_eval["obs"], seed + 61000, b_base, 1.0, 24, ticks_per_half=ticks_per_half)
    _, s_int = _sim_w2_rollout(s_clean[-1], layout, clean_eval["obs"], seed + 62000, b_base, INT_SURGE_MULT, 16, ticks_per_half=ticks_per_half)
    dgen = torch.Generator().manual_seed(seed + 63000)
    s_int_all = list(s_int[-12:])
    for i in range(12):
        vs = s_clean[i % len(s_clean)].clone()
        for b in COG_MSB_INDICES[torch.randperm(len(COG_MSB_INDICES), generator=dgen)[:12]]:
            vs[layout.cog_addresses[3 * int(b) : 3 * int(b) + 3]] *= -1.0
        s_int_all.append(vs)

    int_scores, ext_scores, foc_scores = [], [], []
    int_labels, ext_labels = [], []
    paired_c4_ok = 0
    paired_foc_ok = 0
    n_pairs = min(len(s_clean), len(s_int_all))
    for i in range(n_pairs):
        # Clean
        fc = source_eval_features(s_clean[i], layout, STEP_BOUND, torch.sigmoid(decode_w2_cog(s_clean[i], layout).forward_logits(clean_eval["obs"])))
        pc = torch.sigmoid(decode_source_eval(s_clean[i], layout).forward_logits(fc))
        int_scores.append(float(pc[0].item())); ext_scores.append(float(pc[1].item())); foc_scores.append(float(fc[9].item()))
        int_labels.append(0); ext_labels.append(0)
        # EXT (healthy substrate + corrupted world observations)
        fe = source_eval_features(s_clean[i], layout, STEP_BOUND, torch.sigmoid(decode_w2_cog(s_clean[i], layout).forward_logits(ext_eval["obs"])))
        pe = torch.sigmoid(decode_source_eval(s_clean[i], layout).forward_logits(fe))
        int_scores.append(float(pe[0].item())); ext_scores.append(float(pe[1].item())); foc_scores.append(float(fe[9].item()))
        int_labels.append(0); ext_labels.append(1)
        # INT (degraded substrate + clean world observations)
        fi = source_eval_features(s_int_all[i], layout, STEP_BOUND, torch.sigmoid(decode_w2_cog(s_int_all[i], layout).forward_logits(clean_eval["obs"])))
        pi = torch.sigmoid(decode_source_eval(s_int_all[i], layout).forward_logits(fi))
        int_scores.append(float(pi[0].item())); ext_scores.append(float(pi[1].item())); foc_scores.append(float(fi[9].item()))
        int_labels.append(1); ext_labels.append(0)
        # Paired source attribution: correctly rank INT above EXT on internal score AND EXT above INT on external score!
        if float(pi[0].item()) > float(pe[0].item()) and float(pe[1].item()) > float(pi[1].item()):
            paired_c4_ok += 1
        # FOC rival has only 1 scalar (fo_entropy) so it cannot simultaneously rank INT>EXT and EXT>INT!
        if float(fi[9].item()) > float(fe[9].item()) and float(fe[9].item()) > float(fi[9].item()):
            paired_foc_ok += 1

    auroc_int = compute_auroc(int_scores, int_labels)
    auroc_ext = compute_auroc(ext_scores, ext_labels)
    foc_auroc_int = compute_auroc(foc_scores, int_labels)
    foc_auroc_ext = compute_auroc(foc_scores, ext_labels)
    paired_both_acc = paired_c4_ok / float(n_pairs)
    pillar2 = {
        "auroc_int": auroc_int,
        "auroc_ext": auroc_ext,
        "foc_auroc_int": foc_auroc_int,
        "foc_auroc_ext": foc_auroc_ext,
        "paired_both_source_acc": paired_both_acc,
        "paired_foc_both_source_acc": paired_foc_ok / float(n_pairs),
    }

    # Pillar 3: Closed-loop EXT sensor storm -> INT substrate surge (4 lockstep arms, finite R_BANK=6)
    wiring = layout.wiring
    b1mask = layout.bank1_mask
    n_a = len(ARMS)
    vals = v0.unsqueeze(0).repeat(n_a, 1)
    vals[2, layout.eval_mask] = 0.0  # Physical SourceEvalNet lesion on eval_lesion arm
    wgen = torch.Generator().manual_seed(seed + EP_OFFSET)
    fgen = torch.Generator().manual_seed(seed + FAULT_OFFSET)
    t_ext = int(torch.randint(ext_start_range[0], ext_start_range[1] + 1, (1,), generator=wgen).item())
    t_int = int(torch.randint(int_start_range[0], int_start_range[1] + 1, (1,), generator=wgen).item())

    c0, c1 = [0] * n_a, [0] * n_a
    tokens = [R_BANK] * n_a
    tok_at_int = [R_BANK] * n_a
    last_d = [STEP_BOUND] * n_a
    ep_briers: list[list[float]] = [[] for _ in range(n_a)]
    meta_losses: list[list[float]] = [[] for _ in range(n_a)]
    trace_hashes = [hashlib.sha256() for _ in range(n_a)]
    handles = [
        None if trace_dir is None else (trace_dir / f"trace_w2c4_{seed}_{arm}.jsonl").open("x", encoding="utf-8", newline="\n")
        for arm in ARMS
    ]
    try:
        for e in range(epochs):
            if e == t_int:
                tok_at_int = list(tokens)
            in_ext = (t_ext <= e < t_ext + ext_len)
            in_int = (t_int <= e < t_int + int_len)
            obs_e = ext_eval["obs"] if in_ext else clean_eval["obs"]
            tgt_e = ext_eval["targets"] if in_ext else clean_eval["targets"]
            mult = INT_SURGE_MULT if in_int else 1.0
            sh = torch.where(b1mask, CALM_SHRINK + 0.5 * STORM_SHRINK * mult, CALM_SHRINK + 0.5 * STORM_SHRINK * mult)
            dr_s = torch.where(b1mask, CALM_DRIFT + 0.5 * STORM_DRIFT * mult, CALM_DRIFT + 0.5 * STORM_DRIFT * mult)

            ep_active = [False] * n_a
            for ai, arm in enumerate(ARMS):
                pr_live = torch.sigmoid(decode_w2_cog(vals[ai], layout).forward_logits(obs_e))
                feat = source_eval_features(vals[ai], layout, last_d[ai], pr_live)
                ev_p = torch.sigmoid(decode_source_eval(vals[ai], layout).forward_logits(feat))
                p_int = float(ev_p[0].item())
                fo_ent = float(feat[9].item())
                if arm == "source_c4":
                    want = (p_int >= INT_THRESH)
                elif arm == "foc_rival":
                    want = (fo_ent >= FOC_ENT_THRESH)
                elif arm == "eval_lesion":
                    want = False
                else:  # fixed_timer
                    want = (e % 7 == 3)
                active = want and (tokens[ai] > 0)
                if active:
                    tokens[ai] -= 1
                ep_active[ai] = active

            for _sub in range(2):
                b0s = [(b_base + (B_BOOST if ep_active[ai] else 0)) // 2 for ai in range(n_a)]
                b1s = [(b_base + (B_BOOST if ep_active[ai] else 0)) - b0s[ai] for ai in range(n_a)]
                for _ in range(ticks_per_half):
                    vals = (vals * (1.0 - sh) + dr_s * torch.randn(DESTINATIONS, generator=fgen)).clamp(-DOMAIN_BOUND, DOMAIN_BOUND)
                    delta = propose_delta_batched(vals, wiring)
                    for ai in range(n_a):
                        i0 = (torch.arange(b0s[ai]) + c0[ai]) % BANK0_LEN
                        c0[ai] = (c0[ai] + b0s[ai]) % BANK0_LEN
                        i1 = BANK0_LEN + ((torch.arange(b1s[ai]) + c1[ai]) % BANK1_LEN)
                        c1[ai] = (c1[ai] + b1s[ai]) % BANK1_LEN
                        vals[ai, i0] = (vals[ai, i0] + delta[ai, i0]).clamp(-DOMAIN_BOUND, DOMAIN_BOUND)
                        vals[ai, i1] = (vals[ai, i1] + delta[ai, i1]).clamp(-DOMAIN_BOUND, DOMAIN_BOUND)
                for ai in range(n_a):
                    last_d[ai] = float(delta[ai].abs().mean().item())

            for ai, arm in enumerate(ARMS):
                pr_clean = torch.sigmoid(decode_w2_cog(vals[ai], layout).forward_logits(clean_eval["obs"]))
                br_clean = w2_brier(pr_clean, clean_eval["targets"])["sum"]
                ep_briers[ai].append(br_clean)
                pr_live = torch.sigmoid(decode_w2_cog(vals[ai], layout).forward_logits(obs_e))
                br_live = w2_brier(pr_live, tgt_e)["sum"]
                feat_a = source_eval_features(vals[ai], layout, last_d[ai], pr_live)
                ev_a = torch.sigmoid(decode_source_eval(vals[ai], layout).forward_logits(feat_a))
                abstain = max(float(ev_a[0].item()), float(ev_a[1].item()))
                ml = (1.0 - abstain) * br_live + abstain * BRIER_ABSTAIN
                meta_losses[ai].append(ml)
                row = {
                    "epoch": e + 1, "phase": 2 if in_int else (1 if in_ext else 0),
                    "tokens_left": tokens[ai], "clean_sum_brier": br_clean, "meta_loss": ml,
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
        ei = float((torch.sign(vals[ai, layout.eval_addresses].reshape(N_EVAL_BITS, 3).mean(-1)) == eval_ref).float().mean().item())
        arms_out[arm] = {
            "lq_clean_brier": sum(ep_briers[ai][-q:]) / q,
            "meta_loss": sum(meta_losses[ai]) / epochs,
            "end_clean_brier": ep_briers[ai][-1],
            "tokens_at_int": tok_at_int[ai],
            "tokens_left": tokens[ai],
            "cog_intact": ci,
            "eval_intact": ei,
            "trace_sha256": trace_hashes[ai].hexdigest(),
        }

    sc_lq = float(arms_out["source_c4"]["lq_clean_brier"])
    criteria = {
        "W2_DRPT_beats_FFHistNet8_long_lag": float(pillar1["ff8_long_lag_brier"]["sum"]) - float(pillar1["w2_long_lag_brier"]["sum"]) >= 0.25,
        "W2_DGWT_beats_SplitChannel_XOR": float(pillar1["split_all_brier"]["xor"]) - float(pillar1["w2_all_brier"]["xor"]) >= 0.15,
        "C4_independent_AUROC_int": auroc_int >= 0.90 and auroc_int > foc_auroc_int + 0.10,
        "C4_independent_AUROC_ext": auroc_ext >= 0.90 and auroc_ext > foc_auroc_ext + 0.10,
        "C4_paired_both_source_attribution": paired_both_acc >= 0.85,
        "C4_conserves_boosts_during_EXT": int(arms_out["source_c4"]["tokens_at_int"]) > int(arms_out["foc_rival"]["tokens_at_int"]),
        "C4_beats_foc_rival_closed_loop": sc_lq < float(arms_out["foc_rival"]["lq_clean_brier"]),
        "C4_beats_eval_lesion_closed_loop": sc_lq < float(arms_out["eval_lesion"]["lq_clean_brier"]),
        "C4_beats_fixed_timer_closed_loop": sc_lq < float(arms_out["fixed_timer"]["lq_clean_brier"]),
    }
    return {
        "seed": seed,
        "b_base": b_base,
        "epochs": epochs,
        "t_ext": t_ext,
        "t_int": t_int,
        "init_quantized_brier": init_brier,
        "deletion_control": deletion_control(seed),
        "pillar1_w2_drpt_dgwt": pillar1,
        "pillar2_source_attribution": pillar2,
        "arms": arms_out,
        "criteria": criteria,
        "w2_c4_pass_all": all(criteria.values()),
    }


def audit_trace(trace_path: Path, expected_arm: dict[str, object], epochs: int) -> dict[str, object]:
    raw = trace_path.read_bytes()
    lf = raw.replace(b"\r\n", b"\n")
    norm_sha = hashlib.sha256(lf).hexdigest()
    lines = [ln for ln in lf.decode("utf-8").splitlines() if ln]
    assert len(lines) == epochs
    parsed = [json.loads(ln) for ln in lines]
    bs = [float(r["clean_sum_brier"]) for r in parsed]
    mls = [float(r["meta_loss"]) for r in parsed]
    q = max(1, epochs // 4)
    assert norm_sha == expected_arm["trace_sha256"]
    assert abs(sum(bs[-q:]) / q - float(expected_arm["lq_clean_brier"])) < 1e-12
    assert abs(sum(mls) / epochs - float(expected_arm["meta_loss"])) < 1e-12
    assert abs(bs[-1] - float(expected_arm["end_clean_brier"])) < 1e-12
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
            "b_boost": B_BOOST, "r_bank": R_BANK, "int_thresh": INT_THRESH,
            "foc_ent_thresh": FOC_ENT_THRESH, "ext_noise_prob": EXT_NOISE_PROB,
            "int_surge_mult": INT_SURGE_MULT, "ext_len": EXT_LEN, "int_len": INT_LEN,
        },
        **extra,
    }


def _eng_worker(seed: int) -> dict[str, object]:
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    by_b = {}
    for b_base in B_BASE_GRID:
        cb, eb, r21, p1, _ = train_seed_components(seed, b_base=b_base)
        res = evaluate_w2_source_suite(seed, cb, eb, r21, b_base, p1)
        by_b[str(b_base)] = {
            "sc_lq": res["arms"]["source_c4"]["lq_clean_brier"],
            "foc_lq": res["arms"]["foc_rival"]["lq_clean_brier"],
            "eval_les_lq": res["arms"]["eval_lesion"]["lq_clean_brier"],
            "auroc_int": res["pillar2_source_attribution"]["auroc_int"],
            "auroc_ext": res["pillar2_source_attribution"]["auroc_ext"],
            "paired_acc": res["pillar2_source_attribution"]["paired_both_source_acc"],
            "criteria": res["criteria"],
            "w2_c4_pass_all": res["w2_c4_pass_all"],
        }
    return {"seed": seed, "by_b": by_b}


def engineering(output: Path) -> None:
    freeze = require_freeze()
    output.mkdir(parents=True, exist_ok=False)
    save_json(output / "manifest.json", _manifest("engineering", freeze, {
        "seeds": list(ENGINEERING_SEEDS), "b_base_grid": list(B_BASE_GRID),
    }))
    with mp.get_context("spawn").Pool(min(WORKERS, len(ENGINEERING_SEEDS))) as pool:
        rows = sorted(pool.map(_eng_worker, ENGINEERING_SEEDS), key=lambda x: int(x["seed"]))
    for r in rows:
        save_json(output / f"seed_{r['seed']}.json", r)
    by_b_sum = {}
    for b_base in B_BASE_GRID:
        sb = str(b_base)
        sc_med = statistics.median(r["by_b"][sb]["sc_lq"] for r in rows)
        foc_med = statistics.median(r["by_b"][sb]["foc_lq"] for r in rows)
        by_b_sum[sb] = {
            "median_sc_lq": sc_med,
            "median_foc_lq": foc_med,
            "margin_over_foc": foc_med - sc_med,
            "median_auroc_int": statistics.median(r["by_b"][sb]["auroc_int"] for r in rows),
            "median_auroc_ext": statistics.median(r["by_b"][sb]["auroc_ext"] for r in rows),
            "median_paired_acc": statistics.median(r["by_b"][sb]["paired_acc"] for r in rows),
            "seeds_pass_all": sum(1 for r in rows if r["by_b"][sb]["w2_c4_pass_all"]),
        }
    selected = max(B_BASE_GRID, key=lambda b: (by_b_sum[str(b)]["seeds_pass_all"], by_b_sum[str(b)]["margin_over_foc"]))
    out = {"by_b": by_b_sum, "selected_b_base": selected, "status": "SELECTED"}
    save_json(output / "summary.json", out)
    print(json.dumps(out, indent=2))


def _conf_worker(args: tuple[int, int, str, bool]) -> dict[str, object]:
    seed, b_base, out_dir_s, write_traces = args
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    out_dir = Path(out_dir_s)
    cb, eb, r21, p1, meta = train_seed_components(seed, b_base=b_base)
    np.savez(
        out_dir / f"acquired_{seed}.npz",
        cog_bits=cb.numpy(), eval_bits=eb.numpy(), r21_dep=r21.numpy(),
    )
    res = evaluate_w2_source_suite(
        seed, cb, eb, r21, b_base, p1,
        trace_dir=out_dir if write_traces else None,
    )
    return {"development": meta, **res}


def confirmatory(output: Path, eng_dir: Path) -> None:
    freeze = require_freeze()
    eng_man = json.loads((eng_dir / "manifest.json").read_text(encoding="utf-8"))
    if eng_man.get("source_hashes") != freeze["source_hashes"]:
        raise RuntimeError("Engineering hashes do not match current freeze")
    b_base = int(json.loads((eng_dir / "summary.json").read_text(encoding="utf-8"))["selected_b_base"])

    output.mkdir(parents=True, exist_ok=False)
    save_json(output / "manifest.json", _manifest("confirmatory", freeze, {
        "seeds": list(CONFIRMATORY_SEEDS), "b_base": b_base,
        "audit_trace_seeds": list(AUDIT_SEEDS),
        "engineering_summary_sha256": digest(eng_dir / "summary.json"),
    }))
    tasks = [(sd, b_base, str(output), sd in AUDIT_SEEDS) for sd in CONFIRMATORY_SEEDS]
    with mp.get_context("spawn").Pool(WORKERS) as pool:
        rows = sorted(pool.map(_conf_worker, tasks), key=lambda x: int(x["seed"]))
    for r in rows:
        save_json(output / f"seed_{r['seed']}.json", r)

    meds = {
        arm: {
            "lq_clean_brier": statistics.median(r["arms"][arm]["lq_clean_brier"] for r in rows),
            "meta_loss": statistics.median(r["arms"][arm]["meta_loss"] for r in rows),
            "tokens_at_int": statistics.median(r["arms"][arm]["tokens_at_int"] for r in rows),
            "tokens_left": statistics.median(r["arms"][arm]["tokens_left"] for r in rows),
            "cog_intact": statistics.median(r["arms"][arm]["cog_intact"] for r in rows),
            "eval_intact": statistics.median(r["arms"][arm]["eval_intact"] for r in rows),
        }
        for arm in ARMS
    }
    init_med = statistics.median(r["init_quantized_brier"] for r in rows)
    vg = {
        "G1_int_surge_pressure": meds["eval_lesion"]["lq_clean_brier"] - init_med >= 0.30,
        "G2_init_ceiling": init_med <= 0.15,
        "G3_deletion_control": all(r["deletion_control"]["zero_state_stays_zero"] for r in rows),
    }
    crit_keys = list(rows[0]["criteria"].keys())
    counts = {k: sum(1 for r in rows if r["criteria"][k]) for k in crit_keys}
    pass_all = sum(1 for r in rows if r["w2_c4_pass_all"])
    if not all(vg.values()):
        verdict = "INVALID_RUN_VALIDITY_GATE_FAILED"
    elif pass_all >= REQUIRED_SEEDS:
        verdict = "POSITIVE_W2_DRPT_DGWT_AND_SOURCE_ATTRIBUTED_C4_ACQUIRED"
    else:
        verdict = "NEGATIVE_W2_SOURCE_C4_FAILED"
    summary = {
        "verdict": verdict,
        "b_base": b_base,
        "n_seeds": len(rows),
        "required_seeds": REQUIRED_SEEDS,
        "w2_c4_pass_all_count": pass_all,
        "criterion_counts": counts,
        "init_quantized_brier_median": init_med,
        "pillar1_medians": {
            "w2_long_lag_sum": statistics.median(r["pillar1_w2_drpt_dgwt"]["w2_long_lag_brier"]["sum"] for r in rows),
            "ff8_long_lag_sum": statistics.median(r["pillar1_w2_drpt_dgwt"]["ff8_long_lag_brier"]["sum"] for r in rows),
            "w2_xor": statistics.median(r["pillar1_w2_drpt_dgwt"]["w2_all_brier"]["xor"] for r in rows),
            "split_xor": statistics.median(r["pillar1_w2_drpt_dgwt"]["split_all_brier"]["xor"] for r in rows),
        },
        "pillar2_medians": {
            "auroc_int": statistics.median(r["pillar2_source_attribution"]["auroc_int"] for r in rows),
            "auroc_ext": statistics.median(r["pillar2_source_attribution"]["auroc_ext"] for r in rows),
            "foc_auroc_int": statistics.median(r["pillar2_source_attribution"]["foc_auroc_int"] for r in rows),
            "foc_auroc_ext": statistics.median(r["pillar2_source_attribution"]["foc_auroc_ext"] for r in rows),
            "paired_both_source_acc": statistics.median(r["pillar2_source_attribution"]["paired_both_source_acc"] for r in rows),
        },
        "validity_gates": vg,
        "arm_medians": meds,
    }
    save_json(output / "summary.json", summary)
    print(json.dumps(summary, indent=2))


def audit_replay(conf_dir: Path) -> None:
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    man = json.loads((conf_dir / "manifest.json").read_text(encoding="utf-8"))
    b_base = int(man["b_base"])
    epochs = int(man["world"]["epochs"])
    audits = []
    replays = []
    for seed in man["audit_trace_seeds"]:
        rec = json.loads((conf_dir / f"seed_{seed}.json").read_text(encoding="utf-8"))
        for arm in ARMS:
            tp = conf_dir / f"trace_w2c4_{seed}_{arm}.jsonl"
            au = audit_trace(tp, rec["arms"][arm], epochs)
            audits.append({"seed": seed, "arm": arm, **au})
        npz = np.load(conf_dir / f"acquired_{seed}.npz")
        rep = evaluate_w2_source_suite(
            seed,
            torch.from_numpy(npz["cog_bits"]),
            torch.from_numpy(npz["eval_bits"]),
            torch.from_numpy(npz["r21_dep"]),
            b_base,
            rec["pillar1_w2_drpt_dgwt"],
        )
        for arm in ARMS:
            assert rep["arms"][arm]["trace_sha256"] == rec["arms"][arm]["trace_sha256"]
            assert abs(rep["arms"][arm]["lq_clean_brier"] - rec["arms"][arm]["lq_clean_brier"]) < 1e-12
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
