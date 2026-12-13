"""Runner, deterministic replay verifier, clean-room NumPy parity checker, and freeze manifest builder for Phase 11A."""
from __future__ import annotations

import os
os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("MKL_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import argparse
import concurrent.futures as cf
import datetime as dt
import hashlib
import json
import math
import platform
import statistics
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import torch

from .ecology import (
    ADMISSION_MODES,
    GRID_N,
    L_PHYS,
    T_STEPS,
    VIABILITY_GATE,
    ecology_schedule_at,
    grid_xy,
    make_disk_kernel,
    make_gaussian_kernel,
    make_initial_state,
    run_trial,
    seed_scenario,
    step_ecology,
)
from . import reference_solver_numpy as np_ref
from . import independent_raw_eval as raw_eval

REPO_ROOT = Path(__file__).resolve().parent.parent
RIVAL_MODES = ("fixed_reflex", "scalar_only", "symbolic_4bit", "no_local_plasticity")
ENG_SEEDS = list(range(23000, 23008))
CONF_SEEDS = list(range(23100, 23132))


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def binom_upper_tail(k: int, n: int, p: float = 0.5) -> float:
    return sum(math.comb(n, i) * (p ** i) * ((1.0 - p) ** (n - i)) for i in range(k, n + 1))


def _worker(args: tuple[str, int]) -> dict[str, object]:
    mode, seed = args
    torch.set_num_threads(1)
    return run_trial(mode, seed, n_steps=T_STEPS)


def run_numpy_parity(seed: int = 23000, n_steps: int = 500) -> dict[str, object]:
    """Compare Torch `step_ecology` vs clean-room pure-NumPy `step_ecology_np` across all 5 admission modes past t_fork."""
    torch.set_num_threads(1)
    sc = seed_scenario(seed)
    k_rim_t = make_gaussian_kernel()
    k_disk_t = make_disk_kernel(2.2, L_PHYS / GRID_N)
    xs_t, ys_t, _ = grid_xy(GRID_N, L_PHYS)

    k_rim_n = np_ref.make_gaussian_kernel_np()
    k_disk_n = np_ref.make_disk_kernel_np(2.2, L_PHYS / GRID_N)
    xs_n, ys_n, _ = np_ref.grid_xy_np(GRID_N, L_PHYS)

    arms: dict[str, dict[str, float | bool]] = {}
    worst = 0.0
    for mode in ADMISSION_MODES:
        st_t = make_initial_state(11.0, 20.0)
        st_n = np_ref.make_initial_state_np(11.0, 20.0)
        for t in range(1, n_steps + 1):
            env = ecology_schedule_at(sc, t)
            st_t = step_ecology(st_t, env=env, mode=mode, t=t, k_rim=k_rim_t, k_disk=k_disk_t, xs=xs_t, ys=ys_t)
            st_n = np_ref.step_ecology_np(st_n, env=env, mode=mode, t=t, k_rim=k_rim_n, k_disk=k_disk_n, xs=xs_n, ys=ys_n)
        max_diff = 0.0
        for key in ("S", "T", "M_init", "M_new", "V", "H", "W", "px", "py", "intra"):
            d = float(np.max(np.abs(st_t[key].numpy() - st_n[key])))
            max_diff = max(max_diff, d)
        worst = max(worst, max_diff)
        arms[mode] = {"max_abs_diff": max_diff, "within_1e_10": max_diff < 1e-10}

    return {
        "seed": seed,
        "n_steps": n_steps,
        "t_fork": int(sc["t_fork"]),
        "arms": arms,
        "max_abs_diff_overall": worst,
        "all_within_1e_10": worst < 1e-10,
    }


def run_replay_verification(trials: list[dict[str, object]], replay_seeds: list[int]) -> dict[str, object]:
    """Re-execute selected trials from scratch and verify exact 0.00e+00 bitwise deterministic replay."""
    lookup = {(r["mode"], int(r["seed"])): r for r in trials}
    checks = []
    worst = 0.0
    for mode in ADMISSION_MODES:
        for seed in replay_seeds:
            orig = lookup[(mode, seed)]
            rep = run_trial(mode, seed, n_steps=T_STEPS)
            keys = ("C_final", "M_final", "C_init_frac", "M_init_frac", "min_cp_encl_25", "final_encl_30", "final_T_in", "final_cx", "final_cy")
            d = max(abs(float(orig[k]) - float(rep[k])) for k in keys)
            worst = max(worst, d)
            checks.append({"mode": mode, "seed": seed, "max_abs_diff": d, "exact_zero": d == 0.0})
    return {
        "n_replayed": len(checks),
        "max_abs_diff": worst,
        "all_exact_zero_diff": worst == 0.0,
        "checks": checks,
    }


def verify_freeze_manifest(manifest_path: Path) -> None:
    if not manifest_path.exists():
        raise RuntimeError(f"Prospective freeze manifest missing: {manifest_path}")
    data = json.loads(manifest_path.read_text(encoding="utf-8"))
    for rel, expected in data["file_hashes_sha256"].items():
        actual = sha256_file(REPO_ROOT / rel)
        if actual != expected:
            raise RuntimeError(f"Freeze hash mismatch on {rel}: expected {expected[:12]}, got {actual[:12]}")


def build_freeze_manifest(manifest_path: Path) -> dict[str, object]:
    files = sorted([
        "embodied_ecology_v1/__init__.py",
        "embodied_ecology_v1/topology.py",
        "embodied_ecology_v1/ecology.py",
        "embodied_ecology_v1/reference_solver_numpy.py",
        "embodied_ecology_v1/independent_raw_eval.py",
        "embodied_ecology_v1/runner.py",
        "embodied_ecology_v1/test_embodied_ecology_v1.py",
        "EMBODIED_ECOLOGY_V1_PROTOCOL_v1.md",
    ])
    hashes = {rel: sha256_file(REPO_ROOT / rel) for rel in files}
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=REPO_ROOT, text=True).strip()
    manifest = {
        "schema_version": "1.0",
        "phase": "Phase 11A (CG-3 Admission-First Embodied Ecology)",
        "package": "embodied_ecology_v1",
        "created_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "parent_git_commit": head,
        "engineering_seeds": ENG_SEEDS,
        "confirmatory_seeds": CONF_SEEDS,
        "viability_gate": VIABILITY_GATE,
        "admission_gates": {
            "G1_oracle_solvability": "oracle_n_pass >= 26/32 and binom_p < 1e-4",
            "G2_rival_non_reducibility": "every rival in (fixed_reflex, scalar_only, symbolic_4bit, no_local_plasticity) <= 4/32",
            "G3_replay_exact": "all deterministic replays max_abs_diff == 0.0",
            "G4_numpy_parity": "clean-room pure-NumPy solver max_abs_diff < 1e-10 across all 5 modes over 500 dynamic steps",
        },
        "governance_locks": {
            "bounded_finite_horizon": True,
            "open_ended_goal_preservation": False,
            "physical_hardware_fabricated": False,
            "physical_biochemistry_synthesized": False,
            "thermodynamic_closure_claimed": False,
            "c7_phenomenal_claim_made": False,
        },
        "file_hashes_sha256": hashes,
    }
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest


def run_phase(phase: str, workers: int) -> dict[str, object]:
    t0 = time.perf_counter()
    if phase == "engineering":
        seeds = ENG_SEEDS
        out_dir = REPO_ROOT / "embodied_ecology_results_v1" / "engineering"
        replay_seeds = [ENG_SEEDS[0]]
        parity_seed = ENG_SEEDS[0]
    elif phase == "confirmatory":
        verify_freeze_manifest(REPO_ROOT / "EMBODIED_ECOLOGY_V1_FREEZE_v1.json")
        seeds = CONF_SEEDS
        out_dir = REPO_ROOT / "embodied_ecology_results_v1" / "confirmatory"
        replay_seeds = [CONF_SEEDS[0], CONF_SEEDS[5]]
        parity_seed = CONF_SEEDS[0]
    else:
        raise ValueError(f"Unknown phase: {phase}")

    out_dir.mkdir(parents=True, exist_ok=True)
    jobs = [(m, s) for m in ADMISSION_MODES for s in seeds]
    print(f"[Phase 11A {phase}] Running {len(jobs)} trials across {workers} workers...", flush=True)
    with cf.ProcessPoolExecutor(max_workers=workers) as ex:
        trials = list(ex.map(_worker, jobs))

    print(f"[Phase 11A {phase}] Running deterministic replay verification...", flush=True)
    replay = run_replay_verification(trials, replay_seeds)
    print(f"[Phase 11A {phase}] Running clean-room pure-NumPy parity (500 steps past t_fork)...", flush=True)
    numpy_par = run_numpy_parity(seed=parity_seed, n_steps=500)

    by_mode = {m: [r for r in trials if r["mode"] == m] for m in ADMISSION_MODES}
    modes_summary: dict[str, dict[str, float | int]] = {}
    for m, rows in by_mode.items():
        n = len(rows)
        n_pass = sum(1 for r in rows if r["passed"])
        modes_summary[m] = {
            "n_trials": n,
            "n_pass": n_pass,
            "pass_rate": n_pass / max(1, n),
            "median_C_final": statistics.median(float(r["C_final"]) for r in rows),
            "median_M_final": statistics.median(float(r["M_final"]) for r in rows),
            "median_min_cp_encl_25": statistics.median(float(r["min_cp_encl_25"]) for r in rows),
            "median_final_encl_30": statistics.median(float(r["final_encl_30"]) for r in rows),
            "median_final_T_in": statistics.median(float(r["final_T_in"]) for r in rows),
            "median_M_init_frac": statistics.median(float(r["M_init_frac"]) for r in rows),
        }

    n_tot = len(seeds)
    oracle_pass = int(modes_summary["oracle"]["n_pass"])
    oracle_p = binom_upper_tail(oracle_pass, n_tot, 0.5)
    min_oracle = 26 if n_tot >= 32 else max(1, int(math.ceil(0.75 * n_tot)))
    max_rival = 4 if n_tot >= 32 else max(1, int(math.floor(0.15 * n_tot)))

    g1 = (oracle_pass >= min_oracle) and (oracle_p < 1e-4 if n_tot >= 32 else True)
    g2 = all(int(modes_summary[m]["n_pass"]) <= max_rival for m in RIVAL_MODES)
    g3 = bool(replay["all_exact_zero_diff"])
    g4 = bool(numpy_par["all_within_1e_10"])
    verdict = "ADMITTED_PHASE11A_EMBODIED_ECOLOGY_V1" if (g1 and g2 and g3 and g4) else "NOT_ADMITTED_OR_INCOMPLETE"

    env_meta = {
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "torch": torch.__version__,
        "numpy": np.__version__,
        "timestamp_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "elapsed_sec": round(time.perf_counter() - t0, 2),
    }
    raw_doc = {"phase": phase, "seeds": seeds, "environment": env_meta, "trials": trials}
    summary_doc = {
        "phase": phase,
        "n_seeds": n_tot,
        "seeds": seeds,
        "viability_gate": VIABILITY_GATE,
        "oracle_binom_p": oracle_p,
        "modes": modes_summary,
        "gates": {
            "G1_oracle_solvability": g1,
            "G2_rival_non_reducibility": g2,
            "G3_replay_exact": g3,
            "G4_numpy_parity": g4,
            "all_gates_pass": g1 and g2 and g3 and g4,
        },
        "verdict": verdict,
        "replay_max_abs_diff": replay["max_abs_diff"],
        "numpy_parity_max_abs_diff": numpy_par["max_abs_diff_overall"],
        "governance_locks": {
            "bounded_finite_horizon": True,
            "open_ended_goal_preservation": False,
            "physical_hardware_fabricated": False,
            "physical_biochemistry_synthesized": False,
            "thermodynamic_closure_claimed": False,
            "c7_phenomenal_claim_made": False,
        },
        "environment": env_meta,
    }

    (out_dir / "raw_trials.json").write_text(json.dumps(raw_doc, indent=2) + "\n", encoding="utf-8")
    (out_dir / "replay_verification.json").write_text(json.dumps(replay, indent=2) + "\n", encoding="utf-8")
    (out_dir / "numpy_reference_parity.json").write_text(json.dumps(numpy_par, indent=2) + "\n", encoding="utf-8")
    (out_dir / "summary.json").write_text(json.dumps(summary_doc, indent=2) + "\n", encoding="utf-8")

    # Zero-import independent raw evaluation cross-check
    indep = raw_eval.evaluate_dir(out_dir)
    (out_dir / "independent_raw_eval.json").write_text(json.dumps(indep, indent=2) + "\n", encoding="utf-8")
    if not indep["exact_match_with_summary"]:
        raise RuntimeError("Independent raw evaluator disagreed with summary.json!")

    print(f"[Phase 11A {phase}] Verdict={verdict} | oracle={oracle_pass}/{n_tot} (p={oracle_p:.2e}) | "
          f"rivals={[modes_summary[m]['n_pass'] for m in RIVAL_MODES]} | replay={replay['max_abs_diff']:.2e} | "
          f"numpy={numpy_par['max_abs_diff_overall']:.2e} | elapsed={env_meta['elapsed_sec']}s", flush=True)
    return summary_doc


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--phase", choices=("engineering", "confirmatory"))
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--freeze-build", action="store_true")
    args = ap.parse_args()
    if args.freeze_build:
        m = build_freeze_manifest(REPO_ROOT / "EMBODIED_ECOLOGY_V1_FREEZE_v1.json")
        print(f"Wrote freeze manifest with {len(m['file_hashes_sha256'])} SHA-256 entries.")
        return 0
    if args.phase:
        run_phase(args.phase, args.workers)
        return 0
    ap.print_help()
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
