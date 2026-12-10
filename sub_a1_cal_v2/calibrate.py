"""Batched A1-cal v2 runner for Stage 1b, Stage 2 holdout, and cross-implementation replay.

Executes the EXACT unchanged frozen SUB_A1_SUBSTRATE_BOUNDARY_v1.md,
SUB_A1_CAL_PROTOCOL_v1.md, SUB_A1_VALIDITY_GATE_v1.json, and v1 Stage 1a output,
batching arms and budgets in ``batched.simulate_suite_multi_budget`` so Stage 1b
finishes well inside the frozen 3,600 s wall cap.

Requires BOTH the unchanged v1 freeze AND ``SUB_A1_CAL_FREEZE_v2.json``.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import multiprocessing as mp
import platform
import subprocess
import time
from pathlib import Path

import torch

from sub_a1_cal_v1 import calibrate as v1
from sub_a1_cal_v2.batched import simulate_suite_multi_budget
from sub_a1_v1.witness import simulate_suite as simulate_suite_v1

ROOT = Path(__file__).resolve().parents[1]
FREEZE = "SUB_A1_CAL_FREEZE_v2.json"
KIND = "A1_CAL_V2_BATCHED_CONTROL_AND_WITNESS_ONLY"
WORKERS = 8  # avoids LPE-core tail drag on 12-core hybrid CPU


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def source_hashes() -> dict[str, str]:
    paths = sorted((ROOT / "sub_a1_cal_v2").glob("*.py"))
    return {p.relative_to(ROOT).as_posix(): digest(p) for p in paths}


def require_freeze() -> tuple[dict[str, object], dict[str, object]]:
    base = v1.require_freeze()
    path = ROOT / FREEZE
    if not path.exists():
        raise RuntimeError("No human-approved A1-cal v2 freeze record: not authorized")
    record = json.loads(path.read_text(encoding="utf-8"))
    if not record.get("human_approved"):
        raise RuntimeError("A1-cal v2 freeze record lacks human approval")
    if record.get("source_hashes") != source_hashes():
        raise RuntimeError("A1-cal v2 source hashes do not match current files")
    if record.get("v1_freeze_sha256") != v1.digest(ROOT / v1.FREEZE):
        raise RuntimeError("A1-cal v2 freeze was made against a different v1 freeze")
    return base, record


def manifest(stage: str, record: dict[str, object], extra: dict[str, object]) -> dict[str, object]:
    return {
        "kind": KIND,
        "stage": stage,
        "candidate_evaluated": False,
        "head": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
        "v1_freeze_sha256": v1.digest(ROOT / v1.FREEZE),
        "v2_freeze_sha256": digest(ROOT / FREEZE),
        "source_hashes": record["source_hashes"],
        "python": platform.python_version(),
        "torch": torch.__version__,
        "threads_per_worker": 1,
        "workers": WORKERS,
        "device": "cpu",
        "wall_cap_seconds": v1.WALL_CAP_SECONDS[stage],
        **extra,
    }


def load_v2(directory: Path, stage: str, record: dict[str, object], status: str) -> tuple[dict, str]:
    stored = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
    if stored.get("kind") != KIND or stored.get("stage") != stage:
        raise RuntimeError(f"{directory} is not an A1-cal v2 {stage} output")
    if stored.get("source_hashes") != record["source_hashes"]:
        raise RuntimeError(f"{directory} was produced under different v2 source hashes")
    if stored.get("v2_freeze_sha256") != digest(ROOT / FREEZE):
        raise RuntimeError(f"{directory} was produced under a different v2 freeze record")
    summary_path = directory / "summary.json"
    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    if summary.get("status") != status:
        raise RuntimeError(f"{directory} status is {summary.get('status')}, not {status}")
    return summary, digest(summary_path)


def _job_multi_budget(args: tuple) -> list[dict[str, object]]:
    seed, cell_key, horizon, budgets, deadline = args
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    cell = v1.parse_cell(cell_key)

    def check() -> None:
        if time.time() >= deadline:
            raise TimeoutError("A1-cal v2 stage deadline exhausted")

    started = time.time()
    by_b = simulate_suite_multi_budget(seed, cell, horizon, budgets, checkpoints=(horizon,), deadline_check=check)
    wall = time.time() - started
    per_budget_wall = wall / len(budgets)
    return [
        {
            "seed": seed, "cell": cell_key, "horizon": horizon, "budget": b,
            "arms": by_b[b], "wall_seconds": per_budget_wall,
            "batch_wall_seconds": wall,
        }
        for b in budgets
    ]


def _run_pool(jobs: list[tuple], output: Path, stage: str) -> list[dict[str, object]]:
    deadline = time.time() + v1.WALL_CAP_SECONDS[stage]
    tagged = [job + (deadline,) for job in jobs]
    all_rows: list[dict[str, object]] = []
    with mp.get_context("spawn").Pool(min(WORKERS, len(tagged))) as pool:
        pending = [pool.apply_async(_job_multi_budget, (job,)) for job in tagged]
        try:
            for handle in pending:
                batch_rows = handle.get(timeout=max(1.0, deadline - time.time() + 30))
                for r in batch_rows:
                    name = f"job_{r['seed']}_{r['cell']}_h{r['horizon']}_b{r['budget']}.json"
                    v1.save_json(output / name, r)
                    all_rows.append(r)
        except BaseException:
            pool.terminate()
            raise
    return all_rows


def stage1b(output: Path, stage1a_dir: Path) -> None:
    base, record = require_freeze()
    prev, prev_hash = v1.load_predecessor(stage1a_dir, "stage1a", base, "ADMISSIBLE_PRESSURE_FOUND")
    pairs = prev["admissible_pairs"]
    output.mkdir(parents=True, exist_ok=False)
    v1.save_json(output / "manifest.json", manifest("stage1b", record, {
        "seeds": list(v1.CAL_SEEDS), "admissible_pairs": pairs,
        "budgets": list(v1.BUDGETS), "stage1a_summary_sha256": prev_hash,
    }))
    jobs = [(seed, p["cell"], int(p["horizon"]), v1.BUDGETS) for p in pairs for seed in v1.CAL_SEEDS]
    rows = _run_pool(jobs, output, "stage1b")
    grouped: dict[tuple[str, int, int], list[dict[str, object]]] = {}
    for r in rows:
        grouped.setdefault((str(r["cell"]), int(r["horizon"]), int(r["budget"])), []).append(r)
    stats = [
        v1.regime_budget_stats(sorted(subset, key=lambda x: int(x["seed"])), c, h, b)
        for (c, h, b), subset in sorted(grouped.items())
    ]
    chosen = v1.choose_regime(stats)
    v1.save_json(output / "summary.json", {
        "stats": stats,
        "selected": chosen,
        "status": "SELECTED" if chosen is not None else "NO_ADMISSIBLE_REGIME_STOP_AND_REPORT",
    })


def stage2(output: Path, stage1b_dir: Path) -> None:
    _, record = require_freeze()
    prev, prev_hash = load_v2(stage1b_dir, "stage1b", record, "SELECTED")
    chosen = prev["selected"]
    cell_key, horizon, budget = str(chosen["cell"]), int(chosen["horizon"]), int(chosen["budget"])
    output.mkdir(parents=True, exist_ok=False)
    v1.save_json(output / "manifest.json", manifest("stage2", record, {
        "seeds": list(v1.HOLDOUT_SEEDS), "cell": cell_key, "horizon": horizon,
        "budget": budget, "stage1b_summary_sha256": prev_hash,
    }))
    jobs = [(seed, cell_key, horizon, (budget,)) for seed in v1.HOLDOUT_SEEDS]
    rows = _run_pool(jobs, output, "stage2")
    stats = v1.regime_budget_stats(sorted(rows, key=lambda x: int(x["seed"])), cell_key, horizon, budget)
    v1.save_json(output / "summary.json", {
        "selected": {"cell": cell_key, "horizon": horizon, "budget": budget},
        "holdout": stats,
        "status": "HOLDOUT_PASS_AWAIT_HUMAN_REGIME_FREEZE" if stats["admissible"] else "HOLDOUT_FAIL_STOP_AND_REPORT",
    })


def replay_cross_check(directory: Path, seed: int, cell_key: str, horizon: int, budget: int) -> None:
    """Recompute one stored v2 job with BOTH v2 batched AND frozen v1 scalar implementations."""
    _, record = require_freeze()
    stored_manifest = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
    if stored_manifest.get("source_hashes") != record["source_hashes"]:
        raise RuntimeError("Stored v2 output hashes do not match current v2 freeze")
    name = f"job_{seed}_{cell_key}_h{horizon}_b{budget}.json"
    stored = json.loads((directory / name).read_text(encoding="utf-8"))

    # 1. Exact replay with v2 batched
    cell = v1.parse_cell(cell_key)
    v2_arms = simulate_suite_multi_budget(seed, cell, horizon, (budget,), checkpoints=(horizon,))[budget]
    assert v2_arms == stored["arms"], f"v2 self-replay mismatch on {name}"

    # 2. Cross-implementation replay with original frozen v1 scalar runner
    v1_arms = simulate_suite_v1(seed, cell, horizon, budget, checkpoints=(horizon,))
    for arm_name, v1_data in v1_arms.items():
        v1_data.pop("r_attempts_per_tick", None)
        v2_data = stored["arms"][arm_name]
        assert v1_data["checkpoints"] == v2_data["checkpoints"], (arm_name, "checkpoints")
        for key in ("writes_r", "writes_t", "attempts_r", "attempts_t", "flag"):
            assert v1_data["allocation"][key] == v2_data["allocation"][key], (arm_name, key)
        for key in ("A", "A_disp", "A_attempt"):
            assert abs(float(v1_data["allocation"][key]) - float(v2_data["allocation"][key])) < 1e-6, (arm_name, key)
        assert abs(float(v1_data["mean_abs_r"]) - float(v2_data["mean_abs_r"])) < 1e-5
        assert abs(float(v1_data["mean_abs_t"]) - float(v2_data["mean_abs_t"])) < 1e-5

    print(json.dumps({
        "replay_v2_exact": True,
        "replay_v1_cross_implementation_exact": True,
        "job": name,
    }))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=("stage1b", "stage2", "replay"))
    parser.add_argument("output", type=Path)
    parser.add_argument("--stage1a", type=Path)
    parser.add_argument("--stage1b", type=Path)
    parser.add_argument("--job", nargs=4, metavar=("SEED", "CELL", "HORIZON", "BUDGET"))
    args = parser.parse_args()
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    if args.stage == "stage1b":
        stage1b(args.output, args.stage1a)
    elif args.stage == "stage2":
        stage2(args.output, args.stage1b)
    else:
        s, c, h, b = args.job
        replay_cross_check(args.output, int(s), c, int(h), int(b))


if __name__ == "__main__":
    main()
