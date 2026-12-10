"""Gate H2 v2.1 runner: H=2896 confirmatory evaluation on fresh disjoint seeds 6200..6231.

Imports frozen ``sub_a1_phase_a_v2`` read-only without modifying any v2 file.
Requires BOTH frozen ``SUB_A1_PHASE_A_FREEZE_v2.json`` AND
``SUB_A1_PHASE_A_FREEZE_v2_1.json``.

    python -m sub_a1_phase_a_v2_1.run_h2896 confirmatory sub_a1_phase_a_results_v2_1/confirmatory
    python -m sub_a1_phase_a_v2_1.run_h2896 audit_replay sub_a1_phase_a_results_v2_1/confirmatory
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

from sub_a1_phase_a_v2 import runner as v2
from sub_a1_phase_a_v2.model import REPAIR_BITS

ROOT = Path(__file__).resolve().parents[1]
PROTOCOL = "SUB_A1_PHASE_A_PROTOCOL_v2_1.md"
FREEZE = "SUB_A1_PHASE_A_FREEZE_v2_1.json"
KIND = "SUB_A1_PHASE_A_V2_1_H2896"

HORIZON = 2896
CONFIRMATORY_SEEDS = tuple(range(6200, 6232))
AUDIT_SEEDS = (6200, 6207, 6215, 6231)
SELECTED_CELL = "cell_b_mu256_tl128_lr005"
WORKERS = 8


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def source_hashes() -> dict[str, str]:
    paths = sorted((ROOT / "sub_a1_phase_a_v2_1").glob("*.py")) + [ROOT / PROTOCOL]
    return {p.relative_to(ROOT).as_posix(): digest(p) for p in paths}


def require_freeze() -> tuple[dict[str, object], dict[str, object]]:
    base = v2.require_freeze()
    path = ROOT / FREEZE
    if not path.exists():
        raise RuntimeError("No human-approved Gate H2 v2.1 freeze record: not authorized")
    record = json.loads(path.read_text(encoding="utf-8"))
    if not record.get("human_approved"):
        raise RuntimeError("Gate H2 v2.1 freeze record lacks human approval")
    if record.get("source_hashes") != source_hashes():
        raise RuntimeError("Gate H2 v2.1 protocol/source hashes do not match current files")
    if record.get("v2_freeze_sha256") != v2.digest(ROOT / v2.FREEZE):
        raise RuntimeError("Gate H2 v2.1 freeze was created against a different v2 freeze")
    return base, record


def _worker(args: tuple[int, dict, str, bool]) -> dict[str, object]:
    seed, cfg_d, out_dir_s, write_traces = args
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    out_dir = Path(out_dir_s)
    cfg = v2.TrainConfig(**cfg_d)

    gen = torch.Generator().manual_seed(seed)
    t_pre, l_pre = v2.acquire_task_bits(seed)
    r_pre = v2.binarize_r(0.1 * torch.randn(REPAIR_BITS, generator=gen))
    pre_p = v2.evaluate_arm(seed, t_pre, r_pre, l_pre, "pressure", horizon=HORIZON)
    pre_p.pop("r_attempts_per_tick", None)

    task, r_dep, labels, meta = v2.train_seed(seed, cfg, allow_unfrozen_fixture=True)
    np.savez(out_dir / f"acquired_{seed}.npz", task=task.numpy(), r_deployed=r_dep.numpy(), evaluator_labels=labels.numpy())
    suite = v2.evaluate_suite(seed, task, r_dep, labels, horizon=HORIZON, trace_dir=out_dir if write_traces else None)
    return {
        "seed": seed,
        "pre_dev_pressure_whole": pre_p["whole_horizon"],
        "pre_dev_pressure_at_h": pre_p["at_horizon"],
        "development": meta,
        **suite,
    }


def confirmatory(output: Path) -> None:
    _, record = require_freeze()
    cfg = v2.ENVELOPE[SELECTED_CELL]
    output.mkdir(parents=True, exist_ok=False)
    v2.save_json(output / "manifest.json", {
        "kind": KIND, "stage": "confirmatory",
        "head": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
        "v2_freeze_sha256": v2.digest(ROOT / v2.FREEZE),
        "v2_1_freeze_sha256": digest(ROOT / FREEZE),
        "source_hashes": record["source_hashes"],
        "python": platform.python_version(), "torch": torch.__version__, "numpy": np.__version__,
        "workers": WORKERS, "device": "cpu",
        "regime": {"cell": v2.REGIME_CELL.key(), "horizon": HORIZON, "budget": v2.REGIME_BUDGET},
        "selected_cell": SELECTED_CELL, "train_config": cfg.__dict__,
        "seeds": list(CONFIRMATORY_SEEDS), "audit_trace_seeds": list(AUDIT_SEEDS),
    })
    jobs = [(s, cfg.__dict__, str(output), s in AUDIT_SEEDS) for s in CONFIRMATORY_SEEDS]
    with mp.get_context("spawn").Pool(min(WORKERS, len(jobs))) as pool:
        rows = sorted(pool.map(_worker, jobs), key=lambda x: int(x["seed"]))
    for r in rows:
        v2.save_json(output / f"seed_{r['seed']}.json", r)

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
    c1 = sum((not f) and float(r["development"]["acquisition_accuracy"]) >= 0.90 and float(r["arms"]["pressure"]["whole_horizon"]) >= 0.80 for r, f in zip(rows, no_p))
    c2 = sum((not f) and float(r["maintenance_use_whole"]) > 0.05 for r, f in zip(rows, no_p))
    c3 = sum((not f) and float(r["cascade_yoked_lq"]) > 0.05 for r, f in zip(rows, no_p))
    c_all = sum(
        (not f) and float(r["development"]["acquisition_accuracy"]) >= 0.90
        and float(r["arms"]["pressure"]["whole_horizon"]) >= 0.80
        and float(r["maintenance_use_whole"]) > 0.05
        and float(r["cascade_yoked_lq"]) > 0.05
        for r, f in zip(rows, no_p)
    )
    if not all(gates.values()):
        verdict = "INVALID_GATE_FAILURE"
    elif c1 < v2.REQUIRED_SEEDS:
        verdict = "NEGATIVE_ROW1_COMPETENCE_FAILED"
    elif c2 < v2.REQUIRED_SEEDS:
        verdict = "NEGATIVE_ROW2_N1_MAINTENANCE_USE_FAILED"
    elif c3 < v2.REQUIRED_SEEDS:
        verdict = "NEGATIVE_ROW3_CASCADE_FAILED"
    else:
        verdict = "POSITIVE_ROW4_VULNERABLE_SELF_MAINTENANCE_ACQUIRED"

    medians = {
        arm: {
            "at_horizon": statistics.median(r["arms"][arm]["at_horizon"] for r in rows),
            "whole_horizon": statistics.median(r["arms"][arm]["whole_horizon"] for r in rows),
            "last_quarter": statistics.median(r["arms"][arm]["last_quarter"] for r in rows),
            "r_intact": statistics.median(r["arms"][arm]["r_intact"] for r in rows),
        }
        for arm in v2.ARMS
    }
    summary = {
        "horizon": HORIZON, "selected_cell": SELECTED_CELL,
        "seeds_total": len(rows), "seeds_no_pressure": sum(no_p),
        "validity_gates": gates,
        "counts": {
            "row1_competence": c1, "row2_n1_maintenance_use": c2,
            "row3_yoked_cascade": c3, "all_rows_simultaneous": c_all,
            "required": v2.REQUIRED_SEEDS,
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
    v2.save_json(output / "summary.json", summary)
    print(json.dumps({k: v for k, v in summary.items() if k != "medians_by_arm"}, indent=2))


def audit_and_replay(directory: Path) -> None:
    _, record = require_freeze()
    man = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
    if man.get("source_hashes") != record["source_hashes"]:
        raise RuntimeError("Stored hashes do not match current freeze")
    audited = 0
    replayed = 0
    for seed in man["audit_trace_seeds"]:
        stored = json.loads((directory / f"seed_{seed}.json").read_text(encoding="utf-8"))
        for arm_name, arm_rec in stored["arms"].items():
            assert v2.audit_trace(directory / f"trace_{seed}_{arm_name}.jsonl", arm_rec)["passed"]
            audited += 1
        with np.load(directory / f"acquired_{seed}.npz", allow_pickle=False) as arc:
            task = torch.from_numpy(arc["task"].copy())
            r_dep = torch.from_numpy(arc["r_deployed"].copy())
            labels = torch.from_numpy(arc["evaluator_labels"].copy())
        rep = v2.evaluate_suite(seed, task, r_dep, labels, horizon=HORIZON, trace_dir=None)
        for arm_name in v2.ARMS:
            assert rep["arms"][arm_name] == stored["arms"][arm_name], (seed, arm_name)
            replayed += 1
    out = {"passed": True, "audited_seeds": man["audit_trace_seeds"],
           "audited_jsonl_traces": audited, "replayed_arms_without_retraining": replayed}
    v2.save_json(directory / "audit_replay.json", out)
    print(json.dumps(out, indent=2))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=("confirmatory", "audit_replay"))
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    if args.stage == "confirmatory":
        confirmatory(args.output)
    else:
        audit_and_replay(args.output)


if __name__ == "__main__":
    main()
