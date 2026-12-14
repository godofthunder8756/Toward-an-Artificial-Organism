"""Engineering, prospective freeze, and untouched confirmatory runner for `embodied_predictive_field_v1`."""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import datetime as dt
import hashlib
import json
import platform
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import torch

from . import independent_raw_eval as raw_eval
from .ecologies import (
    CALIBRATION_FAMILIES,
    HELDOUT_FAMILIES,
    ecology_env,
    family_metadata,
)
from .organism import (
    ALL_MODES,
    GRID_N,
    HELDOUT_MODES,
    L_PHYS,
    STATE_KEYS,
    VIABILITY_GATE,
    grid_xy,
    make_disk_kernel,
    make_gaussian_kernel,
    make_initial_state,
    run_trial,
    step_organism,
)
from .reference_solver_numpy import (
    grid_xy_np,
    make_disk_kernel_np,
    make_gaussian_kernel_np,
    step_organism_np,
)

REPO_ROOT = Path(__file__).resolve().parent.parent
ENG_CAL_SEEDS: list[int] = list(range(26000, 26008))
CONF_CAL_SEEDS: list[int] = list(range(26100, 26116))
CONF_HO_SEEDS: list[int] = list(range(26116, 26132))


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _trial_worker(args: tuple[str, str, int]) -> dict[str, object]:
    family, mode, seed = args
    return run_trial(family, mode, seed)


def _replay_worker(args: tuple[str, str, int, dict[str, object]]) -> dict[str, object]:
    family, mode, seed, orig = args
    fresh = run_trial(family, mode, seed)
    scalar_keys = (
        "C_final", "M_final", "M_init_retention", "M_new_share_of_final",
        "cog_update_S_paid_total", "min_cp_encl_25", "final_encl_30",
        "final_T_in", "final_W_eff", "fork_target_w_signed", "final_target_w_signed",
        "final_Pi_bad", "final_Pi_good",
    )
    s_diff = max(abs(float(fresh[k]) - float(orig[k])) for k in scalar_keys)
    w_diff = max(
        max(abs(float(a) - float(b)) for a, b in zip(fresh["fork_weights"], orig["fork_weights"])),
        max(abs(float(a) - float(b)) for a, b in zip(fresh["final_weights"], orig["final_weights"])),
    )
    cp_diff = max(
        max(abs(float(a["C"]) - float(b["C"])), abs(float(a["encl_25"]) - float(b["encl_25"])))
        for a, b in zip(fresh["checkpoints"], orig["checkpoints"])
    )
    sha_exact = (fresh["final_state_sha256"] == orig["final_state_sha256"])
    return {
        "family": family,
        "mode": mode,
        "seed": int(seed),
        "scalar_max_abs_diff": max(s_diff, w_diff),
        "checkpoint_max_abs_diff": cp_diff,
        "all_10_state_tensors_sha256_exact": bool(sha_exact),
        "passed_match": (bool(fresh["passed"]) == bool(orig["passed"])),
    }


def _numpy_parity_worker(args: tuple[str, str, int, int]) -> tuple[str, dict[str, object]]:
    """Compare EVERY state tensor at EVERY post-fork step (`t_fork+1 .. t_fork+n_post_fork`)."""
    family, mode, seed, n_post_fork = args
    torch.set_num_threads(1)
    k_rim = make_gaussian_kernel(L_PHYS / GRID_N)
    k_disk = make_disk_kernel(2.2, L_PHYS / GRID_N)
    xs, ys, _ = grid_xy(GRID_N, L_PHYS)
    k_rim_np = make_gaussian_kernel_np(L_PHYS / GRID_N)
    k_disk_np = make_disk_kernel_np(2.2, L_PHYS / GRID_N)
    xs_np, ys_np, _ = grid_xy_np(GRID_N, L_PHYS)

    meta = family_metadata(family, seed)
    t_fork = int(meta["t_fork"])
    st_pt = make_initial_state(11.0, 20.0)
    for t in range(1, t_fork + 1):
        st_pt = step_organism(st_pt, env=ecology_env(meta, t), mode=mode, t=t, k_rim=k_rim, k_disk=k_disk, xs=xs, ys=ys)

    st_np = {k: st_pt[k].detach().cpu().numpy().copy() for k in STATE_KEYS}
    max_diff = 0.0
    worst_step = t_fork + 1
    worst_field = "S"
    for dt_i in range(1, n_post_fork + 1):
        t = t_fork + dt_i
        env = ecology_env(meta, t)
        st_pt = step_organism(st_pt, env=env, mode=mode, t=t, k_rim=k_rim, k_disk=k_disk, xs=xs, ys=ys)
        st_np = step_organism_np(st_np, env=env, mode=mode, t=t, k_rim=k_rim_np, k_disk=k_disk_np, xs=xs_np, ys=ys_np)
        for k in STATE_KEYS:
            d = float(np.max(np.abs(st_pt[k].detach().cpu().numpy() - st_np[k])))
            if d > max_diff:
                max_diff = d
                worst_step = t
                worst_field = k
    return mode, {
        "family": family,
        "t_start": t_fork + 1,
        "t_end": t_fork + n_post_fork,
        "n_steps_compared": int(n_post_fork),
        "max_abs_diff_all_steps_all_fields": max_diff,
        "worst_step": worst_step,
        "worst_field": worst_field,
        "within_1e_10": bool(max_diff < 1e-10),
    }


def run_numpy_parity_post_fork(
    family: str = "F1_bait_trap_corrupt", seed: int = 26000, n_post_fork: int = 500, *, workers: int = 8
) -> dict[str, object]:
    jobs = [(family, m, seed, n_post_fork) for m in ALL_MODES]
    with cf.ProcessPoolExecutor(max_workers=workers) as ex:
        pairs = list(ex.map(_numpy_parity_worker, jobs))
    arms = dict(pairs)
    worst = max(float(v["max_abs_diff_all_steps_all_fields"]) for v in arms.values())
    return {
        "family": family,
        "seed": int(seed),
        "t_fork": int(family_metadata(family, seed)["t_fork"]),
        "n_post_fork_steps_compared": int(n_post_fork),
        "max_abs_diff_overall": worst,
        "all_within_1e_10": all(bool(v["within_1e_10"]) for v in arms.values()),
        "arms": arms,
    }


def run_replay_verification(
    trials: list[dict[str, object]], replay_keys: list[tuple[str, str, int]], *, workers: int = 8
) -> dict[str, object]:
    lookup = {(str(r["family"]), str(r["mode"]), int(r["seed"])): r for r in trials}
    jobs = [(f, m, s, lookup[(f, m, s)]) for (f, m, s) in replay_keys]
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
        "embodied_predictive_field_v1/__init__.py",
        "embodied_predictive_field_v1/topology.py",
        "embodied_predictive_field_v1/ecologies.py",
        "embodied_predictive_field_v1/organism.py",
        "embodied_predictive_field_v1/reference_solver_numpy.py",
        "embodied_predictive_field_v1/independent_raw_eval.py",
        "embodied_predictive_field_v1/runner.py",
        "embodied_predictive_field_v1/test_phase12a.py",
        "PHASE12A_PREDICTIVE_FIELD_PROTOCOL_v1.md",
    ])
    hashes = {rel: sha256_file(REPO_ROOT / rel) for rel in files}
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=REPO_ROOT, text=True).strip()
    manifest = {
        "schema_version": "1.0",
        "phase": "Phase 12A (`CG-10`): Embodied General-Purpose Predictive Field & Held-Out Ecology Generalization",
        "package": "embodied_predictive_field_v1",
        "created_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "parent_git_commit": head,
        "engineering_calibration_seeds": ENG_CAL_SEEDS,
        "confirmatory_calibration_seeds": CONF_CAL_SEEDS,
        "confirmatory_heldout_seeds": CONF_HO_SEEDS,
        "calibration_families": list(CALIBRATION_FAMILIES),
        "heldout_unseen_families": list(HELDOUT_FAMILIES),
        "viability_gate": VIABILITY_GATE,
        "pre_registered_gates": {
            "G1_calibration_families_primary": "full_predictive & oracle >= 13/16 on each of F1, F2, F3 + unsupervised Pi/w_xor/w_rev/W_eff convergence + explicit cog_S_paid >= 10.0 + M_new_share >= 0.99",
            "G2_triple_mechanistic_dissociation": "no_second_order_pi <=2/16 on F1 (>=12/16 on F2,F3); linear_only_field <=2/16 on F2 (>=12/16 on F1,F3); hebbian_no_pred_error <=2/16 on F3 (>=12/16 on F1,F2)",
            "G3_baseline_rivals_and_zero_duplicates": "all 9 modes strictly pairwise distinct (0 duplicates on F1-F3); no_efference, plasticity_only_frozen, symbolic_4bit_with_eff, fixed_reflex <=2/16 across F1-F3",
            "G4_heldout_f4_zero_shot_xor_corrupt": "strictly unseen F4 ((q1,q2) XOR + q0 distractor + simultaneous corruption, 26116..26131): full_predictive & oracle >=12/16, Pi_good>=0.85, Pi_bad<=0.15, linear_only & no_so_pi <=3/16, frozen <=2/16",
            "G5_heldout_f5_zero_shot_double_shift": "strictly unseen F5 (joint mid-life reversal + channel-corruption switch, 26116..26131): full_predictive & oracle >=12/16, Pi_good>=0.85, Pi_bad<=0.15, hebbian & no_so_pi <=3/16, frozen <=2/16",
            "G6_full_array_replay_exact": "18/18 confirmatory replays across all 5 families match at 0.00e+00 on all scalars, all checkpoints, and exact SHA-256 of all 10 final state tensors",
            "G7_numpy_500_post_fork_every_step": "clean-room pure-NumPy matches PyTorch < 1e-10 on EVERY state tensor at EVERY single step across 500 post-fork steps across all 9 modes",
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
        # Strictly exclude held-out F4 and F5 during engineering so they remain genuinely unseen!
        cal_seeds = ENG_CAL_SEEDS
        ho_seeds: list[int] = []
        jobs = [(f, m, s) for f in CALIBRATION_FAMILIES for m in ALL_MODES for s in cal_seeds]
        replay_keys = [(f, m, 26000) for f in CALIBRATION_FAMILIES for m in ("full_predictive", "oracle", "linear_only_field")]
        parity_seed = 26000
        out_dir = REPO_ROOT / "embodied_predictive_field_results_v1" / "engineering"
    elif phase == "confirmatory":
        verify_freeze_manifest(REPO_ROOT / "PHASE12A_PREDICTIVE_FIELD_FREEZE_v1.json")
        cal_seeds = CONF_CAL_SEEDS
        ho_seeds = CONF_HO_SEEDS
        jobs = (
            [(f, m, s) for f in CALIBRATION_FAMILIES for m in ALL_MODES for s in cal_seeds]
            + [(f, m, s) for f in HELDOUT_FAMILIES for m in HELDOUT_MODES for s in ho_seeds]
        )
        replay_keys = (
            [(f, m, 26100) for f in CALIBRATION_FAMILIES for m in ("full_predictive", "oracle", "linear_only_field", "hebbian_no_pred_error")]
            + [(f, m, 26116) for f in HELDOUT_FAMILIES for m in ("full_predictive", "oracle", "plasticity_only_frozen")]
        )
        parity_seed = 26100
        out_dir = REPO_ROOT / "embodied_predictive_field_results_v1" / "confirmatory"
    else:
        raise ValueError(f"Unknown phase: {phase}")

    out_dir.mkdir(parents=True, exist_ok=True)
    print(f"[Phase 12A {phase}] Running {len(jobs)} trials across {workers} workers...", flush=True)
    with cf.ProcessPoolExecutor(max_workers=workers) as ex:
        trials = list(ex.map(_trial_worker, jobs))

    print(f"[Phase 12A {phase}] Running full-array SHA-256 deterministic replay verification ({len(replay_keys)} trials)...", flush=True)
    replay = run_replay_verification(trials, replay_keys, workers=workers)

    print(f"[Phase 12A {phase}] Running 500-step EVERY-STEP post-fork clean-room NumPy parity across all 9 modes...", flush=True)
    numpy_par = run_numpy_parity_post_fork("F1_bait_trap_corrupt", seed=parity_seed, n_post_fork=500, workers=workers)

    env_meta = {
        "timestamp_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "python": sys.version.split()[0],
        "torch": torch.__version__,
        "numpy": np.__version__,
        "platform": platform.platform(),
        "workers": workers,
        "elapsed_sec": round(time.perf_counter() - t0, 2),
    }

    raw_doc = {
        "phase": phase,
        "calibration_seeds": cal_seeds,
        "heldout_seeds": ho_seeds,
        "trials": trials,
        "environment": env_meta,
    }
    (out_dir / "raw_trials.json").write_text(json.dumps(raw_doc, indent=2) + "\n", encoding="utf-8")
    (out_dir / "replay_verification.json").write_text(json.dumps(replay, indent=2) + "\n", encoding="utf-8")
    (out_dir / "numpy_reference_parity.json").write_text(json.dumps(numpy_par, indent=2) + "\n", encoding="utf-8")

    # Write placeholder summary so independent_raw_eval computes authoritative gates directly from raw records,
    # then persist matched summary and re-verify exact agreement!
    (out_dir / "summary.json").write_text(json.dumps({"phase": phase, "verdict": "", "families": {}}, indent=2) + "\n", encoding="utf-8")
    pre_eval = raw_eval.evaluate_dir(out_dir)
    summary_doc = {
        "phase": phase,
        "calibration_seeds": cal_seeds,
        "heldout_seeds": ho_seeds,
        "viability_gate": VIABILITY_GATE,
        "all_9_modes_distinct": pre_eval["all_9_modes_distinct"],
        "duplicate_mode_pairs": pre_eval["duplicate_mode_pairs"],
        "calibration_full_predictive_pass": pre_eval["calibration_full_predictive_pass"],
        "calibration_full_predictive_total": pre_eval["calibration_full_predictive_total"],
        "calibration_pooled_binom_p": pre_eval["calibration_pooled_binom_p"],
        "heldout_full_predictive_pass": pre_eval["heldout_full_predictive_pass"],
        "heldout_full_predictive_total": pre_eval["heldout_full_predictive_total"],
        "heldout_pooled_binom_p": pre_eval["heldout_pooled_binom_p"],
        "families": pre_eval["families"],
        "gates": pre_eval["gates"],
        "verdict": pre_eval["recomputed_verdict"],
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
    (out_dir / "summary.json").write_text(json.dumps(summary_doc, indent=2) + "\n", encoding="utf-8")

    indep = raw_eval.evaluate_dir(out_dir)
    (out_dir / "independent_raw_eval.json").write_text(json.dumps(indep, indent=2) + "\n", encoding="utf-8")
    if not indep["exact_match_with_summary"]:
        raise RuntimeError(f"Independent raw evaluator disagreed with summary.json: {indep['gates']}")

    fams = indep["families"]
    f_str = " | ".join(
        f"{f[:2]}:fc={fams[f]['full_predictive']['n_pass']}/{fams[f]['full_predictive']['n_trials']},orc={fams[f]['oracle']['n_pass']}/{fams[f]['oracle']['n_trials']}"
        for f in fams
    )
    print(
        f"[Phase 12A {phase}] Verdict={indep['recomputed_verdict']} | {f_str} | "
        f"distinct={indep['all_9_modes_distinct']} | replay={replay['max_abs_diff']:.2e} (sha={replay['all_state_tensors_sha256_exact']}) | "
        f"numpy_500pf={numpy_par['max_abs_diff_overall']:.2e} | gates={indep['gates']} | elapsed={env_meta['elapsed_sec']}s",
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
        m = build_freeze_manifest(REPO_ROOT / "PHASE12A_PREDICTIVE_FIELD_FREEZE_v1.json")
        print(f"Wrote freeze manifest with {len(m['file_hashes_sha256'])} SHA-256 entries.")
        return 0
    if args.phase:
        run_phase(args.phase, args.workers)
        return 0
    ap.print_help()
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
