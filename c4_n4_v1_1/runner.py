"""Gate H4 v1.1 runner: Unconfounded incipient-onset AUROC re-test for full ACO (N1-N5).

Reuses the exact frozen 4,095-trace vulnerable substrate (c4_n4_v1/substrate.py)
and O3/I4 evaluators, replacing the confounded composite AUROC with the unconfounded
3-epoch incipient-onset passive_probe AUROC (e < t_surge + 3) and N4_B_BOOST = 350
granted identically across all 5 strong N4 rivals, on fresh disjoint seeds:
  - Engineering:  8200..8207
  - Confirmatory: 8300..8331
  - Audit/Replay: 8300, 8307, 8315, 8331 (68/68 JSONL traces and 68/68 arm replays)

    python -m c4_n4_v1_1.runner engineering c4_n4_results_v1_1/engineering
    python -m c4_n4_v1_1.runner confirmatory c4_n4_results_v1_1/confirmatory --engineering ...
    python -m c4_n4_v1_1.runner audit_replay c4_n4_results_v1_1/confirmatory
"""
from __future__ import annotations

import argparse
import hashlib
import json
import multiprocessing as mp
import platform
import statistics
import subprocess
from pathlib import Path

import numpy as np
import torch
from torch import Tensor

from aco_bridge_v1_1.runner import (
    CALM_DRIFT, CALM_SHRINK, COG_EPOCHS, COG_N_TRAIN, EPOCHS_ASSAY, R21_CFG,
    STORM_DRIFT, STORM_SHRINK, TICKS_PER_EPOCH,
)
from c4_n4_v1.runner import (
    BUDGET_GRID_O3, EP_N4_OFFSET, FAULT_N4_OFFSET, LAYOUT_OFFSET, N4_ARMS,
    N4_BRIER_ABSTAIN, N4_B_BASE, N4_R_BANK, N4_SURGE_LEN, N4_SURGE_MULT,
    N4_SURGE_START_MAX, N4_SURGE_START_MIN, N4_THRESH, O3_ARMS, REQUIRED_SEEDS,
    WORKERS, audit_trace_file, compute_auroc, deletion_control,
    evaluate_i4_battery, evaluate_o3_suite, save_json,
    train_seed_components as _v1_train_seed_components,
)
from c4_n4_v1.substrate import (
    BANK0_LEN, BANK1_LEN, COV_GAIN, DESTINATIONS, DOMAIN_BOUND, N_COG_BITS,
    N_EVAL_BITS, STEP_BOUND, U_MAX, U_MIN, C4Layout, cov_from_probs,
    decode_cog_model, decode_eval_model, internal_telemetry, load_from_cov,
    propose_delta_batched,
)
from sub_a1_phase_a_v2.runner import TrainConfig as R21Config
from w1_n2_v1.data import CERT_PATH, exact_population_brier, load_population_table

ROOT = Path(__file__).resolve().parents[1]
PROTOCOL = "C4_N4_EVALUATION_PROTOCOL_v1_1.md"
FREEZE = "C4_N4_EVALUATION_FREEZE_v1_1.json"
KIND = "C4_N4_DISSOCIABLE_EVAL_AND_FULL_ACO_V1_1"

ENGINEERING_SEEDS = tuple(range(8200, 8208))
CONFIRMATORY_SEEDS = tuple(range(8300, 8332))
AUDIT_SEEDS = (8300, 8307, 8315, 8331)

# Locked Gate H4 v1.1 remediation parameters (all 5 strong rivals get identical N4_B_BOOST)
N4_B_BOOST = 350
N4_INCIPIENT_WINDOW = 3   # pre-meltdown surge onset window e < t_surge + 3


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def source_hashes() -> dict[str, str]:
    paths = (
        sorted((ROOT / "c4_n4_v1_1").glob("*.py"))
        + [ROOT / "c4_n4_v1" / "substrate.py", ROOT / PROTOCOL, CERT_PATH]
    )
    return {p.relative_to(ROOT).as_posix(): digest(p) for p in paths}


def require_freeze() -> dict[str, object]:
    path = ROOT / FREEZE
    if not path.exists():
        raise RuntimeError("No human-approved Gate H4 v1.1 freeze record: not authorized")
    record = json.loads(path.read_text(encoding="utf-8"))
    if not record.get("human_approved") or not record.get("precautionary_c4_gate_signed"):
        raise RuntimeError("Gate H4 v1.1 freeze record lacks human approval or precautionary C4 sign-off")
    if record.get("source_hashes") != source_hashes():
        raise RuntimeError("Gate H4 v1.1 protocol/source hashes do not match current files")
    return record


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
    if not allow_unfrozen_fixture or seed in ENGINEERING_SEEDS or seed in CONFIRMATORY_SEEDS:
        require_freeze()
    return _v1_train_seed_components(
        seed, pop,
        allow_unfrozen_fixture=True,
        cog_n_train=cog_n_train,
        cog_epochs=cog_epochs,
        r21_cfg=r21_cfg,
        eval_dev_half_ok=eval_dev_half_ok,
        eval_dev_half_surge=eval_dev_half_surge,
        eval_dev_ticks_per_half=eval_dev_ticks_per_half,
        eval_epochs=eval_epochs,
    )


@torch.no_grad()
def evaluate_n4_surge_suite_v11(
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
    incipient_window: int = N4_INCIPIENT_WINDOW,
    trace_dir: Path | None = None,
) -> dict[str, object]:
    """Pillar B: Closed-loop unannounced-surge rescue + unconfounded 3-epoch incipient onset AUROC."""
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
    incip_labs: list[int] = []
    incip_e: list[float] = []
    incip_foc: list[float] = []
    incip_wne: list[float] = []
    onset8_labs: list[int] = []
    onset8_e: list[float] = []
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
                    else:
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
                if arm == "passive_probe":
                    if e < t_surge + incipient_window:
                        incip_labs.append(1 if in_surge else 0)
                        incip_e.append(sc_a)
                        incip_foc.append(float(1.0 - 2.0 * abs(float(pr_a[2]) - 0.5)))
                        incip_wne.append(obs_flips)
                    if e < t_surge + surge_len:
                        onset8_labs.append(1 if in_surge else 0)
                        onset8_e.append(sc_a)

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

    return {
        "t_surge": t_surge,
        "pressure_fire_epochs": pr_fires,
        "passive_incipient_auroc_e": compute_auroc(incip_labs, incip_e),
        "passive_incipient_auroc_foc": compute_auroc(incip_labs, incip_foc),
        "passive_incipient_auroc_wne": compute_auroc(incip_labs, incip_wne),
        "passive_onset_8ep_auroc_e": compute_auroc(onset8_labs, onset8_e),
        "live_auroc_e": compute_auroc(live_labs, live_scores),
        "arms": arms_out,
    }


@torch.no_grad()
def evaluate_full_h4_v11_seed(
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
    incipient_window: int = N4_INCIPIENT_WINDOW,
    i4_eq_half: int = 20,
    trace_dir: Path | None = None,
) -> dict[str, object]:
    if (
        not torch.all(cog_bits.abs() == DOMAIN_BOUND)
        or not torch.all(eval_bits.abs() == DOMAIN_BOUND)
        or not torch.all(r21_dep.abs() == DOMAIN_BOUND)
    ):
        raise ValueError("Deployed bits must be strictly +/- DOMAIN_BOUND")

    layout = C4Layout.create(seed + LAYOUT_OFFSET)
    v0 = layout.pack(cog_bits, eval_bits, r21_dep)
    cog_ref, eval_ref, r_ref = torch.sign(cog_bits), torch.sign(eval_bits), torch.sign(r21_dep)

    del_ctrl = deletion_control(seed, pop)
    i4 = evaluate_i4_battery(
        seed, v0, layout, pop, n_eq_half=i4_eq_half, ticks_per_half=ticks_per_epoch // 2
    )
    o3 = evaluate_o3_suite(
        seed, v0, cog_ref, r_ref, layout, r1_sd, budget_o3, pop,
        epochs=epochs, ticks_per_epoch=ticks_per_epoch, trace_dir=trace_dir,
    )
    n4 = evaluate_n4_surge_suite_v11(
        seed, v0, cog_ref, eval_ref, layout, pop,
        epochs=epochs, ticks_per_half=ticks_per_epoch // 2,
        surge_start_range=surge_start_range, surge_len=surge_len,
        incipient_window=incipient_window, trace_dir=trace_dir,
    )

    p_ml = float(n4["arms"]["pressure"]["meta_loss"])
    p_lq = float(n4["arms"]["pressure"]["lq_sum_brier"])
    inc_e = float(n4["passive_incipient_auroc_e"])
    n4_criteria = {
        "I4_A_selective_e_perturb": bool(i4["i4a_pass"]),
        "I4_B_external_entropy_invariance": bool(i4["i4b_pass"]),
        "I4_C_cog_damage_and_e_lesion": bool(i4["i4c_pass"]),
        "N4_incipient_onset_auroc": (
            inc_e >= 0.80
            and inc_e > float(n4["passive_incipient_auroc_foc"]) + 0.15
            and inc_e > float(n4["passive_incipient_auroc_wne"]) + 0.15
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
            "n4_incipient_window": N4_INCIPIENT_WINDOW,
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
    n4 = evaluate_n4_surge_suite_v11(seed, v0, cog_ref, eval_ref, layout, pop)
    p_ml = float(n4["arms"]["pressure"]["meta_loss"])
    p_lq = float(n4["arms"]["pressure"]["lq_sum_brier"])
    inc_e = float(n4["passive_incipient_auroc_e"])
    n4_ok = (
        i4["i4a_pass"] and i4["i4b_pass"] and i4["i4c_pass"]
        and inc_e >= 0.80
        and inc_e > float(n4["passive_incipient_auroc_foc"]) + 0.15
        and inc_e > float(n4["passive_incipient_auroc_wne"]) + 0.15
        and all(
            p_ml < float(n4["arms"][r]["meta_loss"]) and p_lq < float(n4["arms"][r]["lq_sum_brier"])
            for r in ("first_order_confidence", "world_noise_estimator", "fixed_threshold_timer", "e_lesion", "e_inverted")
        )
    )
    return {
        "seed": seed, "dev": meta, "by_budget_o3": by_b,
        "n4_pressure_ml": p_ml, "n4_e_lesion_ml": float(n4["arms"]["e_lesion"]["meta_loss"]),
        "n4_incipient_auroc_e": inc_e, "n4_pass_all": n4_ok,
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
        "engineering_median_incipient_auroc_e": statistics.median(r["n4_incipient_auroc_e"] for r in rows),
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
    res = evaluate_full_h4_v11_seed(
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
        "median_incipient_auroc_e": statistics.median(r["n4"]["passive_incipient_auroc_e"] for r in rows),
        "median_incipient_auroc_foc": statistics.median(r["n4"]["passive_incipient_auroc_foc"] for r in rows),
        "median_incipient_auroc_wne": statistics.median(r["n4"]["passive_incipient_auroc_wne"] for r in rows),
        "median_onset_8ep_auroc_e": statistics.median(r["n4"]["passive_onset_8ep_auroc_e"] for r in rows),
        "median_live_auroc_e": statistics.median(r["n4"]["live_auroc_e"] for r in rows),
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
        rep = evaluate_full_h4_v11_seed(sd, cog_bits, eval_bits, r21_dep, r1_sd, budget_o3, pop)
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
