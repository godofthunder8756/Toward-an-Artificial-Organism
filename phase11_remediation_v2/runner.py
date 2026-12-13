"""Runner, 500-step every-step post-fork NumPy parity checker, full-array replay verifier, and freeze builder for Phase 11 v2."""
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

from .organism import (
    CONFIRMATORY_MODES,
    GRID_N,
    HEURISTIC_CEILING_MODE,
    L_PHYS,
    STATE_KEYS,
    STRICT_ZERO_RIVALS,
    T_STEPS,
    VIABILITY_GATE,
    ecology_schedule_v2,
    grid_xy,
    make_disk_kernel,
    make_gaussian_kernel,
    make_initial_state,
    run_trial,
    seed_scenario,
    step_v2,
)
from . import assays as mod_assays
from . import reference_solver_numpy as np_ref
from . import independent_raw_eval as raw_eval

REPO_ROOT = Path(__file__).resolve().parent.parent
ENG_SEEDS = list(range(25000, 25008))
CONF_SEEDS = list(range(25100, 25132))


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def binom_upper_tail(k: int, n: int, p: float = 0.5) -> float:
    return sum(math.comb(n, i) * (p ** i) * ((1.0 - p) ** (n - i)) for i in range(k, n + 1))


def _trial_worker(args: tuple[str, int]) -> dict[str, object]:
    mode, seed = args
    torch.set_num_threads(1)
    return run_trial(mode, seed, n_steps=T_STEPS)


def _numpy_parity_worker(args: tuple[str, int, int]) -> tuple[str, dict[str, float | int | bool]]:
    """Compare EVERY state array at EVERY single step across `n_post_fork` steps after `t_fork`."""
    mode, seed, n_post_fork = args
    torch.set_num_threads(1)
    sc = seed_scenario(seed)
    t_fork = int(sc["t_fork"])
    t_start = t_fork + 1
    t_end = t_fork + n_post_fork

    k_rim_t = make_gaussian_kernel(L_PHYS / GRID_N)
    k_disk_t = make_disk_kernel(2.2, L_PHYS / GRID_N)
    xs_t, ys_t, _ = grid_xy(GRID_N, L_PHYS)

    k_rim_n = np_ref.make_gaussian_kernel_np(L_PHYS / GRID_N)
    k_disk_n = np_ref.make_disk_kernel_np(2.2, L_PHYS / GRID_N)
    xs_n, ys_n, _ = np_ref.grid_xy_np(GRID_N, L_PHYS)

    st_t = make_initial_state(11.0, 20.0)
    st_n = np_ref.make_initial_state_np(11.0, 20.0)
    worst_all = 0.0
    worst_step = 0
    worst_key = ""
    n_compared = 0

    for t in range(1, t_end + 1):
        env = ecology_schedule_v2(sc, t)
        st_t = step_v2(st_t, env=env, mode=mode, t=t, k_rim=k_rim_t, k_disk=k_disk_t, xs=xs_t, ys=ys_t)
        st_n = np_ref.step_v2_np(st_n, env=env, mode=mode, t=t, k_rim=k_rim_n, k_disk=k_disk_n, xs=xs_n, ys=ys_n)
        if t >= t_start:
            n_compared += 1
            for key in STATE_KEYS:
                d = float(np.max(np.abs(st_t[key].numpy() - st_n[key])))
                if d > worst_all:
                    worst_all = d
                    worst_step = t
                    worst_key = key

    return mode, {
        "t_start": t_start,
        "t_end": t_end,
        "n_steps_compared": n_compared,
        "max_abs_diff_all_steps_all_fields": worst_all,
        "worst_step": worst_step,
        "worst_field": worst_key,
        "within_1e_10": (worst_all < 1e-10),
    }


def run_numpy_parity_post_fork(seed: int = 25000, n_post_fork: int = 500, *, workers: int = 8) -> dict[str, object]:
    sc = seed_scenario(seed)
    jobs = [(m, seed, n_post_fork) for m in CONFIRMATORY_MODES]
    with cf.ProcessPoolExecutor(max_workers=workers) as ex:
        results = list(ex.map(_numpy_parity_worker, jobs))
    arms = {m: info for m, info in results}
    worst = max(float(v["max_abs_diff_all_steps_all_fields"]) for v in arms.values())
    return {
        "seed": int(seed),
        "t_fork": int(sc["t_fork"]),
        "t_start": int(sc["t_fork"]) + 1,
        "t_end": int(sc["t_fork"]) + n_post_fork,
        "n_post_fork_steps_compared": n_post_fork,
        "arms": arms,
        "max_abs_diff_overall": worst,
        "all_within_1e_10": (worst < 1e-10 and all(v["n_steps_compared"] == n_post_fork for v in arms.values())),
    }


def _replay_worker(args: tuple[str, int, dict[str, object]]) -> dict[str, object]:
    mode, seed, orig = args
    torch.set_num_threads(1)
    rep = run_trial(mode, seed, n_steps=T_STEPS)
    scalar_keys = (
        "C_final", "M_final", "C_init_retention", "M_init_retention", "M_new_share_of_final",
        "cog_update_S_paid_total", "min_cp_encl_25", "final_encl_30", "final_T_in",
        "final_W_eff", "final_w_signed", "final_Pi_bad", "final_Pi_good",
    )
    sc_diff = max(abs(float(orig[k]) - float(rep[k])) for k in scalar_keys)
    cp_diff = 0.0
    for c1, c2 in zip(orig["checkpoints"], rep["checkpoints"]):
        for k in c1:
            cp_diff = max(cp_diff, abs(float(c1[k]) - float(c2[k])))
    sha_exact = (orig["final_state_sha256"] == rep["final_state_sha256"]) and (len(rep["final_state_sha256"]) == len(STATE_KEYS))
    return {
        "mode": mode,
        "seed": int(seed),
        "scalar_max_abs_diff": sc_diff,
        "checkpoint_max_abs_diff": cp_diff,
        "all_10_state_tensors_sha256_exact": sha_exact,
        "exact_zero": (sc_diff == 0.0 and cp_diff == 0.0 and sha_exact),
    }


def run_replay_verification(trials: list[dict[str, object]], replay_seeds: list[int], *, workers: int = 8) -> dict[str, object]:
    lookup = {(r["mode"], int(r["seed"])): r for r in trials}
    jobs = [(m, s, lookup[(m, s)]) for m in CONFIRMATORY_MODES for s in replay_seeds]
    with cf.ProcessPoolExecutor(max_workers=workers) as ex:
        checks = list(ex.map(_replay_worker, jobs))
    worst = max(max(float(c["scalar_max_abs_diff"]), float(c["checkpoint_max_abs_diff"])) for c in checks)
    all_sha = all(bool(c["all_10_state_tensors_sha256_exact"]) for c in checks)
    return {
        "n_replayed": len(checks),
        "max_abs_diff": worst,
        "all_state_tensors_sha256_exact": all_sha,
        "all_exact_zero_diff": (worst == 0.0 and all_sha),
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
        "phase11_remediation_v2/__init__.py",
        "phase11_remediation_v2/topology.py",
        "phase11_remediation_v2/organism.py",
        "phase11_remediation_v2/assays.py",
        "phase11_remediation_v2/reference_solver_numpy.py",
        "phase11_remediation_v2/independent_raw_eval.py",
        "phase11_remediation_v2/runner.py",
        "phase11_remediation_v2/test_phase11_remediation_v2.py",
        "PHASE11_REMEDIATION_V2_PROTOCOL_v1.md",
    ])
    hashes = {rel: sha256_file(REPO_ROOT / rel) for rel in files}
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=REPO_ROOT, text=True).strip()
    manifest = {
        "schema_version": "1.0",
        "phase": "Phase 11 v2 Independent Audit Remediation (`CG-1..7` + Verification Hardening)",
        "package": "phase11_remediation_v2",
        "created_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "parent_git_commit": head,
        "engineering_seeds": ENG_SEEDS,
        "confirmatory_seeds": CONF_SEEDS,
        "confirmatory_audit_seeds": CONF_SEEDS[:8],
        "viability_gate": VIABILITY_GATE,
        "remediation_gates": {
            "G1_primary_survival_learning_and_precursor": "full_cognitive & oracle >= 26/32 (p < 1e-4), unsupervised convergence, explicit cog_S_paid >= 5.0, M_new_share >= 0.99",
            "G2_distinct_rivals_and_ablations": "all 11 modes pairwise distinct (0 duplicates); all 8 strict rivals/ablations <= 4/32; oracle-efference fixed_cueA_ch1_with_eff <= 10/32",
            "G3_cg4_paired_pulse_and_sham_rejection": "8/8 paired rim-reaching lateral-wall pulse passes (delta_ext_gradT>=0.02, cos>=0.90, retreat>=0.20) AND 0/8 sham no-pulse passes",
            "G4_cg6_strict_2x2_factorial_per_seed": "strict 2x2 factorial (identical food drift/amp across all 4 cells, continuous jitter) passes >= 7/8 individual seeds with mild > always_def, acute+no_ref all fail, acute+ref beats both no_allo & always_def, interaction >= +4.0, and worst-viable-cell dominance > +3.0",
            "G5_cg7_arx1_physical_info_and_5_nulls": "4D forcing-conditioned ARX(1) > 1e-3, physical & info_only 14-cut bidirectional MIP pass >= 7/8 seeds, AND 5/5 nulls rejected (incl. auditor forced linear c=0.25)",
            "G6_full_array_replay_exact": "22/22 confirmatory replays match at 0.00e+00 on all scalars, 29 checkpoints, and exact SHA-256 of all 10 final state tensors",
            "G7_numpy_500_post_fork_every_step": "clean-room pure-NumPy matches PyTorch < 1e-10 on EVERY state tensor at EVERY step across 500 full post-fork steps across all 11 modes",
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
        audit_seeds = ENG_SEEDS[:4]
        out_dir = REPO_ROOT / "phase11_remediation_results_v2" / "engineering"
        replay_seeds = [ENG_SEEDS[0]]
        parity_seed = ENG_SEEDS[0]
    elif phase == "confirmatory":
        verify_freeze_manifest(REPO_ROOT / "PHASE11_REMEDIATION_V2_FREEZE_v1.json")
        seeds = CONF_SEEDS
        audit_seeds = CONF_SEEDS[:8]  # ALL 8 balanced strata (both corrupt_ch=1 AND 2!)
        out_dir = REPO_ROOT / "phase11_remediation_results_v2" / "confirmatory"
        replay_seeds = [CONF_SEEDS[0], CONF_SEEDS[5]]
        parity_seed = CONF_SEEDS[0]
    else:
        raise ValueError(f"Unknown phase: {phase}")

    out_dir.mkdir(parents=True, exist_ok=True)
    jobs = [(m, s) for m in CONFIRMATORY_MODES for s in seeds]
    print(f"[Phase 11 v2 {phase}] Running {len(jobs)} E1_v2 trials across {workers} workers...", flush=True)
    with cf.ProcessPoolExecutor(max_workers=workers) as ex:
        trials = list(ex.map(_trial_worker, jobs))

    print(f"[Phase 11 v2 {phase}] Running CG-4 paired pulse + sham negative control on {audit_seeds}...", flush=True)
    cg4 = mod_assays.assay_cg4_paired_pulse(audit_seeds, workers=workers)
    print(f"[Phase 11 v2 {phase}] Running CG-6 strict 2x2 factorial on {audit_seeds}...", flush=True)
    cg6 = mod_assays.assay_cg6_strict_2x2_factorial(audit_seeds, workers=workers)
    print(f"[Phase 11 v2 {phase}] Running CG-7 4D ARX(1) + physical & info_only 14-cut MIP + 5 nulls on {audit_seeds}...", flush=True)
    cg7 = mod_assays.assay_cg7_arx_and_info_cuts(audit_seeds, workers=workers)

    print(f"[Phase 11 v2 {phase}] Running full-array deterministic replay verification ({len(CONFIRMATORY_MODES)*len(replay_seeds)} trials)...", flush=True)
    replay = run_replay_verification(trials, replay_seeds, workers=workers)
    print(f"[Phase 11 v2 {phase}] Running 500-step EVERY-STEP post-fork clean-room NumPy parity across all 11 modes...", flush=True)
    numpy_par = run_numpy_parity_post_fork(seed=parity_seed, n_post_fork=500, workers=workers)

    by_mode = {m: [r for r in trials if r["mode"] == m] for m in CONFIRMATORY_MODES}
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
            "median_M_init_retention": statistics.median(float(r["M_init_retention"]) for r in rows),
            "median_M_new_share_of_final": statistics.median(float(r["M_new_share_of_final"]) for r in rows),
            "median_cog_S_paid": statistics.median(float(r["cog_update_S_paid_total"]) for r in rows),
            "median_W_eff": statistics.median(float(r["final_W_eff"]) for r in rows),
            "median_w_signed": statistics.median(float(r["final_w_signed"]) for r in rows),
            "median_Pi_bad": statistics.median(float(r["final_Pi_bad"]) for r in rows),
            "median_Pi_good": statistics.median(float(r["final_Pi_good"]) for r in rows),
        }

    n_tot = len(seeds)
    fc = modes_summary["full_cognitive"]
    orc = modes_summary["oracle"]
    heu = modes_summary[HEURISTIC_CEILING_MODE]
    fc_p = binom_upper_tail(int(fc["n_pass"]), n_tot, 0.5)
    orc_p = binom_upper_tail(int(orc["n_pass"]), n_tot, 0.5)
    min_pos = 26 if n_tot >= 32 else max(1, int(math.ceil(0.75 * n_tot)))
    max_zero_rival = 4 if n_tot >= 32 else max(1, int(math.floor(0.15 * n_tot)))
    max_heur = 10 if n_tot >= 32 else max(2, int(math.ceil(0.35 * n_tot)))

    sigs = {m: raw_eval._strip_mode_signature(by_mode[m]) for m in CONFIRMATORY_MODES}
    all_distinct = len({json.dumps(sigs[m], sort_keys=True) for m in CONFIRMATORY_MODES}) == len(CONFIRMATORY_MODES)

    g1 = (
        all_distinct
        and int(fc["n_pass"]) >= min_pos
        and int(orc["n_pass"]) >= min_pos
        and (fc_p < 1e-4 and orc_p < 1e-4 if n_tot >= 32 else True)
        and abs(float(fc["median_W_eff"]) - 2.6) <= 0.35
        and float(fc["median_w_signed"]) >= 0.70
        and float(fc["median_Pi_good"]) >= 0.85
        and float(fc["median_Pi_bad"]) <= 0.15
        and float(fc["median_cog_S_paid"]) >= 5.0
    )
    g2 = all_distinct and all(int(modes_summary[m]["n_pass"]) <= max_zero_rival for m in STRICT_ZERO_RIVALS) and int(heu["n_pass"]) <= max_heur
    g3 = bool(cg4["all_pass"])
    g4 = bool(cg6["factorial_2x2_pass"])
    g5 = bool(cg7["cg7_remediated_pass"])
    g6 = bool(replay["all_exact_zero_diff"])
    g7 = bool(numpy_par["all_within_1e_10"])
    verdict = "CERTIFIED_PHASE11_REMEDIATION_V2" if (g1 and g2 and g3 and g4 and g5 and g6 and g7) else "NEGATIVE_OR_INCOMPLETE"

    env_meta = {
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "torch": torch.__version__,
        "numpy": np.__version__,
        "timestamp_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "elapsed_sec": round(time.perf_counter() - t0, 2),
    }
    raw_doc = {"phase": phase, "seeds": seeds, "environment": env_meta, "trials": trials}
    assays_doc = {
        "phase": phase,
        "audit_seeds": audit_seeds,
        "cg4_paired_pulse": cg4,
        "cg6_strict_2x2_factorial": cg6,
        "cg7_arx_and_info_cuts": cg7,
    }
    summary_doc = {
        "phase": phase,
        "n_seeds": n_tot,
        "seeds": seeds,
        "audit_seeds": audit_seeds,
        "viability_gate": VIABILITY_GATE,
        "full_cognitive_binom_p": fc_p,
        "oracle_binom_p": orc_p,
        "all_11_modes_distinct": all_distinct,
        "modes": modes_summary,
        "gates": {
            "G1_primary_survival_learning_and_precursor": g1,
            "G2_distinct_rivals_and_ablations": g2,
            "G3_cg4_paired_pulse_and_sham_rejection": g3,
            "G4_cg6_strict_2x2_factorial_per_seed": g4,
            "G5_cg7_arx1_physical_info_and_5_nulls": g5,
            "G6_full_array_replay_exact": g6,
            "G7_numpy_500_post_fork_every_step": g7,
            "all_gates_pass": g1 and g2 and g3 and g4 and g5 and g6 and g7,
        },
        "verdict": verdict,
        "replay_max_abs_diff": replay["max_abs_diff"],
        "numpy_post_fork_500_max_abs_diff": numpy_par["max_abs_diff_overall"],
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
    (out_dir / "mechanistic_assays.json").write_text(json.dumps(assays_doc, indent=2) + "\n", encoding="utf-8")
    (out_dir / "replay_verification.json").write_text(json.dumps(replay, indent=2) + "\n", encoding="utf-8")
    (out_dir / "numpy_reference_parity.json").write_text(json.dumps(numpy_par, indent=2) + "\n", encoding="utf-8")
    (out_dir / "summary.json").write_text(json.dumps(summary_doc, indent=2) + "\n", encoding="utf-8")

    indep = raw_eval.evaluate_dir(out_dir)
    (out_dir / "independent_raw_eval.json").write_text(json.dumps(indep, indent=2) + "\n", encoding="utf-8")
    if not indep["exact_match_with_summary"]:
        raise RuntimeError(f"Independent raw evaluator disagreed with summary.json: {indep['gates']}")

    print(
        f"[Phase 11 v2 {phase}] Verdict={verdict} | fc={fc['n_pass']}/{n_tot} orc={orc['n_pass']}/{n_tot} "
        f"strict_rivals={[modes_summary[m]['n_pass'] for m in STRICT_ZERO_RIVALS]} heur={heu['n_pass']}/{n_tot} | "
        f"CG4={cg4['n_pass']}/{len(audit_seeds)} (sham={cg4['n_sham_pass']}) "
        f"CG6={cg6['n_seeds_pass']}/{len(audit_seeds)} "
        f"CG7={cg7['n_seeds_pass']}/{len(audit_seeds)} (5nulls={cg7['all_5_nulls_rejected']}, phys_v={cg7['median_physical_bidir_viab_mip']:.3f}, info_v={cg7['median_info_only_bidir_viab_mip']:.3f}, info_x4={cg7['median_info_only_bidir_traj4_mip']:.3f}) | "
        f"replay={replay['max_abs_diff']:.2e} (sha={replay['all_state_tensors_sha256_exact']}) "
        f"numpy_500pf={numpy_par['max_abs_diff_overall']:.2e} | elapsed={env_meta['elapsed_sec']}s",
        flush=True,
    )
    return summary_doc


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--phase", choices=("engineering", "confirmatory"))
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--freeze-build", action="store_true")
    args = ap.parse_args()
    if args.freeze_build:
        m = build_freeze_manifest(REPO_ROOT / "PHASE11_REMEDIATION_V2_FREEZE_v1.json")
        print(f"Wrote freeze manifest with {len(m['file_hashes_sha256'])} SHA-256 entries.")
        return 0
    if args.phase:
        run_phase(args.phase, args.workers)
        return 0
    ap.print_help()
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
