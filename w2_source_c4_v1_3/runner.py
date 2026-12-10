"""Gap-Closure Step 3 v1.3 runner: W2 (D-RPT & D-GWT) + Theorem-Invariant Source-Attributed C4.

Direct prospective measurement remediation of frozen 16/16-replayed w2_source_c4_v1_2:
  1. Uses the exact seesaw-invariant theorem metric over balanced (Clean, EXT, INT):
     any scalar confidence score satisfies 0.5*(foc_int + foc_ext) <= 0.7500 identically;
     requires auroc_int >= 0.90, auroc_ext >= 0.90, AND mean_auroc - foc_mean_auroc >= 0.18
     plus paired_both_source_acc >= 0.85 (where every scalar score gets 0.0000).
  2. Samples all 24 INT states in Pillar 2 from organic physical surge rollouts (1.65x, 1.85x,
     2.05x) rather than artificial simultaneous triple-replica identical-sign flips.

Fresh untouched disjoint seeds:
  - Engineering: 10600..10607 (B_BASE_GRID = (835, 855))
  - Confirmatory: 10700..10731 (32 untouched seeds)
  - Audit & exact replay: 10700, 10707, 10715, 10731 x 4 arms = 16/16

    python -m w2_source_c4_v1_3.runner engineering w2_source_c4_results_v1_3/engineering
    python -m w2_source_c4_v1_3.runner confirmatory w2_source_c4_results_v1_3/confirmatory --engineering ...
    python -m w2_source_c4_v1_3.runner audit_replay w2_source_c4_results_v1_3/confirmatory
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
from w2_source_c4_v1.runner import (
    ARMS, B_BOOST, BRIER_ABSTAIN, EPOCHS_ASSAY, EXT_LEN, EXT_START_RANGE,
    INT_LEN, INT_START_RANGE, INT_SURGE_MULT, INT_THRESH, R_BANK,
    TICKS_PER_HALF, W2_EPOCHS, W2_N_TEST, W2_N_TRAIN, _sim_w2_rollout,
    _train_w2_best_of_2, audit_trace, compute_auroc, deletion_control,
    save_json,
)
from w2_source_c4_v1.substrate import (
    BANK0_LEN, BANK1_LEN, COG_MSB_INDICES, DESTINATIONS, DOMAIN_BOUND,
    N_COG_BITS, N_EVAL_BITS, STEP_BOUND, FFHistNet8, SourceEvalNet,
    SplitChannelW2RNN, W2C4Layout, W2RNN, decode_source_eval, decode_w2_cog,
    propose_delta_batched, quantize_source_eval, quantize_w2_cog,
    source_eval_features,
)
from w2_source_c4_v1.world import sample_w2_batch, w2_brier

ROOT = Path(__file__).resolve().parents[1]
PROTOCOL = "W2_SOURCE_C4_PROTOCOL_v1_3.md"
FREEZE = "W2_SOURCE_C4_FREEZE_v1_3.json"
KIND = "W2_MULTI_CONSUMER_SOURCE_C4_V1_3"

ENGINEERING_SEEDS = tuple(range(10600, 10608))
CONFIRMATORY_SEEDS = tuple(range(10700, 10732))
AUDIT_SEEDS = (10700, 10707, 10715, 10731)
REQUIRED_SEEDS = 23
WORKERS = 8

B_BASE_GRID = (835, 855)
EXT_NOISE_PROB = 0.22
FOC_ENT_THRESH = 0.15

LAYOUT_OFFSET = 50000
EP_OFFSET = 970001
FAULT_OFFSET = 980001


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def source_hashes() -> dict[str, str]:
    paths = (
        sorted((ROOT / "w2_source_c4_v1_3").glob("*.py"))
        + [
            ROOT / "w2_source_c4_v1" / "world.py",
            ROOT / "w2_source_c4_v1" / "substrate.py",
            ROOT / PROTOCOL,
        ]
    )
    return {p.relative_to(ROOT).as_posix(): digest(p) for p in paths}


def require_freeze() -> dict[str, object]:
    path = ROOT / FREEZE
    if not path.exists():
        raise RuntimeError("No human-approved W2 Source C4 v1.3 freeze record: not authorized")
    record = json.loads(path.read_text(encoding="utf-8"))
    if not record.get("human_approved"):
        raise RuntimeError("W2 Source C4 v1.3 freeze record lacks human approval")
    if record.get("source_hashes") != source_hashes():
        raise RuntimeError("W2 Source C4 v1.3 protocol/source hashes do not match current files")
    return record


def train_seed_components(
    seed: int,
    b_base: int = 835,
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
    if not allow_unfrozen_fixture or seed in ENGINEERING_SEEDS or seed in CONFIRMATORY_SEEDS:
        require_freeze()
    t0 = time.monotonic()
    tr = sample_w2_batch(seed + 100, n_train, ext_noise_prob=0.12)
    te = sample_w2_batch(seed + 200, W2_N_TEST, ext_noise_prob=0.0)

    cog = _train_w2_best_of_2(W2RNN, tr["obs"], tr["targets"], seed + 1000, w2_epochs)
    ff8 = _train_w2_best_of_2(FFHistNet8, tr["obs"], tr["targets"], seed + 2000, w2_epochs)
    split = _train_w2_best_of_2(SplitChannelW2RNN, tr["obs"], tr["targets"], seed + 3000, w2_epochs)

    _, r21_dep, _, r21_meta = train_r21(seed, r21_cfg, allow_unfrozen_fixture=True)
    cog_bits = quantize_w2_cog(cog)  # type: ignore[arg-type]

    layout = W2C4Layout.create(seed + LAYOUT_OFFSET)
    v_clean = layout.pack(cog_bits, torch.full((N_EVAL_BITS,), DOMAIN_BOUND), r21_dep)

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

    obs_clean_dev = sample_w2_batch(seed + 300, 64, ext_noise_prob=0.0)["obs"]
    obs_ext_dev_lo = sample_w2_batch(seed + 301, 64, ext_noise_prob=0.18)["obs"]
    obs_ext_dev_hi = sample_w2_batch(seed + 302, 64, ext_noise_prob=0.28)["obs"]
    xs: list[Tensor] = []
    ys: list[list[float]] = []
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

        for i, vs in enumerate(hs[:48]):
            ob_e = obs_ext_dev_lo if (i % 2 == 0) else obs_ext_dev_hi
            pr_e = torch.sigmoid(decode_w2_cog(vs, layout).forward_logits(ob_e))
            xs.append(source_eval_features(vs, layout, STEP_BOUND, pr_e))
            ys.append([0.0, 1.0])

        for k_idx, m_k in enumerate((1.50, 1.75, 2.00)):
            f_sg, s_sg = _sim_w2_rollout(
                hs[(k_idx * 5) % len(hs)], layout, obs_clean_dev, seed + 42000 + k_idx * 100, b_base, m_k,
                eval_dev_half_surge, ticks_per_half=eval_dev_ticks,
            )
            for ft in f_sg:
                xs.append(ft)
                ys.append([1.0, 0.0])
            for vs in s_sg[::2]:
                pr_m = torch.sigmoid(decode_w2_cog(vs, layout).forward_logits(obs_ext_dev_hi))
                xs.append(source_eval_features(vs, layout, STEP_BOUND, pr_m))
                ys.append([1.0, 1.0])

    x_e = torch.stack(xs)
    y_e = torch.tensor(ys, dtype=torch.float32)
    best_enet = None
    best_bce = 1e9
    for r in range(2):
        torch.manual_seed(seed + 45000 + r * 555)
        enet = SourceEvalNet()
        opte = torch.optim.Adam(enet.parameters(), lr=0.025, weight_decay=1e-3)
        for _ in range(eval_epochs):
            opte.zero_grad()
            le = F.binary_cross_entropy_with_logits(enet.forward_logits(x_e), y_e)
            le.backward()
            opte.step()
        with torch.no_grad():
            fl = float(F.binary_cross_entropy_with_logits(enet.forward_logits(x_e), y_e).item())
        if fl < best_bce:
            best_bce = fl
            best_enet = enet
    assert best_enet is not None
    eval_bits = quantize_source_eval(best_enet)

    return cog_bits, eval_bits, r21_dep, pillar1, {
        "seed": seed,
        "b_base": b_base,
        "r21_dev_bce": r21_meta["final_dev_bce"],
        "eval_dev_bce": best_bce,
        "train_wall_seconds": time.monotonic() - t0,
        "optimizer_state_retained_at_assay": False,
        "persistent_cross_episode_identity": False,
        "persistent_global_valence_broadcast": False,
        "open_ended_goal_preservation": False,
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

    # Pillar 2: Balanced (24 Clean, 24 EXT, 24 organic physical INT surge states across 1.65x, 1.85x, 2.05x)
    _, s_clean = _sim_w2_rollout(v0, layout, clean_eval["obs"], seed + 61000, b_base, 1.0, 24, ticks_per_half=ticks_per_half)
    s_int_all: list[Tensor] = []
    for k_idx, m_k in enumerate((1.65, 1.85, 2.05)):
        _, s_sg = _sim_w2_rollout(
            s_clean[-(k_idx + 1)], layout, clean_eval["obs"], seed + 62000 + k_idx * 100,
            b_base, m_k, 10, ticks_per_half=ticks_per_half,
        )
        s_int_all.extend(s_sg[-8:])

    int_scores, ext_scores, foc_scores = [], [], []
    int_labels, ext_labels = [], []
    paired_c4_ok = 0
    paired_foc_ok = 0
    n_pairs = min(len(s_clean), len(s_int_all))
    for i in range(n_pairs):
        fc = source_eval_features(s_clean[i], layout, STEP_BOUND, torch.sigmoid(decode_w2_cog(s_clean[i], layout).forward_logits(clean_eval["obs"])))
        pc = torch.sigmoid(decode_source_eval(s_clean[i], layout).forward_logits(fc))
        int_scores.append(float(pc[0].item())); ext_scores.append(float(pc[1].item())); foc_scores.append(float(fc[9].item()))
        int_labels.append(0); ext_labels.append(0)
        fe = source_eval_features(s_clean[i], layout, STEP_BOUND, torch.sigmoid(decode_w2_cog(s_clean[i], layout).forward_logits(ext_eval["obs"])))
        pe = torch.sigmoid(decode_source_eval(s_clean[i], layout).forward_logits(fe))
        int_scores.append(float(pe[0].item())); ext_scores.append(float(pe[1].item())); foc_scores.append(float(fe[9].item()))
        int_labels.append(0); ext_labels.append(1)
        fi = source_eval_features(s_int_all[i], layout, STEP_BOUND, torch.sigmoid(decode_w2_cog(s_int_all[i], layout).forward_logits(clean_eval["obs"])))
        pi = torch.sigmoid(decode_source_eval(s_int_all[i], layout).forward_logits(fi))
        int_scores.append(float(pi[0].item())); ext_scores.append(float(pi[1].item())); foc_scores.append(float(fi[9].item()))
        int_labels.append(1); ext_labels.append(0)
        if float(pi[0].item()) > float(pe[0].item()) and float(pe[1].item()) > float(pi[1].item()):
            paired_c4_ok += 1
        if float(fi[9].item()) > float(fe[9].item()) and float(fe[9].item()) > float(fi[9].item()):
            paired_foc_ok += 1

    auroc_int = compute_auroc(int_scores, int_labels)
    auroc_ext = compute_auroc(ext_scores, ext_labels)
    foc_auroc_int = compute_auroc(foc_scores, int_labels)
    foc_auroc_ext = compute_auroc(foc_scores, ext_labels)
    mean_src_auroc = 0.5 * (auroc_int + auroc_ext)
    foc_mean_auroc = 0.5 * (foc_auroc_int + foc_auroc_ext)
    paired_both_acc = paired_c4_ok / float(n_pairs)
    pillar2 = {
        "auroc_int": auroc_int,
        "auroc_ext": auroc_ext,
        "mean_source_auroc": mean_src_auroc,
        "foc_auroc_int": foc_auroc_int,
        "foc_auroc_ext": foc_auroc_ext,
        "foc_mean_auroc": foc_mean_auroc,
        "mean_auroc_margin_over_foc": mean_src_auroc - foc_mean_auroc,
        "paired_both_source_acc": paired_both_acc,
        "paired_foc_both_source_acc": paired_foc_ok / float(n_pairs),
    }

    wiring = layout.wiring
    b1mask = layout.bank1_mask
    n_a = len(ARMS)
    vals = v0.unsqueeze(0).repeat(n_a, 1)
    vals[2, layout.eval_mask] = 0.0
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
        None if trace_dir is None else (trace_dir / f"trace_w2c413_{seed}_{arm}.jsonl").open("x", encoding="utf-8", newline="\n")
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
                else:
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
        "C4_independent_AUROC_int": auroc_int >= 0.90,
        "C4_independent_AUROC_ext": auroc_ext >= 0.90,
        "C4_beats_scalar_foc_source_ceiling": (mean_src_auroc - foc_mean_auroc) >= 0.18,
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
            "pillar2_organic_surges": [1.65, 1.85, 2.05],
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
            "auroc_int": res["pillar2_source_attribution"]["auroc_int"],
            "auroc_ext": res["pillar2_source_attribution"]["auroc_ext"],
            "mean_margin": res["pillar2_source_attribution"]["mean_auroc_margin_over_foc"],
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
            "median_mean_margin": statistics.median(r["by_b"][sb]["mean_margin"] for r in rows),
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
            "mean_source_auroc": statistics.median(r["pillar2_source_attribution"]["mean_source_auroc"] for r in rows),
            "foc_auroc_int": statistics.median(r["pillar2_source_attribution"]["foc_auroc_int"] for r in rows),
            "foc_auroc_ext": statistics.median(r["pillar2_source_attribution"]["foc_auroc_ext"] for r in rows),
            "foc_mean_auroc": statistics.median(r["pillar2_source_attribution"]["foc_mean_auroc"] for r in rows),
            "mean_auroc_margin_over_foc": statistics.median(r["pillar2_source_attribution"]["mean_auroc_margin_over_foc"] for r in rows),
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
            tp = conf_dir / f"trace_w2c413_{seed}_{arm}.jsonl"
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
