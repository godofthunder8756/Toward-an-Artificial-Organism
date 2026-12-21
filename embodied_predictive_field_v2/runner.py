"""Engineering-discovery and confirmatory runner for Phase 12A v2 (pure NumPy).

Run from the repository root:

    python -m embodied_predictive_field_v2.runner --phase engineering --workers 4
    python -m embodied_predictive_field_v2.runner --phase engineering --score
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import hashlib
import json
import platform
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

from . import organism_v2 as o2

REPO_ROOT = Path(__file__).resolve().parent.parent
OUT_ROOT = REPO_ROOT / "embodied_predictive_field_results_v2"
ENG_SEEDS: list[int] = list(range(26000, 26008))
CONF_SEEDS: list[int] = list(range(27100, 27116))
KNOWN_FAMILIES: tuple[str, ...] = (
    "F1_bait_trap_corrupt",
    "F2_context_xor",
    "F3_midlife_reversal",
    "F4_heldout_xor_corrupt",
    "F5_heldout_double_shift",
)
LEVERS: dict[str, dict[str, float]] = {
    "A": {"vol_th": 0.50, "vol_w": 0.50, "vol_relax": 2.0},
    "B": {"vol_th": 0.30, "vol_w": 0.30, "vol_relax": 2.0},
    "C": {"vol_th": 0.80, "vol_w": 0.50, "vol_relax": 1.0},
}
BASE_MODES = ("full_predictive", "no_second_order_pi", "oracle", "decoupled_no_volatility")
LEVER_MODES = ("decoupled_volatility", "coupled_volatility")
SOURCE_FILES = (
    "embodied_predictive_field_v2/organism_v2.py",
    "embodied_predictive_field_v2/np_ecologies_v1port.py",
    "embodied_predictive_field_v2/np_topology.py",
    "embodied_predictive_field_v2/runner.py",
    "embodied_predictive_field_v1/reference_solver_numpy.py",
)


def _arm_name(mode: str, lever: str | None) -> str:
    return mode if lever is None else f"{mode}@{lever}"


def _worker(job: tuple[str, str, int, str | None]) -> dict[str, object]:
    family, mode, seed, lever = job
    rec = o2.run_trial(family, mode, seed, vol=LEVERS[lever] if lever else None)
    rec["lever"] = lever
    rec["arm"] = _arm_name(mode, lever)
    return rec


def engineering_jobs() -> list[tuple[str, str, int, str | None]]:
    jobs: list[tuple[str, str, int, str | None]] = []
    for fam in KNOWN_FAMILIES:
        for seed in ENG_SEEDS:
            for mode in BASE_MODES:
                jobs.append((fam, mode, seed, None))
            for mode in LEVER_MODES:
                for lever in LEVERS:
                    jobs.append((fam, mode, seed, lever))
    return jobs


def provenance() -> dict[str, object]:
    def git(*a: str) -> str:
        try:
            return subprocess.check_output(["git", *a], cwd=REPO_ROOT, text=True).strip()
        except Exception as exc:  # pragma: no cover
            return f"unavailable: {exc}"
    return {
        "git_head": git("rev-parse", "HEAD"),
        "git_status_porcelain": git("status", "--porcelain"),
        "source_sha256": {p: hashlib.sha256((REPO_ROOT / p).read_bytes()).hexdigest() for p in SOURCE_FILES},
        "python": sys.version,
        "numpy": np.__version__,
        "platform": platform.platform(),
    }


def run_phase(phase: str, workers: int) -> Path:
    if phase != "engineering":
        raise SystemExit("Confirmatory execution requires the freeze commit (protocol section 5).")
    out_dir = OUT_ROOT / phase
    out_dir.mkdir(parents=True, exist_ok=True)
    jobs = engineering_jobs()
    prov = provenance()
    t0 = time.time()
    recs: list[dict[str, object]] = []
    with cf.ProcessPoolExecutor(max_workers=workers) as ex:
        futs = {ex.submit(_worker, j): j for j in jobs}
        for i, f in enumerate(cf.as_completed(futs), 1):
            recs.append(f.result())
            if i % 20 == 0 or i == len(jobs):
                print(f"[{phase}] {i}/{len(jobs)} trials, {time.time() - t0:.0f}s", flush=True)
    recs.sort(key=lambda r: (r["family"], r["arm"], r["seed"]))
    raw = {"phase": phase, "seeds": ENG_SEEDS, "levers": LEVERS, "provenance": prov, "wall_s": time.time() - t0, "trials": recs}
    path = out_dir / "raw_trials.json"
    path.write_text(json.dumps(raw, indent=1, sort_keys=True))
    return path


def score(phase: str) -> dict[str, object]:
    raw = json.loads((OUT_ROOT / phase / "raw_trials.json").read_text())
    trials = raw["trials"]
    arms = sorted({r["arm"] for r in trials})
    fams = sorted({r["family"] for r in trials})
    table: dict[str, dict[str, dict[str, object]]] = {}
    for arm in arms:
        table[arm] = {}
        for fam in fams:
            rs = [r for r in trials if r["arm"] == arm and r["family"] == fam]
            if not rs:
                continue
            med = lambda k: float(np.median([float(r[k]) for r in rs]))  # noqa: E731
            table[arm][fam] = {
                "n": len(rs),
                "passed": sum(1 for r in rs if r["passed"]),
                "med_C": med("C_final"),
                "med_M": med("M_final"),
                "med_target_w": med("final_target_w_signed"),
                "med_Pi_good": med("final_Pi_good"),
                "med_Pi_bad": med("final_Pi_bad"),
                "med_cog_S_paid": med("cog_update_S_paid_total"),
                "min_M_new_share": min(float(r["M_new_share_of_final"]) for r in rs),
            }
    lever_rank = {}
    for lv in LEVERS:
        arm = _arm_name("decoupled_volatility", lv)
        counts = [table[arm][f]["passed"] for f in fams if f in table.get(arm, {})]
        lever_rank[lv] = {"min": min(counts), "total": sum(counts), "per_family": counts}
    order = sorted(LEVERS, key=lambda lv: (-lever_rank[lv]["min"], -lever_rank[lv]["total"], lv != "A", lv))
    selected = order[0]
    sel_arm = _arm_name("decoupled_volatility", selected)
    discovery_success = all(table[sel_arm][f]["passed"] >= 7 for f in fams)
    out = {
        "phase": phase,
        "table": table,
        "lever_rank": lever_rank,
        "selected_lever": selected,
        "discovery_success": discovery_success,
    }
    (OUT_ROOT / phase / "summary.json").write_text(json.dumps(out, indent=1, sort_keys=True))
    return out


def print_table(summary: dict[str, object]) -> None:
    table = summary["table"]
    fams = sorted({f for a in table.values() for f in a})
    short = [f.split("_")[0] for f in fams]
    print(f"{'arm':38s} " + " ".join(f"{s:>5s}" for s in short))
    for arm, row in table.items():
        print(f"{arm:38s} " + " ".join(f"{row[f]['passed']:>2d}/{row[f]['n']:<2d}" if f in row else "  -  " for f in fams))
    print("lever rank:", summary["lever_rank"])
    print("selected:", summary["selected_lever"], "discovery_success:", summary["discovery_success"])


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--phase", choices=("engineering",), required=True)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--score", action="store_true", help="score existing raw_trials.json only")
    args = ap.parse_args()
    if not args.score:
        run_phase(args.phase, args.workers)
    print_table(score(args.phase))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
