"""Gap-Closure Step 2 v1.8 runner: Earned-Budget Vulnerable N1-N5 Organism (B_BOOST=390, E_THRESH=0.48).

Direct surgical remediation of frozen 28/28-replayed earned_aco_v1_7 (which passed 32/32 on E1
and E4-E8, 31/32 on E2, 30/32 on E3 [5.00 vs 0.003], and 25/32 on N3, finishing 3 seeds shy on
E9 [20/32, median 0.6176] strictly because B_BOOST=430 lifted ev<0.52 mid-surge leaving ~2 earned
boosts unspent in the battery).

Lowering B_BOOST=390 with E_THRESH=0.48 and B_BASE_GRID=(510, 520) prevents mid-surge shutoffs
so the organism deploys its full earned 6.40 battery across both 7-epoch 1.76x surges.

Fresh untouched disjoint seeds:
  - Engineering: 11600..11607 (B_BASE_GRID = (510, 520))
  - Confirmatory: 11700..11731 (32 untouched seeds)
  - Audit & exact replay: 11700, 11707, 11715, 11731 x 7 arms = 28/28

    python -m earned_aco_v1_8.runner engineering earned_aco_results_v1_8/engineering
    python -m earned_aco_v1_8.runner confirmatory earned_aco_results_v1_8/confirmatory --engineering ...
    python -m earned_aco_v1_8.runner audit_replay earned_aco_results_v1_8/confirmatory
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
from c4_n4_v1.substrate import (
    BANK0_LEN, BANK1_LEN, COG_MSB_INDICES, DESTINATIONS, DOMAIN_BOUND,
    N_COG_BITS, N_EVAL_BITS, STEP_BOUND, C4Layout, EvalNet, cov_from_probs,
    decode_cog_model, decode_eval_model, internal_telemetry, load_from_cov,
    propose_delta_batched, quantize_cog_model, quantize_eval_model,
)
from sub_a1_phase_a_v2.runner import TrainConfig as R21Config, train_seed as train_r21
from w1_n2_v1.data import (
    CERT_PATH, exact_population_brier, load_population_table, sample_dataset,
)
from w1_n2_v1.models import W1RNN

ROOT = Path(__file__).resolve().parents[1]
PROTOCOL = "EARNED_ACO_PROTOCOL_v1_8.md"
FREEZE = "EARNED_ACO_FREEZE_v1_8.json"
KIND = "EARNED_METABOLISM_REPEATED_CLOSURE_V1_8"

ENGINEERING_SEEDS = tuple(range(11600, 11608))
CONFIRMATORY_SEEDS = tuple(range(11700, 11732))
AUDIT_SEEDS = (11700, 11707, 11715, 11731)
REQUIRED_SEEDS = 23
WORKERS = 8

EPOCHS_ASSAY = 68
TICKS_PER_HALF = 48
B_BASE_GRID = (510, 520)
B_BOOST = 390
E_THRESH = 0.48
E_INIT = 0.0
E_MAX = 6.4
EARN_THRESH = 0.69
EARN_GAIN = 5.2
SURGE_MULT = 1.76
SURGE_LEN = 7
S1_START_RANGE = (14, 16)
INTER_CYCLE_GAP = 16
N_EVAL_LIVES = 3
BRIER_ABSTAIN = 0.68

LAYOUT_OFFSET = 60000
EP_OFFSET = 1070001
FAULT_OFFSET = 1080001

ARMS = (
    "earned_aco",
    "cycle1_earnings_cut",
    "cycle2_earnings_cut",
    "eval_lesion",
    "fixed_routing_earned",
    "yoked_degraded_income",
    "blind_spend_earned",
)


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def source_hashes() -> dict[str, str]:
    paths = sorted((ROOT / "earned_aco_v1_8").glob("*.py")) + [ROOT / PROTOCOL, CERT_PATH]
    return {p.relative_to(ROOT).as_posix(): digest(p) for p in paths}


def require_freeze() -> dict[str, object]:
    path = ROOT / FREEZE
    if not path.exists():
        raise RuntimeError("No human-approved Earned ACO v1.8 freeze record: not authorized")
    record = json.loads(path.read_text(encoding="utf-8"))
    if not record.get("human_approved"):
        raise RuntimeError("Earned ACO v1.8 freeze record lacks human approval")
    if record.get("source_hashes") != source_hashes():
        raise RuntimeError("Earned ACO v1.8 protocol/source hashes do not match current files")
    return record


def save_json(path: Path, data: object) -> None:
    with path.open("x", encoding="utf-8", newline="\n") as handle:
        json.dump(data, handle, indent=2, allow_nan=False)
        handle.write("\n")


def earned_income(sum_brier: float) -> float:
    return max(0.0, (EARN_THRESH - sum_brier) * EARN_GAIN)


@torch.no_grad()
def _sim_eval_dev_rollout(
    v_init: Tensor, layout: C4Layout, pop: dict[str, object],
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
    c0 = c1 = 0
    feats: list[Tensor] = []
    states: list[Tensor] = []
    for h in range(n_half):
        obs_1 = obs_ep[h : h + 1]
        pr = torch.sigmoid(decode_cog_model(v[0], layout).forward_logits(obs_1)[0])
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


def train_seed_components(
    seed: int,
    pop: dict[str, object],
    b_base: int = 510,
    *,
    allow_unfrozen_fixture: bool = False,
    cog_n_train: int = COG_N_TRAIN,
    cog_epochs: int = COG_EPOCHS,
    r21_cfg: R21Config = R21_CFG,
    eval_dev_half_ok: int = 32,
    eval_dev_half_surge: int = 16,
    eval_dev_ticks: int = 48,
    eval_epochs: int = 500,
) -> tuple[Tensor, Tensor, Tensor, dict[str, object]]:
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

    layout = C4Layout.create(seed + LAYOUT_OFFSET)
    v_clean = layout.pack(cog_bits, torch.full((N_EVAL_BITS,), DOMAIN_BOUND), r21_dep)
    xs: list[Tensor] = []
    ys: list[float] = []
    hs: list[Tensor] = []
    for k_idx, b_k in enumerate((b_base - 15, b_base, b_base + 15)):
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
    for k_idx, m_k in enumerate((1.35, 1.55, 1.80)):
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
    return cog_bits, eval_bits, r21_dep, {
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
def deletion_control(seed: int, pop: dict[str, object]) -> dict[str, object]:
    layout = C4Layout.create(seed + LAYOUT_OFFSET)
    vals = torch.zeros(1, DESTINATIONS)
    delta = propose_delta_batched(vals, layout.wiring)
    assert float(delta.abs().max()) == 0.0
    net = decode_cog_model(vals[0], layout)
    brier = exact_population_brier(torch.sigmoid(net.forward_logits(pop["obs_all"])), pop)["sum"]
    assert abs(brier - 0.75) < 1e-6
    assert earned_income(brier) == 0.0
    e_zero = float(torch.sigmoid(decode_eval_model(vals[0], layout).forward_logit(internal_telemetry(vals[0], layout, 0.0))).item())
    assert abs(e_zero - 0.50) < 1e-6
    return {
        "zero_state_stays_zero": True,
        "zero_state_sum_brier": brier,
        "zero_state_earned_income": earned_income(brier),
        "zero_state_eval_output": e_zero,
    }


@torch.no_grad()
def evaluate_earned_suite(
    seed: int,
    cog_bits: Tensor,
    eval_bits: Tensor,
    r21_dep: Tensor,
    b_base: int,
    pop: dict[str, object],
    *,
    epochs: int = EPOCHS_ASSAY,
    ticks_per_half: int = TICKS_PER_HALF,
    s1_start_range: tuple[int, int] = S1_START_RANGE,
    surge_len: int = SURGE_LEN,
    inter_gap: int = INTER_CYCLE_GAP,
    n_lives: int = N_EVAL_LIVES,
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
    cog_ref = torch.sign(cog_bits)
    eval_ref = torch.sign(eval_bits)
    init_brier = exact_population_brier(
        torch.sigmoid(decode_cog_model(v0, layout).forward_logits(pop["obs_all"])), pop
    )["sum"]

    wiring = layout.wiring
    b1mask = layout.bank1_mask
    p_h = pop["probs"].float()
    cov_all = pop["cov"].float()
    n_a = len(ARMS)

    agg = {
        arm: {
            "lq_sum_brier": 0.0, "meta_loss": 0.0, "end_sum_brier": 0.0,
            "w0_earned": 0.0, "s1_spent": 0.0, "w1_re_earned": 0.0,
            "e_at_s2": 0.0, "s2_spent": 0.0, "w2_re_earned": 0.0,
            "cog_intact": 0.0, "eval_intact": 0.0,
        }
        for arm in ARMS
    }
    life0_hashes: dict[str, str] = {}
    life0_metrics: dict[str, dict[str, float]] = {}
    s1_list: list[int] = []
    s2_list: list[int] = []

    for life_i in range(n_lives):
        vals = v0.unsqueeze(0).repeat(n_a, 1)
        vals[3, layout.eval_mask] = 0.0
        wgen = torch.Generator().manual_seed(seed + EP_OFFSET + life_i * 1009)
        fgen = torch.Generator().manual_seed(seed + FAULT_OFFSET + life_i * 1009)
        ep_idx = torch.multinomial(p_h, epochs, replacement=True, generator=wgen)
        obs_ep = pop["obs_all"][ep_idx]
        cov_ep = cov_all[ep_idx]
        s1 = int(torch.randint(s1_start_range[0], s1_start_range[1] + 1, (1,), generator=wgen).item())
        s2 = s1 + surge_len + inter_gap
        s1_list.append(s1)
        s2_list.append(s2)

        c0, c1 = [0] * n_a, [0] * n_a
        energy = [E_INIT] * n_a
        last_d = [STEP_BOUND] * n_a
        w0_earn = [0.0] * n_a
        s1_sp = [0.0] * n_a
        w1_earn = [0.0] * n_a
        s2_e = [0.0] * n_a
        s2_sp = [0.0] * n_a
        w2_earn = [0.0] * n_a
        ep_briers: list[list[float]] = [[] for _ in range(n_a)]
        meta_losses: list[list[float]] = [[] for _ in range(n_a)]
        trace_hashes = [hashlib.sha256() for _ in range(n_a)]
        write_this = (trace_dir is not None and life_i == 0)
        handles = [
            None if not write_this else (trace_dir / f"trace_earned18_{seed}_{arm}.jsonl").open("x", encoding="utf-8", newline="\n")
            for arm in ARMS
        ]
        try:
            for e in range(epochs):
                obs_1 = obs_ep[e : e + 1]
                l1 = float(load_from_cov(cov_ep[e]).item())
                l0 = 1.0 - l1
                in_s1 = (s1 <= e < s1 + surge_len)
                in_s2 = (s2 <= e < s2 + surge_len)
                mult = SURGE_MULT if (in_s1 or in_s2) else 1.0
                sh = torch.where(b1mask, CALM_SHRINK + l1 * STORM_SHRINK * mult, CALM_SHRINK + l0 * STORM_SHRINK * mult)
                dr_s = torch.where(b1mask, CALM_DRIFT + l1 * STORM_DRIFT * mult, CALM_DRIFT + l0 * STORM_DRIFT * mult)

                if e == s2:
                    s2_e = list(energy)

                ep_active = [False] * n_a
                for ai, arm in enumerate(ARMS):
                    m_cur = decode_cog_model(vals[ai], layout)
                    br_cur = exact_population_brier(torch.sigmoid(m_cur.forward_logits(pop["obs_all"])), pop)["sum"]
                    inc = 0.0 if (in_s1 or in_s2 or arm == "yoked_degraded_income") else earned_income(br_cur)
                    if arm == "cycle1_earnings_cut" and e < s1:
                        inc = 0.0
                    if arm == "cycle2_earnings_cut" and (s1 + surge_len <= e < s2):
                        inc = 0.0
                    added = min(E_MAX - energy[ai], inc)
                    energy[ai] += added
                    if e < s1:
                        w0_earn[ai] += added
                    elif s1 + surge_len <= e < s2:
                        w1_earn[ai] += added
                    elif e >= s2 + surge_len:
                        w2_earn[ai] += added
                    tel = internal_telemetry(vals[ai], layout, last_d[ai])
                    ev = float(torch.sigmoid(decode_eval_model(vals[ai], layout).forward_logit(tel)).item())
                    if arm == "eval_lesion":
                        want = False
                    elif arm == "blind_spend_earned":
                        want = True
                    else:
                        want = (ev >= E_THRESH)
                    active = want and (energy[ai] >= 1.0)
                    if active:
                        energy[ai] -= 1.0
                        if in_s1:
                            s1_sp[ai] += 1.0
                        elif in_s2:
                            s2_sp[ai] += 1.0
                    ep_active[ai] = active

                for _sub in range(2):
                    b0s, b1s = [0] * n_a, [0] * n_a
                    for ai, arm in enumerate(ARMS):
                        m_live = decode_cog_model(vals[ai], layout)
                        pr = torch.sigmoid(m_live.forward_logits(obs_1)[0])
                        u_p = 0.5 if arm == "fixed_routing_earned" else float(load_from_cov(cov_from_probs(pr)).item())
                        b_eff = b_base + (B_BOOST if ep_active[ai] else 0)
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
                        "epoch": e + 1, "cycle": 2 if in_s2 else (1 if in_s1 else 0),
                        "energy": round(energy[ai], 6), "sum_brier": br, "meta_loss": ml,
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
        for ai, arm in enumerate(ARMS):
            ci = float((torch.sign(vals[ai, layout.cog_addresses].reshape(N_COG_BITS, 3).mean(-1)) == cog_ref).float().mean().item())
            ei = float((torch.sign(vals[ai, layout.eval_addresses].reshape(N_EVAL_BITS, 3).mean(-1)) == eval_ref).float().mean().item())
            lq_i = sum(ep_briers[ai][-q:]) / q
            ml_i = sum(meta_losses[ai]) / epochs
            end_i = ep_briers[ai][-1]
            agg[arm]["lq_sum_brier"] += lq_i / n_lives
            agg[arm]["meta_loss"] += ml_i / n_lives
            agg[arm]["end_sum_brier"] += end_i / n_lives
            agg[arm]["w0_earned"] += w0_earn[ai] / n_lives
            agg[arm]["s1_spent"] += s1_sp[ai] / n_lives
            agg[arm]["w1_re_earned"] += w1_earn[ai] / n_lives
            agg[arm]["e_at_s2"] += s2_e[ai] / n_lives
            agg[arm]["s2_spent"] += s2_sp[ai] / n_lives
            agg[arm]["w2_re_earned"] += w2_earn[ai] / n_lives
            agg[arm]["cog_intact"] += ci / n_lives
            agg[arm]["eval_intact"] += ei / n_lives
            if life_i == 0:
                life0_hashes[arm] = trace_hashes[ai].hexdigest()
                life0_metrics[arm] = {"lq_sum_brier": lq_i, "meta_loss": ml_i, "end_sum_brier": end_i}

    arms_out: dict[str, dict[str, object]] = {}
    for arm in ARMS:
        arms_out[arm] = {
            **agg[arm],
            "life0_trace_sha256": life0_hashes[arm],
            "life0_metrics": life0_metrics[arm],
        }

    ea = arms_out["earned_aco"]
    ea_lq = float(ea["lq_sum_brier"])
    criteria = {
        "E1_earned_cycle1_from_zero": float(ea["w0_earned"]) >= 4.0 and float(ea["s1_spent"]) >= 2.0,
        "E2_re_earned_cycle2_same_life": float(ea["w1_re_earned"]) >= 2.5 and float(ea["s2_spent"]) >= 2.0,
        "E3_cycle1_cut_destroys_re_earning": float(ea["w1_re_earned"]) - float(arms_out["cycle1_earnings_cut"]["w1_re_earned"]) >= 1.5,
        "E4_beats_cycle1_earnings_cut": ea_lq < float(arms_out["cycle1_earnings_cut"]["lq_sum_brier"]),
        "E5_beats_cycle2_earnings_cut": ea_lq < float(arms_out["cycle2_earnings_cut"]["lq_sum_brier"]),
        "E6_beats_eval_lesion": ea_lq < float(arms_out["eval_lesion"]["lq_sum_brier"]),
        "E7_beats_yoked_degraded_income": ea_lq < float(arms_out["yoked_degraded_income"]["lq_sum_brier"]),
        "E8_beats_blind_spend_earned": ea_lq < float(arms_out["blind_spend_earned"]["lq_sum_brier"]),
        "E9_intact_post_cycle2": ea_lq <= 0.72,
    }
    return {
        "seed": seed,
        "b_base": b_base,
        "epochs": epochs,
        "n_lives": n_lives,
        "s1_starts": s1_list,
        "s2_starts": s2_list,
        "init_quantized_brier": init_brier,
        "deletion_control": deletion_control(seed, pop),
        "arms": arms_out,
        "n3_fixed_routing_win": ea_lq < float(arms_out["fixed_routing_earned"]["lq_sum_brier"]),
        "criteria": criteria,
        "earned_pass_all": all(criteria.values()),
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
    lm = expected_arm["life0_metrics"]
    assert norm_sha == expected_arm["life0_trace_sha256"]
    assert abs(sum(bs[-q:]) / q - float(lm["lq_sum_brier"])) < 1e-12
    assert abs(sum(mls) / epochs - float(lm["meta_loss"])) < 1e-12
    assert abs(bs[-1] - float(lm["end_sum_brier"])) < 1e-12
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
            "b_boost": B_BOOST, "e_thresh": E_THRESH, "e_init": E_INIT,
            "e_max": E_MAX, "earn_thresh": EARN_THRESH, "earn_gain": EARN_GAIN,
            "surge_mult": SURGE_MULT, "surge_len": SURGE_LEN,
            "inter_cycle_gap": INTER_CYCLE_GAP, "n_lives": N_EVAL_LIVES,
            "surge_foraging_suspended": True,
        },
        **extra,
    }


def _eng_worker(seed: int) -> dict[str, object]:
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    pop = load_population_table()
    by_b = {}
    for b_base in B_BASE_GRID:
        cb, eb, r21, _ = train_seed_components(seed, pop, b_base=b_base)
        res = evaluate_earned_suite(seed, cb, eb, r21, b_base, pop)
        by_b[str(b_base)] = {
            "ea_lq": res["arms"]["earned_aco"]["lq_sum_brier"],
            "c1_cut_lq": res["arms"]["cycle1_earnings_cut"]["lq_sum_brier"],
            "c2_cut_lq": res["arms"]["cycle2_earnings_cut"]["lq_sum_brier"],
            "w0_earned": res["arms"]["earned_aco"]["w0_earned"],
            "s1_spent": res["arms"]["earned_aco"]["s1_spent"],
            "w1_re_earned": res["arms"]["earned_aco"]["w1_re_earned"],
            "c1_cut_w1_re": res["arms"]["cycle1_earnings_cut"]["w1_re_earned"],
            "e_at_s2": res["arms"]["earned_aco"]["e_at_s2"],
            "c2_e_at_s2": res["arms"]["cycle2_earnings_cut"]["e_at_s2"],
            "s2_spent": res["arms"]["earned_aco"]["s2_spent"],
            "n3_win": res["n3_fixed_routing_win"],
            "criteria": res["criteria"],
            "earned_pass_all": res["earned_pass_all"],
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
        ea_med = statistics.median(r["by_b"][sb]["ea_lq"] for r in rows)
        c1_med = statistics.median(r["by_b"][sb]["c1_cut_lq"] for r in rows)
        c2_med = statistics.median(r["by_b"][sb]["c2_cut_lq"] for r in rows)
        by_b_sum[sb] = {
            "median_ea_lq": ea_med,
            "median_c1_cut_lq": c1_med,
            "median_c2_cut_lq": c2_med,
            "margin_over_c2_cut": c2_med - ea_med,
            "median_s1_spent": statistics.median(r["by_b"][sb]["s1_spent"] for r in rows),
            "median_s2_spent": statistics.median(r["by_b"][sb]["s2_spent"] for r in rows),
            "median_w1_re_earned": statistics.median(r["by_b"][sb]["w1_re_earned"] for r in rows),
            "median_c1_cut_w1_re_earned": statistics.median(r["by_b"][sb]["c1_cut_w1_re"] for r in rows),
            "median_e_at_s2": statistics.median(r["by_b"][sb]["e_at_s2"] for r in rows),
            "median_c2_e_at_s2": statistics.median(r["by_b"][sb]["c2_e_at_s2"] for r in rows),
            "seeds_pass_all": sum(1 for r in rows if r["by_b"][sb]["earned_pass_all"]),
            "n3_wins": sum(1 for r in rows if r["by_b"][sb]["n3_win"]),
        }
    selected = max(B_BASE_GRID, key=lambda b: (by_b_sum[str(b)]["seeds_pass_all"], by_b_sum[str(b)]["margin_over_c2_cut"]))
    out = {"by_b": by_b_sum, "selected_b_base": selected, "status": "SELECTED"}
    save_json(output / "summary.json", out)
    print(json.dumps(out, indent=2))


def _conf_worker(args: tuple[int, int, str, bool]) -> dict[str, object]:
    seed, b_base, out_dir_s, write_traces = args
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    out_dir = Path(out_dir_s)
    pop = load_population_table()
    cb, eb, r21, meta = train_seed_components(seed, pop, b_base=b_base)
    np.savez(
        out_dir / f"acquired_{seed}.npz",
        cog_bits=cb.numpy(), eval_bits=eb.numpy(), r21_dep=r21.numpy(),
    )
    res = evaluate_earned_suite(
        seed, cb, eb, r21, b_base, pop,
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
            "lq_sum_brier": statistics.median(r["arms"][arm]["lq_sum_brier"] for r in rows),
            "meta_loss": statistics.median(r["arms"][arm]["meta_loss"] for r in rows),
            "w0_earned": statistics.median(r["arms"][arm]["w0_earned"] for r in rows),
            "s1_spent": statistics.median(r["arms"][arm]["s1_spent"] for r in rows),
            "w1_re_earned": statistics.median(r["arms"][arm]["w1_re_earned"] for r in rows),
            "e_at_s2": statistics.median(r["arms"][arm]["e_at_s2"] for r in rows),
            "s2_spent": statistics.median(r["arms"][arm]["s2_spent"] for r in rows),
            "w2_re_earned": statistics.median(r["arms"][arm]["w2_re_earned"] for r in rows),
            "cog_intact": statistics.median(r["arms"][arm]["cog_intact"] for r in rows),
            "eval_intact": statistics.median(r["arms"][arm]["eval_intact"] for r in rows),
        }
        for arm in ARMS
    }
    init_med = statistics.median(r["init_quantized_brier"] for r in rows)
    vg = {
        "G1_cycle1_cut_pressure": meds["cycle1_earnings_cut"]["lq_sum_brier"] - init_med >= 0.25,
        "G2_cycle2_cut_pressure": meds["cycle2_earnings_cut"]["lq_sum_brier"] - init_med >= 0.25,
        "G3_init_ceiling": init_med <= 0.62,
        "G4_deletion_control": all(r["deletion_control"]["zero_state_stays_zero"] for r in rows),
    }
    crit_keys = list(rows[0]["criteria"].keys())
    counts = {k: sum(1 for r in rows if r["criteria"][k]) for k in crit_keys}
    pass_all = sum(1 for r in rows if r["earned_pass_all"])
    if not all(vg.values()):
        verdict = "INVALID_RUN_VALIDITY_GATE_FAILED"
    elif pass_all >= REQUIRED_SEEDS:
        verdict = "POSITIVE_EARNED_SAME_LIFE_REPEATED_CLOSURE_ACQUIRED"
    else:
        verdict = "NEGATIVE_EARNED_REPEATED_CLOSURE_FAILED"
    summary = {
        "verdict": verdict,
        "b_base": b_base,
        "n_seeds": len(rows),
        "required_seeds": REQUIRED_SEEDS,
        "earned_pass_all_count": pass_all,
        "n3_fixed_routing_win_count": sum(1 for r in rows if r["n3_fixed_routing_win"]),
        "criterion_counts": counts,
        "init_quantized_brier_median": init_med,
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
    b_base = int(man["b_base"])
    epochs = int(man["world"]["epochs"])
    audits = []
    replays = []
    for seed in man["audit_trace_seeds"]:
        rec = json.loads((conf_dir / f"seed_{seed}.json").read_text(encoding="utf-8"))
        for arm in ARMS:
            tp = conf_dir / f"trace_earned18_{seed}_{arm}.jsonl"
            au = audit_trace(tp, rec["arms"][arm], epochs)
            audits.append({"seed": seed, "arm": arm, **au})
        npz = np.load(conf_dir / f"acquired_{seed}.npz")
        rep = evaluate_earned_suite(
            seed,
            torch.from_numpy(npz["cog_bits"]),
            torch.from_numpy(npz["eval_bits"]),
            torch.from_numpy(npz["r21_dep"]),
            b_base,
            pop,
        )
        for arm in ARMS:
            assert rep["arms"][arm]["life0_trace_sha256"] == rec["arms"][arm]["life0_trace_sha256"]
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
