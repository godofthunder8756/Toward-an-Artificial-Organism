"""One-command full-program integrity, freeze-manifest, transitive-closure, replay, and test verifier (`verify_all.py`).

Run from repository root:
    python verify_all.py
    python verify_all.py --skip-pytest                # Fast SHA-256 + transitive closure + raw-eval + archived replay check (~3s)
    python verify_all.py --skip-pytest --execute-replays  # Also executes live deterministic same-implementation reproduction on sample audit seeds
    python verify_all.py --skip-pytest --self-perception  # Recompute v1-v6, including their Git chronology
"""
from __future__ import annotations

import argparse
import hashlib
import importlib
import json
import math
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent

CERTIFIED_REPLAYS = (
    "non_tmr_analog_aco_results_v1_6/confirmatory/audit_replay.json",
    "async_plastic_aco_results_v1_3/confirmatory/audit_replay.json",
    "l6_valence_continuity_results_v1/confirmatory/audit_replay.json",
    "unified_aco_results_v1_2/confirmatory/audit_replay.json",
    "genesis_aco_results_v1_1/confirmatory/audit_replay.json",
    "gwt_ast_aco_results_v1_2/confirmatory/audit_replay.json",
    "neuromorphic_aco_results_v1_5/confirmatory/audit_replay.json",
    "autopoietic_aco_results_v1_1/confirmatory/audit_replay.json",
    "autopoietic_aco_results_v2/confirmatory/audit_replay.json",
    "autopoietic_aco_results_v3/confirmatory/audit_replay.json",
    "autopoietic_aco_results_v3_1/confirmatory/audit_replay.json",
    "embodied_ecology_results_v1/confirmatory/replay_verification.json",
    "cognitive_autopoietic_aco_results_v1/confirmatory/replay_verification.json",
    "phase11_remediation_results_v2/confirmatory/replay_verification.json",
    "embodied_predictive_field_results_v1/confirmatory/replay_verification.json",
)

CERTIFIED_TEST_PKGS = (
    "non_tmr_analog_aco_v1_6/",
    "async_plastic_aco_v1_3/",
    "l6_valence_continuity_v1/",
    "unified_aco_v1_2/",
    "genesis_aco_v1_1/",
    "gwt_ast_aco_v1_2/",
    "neuromorphic_aco_v1_5/",
    "autopoietic_aco_v1_1/",
    "autopoietic_aco_v2/",
    "autopoietic_aco_v3/",
    "autopoietic_aco_v3_1/",
    "embodied_ecology_v1/",
    "cognitive_autopoietic_aco_v1/",
    "phase11_remediation_v2/",
    "embodied_predictive_field_v1/",
    "phase8_9_audit_remediation_v1/",
)


def verify_all_freezes() -> tuple[int, int, int]:
    freezes = sorted(ROOT.glob("*FREEZE*.json"))
    checked_files = 0
    mismatches = 0
    for f in freezes:
        rec = json.loads(f.read_text(encoding="utf-8"))
        hash_map = rec.get("source_hashes") or rec.get("files") or rec.get("file_hashes_sha256") or {}
        for rel, expected in hash_map.items():
            checked_files += 1
            p = ROOT / rel
            if not p.exists() or hashlib.sha256(p.read_bytes()).hexdigest() != expected:
                print(f"  [FAIL] Hash mismatch in {f.name}: {rel}")
                mismatches += 1
    return len(freezes), checked_files, mismatches


def verify_transitive_closure_manifest() -> tuple[int, int]:
    """Verify complete transitive dependency closure manifest (Workstream 1 / A14)."""
    p = ROOT / "PHASE8_10_TRANSITIVE_CLOSURE_MANIFEST_v1.json"
    if not p.exists():
        return 0, 0
    rec = json.loads(p.read_text(encoding="utf-8"))
    checked = 0
    mismatches = 0
    for study_id, entry in rec.get("studies", {}).items():
        for rel, expected in entry.get("complete_transitive_source_hashes", {}).items():
            checked += 1
            fp = ROOT / rel
            if not fp.exists() or hashlib.sha256(fp.read_bytes()).hexdigest() != expected:
                print(f"  [FAIL] Transitive closure mismatch in {study_id}: {rel}")
                mismatches += 1
    return checked, mismatches


def verify_replays() -> list[dict[str, object]]:
    out: list[dict[str, object]] = []
    for rel in CERTIFIED_REPLAYS:
        p = ROOT / rel
        if not p.exists():
            print(f"  [MISSING] {rel}")
            out.append({"path": rel, "exists": False, "all_passed": False})
            continue
        d = json.loads(p.read_text(encoding="utf-8"))
        if "all_exact_zero_diff" in d:
            n_rep = int(d.get("n_replayed", 0))
            checks = d.get("checks", [])
            n_aud = len(checks)
            err = d.get("max_abs_diff", None)
            sha_ok = bool(d.get("all_state_tensors_sha256_exact", True))
            pm_ok = all(bool(c.get("passed_match")) for c in checks if "passed_match" in c)
            ok = (
                bool(d.get("all_exact_zero_diff"))
                and sha_ok
                and pm_ok
                and n_rep > 0
                and n_rep == n_aud
                and isinstance(err, (int, float))
                and float(err) == 0.0
            )
        else:
            ok = bool(d.get("all_passed"))
            n_rep = int(d.get("n_replays", 0))
            n_aud = int(d.get("n_audits", 0))
            err = d.get("max_abs_err", None)
        tag = "OK" if ok else "FAIL"
        err_s = f", max_err={err:.2e}" if isinstance(err, (int, float)) else ""
        print(f"  [{tag}] {rel}: {n_rep}/{n_aud} deterministic same-implementation replays{err_s}")
        out.append({"path": rel, "exists": True, "all_passed": ok, "n_replays": n_rep, "n_audits": n_aud})
    return out


def _max_nested_diff(a: object, b: object) -> float:
    if isinstance(a, dict) and isinstance(b, dict):
        return max(
            (_max_nested_diff(a[k], b[k]) for k in a if k in b and k != "elapsed_s"),
            default=0.0,
        )
    if isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b):
            return float("inf")
        return max((_max_nested_diff(x, y) for x, y in zip(a, b)), default=0.0)
    if isinstance(a, bool) or isinstance(b, bool):
        return 0.0 if a == b else 1.0
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return abs(float(a) - float(b))
    return 0.0


def execute_live_replays() -> bool:
    """Actually execute deterministic same-implementation reproduction on one live audit seed per Phase 8-11B study."""
    os.environ["OMP_NUM_THREADS"] = "1"
    os.environ["MKL_NUM_THREADS"] = "1"
    os.environ["OPENBLAS_NUM_THREADS"] = "1"
    import torch

    torch.set_num_threads(1)
    ok = True

    for label, mod_name, summ_rel in (
        ("Phase8 (unified_aco_v1_2)", "unified_aco_v1_2.runner", "unified_aco_results_v1_2/confirmatory/summary.json"),
        ("NG-1 (genesis_aco_v1_1)", "genesis_aco_v1_1.runner", "genesis_aco_results_v1_1/confirmatory/summary.json"),
        ("NG-2 (gwt_ast_aco_v1_2)", "gwt_ast_aco_v1_2.runner", "gwt_ast_aco_results_v1_2/confirmatory/summary.json"),
        ("NG-3 (neuromorphic_aco_v1_5)", "neuromorphic_aco_v1_5.runner", "neuromorphic_aco_results_v1_5/confirmatory/summary.json"),
    ):
        data = json.loads((ROOT / summ_rel).read_text(encoding="utf-8"))
        orig = data["records"][0]
        seed = int(orig["seed"])
        ds_gain = float(orig["ds_gain"])
        mod = __import__(mod_name, fromlist=["run_seed"])
        fresh = mod.run_seed((seed, ds_gain, None))
        err = _max_nested_diff(fresh["arms"], orig["arms"])
        crit_match = (fresh["criteria"] == orig["criteria"])
        passed = (err == 0.0) and crit_match
        print(f"  [{'OK' if passed else 'FAIL'}] LIVE {label} seed={seed}: max_arm_err={err:.2e}, criteria_match={crit_match}")
        if not passed:
            ok = False

    # Phase 10 v1.1 live deterministic reproduction on first confirmatory audit seed (19300)
    from autopoietic_aco_v1_1.runner import run_single_seed

    jsonl_lines = (ROOT / "autopoietic_aco_results_v1_1/confirmatory/results.jsonl").read_text(encoding="utf-8").splitlines()
    orig10 = json.loads(jsonl_lines[0])
    fresh10 = run_single_seed(int(orig10["seed"]))
    err10 = _max_nested_diff(fresh10["arms"], orig10["arms"])
    match10 = (fresh10["checks"] == orig10["checks"]) and (err10 == 0.0)
    print(f"  [{'OK' if match10 else 'FAIL'}] LIVE Phase10 (autopoietic_aco_v1_1) seed={orig10['seed']}: max_arm_err={err10:.2e}, checks_match={fresh10['checks'] == orig10['checks']}")
    if not match10:
        ok = False
    # Phase 10 v2 live deterministic reproduction on first confirmatory audit seed (20100)
    from autopoietic_aco_v2.runner import run_single_seed as run_v2_seed

    jsonl_v2 = (ROOT / "autopoietic_aco_results_v2/confirmatory/results.jsonl").read_text(encoding="utf-8").splitlines()
    orig_v2 = json.loads(jsonl_v2[0])
    fresh_v2 = run_v2_seed(int(orig_v2["seed"]))
    err_v2 = _max_nested_diff(fresh_v2["arms"], orig_v2["arms"])
    match_v2 = (fresh_v2["checks"] == orig_v2["checks"]) and (err_v2 == 0.0)
    print(f"  [{'OK' if match_v2 else 'FAIL'}] LIVE Phase10-v2 (autopoietic_aco_v2) seed={orig_v2['seed']}: max_arm_err={err_v2:.2e}, checks_match={fresh_v2['checks'] == orig_v2['checks']}")
    if not match_v2:
        ok = False
    # Phase 10 v3 live deterministic reproduction on first confirmatory audit seed (21100)
    from autopoietic_aco_v3.runner import run_single_seed as run_v3_seed

    jsonl_v3 = (ROOT / "autopoietic_aco_results_v3/confirmatory/results.jsonl").read_text(encoding="utf-8").splitlines()
    orig_v3 = json.loads(jsonl_v3[0])
    fresh_v3 = run_v3_seed(int(orig_v3["seed"]))
    err_v3 = _max_nested_diff(fresh_v3["arms"], orig_v3["arms"])
    match_v3 = (fresh_v3["checks"] == orig_v3["checks"]) and (err_v3 == 0.0)
    print(f"  [{'OK' if match_v3 else 'FAIL'}] LIVE Phase10-v3 (autopoietic_aco_v3) seed={orig_v3['seed']}: max_arm_err={err_v3:.2e}, checks_match={fresh_v3['checks'] == orig_v3['checks']}")
    if not match_v3:
        ok = False
    # Phase 10 v3.1 live deterministic reproduction on first confirmatory audit seed (22100)
    from autopoietic_aco_v3_1.runner import run_single_seed as run_v31_seed

    jsonl_v31 = (ROOT / "autopoietic_aco_results_v3_1/confirmatory/results.jsonl").read_text(encoding="utf-8").splitlines()
    orig_v31 = json.loads(jsonl_v31[0])
    fresh_v31 = run_v31_seed(int(orig_v31["seed"]))
    err_v31 = _max_nested_diff(fresh_v31["arms"], orig_v31["arms"])
    match_v31 = (fresh_v31["checks"] == orig_v31["checks"]) and (err_v31 == 0.0)
    print(f"  [{'OK' if match_v31 else 'FAIL'}] LIVE Phase10-v3.1 (autopoietic_aco_v3_1) seed={orig_v31['seed']}: max_arm_err={err_v31:.2e}, checks_match={fresh_v31['checks'] == orig_v31['checks']}")
    if not match_v31:
        ok = False

    # Phase 11A live deterministic reproduction on first confirmatory oracle seed (23100)
    from embodied_ecology_v1.ecology import run_trial as run_11a_trial

    raw_11a = json.loads((ROOT / "embodied_ecology_results_v1/confirmatory/raw_trials.json").read_text(encoding="utf-8"))
    orig_11a = next(r for r in raw_11a["trials"] if r["mode"] == "oracle" and int(r["seed"]) == 23100)
    fresh_11a = run_11a_trial("oracle", 23100)
    err_11a = _max_nested_diff(fresh_11a, orig_11a)
    match_11a = (fresh_11a["passed"] == orig_11a["passed"]) and (err_11a == 0.0)
    print(f"  [{'OK' if match_11a else 'FAIL'}] LIVE Phase11A (embodied_ecology_v1) oracle seed=23100: max_err={err_11a:.2e}, passed_match={fresh_11a['passed'] == orig_11a['passed']}")
    if not match_11a:
        ok = False

    # Phase 11B live deterministic reproduction on first confirmatory full_cognitive seed (24100)
    from cognitive_autopoietic_aco_v1.organism import run_trial as run_11b_trial

    raw_11b = json.loads((ROOT / "cognitive_autopoietic_aco_results_v1/confirmatory/raw_trials.json").read_text(encoding="utf-8"))
    orig_11b = next(r for r in raw_11b["trials"] if r["mode"] == "full_cognitive" and int(r["seed"]) == 24100)
    fresh_11b = run_11b_trial("full_cognitive", 24100)
    err_11b = _max_nested_diff(fresh_11b, orig_11b)
    match_11b = (fresh_11b["passed"] == orig_11b["passed"]) and (err_11b == 0.0)
    print(f"  [{'OK' if match_11b else 'FAIL'}] LIVE Phase11B (cognitive_autopoietic_aco_v1) full_cognitive seed=24100: max_err={err_11b:.2e}, passed_match={fresh_11b['passed'] == orig_11b['passed']}")
    if not match_11b:
        ok = False

    # Phase 11 v2 live full-array deterministic reproduction on confirmatory full_cognitive seed (25100)
    from phase11_remediation_v2.organism import run_trial as run_11v2_trial

    raw_11v2 = json.loads((ROOT / "phase11_remediation_results_v2/confirmatory/raw_trials.json").read_text(encoding="utf-8"))
    orig_11v2 = next(r for r in raw_11v2["trials"] if r["mode"] == "full_cognitive" and int(r["seed"]) == 25100)
    fresh_11v2 = run_11v2_trial("full_cognitive", 25100)
    err_11v2 = _max_nested_diff(fresh_11v2, orig_11v2)
    sha_11v2 = fresh_11v2.get("final_state_sha256") == orig_11v2.get("final_state_sha256")
    match_11v2 = (fresh_11v2["passed"] == orig_11v2["passed"]) and (err_11v2 == 0.0) and sha_11v2
    print(f"  [{'OK' if match_11v2 else 'FAIL'}] LIVE Phase11-v2 (phase11_remediation_v2) full_cognitive seed=25100: max_err={err_11v2:.2e}, all_10_tensors_sha256={sha_11v2}")
    if not match_11v2:
        ok = False

    # Phase 12A live full-array deterministic reproduction on confirmatory F1 full_predictive seed (26100)
    from embodied_predictive_field_v1.organism import run_trial as run_12a_trial

    raw_12a = json.loads((ROOT / "embodied_predictive_field_results_v1/confirmatory/raw_trials.json").read_text(encoding="utf-8"))
    orig_12a = next(
        r for r in raw_12a["trials"]
        if r["family"] == "F1_bait_trap_corrupt" and r["mode"] == "full_predictive" and int(r["seed"]) == 26100
    )
    fresh_12a = run_12a_trial("F1_bait_trap_corrupt", "full_predictive", 26100)
    err_12a = _max_nested_diff(fresh_12a, orig_12a)
    sha_12a = fresh_12a.get("final_state_sha256") == orig_12a.get("final_state_sha256")
    match_12a = (fresh_12a["passed"] == orig_12a["passed"]) and (err_12a == 0.0) and sha_12a
    print(f"  [{'OK' if match_12a else 'FAIL'}] LIVE Phase12A (embodied_predictive_field_v1) F1 full_predictive seed=26100: max_err={err_12a:.2e}, all_10_tensors_sha256={sha_12a}")
    if not match_12a:
        ok = False
    return ok


def verify_governance_flags() -> bool:
    ok = True
    for rel in (
        "l6_valence_continuity_results_v1/confirmatory/summary.json",
        "unified_aco_results_v1_2/confirmatory/summary.json",
        "genesis_aco_results_v1_1/confirmatory/summary.json",
        "gwt_ast_aco_results_v1_2/confirmatory/summary.json",
        "neuromorphic_aco_results_v1_5/confirmatory/summary.json",
        "autopoietic_aco_results_v1_1/confirmatory/summary.json",
        "autopoietic_aco_results_v2/confirmatory/summary.json",
        "autopoietic_aco_results_v3/confirmatory/summary.json",
        "autopoietic_aco_results_v3_1/confirmatory/summary.json",
        "embodied_ecology_results_v1/confirmatory/summary.json",
        "cognitive_autopoietic_aco_results_v1/confirmatory/summary.json",
        "phase11_remediation_results_v2/confirmatory/summary.json",
        "embodied_predictive_field_results_v1/confirmatory/summary.json",
    ):
        p = ROOT / rel
        if not p.exists():
            ok = False
            continue
        raw = json.loads(p.read_text(encoding="utf-8"))
        s = raw.get("summary", raw)
        gov = s.get("precautionary_governance") or s.get("governance_flags") or s.get("governance_locks") or {}
        if (
            gov.get("bounded_finite_horizon") is not True
            or gov.get("open_ended_goal_preservation") is not False
            or gov.get("c7_phenomenal_claim_made") is not False
            or ("physical_hardware_fabricated" in gov and gov.get("physical_hardware_fabricated") is not False)
            or ("physical_biochemistry_synthesized" in gov and gov.get("physical_biochemistry_synthesized") is not False)
            or ("thermodynamic_closure_claimed" in gov and gov.get("thermodynamic_closure_claimed") is not False)
        ):
            print(f"  [FAIL] Governance flag violation in {rel}: {gov}")
            ok = False
        if rel in (
            "autopoietic_aco_results_v2/confirmatory/summary.json",
            "autopoietic_aco_results_v3/confirmatory/summary.json",
            "autopoietic_aco_results_v3_1/confirmatory/summary.json",
            "embodied_ecology_results_v1/confirmatory/summary.json",
            "cognitive_autopoietic_aco_results_v1/confirmatory/summary.json",
            "phase11_remediation_results_v2/confirmatory/summary.json",
            "embodied_predictive_field_results_v1/confirmatory/summary.json",
        ):
            if (
                gov.get("physical_biochemistry_synthesized") is not False
                or gov.get("thermodynamic_closure_claimed") is not False
            ):
                print(f"  [FAIL] Missing standing honesty flags in {rel}: {gov}")
                ok = False
        if rel in (
            "embodied_ecology_results_v1/confirmatory/summary.json",
            "cognitive_autopoietic_aco_results_v1/confirmatory/summary.json",
            "phase11_remediation_results_v2/confirmatory/summary.json",
            "embodied_predictive_field_results_v1/confirmatory/summary.json",
        ):
            if gov.get("physical_hardware_fabricated") is not False:
                print(f"  [FAIL] Missing physical_hardware_fabricated=False in {rel}: {gov}")
                ok = False
    return ok


def verify_raw_evals_and_audits() -> bool:
    """Verify archived zero-import independent raw evaluators, clean-room NumPy parity, and audit batteries."""
    ok = True
    for rel in (
        "autopoietic_aco_results_v2/confirmatory/independent_raw_eval.json",
        "autopoietic_aco_results_v3/confirmatory/independent_raw_eval.json",
        "autopoietic_aco_results_v3_1/confirmatory/independent_raw_eval.json",
        "embodied_ecology_results_v1/confirmatory/independent_raw_eval.json",
        "cognitive_autopoietic_aco_results_v1/confirmatory/independent_raw_eval.json",
        "phase11_remediation_results_v2/confirmatory/independent_raw_eval.json",
    ):
        p = ROOT / rel
        if not p.exists():
            print(f"  [MISSING] {rel}")
            ok = False
            continue
        d = json.loads(p.read_text(encoding="utf-8"))
        if "modes" in d:
            matched = (d.get("exact_match_with_summary") is True) and bool((d.get("gates") or {}).get("all_gates_pass"))
            primary = "full_cognitive" if "full_cognitive" in d["modes"] else "oracle"
            n_pass = d["modes"][primary]["n_pass"]
        elif "exact_match_with_summary" in d:
            matched = (d.get("exact_match_with_summary") is True) and (d.get("mismatches") == [])
            n_pass = d.get("recomputed_n_pass_all")
        else:
            matched = (
                (d.get("exact_match") is True)
                and (d.get("count_mismatches") == {})
                and (d.get("arm_median_mismatches") == {})
            )
            n_pass = d.get("recomputed_pass_all")
        print(f"  [{'OK' if matched else 'FAIL'}] {rel}: exact_match={matched}, n_pass={n_pass}/{d.get('n_seeds')}")
        if not matched:
            ok = False

    # Verify Phase 11A & 11B raw trial grid completeness (exact mode x seed grid + 29 checkpoints per trial)
    for rel, exp_modes, exp_seeds in (
        (
            "embodied_ecology_results_v1/confirmatory/raw_trials.json",
            ("oracle", "fixed_reflex", "scalar_only", "symbolic_4bit", "no_local_plasticity"),
            list(range(23100, 23132)),
        ),
        (
            "cognitive_autopoietic_aco_results_v1/confirmatory/raw_trials.json",
            ("full_cognitive", "no_efference", "inv_efference", "no_second_order", "meta_swap", "no_local_plasticity", "fixed_reflex"),
            list(range(24100, 24132)),
        ),
    ):
        p = ROOT / rel
        if not p.exists():
            print(f"  [MISSING] {rel}")
            ok = False
            continue
        raw_d = json.loads(p.read_text(encoding="utf-8"))
        trials = raw_d.get("trials", [])
        seen = {(r.get("mode"), int(r.get("seed", -1))) for r in trials}
        expected = {(m, s) for m in exp_modes for s in exp_seeds}
        cp_times_expected = list(range(50, 1451, 50))
        cps_ok = all([int(cp["t"]) for cp in r.get("checkpoints", [])] == cp_times_expected for r in trials)
        grid_ok = (len(trials) == len(expected)) and (seen == expected) and cps_ok
        print(f"  [{'OK' if grid_ok else 'FAIL'}] {rel}: complete_grid={grid_ok} ({len(trials)}/{len(expected)} trials, 29 CPs/trial={cps_ok})")
        if not grid_ok:
            ok = False

    # Live independent recomputation of Phase 11 v2 raw evaluator directly from raw files
    from phase11_remediation_v2 import independent_raw_eval as p11v2_raw_eval

    p11v2_live = p11v2_raw_eval.evaluate_dir(ROOT / "phase11_remediation_results_v2/confirmatory")
    p11v2_ok = (
        bool(p11v2_live.get("grid_complete"))
        and bool(p11v2_live.get("all_11_modes_distinct"))
        and bool((p11v2_live.get("gates") or {}).get("all_gates_pass"))
        and bool(p11v2_live.get("exact_match_with_summary"))
    )
    print(
        f"  [{'OK' if p11v2_ok else 'FAIL'}] LIVE phase11_remediation_v2/independent_raw_eval.py: "
        f"verdict={p11v2_live.get('recomputed_verdict')}, grid_complete={p11v2_live.get('grid_complete')}, "
        f"all_11_modes_distinct={p11v2_live.get('all_11_modes_distinct')}, "
        f"CG4={p11v2_live.get('cg4_n_pass')}/8 (sham={p11v2_live.get('cg4_n_sham_pass')}), "
        f"CG6={p11v2_live.get('cg6_n_seeds_pass')}/8, CG7={p11v2_live.get('cg7_n_seeds_pass')}/8 (5nulls={p11v2_live.get('cg7_all_5_nulls_rejected')})"
    )
    if not p11v2_ok:
        ok = False

    # Live independent recomputation of Phase 12A raw evaluator directly from raw files
    # Verifies honest NEGATIVE_OR_INCOMPLETE (5/7 gates: G1,G2,G3,G6,G7 pass; unseen G4,G5 fail)
    # plus full cross-checks against archived independent_raw_eval.json, summary.json, replay, NumPy parity, and all 624 raw rows.
    from embodied_predictive_field_v1 import independent_raw_eval as p12a_raw_eval

    p12a_dir = ROOT / "embodied_predictive_field_results_v1/confirmatory"
    p12a_live = p12a_raw_eval.evaluate_dir(p12a_dir)
    p12a_g = p12a_live.get("gates") or {}
    p12a_arch_p = p12a_dir / "independent_raw_eval.json"
    p12a_summ_p = p12a_dir / "summary.json"
    p12a_rep_p = p12a_dir / "replay_verification.json"
    p12a_np_p = p12a_dir / "numpy_reference_parity.json"
    p12a_raw_p = p12a_dir / "raw_trials.json"

    p12a_arch_ok = False
    p12a_summ_ok = False
    p12a_rows_ok = False
    if all(p.exists() for p in (p12a_arch_p, p12a_summ_p, p12a_rep_p, p12a_np_p, p12a_raw_p)):
        p12a_arch = json.loads(p12a_arch_p.read_text(encoding="utf-8"))
        p12a_summ = json.loads(p12a_summ_p.read_text(encoding="utf-8"))
        p12a_rep = json.loads(p12a_rep_p.read_text(encoding="utf-8"))
        p12a_np = json.loads(p12a_np_p.read_text(encoding="utf-8"))
        p12a_raw = json.loads(p12a_raw_p.read_text(encoding="utf-8"))

        arch_keys = (
            "phase", "grid_complete", "all_9_modes_distinct", "duplicate_mode_pairs",
            "calibration_full_predictive_pass", "calibration_full_predictive_total",
            "calibration_pooled_binom_p", "heldout_full_predictive_pass",
            "heldout_full_predictive_total", "heldout_pooled_binom_p",
            "families", "gates", "recomputed_verdict", "summary_verdict",
            "exact_match_with_summary",
        )
        p12a_arch_ok = all(p12a_arch.get(k) == p12a_live.get(k) for k in arch_keys)
        summ_keys = (
            "gates", "all_9_modes_distinct", "duplicate_mode_pairs",
            "calibration_full_predictive_pass", "calibration_full_predictive_total",
            "calibration_pooled_binom_p", "heldout_full_predictive_pass",
            "heldout_full_predictive_total", "heldout_pooled_binom_p",
            "families",
        )
        p12a_summ_ok = (
            all(p12a_summ.get(k) == p12a_live.get(k) for k in summ_keys)
            and (p12a_summ.get("replay_max_abs_diff") == p12a_rep.get("max_abs_diff"))
            and (p12a_summ.get("numpy_post_fork_500_max_abs_diff") == p12a_np.get("max_abs_diff_overall"))
            and all(bool(c.get("passed_match")) for c in p12a_rep.get("checks", []))
        )
        p12a_trials = p12a_raw.get("trials", [])
        p12a_rows_ok = (len(p12a_trials) == 624) and all(
            bool(r.get("passed")) == p12a_raw_eval.recompute_trial_pass(r) for r in p12a_trials
        )

    p12a_ok = (
        bool(p12a_live.get("grid_complete"))
        and bool(p12a_live.get("all_9_modes_distinct"))
        and bool(p12a_live.get("exact_match_with_summary"))
        and (p12a_live.get("recomputed_verdict") == "NEGATIVE_OR_INCOMPLETE")
        and bool(p12a_g.get("G1_calibration_families_primary"))
        and bool(p12a_g.get("G2_triple_mechanistic_dissociation"))
        and bool(p12a_g.get("G3_baseline_rivals_and_zero_duplicates"))
        and (p12a_g.get("G4_heldout_f4_zero_shot_xor_corrupt") is False)
        and (p12a_g.get("G5_heldout_f5_zero_shot_double_shift") is False)
        and bool(p12a_g.get("G6_full_array_replay_exact"))
        and bool(p12a_g.get("G7_numpy_500_post_fork_every_step"))
        and p12a_arch_ok
        and p12a_summ_ok
        and p12a_rows_ok
    )
    print(
        f"  [{'OK' if p12a_ok else 'FAIL'}] LIVE embodied_predictive_field_v1/independent_raw_eval.py: "
        f"verdict={p12a_live.get('recomputed_verdict')}, grid_complete={p12a_live.get('grid_complete')}, "
        f"all_9_modes_distinct={p12a_live.get('all_9_modes_distinct')}, "
        f"arch_match={p12a_arch_ok}, summ_match={p12a_summ_ok}, rows_624_ok={p12a_rows_ok}, "
        f"cal={p12a_live.get('calibration_full_predictive_pass')}/{p12a_live.get('calibration_full_predictive_total')}, "
        f"heldout={p12a_live.get('heldout_full_predictive_pass')}/{p12a_live.get('heldout_full_predictive_total')}"
    )
    if not p12a_ok:
        ok = False

    # Verify Phase 11A, 11B, 11 v2, & 12A clean-room pure-NumPy parity and mechanistic assays
    for rel in (
        "embodied_ecology_results_v1/confirmatory/numpy_reference_parity.json",
        "cognitive_autopoietic_aco_results_v1/confirmatory/numpy_reference_parity.json",
        "phase11_remediation_results_v2/confirmatory/numpy_reference_parity.json",
        "embodied_predictive_field_results_v1/confirmatory/numpy_reference_parity.json",
    ):
        p = ROOT / rel
        if not p.exists():
            print(f"  [MISSING] {rel}")
            ok = False
            continue
        d = json.loads(p.read_text(encoding="utf-8"))
        max_d = float(d.get("max_abs_diff_overall", float("inf")))
        within = bool(d.get("all_within_1e_10")) and math.isfinite(max_d) and (max_d < 1e-10)
        print(f"  [{'OK' if within else 'FAIL'}] {rel}: all_within_1e_10={within} (max_diff={max_d:.2e})")
        if not within:
            ok = False

    p_11b_assays = ROOT / "cognitive_autopoietic_aco_results_v1/confirmatory/mechanistic_assays.json"
    if not p_11b_assays.exists():
        print("  [MISSING] cognitive_autopoietic_aco_results_v1/confirmatory/mechanistic_assays.json")
        ok = False
    else:
        a = json.loads(p_11b_assays.read_text(encoding="utf-8"))
        cg4_ok = bool((a.get("cg4_reafference_counterfactual") or {}).get("all_pass"))
        cg6_ok = bool((a.get("cg6_allostatic_conflict") or {}).get("allostatic_double_dissociation_pass"))
        cg7 = a.get("cg7_operating_mip") or {}
        cg7_ok = bool(cg7.get("cg7_counterexample_proof_pass")) and bool(cg7.get("all_nulls_rejected"))
        all_a = cg4_ok and cg6_ok and cg7_ok
        print(
            f"  [{'OK' if all_a else 'FAIL'}] cognitive_autopoietic_aco_results_v1/confirmatory/mechanistic_assays.json: "
            f"CG4={cg4_ok}, CG6={cg6_ok}, CG7={cg7_ok} (bidir_viab_mip={float(cg7.get('median_bidir_viab_mip', 0.0)):.3f}, 4/4 nulls rejected={cg7.get('all_nulls_rejected')})"
        )
        if not all_a:
            ok = False

    for rel in (
        "autopoietic_aco_results_v2/confirmatory/audit_battery.json",
        "autopoietic_aco_results_v3/confirmatory/audit_battery.json",
        "autopoietic_aco_results_v3_1/confirmatory/audit_battery.json",
    ):
        p = ROOT / rel
        if not p.exists():
            print(f"  [MISSING] {rel}")
            ok = False
            continue
        d = json.loads(p.read_text(encoding="utf-8"))
        gov = d.get("governance_flags") or d
        gov_ok = (
            gov.get("bounded_finite_horizon") is True
            and gov.get("open_ended_goal_preservation") is False
            and gov.get("physical_biochemistry_synthesized") is False
            and gov.get("thermodynamic_closure_claimed") is False
            and gov.get("c7_phenomenal_claim_made") is False
        )
        if rel in (
            "autopoietic_aco_results_v3/confirmatory/audit_battery.json",
            "autopoietic_aco_results_v3_1/confirmatory/audit_battery.json",
        ):
            ref = d.get("p10_10_reference_solver")
            key = "agrees_within_1e_10" if "v3_1" in rel else "agrees_within_1e_5"
            if not isinstance(ref, dict) or not isinstance(ref.get(key), bool) or not isinstance(ref.get("max_abs_diff"), (int, float)):
                print(f"  [FAIL] Missing or malformed p10_10_reference_solver in {rel}")
                ok = False
                continue
            agrees = ref[key]
            max_d = float(ref["max_abs_diff"])
            note = " (4-gate protocol verdict: NEGATIVE_OR_INCOMPLETE)" if not agrees else " (4/4 GATES CERTIFIED)"
            print(f"  [{'OK' if gov_ok else 'FAIL'}] {rel}: gov_ok={gov_ok}, p10_10_ref_agrees={agrees} (max_diff={max_d:.2e}){note}")
            if "v3_1" in rel and not agrees:
                ok = False
        else:
            ref_v2 = d.get("p10_10_numpy_reference_solver")
            fac_v2 = (d.get("p10_02_factorial") or {}).get("v2_pure_lateral_bath_factorial") or {}
            req_arms = ("intact", "no_membrane_synth", "permeable_membrane", "no_catalyst_regen", "starvation_control")
            if not isinstance(ref_v2, dict) or any(a not in ref_v2 for a in req_arms):
                print(f"  [FAIL] Missing p10_10_numpy_reference_solver arms in {rel}")
                ok = False
                continue
            arm_pairs = (
                ("intact", "v2_intact_pure_lateral_bath"),
                ("no_membrane_synth", "v2_no_membrane_synth"),
                ("permeable_membrane", "v2_permeable_membrane_D_T_open"),
                ("no_catalyst_regen", "v2_no_catalyst_regen"),
            )
            diffs = [
                abs(float(ref_v2[a]["C_tot"]) - float(fac_v2[b]["C_tot"]))
                for a, b in arm_pairs
                if b in fac_v2
            ]
            max_d = max(diffs) if diffs else float("inf")
            closure_ok = (
                float(ref_v2["intact"]["C_tot"]) > 15.0
                and float(ref_v2["intact"]["enclosed_C_frac"]) > 0.99
                and all(float(ref_v2[a]["C_tot"]) < 1e-10 for a in req_arms[1:])
                and max_d <= 1e-4
            )
            if not closure_ok:
                ok = False
            print(
                f"  [{'OK' if (gov_ok and closure_ok) else 'FAIL'}] {rel}: "
                f"gov_ok={gov_ok}, p10_10_v2_ref_ok={closure_ok} (4dp_vs_p10_02_max_diff={max_d:.2e})"
            )
        if not gov_ok:
            ok = False
    return ok


def verify_self_perception() -> bool:
    """Preserve both the positive and the negative registered results."""
    failures = (
        {"unannounced_rerouting"}, {"within_pair_stability"}, set(),
        {"added_value"}, set(), {"net_value"},
    )
    ok = True
    for version, expected in enumerate(failures, 1):
        runner = importlib.import_module(f"active_self_perception_v{version}.runner")
        engineering = runner.verify("engineering")
        result = runner.verify("confirmatory")
        actual = {name for name, passed in result["gates"].items() if not passed}
        verdict = "NEGATIVE_OR_INCOMPLETE" if expected else "PASS"
        matched = (engineering["verdict"] == "ENGINEERING_ONLY" and all(engineering["gates"].values())
                   and actual == expected and result["verdict"] == verdict)
        print(f"  [{'OK' if matched else 'FAIL'}] v{version}: {result['verdict']}, failed={sorted(actual)}")
        ok &= matched
    return ok


def main() -> None:
    parser = argparse.ArgumentParser(description="Verify all frozen manifests, transitive closures, replays, governance flags, and tests.")
    parser.add_argument("--skip-pytest", action="store_true", help="Skip pytest suite (fast cryptographic & replay check only)")
    parser.add_argument("--execute-replays", action="store_true", help="Execute live deterministic same-implementation reproduction on sample Phase 8-11B audit seeds")
    parser.add_argument("--self-perception", action="store_true", help="Check registered v1-v6 records in a Git checkout")
    args = parser.parse_args()

    print("=== 1. Verifying all repository SHA-256 freeze manifests ===")
    n_freezes, n_files, bad = verify_all_freezes()
    print(f"  Verified {n_freezes} freeze manifests ({n_files} hashed entries): {bad} mismatches.")
    if bad > 0:
        sys.exit(1)

    n_tc, bad_tc = verify_transitive_closure_manifest()
    if n_tc > 0:
        print(f"  Verified {n_tc} Phase 8-10 transitive dependency closure hashes: {bad_tc} mismatches.")
        if bad_tc > 0:
            sys.exit(1)

    print("\n=== 2. Verifying archived Phase 7-11B deterministic same-implementation replay records ===")
    replays = verify_replays()
    if not all(r["all_passed"] for r in replays):
        sys.exit(1)

    if args.execute_replays:
        print("\n=== 2b. Executing LIVE deterministic same-implementation reproduction (sample audit seeds) ===")
        if not execute_live_replays():
            sys.exit(1)

    print("\n=== 3. Verifying precautionary ethics, raw evaluators, & C7 boundary governance flags ===")
    gov_ok = verify_governance_flags()
    raw_ok = verify_raw_evals_and_audits()
    print(f"  Governance, raw-eval, & C7 boundary flags: {'PASS' if (gov_ok and raw_ok) else 'FAIL'}")
    if not (gov_ok and raw_ok):
        sys.exit(1)

    if args.self_perception:
        print("\n=== 3b. Recomputing active self-perception engineering and confirmation panels ===")
        if not verify_self_perception():
            sys.exit(1)

    if not args.skip_pytest:
        print("\n=== 4. Running pytest across certified Phase 7-11B packages ===")
        env = dict(os.environ)
        env["OMP_NUM_THREADS"] = "1"
        env["MKL_NUM_THREADS"] = "1"
        env["OPENBLAS_NUM_THREADS"] = "1"
        cmd = [sys.executable, "-m", "pytest", "-q", *CERTIFIED_TEST_PKGS]
        res = subprocess.run(cmd, cwd=ROOT, env=env)
        if res.returncode != 0:
            sys.exit(res.returncode)

    print("\nALL VERIFICATION CHECKS PASSED (c7_phenomenal_claim_made = False; replays are deterministic same-implementation reproductions).")


if __name__ == "__main__":
    main()
