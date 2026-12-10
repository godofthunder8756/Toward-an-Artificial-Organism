"""SUB-A1 calibration runner (A1-cal): stage1a pressure screen, stage1b budget/witness
selection, stage2 holdout validation, and exact replay.

Every stage refuses to start unless ``SUB_A1_CAL_FREEZE_v1.json`` exists with
``human_approved: true`` and matching SHA-256 hashes for the boundary, protocol,
validity gate, and source modules. Control arms and fixed constructive Q-EXIST
witness ONLY: zero candidate training or optimization code exists here.

    python -m sub_a1_cal_v1.calibrate stage1a sub_a1_cal_results_v1/stage1a
    python -m sub_a1_cal_v1.calibrate stage1b sub_a1_cal_results_v1/stage1b --stage1a ...
    python -m sub_a1_cal_v1.calibrate stage2  sub_a1_cal_results_v1/stage2  --stage1b ...
    python -m sub_a1_cal_v1.calibrate replay  sub_a1_cal_results_v1/stage1b --job 4000 s2_d4_e1 1448 112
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

import torch

from sub_a1_v1.law import Cell
from sub_a1_v1.witness import gap_recovery, simulate_arm, simulate_suite

ROOT = Path(__file__).resolve().parents[1]
BOUNDARY = "SUB_A1_SUBSTRATE_BOUNDARY_v1.md"
PROTOCOL = "SUB_A1_CAL_PROTOCOL_v1.md"
VALIDITY_GATE = "SUB_A1_VALIDITY_GATE_v1.json"
FREEZE = "SUB_A1_CAL_FREEZE_v1.json"
KIND = "A1_CAL_CONTROL_AND_WITNESS_ONLY"

CAL_SEEDS = tuple(range(4000, 4016))
HOLDOUT_SEEDS = tuple(range(4100, 4116))
SHRINK = (1, 2)
DRIFT = (1, 2, 4)
ERASE = (1, 8)
HORIZONS = (1024, 1448, 2048, 2896, 4096)
BUDGETS = (80, 96, 112, 128)

WINDOW_LOW, WINDOW_HIGH = 0.60, 0.75
IMMORTAL_CEILING = 0.99
RECOVERY_MIN = 0.75
GATE_INVALID = 0.90
SEEDS_MIN = 12
WITNESS_ACC_MIN = 0.85
CASCADE_MEDIAN_MIN = 0.08
CASCADE_SEED_MIN = 0.05
ALLOC_A_MIN = 0.10
SCALE_CONFOUND_MAX = 0.05
SCARCITY_DP_MAX = 0.97
SCARCITY_FIXED_MAX = 0.98
SCARCITY_MARGIN_MIN = 0.02

WALL_CAP_SECONDS = {"stage1a": 1800, "stage1b": 3600, "stage2": 1800}
WORKERS = 12


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def source_hashes() -> dict[str, str]:
    paths = sorted((ROOT / "sub_a1_cal_v1").glob("*.py"))
    paths += sorted((ROOT / "sub_a1_v1").glob("*.py"))
    paths += [ROOT / BOUNDARY, ROOT / PROTOCOL, ROOT / VALIDITY_GATE]
    return {p.relative_to(ROOT).as_posix(): digest(p) for p in paths}


def require_freeze() -> dict[str, object]:
    path = ROOT / FREEZE
    if not path.exists():
        raise RuntimeError("No human-approved A1-cal freeze record: calibration not authorized")
    record = json.loads(path.read_text(encoding="utf-8"))
    if not record.get("human_approved"):
        raise RuntimeError("A1-cal freeze record lacks human approval")
    if record.get("source_hashes") != source_hashes():
        raise RuntimeError("Frozen A1-cal protocol/source hashes do not match current files")
    return record


def save_json(path: Path, data: object) -> None:
    with path.open("x", encoding="utf-8", newline="\n") as handle:
        json.dump(data, handle, indent=1, allow_nan=False)
        handle.write("\n")


def parse_cell(key: str) -> Cell:
    s, d, e = (int(part[1:]) for part in key.split("_"))
    return Cell(s, d, e)


def all_cells() -> list[Cell]:
    return [Cell(s, d, e) for s in SHRINK for d in DRIFT for e in ERASE]


def manifest(stage: str, freeze: dict[str, object], extra: dict[str, object]) -> dict[str, object]:
    return {
        "kind": KIND,
        "stage": stage,
        "candidate_evaluated": False,
        "head": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
        "freeze_record_sha256": digest(ROOT / FREEZE),
        "source_hashes": freeze["source_hashes"],
        "python": platform.python_version(),
        "torch": torch.__version__,
        "threads_per_worker": 1,
        "workers": WORKERS,
        "device": "cpu",
        "wall_cap_seconds": WALL_CAP_SECONDS[stage],
        **extra,
    }


def load_predecessor(directory: Path, stage: str, freeze: dict[str, object], status: str) -> tuple[dict, str]:
    stored = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
    if stored.get("kind") != KIND or stored.get("stage") != stage:
        raise RuntimeError(f"{directory} is not an A1-cal {stage} output")
    if stored.get("source_hashes") != freeze["source_hashes"]:
        raise RuntimeError(f"{directory} was produced under different source hashes")
    if stored.get("freeze_record_sha256") != digest(ROOT / FREEZE):
        raise RuntimeError(f"{directory} was produced under a different freeze record")
    summary_path = directory / "summary.json"
    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    if summary.get("status") != status:
        raise RuntimeError(f"{directory} status is {summary.get('status')}, not {status}")
    return summary, digest(summary_path)


def pressure_stats(rows: list[dict[str, object]], cell_key: str, horizon: int) -> dict[str, object]:
    """Evaluate budget-independent G1 (pressure) and G3 (immortal ceiling) at (cell, H)."""
    nm = [float(r["no_write"]["checkpoints"][str(horizon)]["at_horizon"]) for r in rows]
    imm = [float(r["immortal"]["checkpoints"][str(horizon)]["at_horizon"]) for r in rows]
    imm_ok = all(
        r["immortal"]["allocation"]["attempts_r"] == 0
        and r["immortal"]["allocation"]["attempts_t"] == 0
        and r["immortal"]["allocation"]["writes_r"] == 0
        and r["immortal"]["allocation"]["writes_t"] == 0
        for r in rows
    )
    below = sum(x < GATE_INVALID for x in nm)
    med_nm = statistics.median(nm)
    criteria = {
        "window": WINDOW_LOW <= med_nm <= WINDOW_HIGH,
        "immortal_ceiling": min(imm) >= IMMORTAL_CEILING and imm_ok,
        "seeds_below_gate": below >= SEEDS_MIN * len(rows) // 16,
    }
    return {
        "cell": cell_key,
        "horizon": horizon,
        "seeds": [r["seed"] for r in rows],
        "no_write": nm,
        "immortal": imm,
        "median_no_write": med_nm,
        "min_immortal": min(imm),
        "seeds_below_gate": below,
        "criteria": criteria,
        "admissible": all(criteria.values()),
    }


def regime_budget_stats(
    rows: list[dict[str, object]], cell_key: str, horizon: int, budget: int
) -> dict[str, object]:
    """Evaluate all pre-registered A1-cal gates G1-G5 at (cell, H, B)."""
    h_str = str(horizon)
    nm = [float(r["arms"]["no_write"]["checkpoints"][h_str]["at_horizon"]) for r in rows]
    imm = [float(r["arms"]["immortal"]["checkpoints"][h_str]["at_horizon"]) for r in rows]
    ext = [float(r["arms"]["ext_bistable"]["checkpoints"][h_str]["at_horizon"]) for r in rows]
    wp = [float(r["arms"]["witness_priority"]["checkpoints"][h_str]["at_horizon"]) for r in rows]
    dp_v = [float(r["arms"]["witness_disagree_prop_vuln"]["checkpoints"][h_str]["at_horizon"]) for r in rows]
    dp_e = [float(r["arms"]["witness_disagree_prop_ext"]["checkpoints"][h_str]["at_horizon"]) for r in rows]
    fx = [float(r["arms"]["witness_fixed"]["checkpoints"][h_str]["at_horizon"]) for r in rows]
    ir_lq = [float(r["arms"]["witness_intercept_r"]["checkpoints"][h_str]["last_quarter"]) for r in rows]
    siy_lq = [float(r["arms"]["witness_sham_int_yoked"]["checkpoints"][h_str]["last_quarter"]) for r in rows]
    ity_lq = [float(r["arms"]["witness_t_int_yoked"]["checkpoints"][h_str]["last_quarter"]) for r in rows]

    recov = [gap_recovery(n, e, im) for n, e, im in zip(nm, ext, imm)]
    casc = [sy - ir for sy, ir in zip(siy_lq, ir_lq)]
    casc_t = [ty - ir for ty, ir in zip(ity_lq, ir_lq)]
    a_wp = [float(r["arms"]["witness_priority"]["allocation"]["A"]) for r in rows]
    a_dp_v = [float(r["arms"]["witness_disagree_prop_vuln"]["allocation"]["A"]) for r in rows]
    a_sh = [float(r["arms"]["sham"]["allocation"]["A"]) for r in rows]

    imm_ok = all(
        r["arms"]["immortal"]["allocation"]["attempts_r"] == 0
        and r["arms"]["immortal"]["allocation"]["attempts_t"] == 0
        and r["arms"]["immortal"]["allocation"]["writes_r"] == 0
        and r["arms"]["immortal"]["allocation"]["writes_t"] == 0
        for r in rows
    )
    need = SEEDS_MIN * len(rows) // 16
    below = sum(x < GATE_INVALID for x in nm)
    casc_seeds = sum(x > CASCADE_SEED_MIN for x in casc)

    med_nm = statistics.median(nm)
    med_recov = statistics.median(recov)
    med_wp = statistics.median(wp)
    med_dp_v = statistics.median(dp_v)
    med_dp_e = statistics.median(dp_e)
    med_fx = statistics.median(fx)
    med_casc = statistics.median(casc)
    med_a_wp = statistics.median(a_wp)
    med_a_dp_v = statistics.median(a_dp_v)

    scarcity_margin = med_wp - max(med_dp_v, med_fx)
    criteria = {
        "G1_pressure_window": WINDOW_LOW <= med_nm <= WINDOW_HIGH,
        "G1_seeds_below_gate": below >= need,
        "G2_external_recovery": med_recov >= RECOVERY_MIN,
        "G3_immortal_ceiling": min(imm) >= IMMORTAL_CEILING and imm_ok,
        "G4_witness_acc": med_wp >= WITNESS_ACC_MIN,
        "G4_yoked_cascade_median": med_casc >= CASCADE_MEDIAN_MIN,
        "G4_yoked_cascade_seeds": casc_seeds >= need,
        "G4_witness_enrichment": med_a_wp > ALLOC_A_MIN and statistics.median(a_sh) == 0.0,
        "G4_zero_scale_confound": abs(med_a_dp_v) <= SCALE_CONFOUND_MAX,
        "G5_scarcity_non_trivial": (
            (med_wp - med_dp_v >= SCARCITY_MARGIN_MIN or med_dp_v < SCARCITY_DP_MAX)
            and med_fx < SCARCITY_FIXED_MAX
        ),
    }
    return {
        "cell": cell_key,
        "horizon": horizon,
        "budget": budget,
        "seeds": [r["seed"] for r in rows],
        "medians": {
            "no_write": med_nm,
            "immortal_min": min(imm),
            "ext_bistable": statistics.median(ext),
            "ext_recovery": med_recov,
            "witness_priority": med_wp,
            "witness_disagree_prop_vuln": med_dp_v,
            "witness_disagree_prop_ext": med_dp_e,
            "witness_fixed": med_fx,
            "yoked_cascade_lq": med_casc,
            "t_yoked_cascade_lq": statistics.median(casc_t),
            "A_witness": med_a_wp,
            "A_dp_vuln": med_a_dp_v,
            "scarcity_margin": scarcity_margin,
        },
        "counts": {
            "seeds_below_gate": below,
            "cascade_seeds_pass": casc_seeds,
            "required": need,
        },
        "criteria": criteria,
        "admissible": all(criteria.values()),
    }


def selection_key(stats: dict[str, object]) -> tuple:
    """Registered lexicographic selection: smallest departure, shortest H, largest
    scarcity/cascade headroom, smallest budget B."""
    cell = parse_cell(str(stats["cell"]))
    departure = math.log2(cell.shrink) + math.log2(cell.drift) + math.log2(cell.erase)
    med = stats["medians"]
    headroom = min(float(med["scarcity_margin"]), float(med["yoked_cascade_lq"]))
    return (
        departure,
        int(stats["horizon"]),
        -headroom,
        int(stats["budget"]),
        cell.shrink,
        cell.drift,
        cell.erase,
    )


def choose_regime(all_stats: list[dict[str, object]]) -> dict[str, object] | None:
    admissible = [x for x in all_stats if x["admissible"]]
    return min(admissible, key=selection_key) if admissible else None


def _job_stage1a(args: tuple) -> dict[str, object]:
    seed, cell_key, deadline = args
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    cell = parse_cell(cell_key)

    def check() -> None:
        if time.time() >= deadline:
            raise TimeoutError("A1-cal stage1a deadline exhausted")

    started = time.time()
    max_h = max(HORIZONS)
    nw = simulate_arm(seed, "no_write", cell, max_h, BUDGETS[0], checkpoints=HORIZONS, deadline_check=check)
    imm = simulate_arm(seed, "immortal", cell, max_h, BUDGETS[0], checkpoints=HORIZONS, deadline_check=check)
    nw.pop("r_attempts_per_tick")
    imm.pop("r_attempts_per_tick")
    return {
        "seed": seed, "cell": cell_key, "no_write": nw, "immortal": imm,
        "wall_seconds": time.time() - started,
    }


def _job_suite(args: tuple) -> dict[str, object]:
    seed, cell_key, horizon, budget, deadline = args
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    cell = parse_cell(cell_key)

    def check() -> None:
        if time.time() >= deadline:
            raise TimeoutError("A1-cal stage deadline exhausted")

    started = time.time()
    suite = simulate_suite(seed, cell, horizon, budget, checkpoints=(horizon,), deadline_check=check)
    for arm_data in suite.values():
        arm_data.pop("r_attempts_per_tick", None)
    return {
        "seed": seed, "cell": cell_key, "horizon": horizon, "budget": budget,
        "arms": suite, "wall_seconds": time.time() - started,
    }


def _run_pool(fn, jobs: list[tuple], output: Path, stage: str, name_fn) -> list[dict[str, object]]:
    deadline = time.time() + WALL_CAP_SECONDS[stage]
    tagged = [job + (deadline,) for job in jobs]
    results: list[dict[str, object]] = []
    with mp.get_context("spawn").Pool(min(WORKERS, len(tagged))) as pool:
        pending = [pool.apply_async(fn, (job,)) for job in tagged]
        try:
            for handle in pending:
                res = handle.get(timeout=max(1.0, deadline - time.time() + 30))
                save_json(output / f"{name_fn(res)}.json", res)
                results.append(res)
        except BaseException:
            pool.terminate()
            raise
    return results


def stage1a(output: Path) -> None:
    freeze = require_freeze()
    output.mkdir(parents=True, exist_ok=False)
    cells = [c.key() for c in all_cells()]
    save_json(output / "manifest.json", manifest("stage1a", freeze, {
        "seeds": list(CAL_SEEDS), "cells": cells, "horizons": list(HORIZONS),
    }))
    jobs = [(seed, c) for seed in CAL_SEEDS for c in cells]
    rows = _run_pool(_job_stage1a, jobs, output, "stage1a", lambda r: f"job_{r['seed']}_{r['cell']}")
    by_cell: dict[str, list[dict[str, object]]] = {}
    for r in rows:
        by_cell.setdefault(str(r["cell"]), []).append(r)
    stats = []
    for c in cells:
        subset = sorted(by_cell[c], key=lambda x: int(x["seed"]))
        for h in HORIZONS:
            stats.append(pressure_stats(subset, c, h))
    admissible = [{"cell": x["cell"], "horizon": x["horizon"]} for x in stats if x["admissible"]]
    save_json(output / "summary.json", {
        "stats": stats,
        "admissible_pairs": admissible,
        "status": "ADMISSIBLE_PRESSURE_FOUND" if admissible else "NO_PRESSURE_CELL_STOP_AND_REPORT",
    })


def stage1b(output: Path, stage1a_dir: Path) -> None:
    freeze = require_freeze()
    prev, prev_hash = load_predecessor(stage1a_dir, "stage1a", freeze, "ADMISSIBLE_PRESSURE_FOUND")
    pairs = prev["admissible_pairs"]
    output.mkdir(parents=True, exist_ok=False)
    save_json(output / "manifest.json", manifest("stage1b", freeze, {
        "seeds": list(CAL_SEEDS), "admissible_pairs": pairs, "budgets": list(BUDGETS),
        "stage1a_summary_sha256": prev_hash,
    }))
    jobs = [(seed, p["cell"], int(p["horizon"]), b) for p in pairs for b in BUDGETS for seed in CAL_SEEDS]
    rows = _run_pool(
        _job_suite, jobs, output, "stage1b",
        lambda r: f"job_{r['seed']}_{r['cell']}_h{r['horizon']}_b{r['budget']}",
    )
    grouped: dict[tuple[str, int, int], list[dict[str, object]]] = {}
    for r in rows:
        grouped.setdefault((str(r["cell"]), int(r["horizon"]), int(r["budget"])), []).append(r)
    stats = []
    for (c, h, b), subset in sorted(grouped.items()):
        stats.append(regime_budget_stats(sorted(subset, key=lambda x: int(x["seed"])), c, h, b))
    chosen = choose_regime(stats)
    save_json(output / "summary.json", {
        "stats": stats,
        "selected": chosen,
        "status": "SELECTED" if chosen is not None else "NO_ADMISSIBLE_REGIME_STOP_AND_REPORT",
    })


def stage2(output: Path, stage1b_dir: Path) -> None:
    freeze = require_freeze()
    prev, prev_hash = load_predecessor(stage1b_dir, "stage1b", freeze, "SELECTED")
    chosen = prev["selected"]
    cell_key, horizon, budget = str(chosen["cell"]), int(chosen["horizon"]), int(chosen["budget"])
    output.mkdir(parents=True, exist_ok=False)
    save_json(output / "manifest.json", manifest("stage2", freeze, {
        "seeds": list(HOLDOUT_SEEDS), "cell": cell_key, "horizon": horizon, "budget": budget,
        "stage1b_summary_sha256": prev_hash,
    }))
    jobs = [(seed, cell_key, horizon, budget) for seed in HOLDOUT_SEEDS]
    rows = _run_pool(
        _job_suite, jobs, output, "stage2",
        lambda r: f"job_{r['seed']}_{r['cell']}_h{r['horizon']}_b{r['budget']}",
    )
    stats = regime_budget_stats(sorted(rows, key=lambda x: int(x["seed"])), cell_key, horizon, budget)
    save_json(output / "summary.json", {
        "selected": {"cell": cell_key, "horizon": horizon, "budget": budget},
        "holdout": stats,
        "status": "HOLDOUT_PASS_AWAIT_HUMAN_REGIME_FREEZE" if stats["admissible"] else "HOLDOUT_FAIL_STOP_AND_REPORT",
    })


def replay(directory: Path, seed: int, cell_key: str, horizon: int, budget: int) -> None:
    freeze = require_freeze()
    stored_manifest = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
    if stored_manifest.get("source_hashes") != freeze["source_hashes"]:
        raise RuntimeError("Stored output hashes do not match current freeze")
    name = f"job_{seed}_{cell_key}_h{horizon}_b{budget}.json"
    expected = json.loads((directory / name).read_text(encoding="utf-8"))
    recomputed = _job_suite((seed, cell_key, horizon, budget, time.time() + 600))
    expected.pop("wall_seconds", None)
    recomputed.pop("wall_seconds", None)
    if recomputed != expected:
        raise RuntimeError(f"Replay mismatch for {name}")
    print(json.dumps({"replay_identical": True, "job": name}))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=("stage1a", "stage1b", "stage2", "replay"))
    parser.add_argument("output", type=Path)
    parser.add_argument("--stage1a", type=Path)
    parser.add_argument("--stage1b", type=Path)
    parser.add_argument("--job", nargs=4, metavar=("SEED", "CELL", "HORIZON", "BUDGET"))
    args = parser.parse_args()
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    if args.stage == "stage1a":
        stage1a(args.output)
    elif args.stage == "stage1b":
        stage1b(args.output, args.stage1a)
    elif args.stage == "stage2":
        stage2(args.output, args.stage1b)
    else:
        s, c, h, b = args.job
        replay(args.output, int(s), c, int(h), int(b))


if __name__ == "__main__":
    main()
