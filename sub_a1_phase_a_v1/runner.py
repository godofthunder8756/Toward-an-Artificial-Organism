"""Gate H2 runner: SUB-A1 Phase A engineering (4200..4207), confirmatory (1000..1031),
fresh-instance replay, and independent JSONL trace audit.

    python -m sub_a1_phase_a_v1.runner engineering sub_a1_phase_a_results_v1/engineering
    python -m sub_a1_phase_a_v1.runner confirmatory sub_a1_phase_a_results_v1/confirmatory --engineering sub_a1_phase_a_results_v1/engineering
    python -m sub_a1_phase_a_v1.runner audit_replay sub_a1_phase_a_results_v1/confirmatory
"""
from __future__ import annotations

import argparse
import json
import multiprocessing as mp
import platform
import statistics
import subprocess
import time
from pathlib import Path

import numpy as np
import torch

from sub_a1_phase_a_v1 import audit, evaluate, train
from sub_a1_phase_a_v1.train import (
    CONFIRMATORY_SEEDS, ENGINEERING_SEEDS, FREEZE, REGIME_BUDGET, REGIME_CELL,
    REGIME_HORIZON, ROOT, TrainConfig, binarize_r, digest, require_freeze,
    train_seed,
)
from sub_a1_v1.model import REPAIR_BITS
from sub_a1_v1.witness import acquire_task_bits

KIND = "SUB_A1_PHASE_A_Q_LEARN_V1"
WORKERS = 8
REQUIRED_SEEDS = 23
AUDIT_SEEDS = (1000, 1007, 1015, 1031)

ENVELOPE: dict[str, TrainConfig] = {
    "cell_a_mu128_tl256_lr005": TrainConfig(meta_updates=128, traj_length=256, lr=0.05, budget=REGIME_BUDGET),
    "cell_b_mu256_tl128_lr002": TrainConfig(meta_updates=256, traj_length=128, lr=0.02, budget=REGIME_BUDGET),
}


def save_json(path: Path, data: object) -> None:
    with path.open("x", encoding="utf-8", newline="\n") as handle:
        json.dump(data, handle, indent=2, allow_nan=False)
        handle.write("\n")


def _manifest(stage: str, freeze: dict[str, object], extra: dict[str, object]) -> dict[str, object]:
    return {
        "kind": KIND,
        "stage": stage,
        "head": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
        "freeze_sha256": digest(ROOT / FREEZE),
        "source_hashes": freeze["source_hashes"],
        "python": platform.python_version(),
        "torch": torch.__version__,
        "numpy": np.__version__,
        "threads_per_worker": 1,
        "workers": WORKERS,
        "device": "cpu",
        "regime": {"cell": REGIME_CELL.key(), "horizon": REGIME_HORIZON, "budget": REGIME_BUDGET},
        **extra,
    }


def _eng_worker(args: tuple[str, int, dict]) -> dict[str, object]:
    cell_name, seed, cfg_dict = args
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    cfg = TrainConfig(**cfg_dict)
    task, r_dep, labels, meta = train_seed(seed, cfg)
    p = evaluate.evaluate_arm(seed, task, r_dep, labels, "pressure")
    p.pop("r_attempts_per_tick", None)
    return {
        "cell_name": cell_name,
        "seed": seed,
        "development": {k: v for k, v in meta.items() if k != "dev_bce_history"},
        "pressure_at_horizon": p["at_horizon"],
        "pressure_whole_horizon": p["whole_horizon"],
        "pressure_final_bce": p["final_bce"],
        "pressure_r_intact": p["r_intact"],
    }


def engineering(output: Path) -> None:
    freeze = require_freeze()
    output.mkdir(parents=True, exist_ok=False)
    save_json(output / "manifest.json", _manifest("engineering", freeze, {
        "seeds": list(ENGINEERING_SEEDS),
        "envelope": {k: v.__dict__ for k, v in ENVELOPE.items()},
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
    seed, cfg_dict, out_dir_str, write_traces = args
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    out_dir = Path(out_dir_str)
    cfg = TrainConfig(**cfg_dict)

    # Pre-development descriptive baseline (random binarized R before step 1)
    gen = torch.Generator().manual_seed(seed)
    t_pre, l_pre = acquire_task_bits(seed)
    r_pre = binarize_r(0.1 * torch.randn(REPAIR_BITS, generator=gen))
    pre_p = evaluate.evaluate_arm(seed, t_pre, r_pre, l_pre, "pressure")
    pre_p.pop("r_attempts_per_tick", None)

    task, r_dep, labels, meta = train_seed(seed, cfg)
    np.savez(
        out_dir / f"acquired_{seed}.npz",
        task=task.numpy(),
        r_deployed=r_dep.numpy(),
        evaluator_labels=labels.numpy(),
    )
    suite = evaluate.evaluate_seed_suite(
        seed, task, r_dep, labels,
        trace_dir=out_dir if write_traces else None,
    )
    return {
        "seed": seed,
        "pre_dev_pressure_whole": pre_p["whole_horizon"],
        "pre_dev_pressure_at_h": pre_p["at_horizon"],
        "pre_dev_A": pre_p["allocation"]["A"],
        "development": {k: v for k, v in meta.items() if k != "dev_bce_history"},
        **suite,
    }


def confirmatory(output: Path, eng_dir: Path) -> None:
    freeze = require_freeze()
    eng_man = json.loads((eng_dir / "manifest.json").read_text(encoding="utf-8"))
    if eng_man.get("source_hashes") != freeze["source_hashes"]:
        raise RuntimeError("Engineering hashes do not match current freeze")
    eng_sum = json.loads((eng_dir / "summary.json").read_text(encoding="utf-8"))
    cell_name = str(eng_sum["selected_cell"])
    cfg = ENVELOPE[cell_name]

    output.mkdir(parents=True, exist_ok=False)
    save_json(output / "manifest.json", _manifest("confirmatory", freeze, {
        "seeds": list(CONFIRMATORY_SEEDS),
        "selected_cell": cell_name,
        "train_config": cfg.__dict__,
        "audit_trace_seeds": list(AUDIT_SEEDS),
        "engineering_summary_sha256": digest(eng_dir / "summary.json"),
    }))
    jobs = [(s, cfg.__dict__, str(output), s in AUDIT_SEEDS) for s in CONFIRMATORY_SEEDS]
    with mp.get_context("spawn").Pool(min(WORKERS, len(jobs))) as pool:
        rows = sorted(pool.map(_conf_worker, jobs), key=lambda x: int(x["seed"]))
    for r in rows:
        save_json(output / f"seed_{r['seed']}.json", r)

    # Evaluate validity gates G1-G4 and ordered go/no-go rows 0-4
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

    no_pressure = [x >= 0.90 for x in nw_at]
    row1_pass = [
        (not np_flag)
        and float(r["development"]["acquisition_accuracy"]) >= 0.90
        and float(r["arms"]["pressure"]["whole_horizon"]) >= 0.80
        for r, np_flag in zip(rows, no_pressure)
    ]
    row2_pass = [
        (not np_flag) and float(r["maintenance_use_whole"]) > 0.05
        for r, np_flag in zip(rows, no_pressure)
    ]
    row3_pass = [
        (not np_flag) and float(r["cascade_yoked_lq"]) > 0.05
        for r, np_flag in zip(rows, no_pressure)
    ]

    c1, c2, c3 = sum(row1_pass), sum(row2_pass), sum(row3_pass)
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
        for arm in evaluate.PHASE_A_ARMS
    }
    summary = {
        "selected_cell": cell_name,
        "seeds_total": len(rows),
        "seeds_no_pressure": sum(no_pressure),
        "validity_gates": gates,
        "counts": {
            "row1_competence": c1,
            "row2_n1_maintenance_use": c2,
            "row3_yoked_cascade": c3,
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
            "allocation_A_pressure": medians["pressure"]["A"],
            "allocation_D_descriptive": statistics.median(r["allocation_D_descriptive"] for r in rows),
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
        raise RuntimeError("Stored confirmatory hashes do not match current freeze")

    audited_traces = 0
    replayed_arms = 0
    for seed in man["audit_trace_seeds"]:
        stored = json.loads((directory / f"seed_{seed}.json").read_text(encoding="utf-8"))
        # 1. Independent tick-level JSONL trace audit for all 12 arms
        for arm_name, arm_rec in stored["arms"].items():
            res = audit.audit_trace(directory / f"trace_{seed}_{arm_name}.jsonl", arm_rec)
            assert res["passed"] is True
            audited_traces += 1
        # 2. Fresh-instance replay from saved .npz checkpoint WITHOUT retraining
        with np.load(directory / f"acquired_{seed}.npz", allow_pickle=False) as arc:
            task = torch.from_numpy(arc["task"].copy())
            r_dep = torch.from_numpy(arc["r_deployed"].copy())
            labels = torch.from_numpy(arc["evaluator_labels"].copy())
        replayed = evaluate.evaluate_seed_suite(seed, task, r_dep, labels, trace_dir=None)
        for arm_name in evaluate.PHASE_A_ARMS:
            assert replayed["arms"][arm_name] == stored["arms"][arm_name], (seed, arm_name)
            replayed_arms += 1

    report = {
        "passed": True,
        "audited_seeds": man["audit_trace_seeds"],
        "audited_jsonl_traces": audited_traces,
        "replayed_arms_without_retraining": replayed_arms,
    }
    save_json(directory / "audit_replay.json", report)
    print(json.dumps(report, indent=2))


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
