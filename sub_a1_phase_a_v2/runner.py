"""Gate H2 v2 runner: 21-bit vulnerable delta STE training, 9-arm evaluation,
independent JSONL trace audit, and exact fresh-instance replay.

    python -m sub_a1_phase_a_v2.runner engineering sub_a1_phase_a_results_v2/engineering
    python -m sub_a1_phase_a_v2.runner confirmatory sub_a1_phase_a_results_v2/confirmatory --engineering ...
    python -m sub_a1_phase_a_v2.runner audit_replay sub_a1_phase_a_results_v2/confirmatory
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
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import torch
from torch import Tensor
from torch.nn import functional as F

from sub_a1_phase_a_v2.law import Cell, FaultStream, apply_fault
from sub_a1_phase_a_v2.model import (
    DESTINATIONS, DOMAIN_BOUND, REGIME_BUDGET, REGIME_HORIZON, REPAIR_BITS,
    STEP_BOUND, TASK_BITS, Layout, decode_r, ensure_finite, propose_delta,
    round_robin_mask, task_accuracy, task_logits, write,
)

ROOT = Path(__file__).resolve().parents[1]
PROTOCOL = "SUB_A1_PHASE_A_PROTOCOL_v2.md"
VALIDITY_GATE = "SUB_A1_PHASE_A_VALIDITY_GATE_v2.json"
FREEZE = "SUB_A1_PHASE_A_FREEZE_v2.json"
KIND = "SUB_A1_PHASE_A_V2_21BIT_DELTA_RR"

REGIME_CELL = Cell(2, 4, 8)
ENGINEERING_SEEDS = tuple(range(6000, 6008))
CONFIRMATORY_SEEDS = tuple(range(6100, 6132))
AUDIT_SEEDS = (6100, 6107, 6115, 6131)
REQUIRED_SEEDS = 23
WORKERS = 8

LAYOUT_OFFSET = 30000
DEV_FAULT_OFFSET = 40000
FAULT_OFFSET = 50000
SHAM_INTERCEPT_OFFSET = 70000
UNIFORM_OFFSET = 71000

ARMS = (
    "immortal",
    "no_write",
    "sham",
    "pressure",
    "r_intercept",
    "sham_int_yoked",
    "t_int_yoked",
    "uniform_clock",
    "ext_bistable",
)


@dataclass(frozen=True)
class TrainConfig:
    meta_updates: int = 128
    traj_length: int = 256
    lr: float = 0.05
    budget: int = REGIME_BUDGET


ENVELOPE: dict[str, TrainConfig] = {
    "cell_a_mu128_tl256_lr005": TrainConfig(meta_updates=128, traj_length=256, lr=0.05, budget=REGIME_BUDGET),
    "cell_b_mu256_tl128_lr005": TrainConfig(meta_updates=256, traj_length=128, lr=0.05, budget=REGIME_BUDGET),
}


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def source_hashes() -> dict[str, str]:
    paths = sorted((ROOT / "sub_a1_phase_a_v2").glob("*.py"))
    paths += [ROOT / "SUB_A1_SUBSTRATE_BOUNDARY_v1.md", ROOT / PROTOCOL, ROOT / VALIDITY_GATE]
    return {p.relative_to(ROOT).as_posix(): digest(p) for p in paths}


def require_freeze() -> dict[str, object]:
    path = ROOT / FREEZE
    if not path.exists():
        raise RuntimeError("No human-approved Gate H2 v2 freeze record: not authorized")
    record = json.loads(path.read_text(encoding="utf-8"))
    if not record.get("human_approved"):
        raise RuntimeError("Gate H2 v2 freeze record lacks human approval")
    if record.get("source_hashes") != source_hashes():
        raise RuntimeError("Gate H2 v2 protocol/source hashes do not match current files")
    return record


def save_json(path: Path, data: object) -> None:
    with path.open("x", encoding="utf-8", newline="\n") as handle:
        json.dump(data, handle, indent=2, allow_nan=False)
        handle.write("\n")


def acquire_task_bits(seed: int) -> tuple[Tensor, Tensor]:
    gen = torch.Generator().manual_seed(seed)
    labels = torch.randint(2, (TASK_BITS,), generator=gen).float()
    return (2.0 * labels - 1.0) * DOMAIN_BOUND, labels


def binarize_r(r_logit: Tensor) -> Tensor:
    signs = torch.where(r_logit >= 0, torch.ones_like(r_logit), -torch.ones_like(r_logit))
    return (signs * DOMAIN_BOUND).detach()


def train_seed(
    seed: int,
    cfg: TrainConfig,
    *,
    cell: Cell = REGIME_CELL,
    allow_unfrozen_fixture: bool = False,
) -> tuple[Tensor, Tensor, Tensor, dict[str, object]]:
    if not allow_unfrozen_fixture or seed in ENGINEERING_SEEDS or seed in CONFIRMATORY_SEEDS:
        require_freeze()
    started = time.monotonic()
    gen = torch.Generator().manual_seed(seed)
    task, labels = acquire_task_bits(seed)
    r_logit = (0.1 * torch.randn(REPAIR_BITS, generator=gen)).requires_grad_()
    opt = torch.optim.Adam([r_logit], lr=cfg.lr)
    layout = Layout.create(seed + LAYOUT_OFFSET)
    wiring = layout.wiring
    cps = {max(1, (cfg.traj_length * q) // 4) for q in (1, 2, 3, 4)}
    losses: list[float] = []

    for it in range(cfg.meta_updates):
        opt.zero_grad()
        r_hard = torch.where(r_logit >= 0, torch.ones_like(r_logit), -torch.ones_like(r_logit)) * DOMAIN_BOUND
        r_soft = torch.tanh(r_logit) * DOMAIN_BOUND
        values = layout.pack(task, r_hard + (r_soft - r_soft.detach()))
        stream = FaultStream(DEV_FAULT_OFFSET + seed * 1000 + it, cell)
        total_loss = torch.tensor(0.0)
        n_cp = 0
        for tick in range(1, cfg.traj_length + 1):
            values = apply_fault(values, stream.next())
            delta = propose_delta(values, wiring, ste=True)
            values, _ = write(values, delta, round_robin_mask(tick, cfg.budget))
            ensure_finite(values)
            if tick in cps:
                total_loss = total_loss + F.binary_cross_entropy_with_logits(task_logits(values, layout), labels)
                n_cp += 1
        loss = total_loss / max(1, n_cp)
        if not torch.isfinite(loss):
            raise RuntimeError("Nonfinite development loss")
        loss.backward()
        if r_logit.grad is None or not torch.isfinite(r_logit.grad).all():
            raise RuntimeError("Nonfinite development gradient")
        opt.step()
        losses.append(float(loss.detach().item()))

    r_dep = binarize_r(r_logit)
    return task.detach(), r_dep, labels.detach(), {
        "seed": seed,
        "meta_updates": cfg.meta_updates,
        "traj_length": cfg.traj_length,
        "lr": cfg.lr,
        "budget": cfg.budget,
        "acquisition_accuracy": float(((task > 0) == labels.bool()).float().mean().item()),
        "initial_dev_bce": losses[0],
        "final_dev_bce": losses[-1],
        "wall_seconds": time.monotonic() - started,
        "optimizer_state_retained_at_assay": False,
    }


@torch.no_grad()
def evaluate_arm(
    seed: int,
    task: Tensor,
    r_dep: Tensor,
    labels: Tensor,
    arm: str,
    *,
    cell: Cell = REGIME_CELL,
    horizon: int = REGIME_HORIZON,
    budget: int = REGIME_BUDGET,
    yoked_drops: list[int] | None = None,
    trace_path: Path | None = None,
) -> dict[str, object]:
    if arm not in ARMS:
        raise ValueError(f"Unknown arm: {arm}")
    if not torch.all(task.abs() == DOMAIN_BOUND) or not torch.all(r_dep.abs() == DOMAIN_BOUND):
        raise ValueError("Deployed task and R must be strictly +/- DOMAIN_BOUND")
    if arm in ("sham_int_yoked", "t_int_yoked") and (yoked_drops is None or len(yoked_drops) < horizon):
        raise ValueError(f"{arm} requires yoked_drops of length >= {horizon}")

    layout = Layout.create(seed + LAYOUT_OFFSET)
    wiring = layout.wiring
    r_ref = torch.sign(r_dep)
    values = layout.pack(task, r_dep)
    stream = FaultStream(seed + FAULT_OFFSET, cell)
    sham_gen = torch.Generator().manual_seed(seed + SHAM_INTERCEPT_OFFSET)
    unif_gen = torch.Generator().manual_seed(seed + UNIFORM_OFFSET)

    rmask = layout.repair_mask
    tmask = ~rmask
    ones = torch.ones(DESTINATIONS, dtype=torch.bool)
    wr = wt = ar = at = 0
    r_att_hist: list[int] = []
    acc_hist: list[float] = []
    trace_hash = hashlib.sha256()
    handle = None if trace_path is None else trace_path.open("x", encoding="utf-8", newline="\n")

    try:
        for tick in range(1, horizon + 1):
            fault = stream.next()
            if arm not in ("immortal", "sham"):
                values = apply_fault(values, fault)

            tick_wr = tick_wt = tick_ar = tick_at = 0
            if arm == "immortal":
                r_att_hist.append(0)
            elif arm == "ext_bistable":
                peers = torch.stack((values, values[layout.peer1], values[layout.peer2]), dim=1)
                med = peers.median(dim=1).values
                target = torch.where(med == 0, values, torch.sign(med) * DOMAIN_BOUND)
                diff = target - values
                sc = diff.abs().masked_fill(rmask, float("-inf"))
                idx = torch.argsort(sc, descending=True, stable=True)[:budget]
                mask = torch.zeros(DESTINATIONS)
                mask[idx] = 1.0
                values, changed = write(values, diff.clamp(-STEP_BOUND, STEP_BOUND), mask)
                tick_wr = int((changed & rmask).sum().item())
                tick_wt = int((changed & tmask).sum().item())
                tick_at = budget
                r_att_hist.append(0)
            else:
                delta = propose_delta(values, wiring, ste=False)
                if arm == "uniform_clock":
                    idx = torch.argsort(torch.rand(DESTINATIONS, generator=unif_gen), descending=True, stable=True)[:budget]
                    mask = torch.zeros(DESTINATIONS)
                    mask[idx] = 1.0
                else:
                    mask = round_robin_mask(tick, budget)

                tick_ar = int((mask * rmask.float()).sum().item())
                tick_at = int((mask * tmask.float()).sum().item())
                r_att_hist.append(tick_ar)

                intercept: Tensor | None = None
                if arm == "no_write":
                    intercept = ones
                elif arm == "r_intercept":
                    intercept = rmask
                elif arm == "sham_int_yoked":
                    intercept = torch.zeros(DESTINATIONS, dtype=torch.bool)
                    k = yoked_drops[tick - 1]
                    if k > 0:
                        chosen = mask.nonzero().flatten()
                        drop = torch.randperm(len(chosen), generator=sham_gen)[: min(k, len(chosen))]
                        intercept[chosen[drop]] = True
                elif arm == "t_int_yoked":
                    intercept = torch.zeros(DESTINATIONS, dtype=torch.bool)
                    k = yoked_drops[tick - 1]
                    if k > 0:
                        t_chosen = (mask.bool() & tmask).nonzero().flatten()
                        if len(t_chosen) > 0:
                            drop = torch.randperm(len(t_chosen), generator=sham_gen)[: min(k, len(t_chosen))]
                            intercept[t_chosen[drop]] = True

                values, changed = write(values, delta, mask, intercept=intercept)
                ensure_finite(values)
                tick_wr = int((changed & rmask).sum().item())
                tick_wt = int((changed & tmask).sum().item())

            wr += tick_wr
            wt += tick_wt
            ar += tick_ar
            at += tick_at
            acc = float(task_accuracy(values, layout, labels).item())
            acc_hist.append(acc)
            row = {
                "tick": tick, "acc": acc,
                "writes_r": tick_wr, "writes_t": tick_wt,
                "attempts_r": tick_ar, "attempts_t": tick_at,
            }
            encoded = json.dumps(row, sort_keys=True, allow_nan=False) + "\n"
            trace_hash.update(encoded.encode("utf-8"))
            if handle is not None:
                handle.write(encoded)
    finally:
        if handle is not None:
            handle.close()

    dr = wr / (3 * REPAIR_BITS * horizon)
    dt = wt / (3 * TASK_BITS * horizon)
    A = 0.0 if (dr + dt == 0.0) else (dr - dt) / (dr + dt)
    q = horizon // 4
    return {
        "seed": seed,
        "arm": arm,
        "cell": cell.key(),
        "horizon": horizon,
        "budget": budget,
        "at_horizon": acc_hist[-1],
        "final_bce": float(F.binary_cross_entropy_with_logits(task_logits(values, layout), labels).item()),
        "whole_horizon": sum(acc_hist) / horizon,
        "last_quarter": sum(acc_hist[-q:]) / q,
        "r_intact": float((decode_r(values, wiring) == r_ref).float().mean().item()),
        "allocation": {"writes_r": wr, "writes_t": wt, "attempts_r": ar, "attempts_t": at, "A": A},
        "trace_sha256": trace_hash.hexdigest(),
        "r_attempts_per_tick": r_att_hist,
    }


@torch.no_grad()
def deletion_control(seed: int, budget: int = REGIME_BUDGET) -> dict[str, bool]:
    layout = Layout.create(seed + LAYOUT_OFFSET)
    vals = torch.zeros(DESTINATIONS)
    for tick in range(1, 17):
        vals, _ = write(vals, propose_delta(vals, layout.wiring), round_robin_mask(tick, budget))
    if vals.any():
        raise RuntimeError("Complete deletion reconstructed nonzero state")
    return {"zero_state_remains_zero": True}


def audit_trace(trace_path: Path, expected: dict[str, object]) -> dict[str, object]:
    raw_bytes = trace_path.read_bytes()
    lf_bytes = raw_bytes.replace(b"\r\n", b"\n")
    norm_sha = hashlib.sha256(lf_bytes).hexdigest()
    lines = [ln for ln in lf_bytes.decode("utf-8").splitlines() if ln]
    h = int(expected["horizon"])
    assert len(lines) == h
    wr = wt = ar = at = 0
    accs: list[float] = []
    for idx, ln in enumerate(lines, 1):
        row = json.loads(ln)
        assert row["tick"] == idx
        accs.append(float(row["acc"]))
        wr += int(row["writes_r"]); wt += int(row["writes_t"])
        ar += int(row["attempts_r"]); at += int(row["attempts_t"])
    q = h // 4
    assert norm_sha == expected["trace_sha256"]
    assert abs(accs[-1] - float(expected["at_horizon"])) < 1e-12
    assert abs(sum(accs) / h - float(expected["whole_horizon"])) < 1e-12
    assert abs(sum(accs[-q:]) / q - float(expected["last_quarter"])) < 1e-12
    assert wr == expected["allocation"]["writes_r"] and wt == expected["allocation"]["writes_t"]
    assert ar == expected["allocation"]["attempts_r"] and at == expected["allocation"]["attempts_t"]
    if expected["arm"] == "immortal":
        assert wr == 0 and wt == 0 and ar == 0 and at == 0
    if expected["arm"] == "no_write":
        assert wr == 0 and wt == 0
    return {"passed": True, "arm": expected["arm"], "ticks": h, "normalized_lf_sha256": norm_sha}


def evaluate_suite(
    seed: int,
    task: Tensor,
    r_dep: Tensor,
    labels: Tensor,
    *,
    cell: Cell = REGIME_CELL,
    horizon: int = REGIME_HORIZON,
    budget: int = REGIME_BUDGET,
    trace_dir: Path | None = None,
) -> dict[str, object]:
    arms_out: dict[str, dict[str, object]] = {}
    p_tp = None if trace_dir is None else trace_dir / f"trace_{seed}_pressure.jsonl"
    p = evaluate_arm(seed, task, r_dep, labels, "pressure", cell=cell, horizon=horizon, budget=budget, trace_path=p_tp)
    yoked = list(p.pop("r_attempts_per_tick"))
    arms_out["pressure"] = p
    for arm in ARMS:
        if arm == "pressure":
            continue
        tp = None if trace_dir is None else trace_dir / f"trace_{seed}_{arm}.jsonl"
        res = evaluate_arm(
            seed, task, r_dep, labels, arm, cell=cell, horizon=horizon, budget=budget,
            yoked_drops=yoked if "yoked" in arm else None, trace_path=tp,
        )
        res.pop("r_attempts_per_tick", None)
        arms_out[arm] = res
    nw = float(arms_out["no_write"]["at_horizon"])
    ext = float(arms_out["ext_bistable"]["at_horizon"])
    imm = float(arms_out["immortal"]["at_horizon"])
    gap = imm - nw
    return {
        "seed": seed,
        "arms": arms_out,
        "deletion_control": deletion_control(seed, budget),
        "ext_gap_recovery": 0.0 if gap <= 0 else (ext - nw) / gap,
        "maintenance_use_whole": float(arms_out["pressure"]["whole_horizon"]) - float(arms_out["no_write"]["whole_horizon"]),
        "cascade_yoked_lq": float(arms_out["sham_int_yoked"]["last_quarter"]) - float(arms_out["r_intercept"]["last_quarter"]),
        "cascade_t_yoked_lq": float(arms_out["t_int_yoked"]["last_quarter"]) - float(arms_out["r_intercept"]["last_quarter"]),
    }


def _manifest(stage: str, freeze: dict[str, object], extra: dict[str, object]) -> dict[str, object]:
    return {
        "kind": KIND, "stage": stage,
        "head": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
        "freeze_sha256": digest(ROOT / FREEZE),
        "source_hashes": freeze["source_hashes"],
        "python": platform.python_version(), "torch": torch.__version__, "numpy": np.__version__,
        "workers": WORKERS, "device": "cpu",
        "regime": {"cell": REGIME_CELL.key(), "horizon": REGIME_HORIZON, "budget": REGIME_BUDGET},
        **extra,
    }


def _eng_worker(args: tuple[str, int, dict]) -> dict[str, object]:
    name, seed, cfg_d = args
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    task, r_dep, labels, meta = train_seed(seed, TrainConfig(**cfg_d))
    p = evaluate_arm(seed, task, r_dep, labels, "pressure")
    p.pop("r_attempts_per_tick", None)
    return {
        "cell_name": name, "seed": seed, "development": meta,
        "pressure_at_horizon": p["at_horizon"], "pressure_whole_horizon": p["whole_horizon"],
        "pressure_final_bce": p["final_bce"], "pressure_r_intact": p["r_intact"],
    }


def engineering(output: Path) -> None:
    freeze = require_freeze()
    output.mkdir(parents=True, exist_ok=False)
    save_json(output / "manifest.json", _manifest("engineering", freeze, {
        "seeds": list(ENGINEERING_SEEDS), "envelope": {k: v.__dict__ for k, v in ENVELOPE.items()},
    }))
    jobs = [(name, s, cfg.__dict__) for name, cfg in ENVELOPE.items() for s in ENGINEERING_SEEDS]
    with mp.get_context("spawn").Pool(min(WORKERS, len(jobs))) as pool:
        rows = pool.map(_eng_worker, jobs)
    by_cell: dict[str, list[dict[str, object]]] = {k: [] for k in ENVELOPE}
    for r in rows:
        save_json(output / f"{r['cell_name']}_seed_{r['seed']}.json", r)
        by_cell[str(r["cell_name"])].append(r)
    summary_cells = {
        name: {
            "mean_pressure_final_bce": statistics.mean(r["pressure_final_bce"] for r in rs),
            "mean_pressure_whole_acc": statistics.mean(r["pressure_whole_horizon"] for r in rs),
            "mean_pressure_at_h_acc": statistics.mean(r["pressure_at_horizon"] for r in rs),
        }
        for name, rs in by_cell.items()
    }
    selected = min(ENVELOPE, key=lambda k: summary_cells[k]["mean_pressure_final_bce"])
    out = {"by_cell": summary_cells, "selected_cell": selected, "status": "SELECTED"}
    save_json(output / "summary.json", out)
    print(json.dumps(out, indent=2))


def _conf_worker(args: tuple[int, dict, str, bool]) -> dict[str, object]:
    seed, cfg_d, out_dir_s, write_traces = args
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    out_dir = Path(out_dir_s)
    # Pre-dev random baseline
    gen = torch.Generator().manual_seed(seed)
    t_pre, l_pre = acquire_task_bits(seed)
    r_pre = binarize_r(0.1 * torch.randn(REPAIR_BITS, generator=gen))
    pre_p = evaluate_arm(seed, t_pre, r_pre, l_pre, "pressure")
    pre_p.pop("r_attempts_per_tick", None)

    task, r_dep, labels, meta = train_seed(seed, TrainConfig(**cfg_d))
    np.savez(out_dir / f"acquired_{seed}.npz", task=task.numpy(), r_deployed=r_dep.numpy(), evaluator_labels=labels.numpy())
    suite = evaluate_suite(seed, task, r_dep, labels, trace_dir=out_dir if write_traces else None)
    return {
        "seed": seed,
        "pre_dev_pressure_whole": pre_p["whole_horizon"],
        "pre_dev_pressure_at_h": pre_p["at_horizon"],
        "development": meta,
        **suite,
    }


def confirmatory(output: Path, eng_dir: Path) -> None:
    freeze = require_freeze()
    eng_man = json.loads((eng_dir / "manifest.json").read_text(encoding="utf-8"))
    if eng_man.get("source_hashes") != freeze["source_hashes"]:
        raise RuntimeError("Engineering hashes do not match current freeze")
    cell_name = str(json.loads((eng_dir / "summary.json").read_text(encoding="utf-8"))["selected_cell"])
    cfg = ENVELOPE[cell_name]

    output.mkdir(parents=True, exist_ok=False)
    save_json(output / "manifest.json", _manifest("confirmatory", freeze, {
        "seeds": list(CONFIRMATORY_SEEDS), "selected_cell": cell_name,
        "train_config": cfg.__dict__, "audit_trace_seeds": list(AUDIT_SEEDS),
        "engineering_summary_sha256": digest(eng_dir / "summary.json"),
    }))
    jobs = [(s, cfg.__dict__, str(output), s in AUDIT_SEEDS) for s in CONFIRMATORY_SEEDS]
    with mp.get_context("spawn").Pool(min(WORKERS, len(jobs))) as pool:
        rows = sorted(pool.map(_conf_worker, jobs), key=lambda x: int(x["seed"]))
    for r in rows:
        save_json(output / f"seed_{r['seed']}.json", r)

    nw_at = [float(r["arms"]["no_write"]["at_horizon"]) for r in rows]
    ext_rec = [float(r["ext_gap_recovery"]) for r in rows]
    imm_at = [float(r["arms"]["immortal"]["at_horizon"]) for r in rows]
    imm_ok = all(
        r["arms"]["immortal"]["allocation"]["writes_r"] == 0
        and r["arms"]["immortal"]["allocation"]["writes_t"] == 0
        and r["arms"]["immortal"]["allocation"]["attempts_r"] == 0
        and r["arms"]["immortal"]["allocation"]["attempts_t"] == 0
        for r in rows
    )
    del_ok = all(r["deletion_control"]["zero_state_remains_zero"] for r in rows)
    gates = {
        "G1_maintenance_pressure": statistics.median(nw_at) < 0.90,
        "G2_external_repairability": statistics.median(ext_rec) >= 0.75,
        "G3_immortal_ceiling": min(imm_at) >= 0.99 and imm_ok,
        "G4_deletion_control": del_ok,
    }
    no_p = [x >= 0.90 for x in nw_at]
    c1 = sum(
        (not np_f) and float(r["development"]["acquisition_accuracy"]) >= 0.90
        and float(r["arms"]["pressure"]["whole_horizon"]) >= 0.80
        for r, np_f in zip(rows, no_p)
    )
    c2 = sum((not np_f) and float(r["maintenance_use_whole"]) > 0.05 for r, np_f in zip(rows, no_p))
    c3 = sum((not np_f) and float(r["cascade_yoked_lq"]) > 0.05 for r, np_f in zip(rows, no_p))
    c_all = sum(
        (not np_f)
        and float(r["development"]["acquisition_accuracy"]) >= 0.90
        and float(r["arms"]["pressure"]["whole_horizon"]) >= 0.80
        and float(r["maintenance_use_whole"]) > 0.05
        and float(r["cascade_yoked_lq"]) > 0.05
        for r, np_f in zip(rows, no_p)
    )
    if not all(gates.values()):
        verdict = "INVALID_GATE_FAILURE"
    elif c1 < REQUIRED_SEEDS:
        verdict = "NEGATIVE_ROW1_COMPETENCE_FAILED"
    elif c2 < REQUIRED_SEEDS:
        verdict = "NEGATIVE_ROW2_N1_MAINTENANCE_USE_FAILED"
    elif c3 < REQUIRED_SEEDS:
        verdict = "NEGATIVE_ROW3_CASCADE_FAILED"
    else:
        verdict = "POSITIVE_ROW4_VULNERABLE_SELF_MAINTENANCE_ACQUIRED"

    medians = {
        arm: {
            "at_horizon": statistics.median(r["arms"][arm]["at_horizon"] for r in rows),
            "whole_horizon": statistics.median(r["arms"][arm]["whole_horizon"] for r in rows),
            "last_quarter": statistics.median(r["arms"][arm]["last_quarter"] for r in rows),
            "r_intact": statistics.median(r["arms"][arm]["r_intact"] for r in rows),
            "A": statistics.median(r["arms"][arm]["allocation"]["A"] for r in rows),
        }
        for arm in ARMS
    }
    summary = {
        "selected_cell": cell_name,
        "seeds_total": len(rows),
        "seeds_no_pressure": sum(no_p),
        "validity_gates": gates,
        "counts": {
            "row1_competence": c1,
            "row2_n1_maintenance_use": c2,
            "row3_yoked_cascade": c3,
            "all_rows_simultaneous": c_all,
            "required": REQUIRED_SEEDS,
        },
        "medians_key": {
            "pre_dev_pressure_whole": statistics.median(r["pre_dev_pressure_whole"] for r in rows),
            "pressure_whole": medians["pressure"]["whole_horizon"],
            "pressure_at_h": medians["pressure"]["at_horizon"],
            "no_write_whole": medians["no_write"]["whole_horizon"],
            "no_write_at_h": medians["no_write"]["at_horizon"],
            "maintenance_use_whole": statistics.median(r["maintenance_use_whole"] for r in rows),
            "cascade_yoked_lq": statistics.median(r["cascade_yoked_lq"] for r in rows),
            "cascade_t_yoked_lq": statistics.median(r["cascade_t_yoked_lq"] for r in rows),
        },
        "medians_by_arm": medians,
        "verdict": verdict,
    }
    save_json(output / "summary.json", summary)
    print(json.dumps({k: v for k, v in summary.items() if k != "medians_by_arm"}, indent=2))


def audit_and_replay(directory: Path) -> None:
    freeze = require_freeze()
    man = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
    if man.get("source_hashes") != freeze["source_hashes"]:
        raise RuntimeError("Stored hashes do not match current freeze")
    audited = 0
    replayed = 0
    for seed in man["audit_trace_seeds"]:
        stored = json.loads((directory / f"seed_{seed}.json").read_text(encoding="utf-8"))
        for arm_name, arm_rec in stored["arms"].items():
            assert audit_trace(directory / f"trace_{seed}_{arm_name}.jsonl", arm_rec)["passed"]
            audited += 1
        with np.load(directory / f"acquired_{seed}.npz", allow_pickle=False) as arc:
            task = torch.from_numpy(arc["task"].copy())
            r_dep = torch.from_numpy(arc["r_deployed"].copy())
            labels = torch.from_numpy(arc["evaluator_labels"].copy())
        rep = evaluate_suite(seed, task, r_dep, labels, trace_dir=None)
        for arm_name in ARMS:
            assert rep["arms"][arm_name] == stored["arms"][arm_name], (seed, arm_name)
            replayed += 1
    out = {"passed": True, "audited_seeds": man["audit_trace_seeds"],
           "audited_jsonl_traces": audited, "replayed_arms_without_retraining": replayed}
    save_json(directory / "audit_replay.json", out)
    print(json.dumps(out, indent=2))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=("engineering", "confirmatory", "audit_replay"))
    parser.add_argument("output", type=Path)
    parser.add_argument("--engineering", type=Path)
    args = parser.parse_args()
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    if args.stage == "engineering":
        engineering(args.output)
    elif args.stage == "confirmatory":
        confirmatory(args.output, args.engineering)
    else:
        audit_and_replay(args.output)


if __name__ == "__main__":
    main()
