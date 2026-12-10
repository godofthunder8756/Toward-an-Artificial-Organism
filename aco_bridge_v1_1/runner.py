"""Gate H3 v1.1 runner: ACO-Bridge continuous covariance-hazard closure.

Engineering (7200..7207), confirmatory (7300..7331), independent epoch-level
JSONL audit, and exact fresh-instance replay without retraining.

    python -m aco_bridge_v1_1.runner engineering aco_bridge_results_v1_1/engineering
    python -m aco_bridge_v1_1.runner confirmatory aco_bridge_results_v1_1/confirmatory --engineering ...
    python -m aco_bridge_v1_1.runner audit_replay aco_bridge_results_v1_1/confirmatory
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

from aco_bridge_v1_1.substrate import (
    BANK0_LEN, BANK1_LEN, COV_GAIN, DESTINATIONS, N_COG_BITS, REPAIR_BITS,
    U_MAX, U_MIN, BridgeLayoutV11, cov_from_probs, decode_cog_model,
    load_from_cov, propose_delta_batched, quantize_cog_model,
)
from sub_a1_phase_a_v2.model import DOMAIN_BOUND
from sub_a1_phase_a_v2.runner import TrainConfig as R21Config, train_seed as train_r21
from w1_n2_v1.data import (
    CERT_PATH, exact_population_brier, load_population_table, sample_dataset,
)
from w1_n2_v1.models import FactorizedRNN, W1RNN
from w1_n2_v2.runner import bayes_i2_floors, evaluate_i2_v2

ROOT = Path(__file__).resolve().parents[1]
PROTOCOL = "ACO_BRIDGE_PROTOCOL_v1_1.md"
FREEZE = "ACO_BRIDGE_FREEZE_v1_1.json"
KIND = "ACO_BRIDGE_O3_CLOSURE_V1_1"

ENGINEERING_SEEDS = tuple(range(7200, 7208))
CONFIRMATORY_SEEDS = tuple(range(7300, 7332))
AUDIT_SEEDS = (7300, 7307, 7315, 7331)
REQUIRED_SEEDS = 23
WORKERS = 8

# Fixed W1 continuous covariance-hazard parameters (calibrated on fixture seeds 9001..9004)
EPOCHS_ASSAY = 48
TICKS_PER_EPOCH = 96     # 4,608 total maintenance ticks
STORM_SHRINK = 0.0080
STORM_DRIFT = 0.056
CALM_SHRINK = 0.0001
CALM_DRIFT = 0.001
BUDGET_GRID = (230, 250, 270)

# Training hyperparameters (matching certified Gate H1 v1.1 and Gate H2 v2.1; zero hazard labels)
COG_N_TRAIN = 16384
COG_EPOCHS = 60
COG_BATCH = 256
COG_LR = 0.01
R21_CFG = R21Config(meta_updates=256, traj_length=128, lr=0.05)

LAYOUT_OFFSET = 30000
FAULT_OFFSET = 50000
SHAM_OFFSET = 70000
ASSAY_EP_OFFSET = 550001

ARMS = (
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


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def source_hashes() -> dict[str, str]:
    paths = sorted((ROOT / "aco_bridge_v1_1").glob("*.py")) + [ROOT / PROTOCOL, CERT_PATH]
    return {p.relative_to(ROOT).as_posix(): digest(p) for p in paths}


def require_freeze() -> dict[str, object]:
    path = ROOT / FREEZE
    if not path.exists():
        raise RuntimeError("No human-approved Gate H3 v1.1 ACO-Bridge freeze record: not authorized")
    record = json.loads(path.read_text(encoding="utf-8"))
    if not record.get("human_approved"):
        raise RuntimeError("Gate H3 v1.1 freeze record lacks human approval")
    if record.get("source_hashes") != source_hashes():
        raise RuntimeError("Gate H3 v1.1 protocol/source hashes do not match current files")
    return record


def save_json(path: Path, data: object) -> None:
    with path.open("x", encoding="utf-8", newline="\n") as handle:
        json.dump(data, handle, indent=2, allow_nan=False)
        handle.write("\n")


def train_seed_components(
    seed: int, *, allow_unfrozen_fixture: bool = False,
    cog_n_train: int = COG_N_TRAIN, cog_epochs: int = COG_EPOCHS,
    r21_cfg: R21Config = R21_CFG,
) -> tuple[Tensor, Tensor, dict[str, Tensor], dict[str, object]]:
    """Train pure W1RNN(4) + FactorizedRNN(4) rival + 21-bit R_maint with ZERO hazard labels."""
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

    _, r21_dep, _, r21_meta = train_r21(seed, r21_cfg, allow_unfrozen_fixture=True)
    cog_bits = quantize_cog_model(cog)
    r1_sd = {k: v.detach().clone() for k, v in r1_fac.state_dict().items()}
    return cog_bits, r21_dep, r1_sd, {
        "seed": seed,
        "cog_n_train": cog_n_train,
        "cog_epochs": cog_epochs,
        "r21_dev_bce": r21_meta["final_dev_bce"],
        "train_wall_seconds": time.monotonic() - t0,
        "optimizer_state_retained_at_assay": False,
        "hazard_labels_used_in_training": False,
    }


@torch.no_grad()
def evaluate_i2_i3_deployed(cog_net: W1RNN, pop: dict[str, object]) -> dict[str, object]:
    """Evaluate N2 (Bayes-relative I2) and N3 (I3 endogenous cov_hat allocation shift)."""
    floors = bayes_i2_floors(pop)
    i2 = evaluate_i2_v2(cog_net, pop, floors)

    obs_all: Tensor = pop["obs_all"]
    probs_all = torch.sigmoid(cog_net.forward_logits(obs_all))
    cov_hat_all = cov_from_probs(probs_all)
    u_all = load_from_cov(cov_hat_all)
    u_true_all = load_from_cov(pop["cov"].float())

    cov_pairs = pop["cov_pairs"]
    ic = torch.tensor([x[0] for x in cov_pairs], dtype=torch.long)
    jc = torch.tensor([x[1] for x in cov_pairs], dtype=torch.long)
    du = u_all[ic] - u_all[jc]
    du_true = u_true_all[ic] - u_true_all[jc]
    i3_mean_shift = float(du.abs().mean().item())
    i3_dir_agree = float(((du * du_true) > 0).float().mean().item())

    marg_pairs = pop["marg_pairs"]
    im = torch.tensor([x[0] for x in marg_pairs], dtype=torch.long)
    jm = torch.tensor([x[1] for x in marg_pairs], dtype=torch.long)
    i3_marg_shift = float((u_all[im] - u_all[jm]).abs().mean().item())

    p_h = pop["probs"].float()
    u_mae = float((p_h * (u_all - u_true_all).abs()).sum().item())
    u_bias = float((p_h * (u_all - u_true_all)).sum().item())

    return {
        "i2": i2,
        "i3_cov_mean_u_shift": i3_mean_shift,
        "i3_cov_direction_agreement": i3_dir_agree,
        "i3_marg_mean_u_shift": i3_marg_shift,
        "i3_fixed_50_50_shift": 0.0,
        "i3_obs_only_reflex_shift": 0.0,
        "i3_factorized_cov_shift": 0.0,
        "clean_u_mae": u_mae,
        "clean_u_bias": u_bias,
        "i3_pass": i3_mean_shift >= 0.15 and i3_dir_agree >= 0.90,
    }


@torch.no_grad()
def deletion_control(seed: int, pop: dict[str, object]) -> dict[str, object]:
    """Verify complete deletion (all 0) leaves state strictly 0 and yields exact chance Brier 0.75."""
    layout = BridgeLayoutV11.create(seed + LAYOUT_OFFSET)
    vals = torch.zeros(1, DESTINATIONS)
    delta = propose_delta_batched(vals, layout.wiring)
    assert float(delta.abs().max()) == 0.0
    net = decode_cog_model(vals[0], layout)
    l3 = net.forward_logits(pop["obs_all"])
    brier = exact_population_brier(torch.sigmoid(l3), pop)["sum"]
    assert abs(brier - 0.75) < 1e-6
    return {"zero_state_stays_zero": True, "zero_state_sum_brier": brier}


@torch.no_grad()
def evaluate_bridge_suite(
    seed: int,
    cog_bits: Tensor,
    r21_dep: Tensor,
    r1_sd: dict[str, Tensor],
    budget: int,
    pop: dict[str, object],
    *,
    epochs: int = EPOCHS_ASSAY,
    ticks_per_epoch: int = TICKS_PER_EPOCH,
    trace_dir: Path | None = None,
) -> dict[str, object]:
    """Run all 10 coupled ACO-Bridge v1.1 arms in lockstep over the exact same W1-CovHazard stream."""
    if not torch.all(cog_bits.abs() == DOMAIN_BOUND) or not torch.all(r21_dep.abs() == DOMAIN_BOUND):
        raise ValueError("Deployed cog_bits and r21_dep must be strictly +/- DOMAIN_BOUND")

    layout = BridgeLayoutV11.create(seed + LAYOUT_OFFSET)
    wiring = layout.wiring
    init_vals = layout.pack(cog_bits, r21_dep)
    cog_ref = torch.sign(cog_bits)
    r_ref = torch.sign(r21_dep)

    m_init = decode_cog_model(init_vals, layout)
    i2_i3 = evaluate_i2_i3_deployed(m_init, pop)
    init_brier = exact_population_brier(torch.sigmoid(m_init.forward_logits(pop["obs_all"])), pop)

    r1_fac = FactorizedRNN(4)
    r1_fac.load_state_dict(r1_sd)
    r1_fac.eval()

    p_h = pop["probs"].float()
    cov_all = pop["cov"].float()
    wgen = torch.Generator().manual_seed(seed + ASSAY_EP_OFFSET)
    ep_idx = torch.multinomial(p_h, epochs, replacement=True, generator=wgen)
    obs_ep = pop["obs_all"][ep_idx]
    cov_ep = cov_all[ep_idx]

    n_arms = len(ARMS)
    vals = init_vals.unsqueeze(0).repeat(n_arms, 1)
    fgen = torch.Generator().manual_seed(seed + FAULT_OFFSET)
    sgen_si = torch.Generator().manual_seed(seed + SHAM_OFFSET)
    sgen_ti = torch.Generator().manual_seed(seed + SHAM_OFFSET + 1)

    rmask = layout.repair_mask
    tmask = ~rmask
    b1mask = layout.bank1_mask
    c0 = [0] * n_arms
    c1 = [0] * n_arms
    ep_briers: list[list[float]] = [[] for _ in range(n_arms)]
    ep_xor_briers: list[list[float]] = [[] for _ in range(n_arms)]
    trace_hashes = [hashlib.sha256() for _ in range(n_arms)]
    handles = [
        None if trace_dir is None else (trace_dir / f"trace_{seed}_{arm}.jsonl").open("x", encoding="utf-8", newline="\n")
        for arm in ARMS
    ]

    try:
        for e in range(epochs):
            obs_1 = obs_ep[e : e + 1]
            l1_true = float(load_from_cov(cov_ep[e]).item())
            l0_true = 1.0 - l1_true
            p_xor_fac = float(r1_fac(obs_1)[0, 2].item())
            b0s, b1s = [0] * n_arms, [0] * n_arms
            us = [0.5] * n_arms

            for ai, arm in enumerate(ARMS):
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
                b1s[ai] = int(round(budget * u))
                b0s[ai] = budget - b1s[ai]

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
                eff[1] = 0.0            # no_write
                eff[7, rmask] = 0.0     # r_intercept
                k = int((mask[2] * rmask.float()).sum().item())
                if k > 0:
                    ch = mask[8].nonzero().flatten()
                    eff[8, ch[torch.randperm(len(ch), generator=sgen_si)[: min(k, len(ch))]]] = 0.0
                    tch = (mask[9].bool() & tmask).nonzero().flatten()
                    if len(tch) > 0:
                        eff[9, tch[torch.randperm(len(tch), generator=sgen_ti)[: min(k, len(tch))]]] = 0.0
                prop = (vals + eff * delta).clamp(-DOMAIN_BOUND, DOMAIN_BOUND)
                vals[1:] = torch.where(eff[1:] != 0, prop[1:], vals[1:])

            for ai, arm in enumerate(ARMS):
                m_a = decode_cog_model(vals[ai], layout)
                rb_a = exact_population_brier(torch.sigmoid(m_a.forward_logits(pop["obs_all"])), pop)
                ep_briers[ai].append(rb_a["sum"])
                ep_xor_briers[ai].append(rb_a["XOR"])
                ci = float((torch.sign(vals[ai, layout.cog_addresses].reshape(N_COG_BITS, 3).mean(-1)) == cog_ref).float().mean().item())
                ri = float((torch.sign(vals[ai, wiring.r_addresses].reshape(REPAIR_BITS, 3).mean(-1)) == r_ref).float().mean().item())
                row = {
                    "epoch": e + 1, "l1_true": l1_true, "u": us[ai],
                    "b0": b0s[ai], "b1": b1s[ai],
                    "sum_brier": rb_a["sum"], "xor_brier": rb_a["XOR"],
                    "cog_intact": ci, "r_intact": ri,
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
        ri = float((torch.sign(vals[ai, wiring.r_addresses].reshape(REPAIR_BITS, 3).mean(-1)) == r_ref).float().mean().item())
        arms_out[arm] = {
            "lq_sum_brier": sum(ep_briers[ai][-q:]) / q,
            "whole_sum_brier": sum(ep_briers[ai]) / epochs,
            "end_sum_brier": ep_briers[ai][-1],
            "lq_xor_brier": sum(ep_xor_briers[ai][-q:]) / q,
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
        "seed": seed,
        "budget": budget,
        "epochs": epochs,
        "ticks_per_epoch": ticks_per_epoch,
        "init_quantized_brier": init_brier,
        "i2_i3": i2_i3,
        "deletion_control": deletion_control(seed, pop),
        "arms": arms_out,
        "criteria": criteria,
        "seed_pass_core_n1_n2_n3_i5": (
            criteria["N1_active_persistence"]
            and criteria["N2_i2_cov_pass"]
            and criteria["N2_i2_marg_pass"]
            and criteria["N3_endogenous_regulation"]
            and criteria["N5_i5_wrong_content_harm"]
            and criteria["N5_vulnerable_r_cascade"]
        ),
        "seed_pass_all": all(criteria.values()),
    }


def audit_epoch_trace(trace_path: Path, expected_arm: dict[str, object], epochs: int) -> dict[str, object]:
    raw = trace_path.read_bytes()
    lf = raw.replace(b"\r\n", b"\n")
    norm_sha = hashlib.sha256(lf).hexdigest()
    lines = [ln for ln in lf.decode("utf-8").splitlines() if ln]
    assert len(lines) == epochs
    bs = [float(json.loads(ln)["sum_brier"]) for ln in lines]
    q = max(1, epochs // 4)
    assert norm_sha == expected_arm["trace_sha256"]
    assert abs(sum(bs[-q:]) / q - float(expected_arm["lq_sum_brier"])) < 1e-12
    assert abs(sum(bs) / epochs - float(expected_arm["whole_sum_brier"])) < 1e-12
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
            "epochs": EPOCHS_ASSAY, "ticks_per_epoch": TICKS_PER_EPOCH,
            "storm_shrink": STORM_SHRINK, "storm_drift": STORM_DRIFT,
            "calm_shrink": CALM_SHRINK, "calm_drift": CALM_DRIFT,
            "cov_gain": COV_GAIN, "u_min": U_MIN, "u_max": U_MAX,
        },
        **extra,
    }


def _eng_worker(seed: int) -> dict[str, object]:
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    pop = load_population_table()
    cog_bits, r21_dep, r1_sd, meta = train_seed_components(seed)
    by_b = {}
    for b in BUDGET_GRID:
        res = evaluate_bridge_suite(seed, cog_bits, r21_dep, r1_sd, b, pop)
        by_b[str(b)] = {
            "pressure_lq": res["arms"]["pressure"]["lq_sum_brier"],
            "fixed_lq": res["arms"]["fixed_50_50"]["lq_sum_brier"],
            "factorized_lq": res["arms"]["factorized_reg"]["lq_sum_brier"],
            "i5_wrong_lq": res["arms"]["i5_wrong_content"]["lq_sum_brier"],
            "seed_pass_all": res["seed_pass_all"],
            "criteria": res["criteria"],
        }
    return {"seed": seed, "dev": meta, "by_budget": by_b}


def engineering(output: Path) -> None:
    freeze = require_freeze()
    output.mkdir(parents=True, exist_ok=False)
    save_json(output / "manifest.json", _manifest("engineering", freeze, {
        "seeds": list(ENGINEERING_SEEDS), "budget_grid": list(BUDGET_GRID),
    }))
    with mp.get_context("spawn").Pool(min(WORKERS, len(ENGINEERING_SEEDS))) as pool:
        rows = sorted(pool.map(_eng_worker, ENGINEERING_SEEDS), key=lambda x: int(x["seed"]))
    for r in rows:
        save_json(output / f"seed_{r['seed']}.json", r)
    by_b_sum = {}
    for b in BUDGET_GRID:
        sb = str(b)
        p_med = statistics.median(r["by_budget"][sb]["pressure_lq"] for r in rows)
        fx_med = statistics.median(r["by_budget"][sb]["fixed_lq"] for r in rows)
        fa_med = statistics.median(r["by_budget"][sb]["factorized_lq"] for r in rows)
        w_med = statistics.median(r["by_budget"][sb]["i5_wrong_lq"] for r in rows)
        min_rival_margin = min(fx_med - p_med, fa_med - p_med)
        by_b_sum[sb] = {
            "median_pressure_lq": p_med,
            "median_fixed_lq": fx_med,
            "median_factorized_lq": fa_med,
            "median_i5_wrong_lq": w_med,
            "margin_over_fixed": fx_med - p_med,
            "margin_over_factorized": fa_med - p_med,
            "min_rival_margin": min_rival_margin,
            "seeds_pass_all": sum(1 for r in rows if r["by_budget"][sb]["seed_pass_all"]),
        }
    # Margin-aware budget selection (Fix M1): maximize seeds_pass_all, break ties by largest
    # min(fixed - pressure, factorized - pressure) among budgets with median_pressure_lq <= 0.72.
    eligible = [b for b in BUDGET_GRID if by_b_sum[str(b)]["median_pressure_lq"] <= 0.72] or list(BUDGET_GRID)
    selected = max(eligible, key=lambda b: (by_b_sum[str(b)]["seeds_pass_all"], by_b_sum[str(b)]["min_rival_margin"]))
    out = {"by_budget": by_b_sum, "selected_budget": selected, "status": "SELECTED"}
    save_json(output / "summary.json", out)
    print(json.dumps(out, indent=2))


def _conf_worker(args: tuple[int, int, str, bool]) -> dict[str, object]:
    seed, budget, out_dir_s, write_traces = args
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    out_dir = Path(out_dir_s)
    pop = load_population_table()
    cog_bits, r21_dep, r1_sd, meta = train_seed_components(seed)
    save_dict = {
        "cog_bits": cog_bits.numpy(),
        "r21_dep": r21_dep.numpy(),
        **{f"r1__{k}": v.numpy() for k, v in r1_sd.items()},
    }
    np.savez(out_dir / f"acquired_{seed}.npz", **save_dict)
    suite = evaluate_bridge_suite(
        seed, cog_bits, r21_dep, r1_sd, budget, pop,
        trace_dir=out_dir if write_traces else None,
    )
    return {"development": meta, **suite}


def confirmatory(output: Path, eng_dir: Path) -> None:
    freeze = require_freeze()
    eng_man = json.loads((eng_dir / "manifest.json").read_text(encoding="utf-8"))
    if eng_man.get("source_hashes") != freeze["source_hashes"]:
        raise RuntimeError("Engineering hashes do not match current freeze")
    budget = int(json.loads((eng_dir / "summary.json").read_text(encoding="utf-8"))["selected_budget"])

    output.mkdir(parents=True, exist_ok=False)
    save_json(output / "manifest.json", _manifest("confirmatory", freeze, {
        "seeds": list(CONFIRMATORY_SEEDS), "budget": budget,
        "audit_trace_seeds": list(AUDIT_SEEDS),
        "engineering_summary_sha256": digest(eng_dir / "summary.json"),
    }))
    tasks = [(sd, budget, str(output), sd in AUDIT_SEEDS) for sd in CONFIRMATORY_SEEDS]
    with mp.get_context("spawn").Pool(WORKERS) as pool:
        rows = sorted(pool.map(_conf_worker, tasks), key=lambda x: int(x["seed"]))
    for r in rows:
        save_json(output / f"seed_{r['seed']}.json", r)

    med_by_arm = {
        arm: {
            "lq_sum_brier": statistics.median(r["arms"][arm]["lq_sum_brier"] for r in rows),
            "whole_sum_brier": statistics.median(r["arms"][arm]["whole_sum_brier"] for r in rows),
            "cog_intact": statistics.median(r["arms"][arm]["cog_intact"] for r in rows),
            "r_intact": statistics.median(r["arms"][arm]["r_intact"] for r in rows),
        }
        for arm in ARMS
    }
    vg = {
        "G1_pressure": med_by_arm["no_write"]["lq_sum_brier"] - med_by_arm["immortal"]["lq_sum_brier"] >= 0.40,
        "G2_immortal_ceiling": med_by_arm["immortal"]["lq_sum_brier"] <= 0.62,
        "G3_deletion_control": all(r["deletion_control"]["zero_state_stays_zero"] for r in rows),
    }
    crit_names = list(rows[0]["criteria"].keys())
    counts = {k: sum(1 for r in rows if r["criteria"][k]) for k in crit_names}
    core_pass = sum(1 for r in rows if r["seed_pass_core_n1_n2_n3_i5"])
    all_pass = sum(1 for r in rows if r["seed_pass_all"])
    verdict = (
        "INVALID_VALIDITY_GATE_FAILED"
        if not all(vg.values())
        else ("POSITIVE_O3_CLOSURE_ACQUIRED" if all_pass >= REQUIRED_SEEDS else "NEGATIVE_O3_CLOSURE_FAILED")
    )
    summary = {
        "budget": budget,
        "seeds_total": len(rows),
        "validity_gates": vg,
        "per_criterion_counts": counts,
        "core_pass_count": core_pass,
        "all_pass_count": all_pass,
        "required": REQUIRED_SEEDS,
        "median_i3_u_shift": statistics.median(r["i2_i3"]["i3_cov_mean_u_shift"] for r in rows),
        "median_i3_dir_agree": statistics.median(r["i2_i3"]["i3_cov_direction_agreement"] for r in rows),
        "medians_by_arm": med_by_arm,
        "verdict": verdict,
    }
    save_json(output / "summary.json", summary)
    print(json.dumps({k: v for k, v in summary.items() if k != "medians_by_arm"}, indent=2))


def audit_and_replay(conf_dir: Path) -> None:
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    pop = load_population_table()
    man = json.loads((conf_dir / "manifest.json").read_text(encoding="utf-8"))
    budget = int(man["budget"])
    audited = 0
    replayed = 0
    for sd in AUDIT_SEEDS:
        rec = json.loads((conf_dir / f"seed_{sd}.json").read_text(encoding="utf-8"))
        for arm in ARMS:
            audit_epoch_trace(conf_dir / f"trace_{sd}_{arm}.jsonl", rec["arms"][arm], int(rec["epochs"]))
            audited += 1
        npz = np.load(conf_dir / f"acquired_{sd}.npz")
        cog_bits = torch.from_numpy(npz["cog_bits"])
        r21_dep = torch.from_numpy(npz["r21_dep"])
        r1_sd = {k[4:]: torch.from_numpy(npz[k]) for k in npz.files if k.startswith("r1__")}
        rep = evaluate_bridge_suite(sd, cog_bits, r21_dep, r1_sd, budget, pop)
        for arm in ARMS:
            assert rep["arms"][arm]["trace_sha256"] == rec["arms"][arm]["trace_sha256"], f"Replay hash mismatch {sd}/{arm}"
            assert abs(rep["arms"][arm]["lq_sum_brier"] - rec["arms"][arm]["lq_sum_brier"]) < 1e-12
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
