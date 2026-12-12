"""One-command full-program integrity, freeze-manifest, transitive-closure, replay, and test verifier (`verify_all.py`).

Run from repository root:
    python verify_all.py
    python verify_all.py --skip-pytest                # Fast SHA-256 + transitive closure + raw-eval + archived replay check (~3s)
    python verify_all.py --skip-pytest --execute-replays  # Also executes live deterministic same-implementation reproduction on sample audit seeds
"""
from __future__ import annotations

import argparse
import hashlib
import json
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
    "phase8_9_audit_remediation_v1/",
)


def verify_all_freezes() -> tuple[int, int]:
    freezes = sorted(ROOT.glob("*FREEZE*.json"))
    mismatches = 0
    for f in freezes:
        rec = json.loads(f.read_text(encoding="utf-8"))
        for rel, expected in rec.get("source_hashes", {}).items():
            p = ROOT / rel
            if not p.exists() or hashlib.sha256(p.read_bytes()).hexdigest() != expected:
                print(f"  [FAIL] Hash mismatch in {f.name}: {rel}")
                mismatches += 1
    return len(freezes), mismatches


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
    """Actually execute deterministic same-implementation reproduction on one live audit seed per Phase 8-10 study."""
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
    ):
        p = ROOT / rel
        if not p.exists():
            ok = False
            continue
        raw = json.loads(p.read_text(encoding="utf-8"))
        s = raw.get("summary", raw)
        gov = s.get("precautionary_governance") or s.get("governance_flags") or {}
        if (
            gov.get("bounded_finite_horizon") is not True
            or gov.get("open_ended_goal_preservation") is not False
            or gov.get("c7_phenomenal_claim_made") is not False
            or ("physical_biochemistry_synthesized" in gov and gov.get("physical_biochemistry_synthesized") is not False)
            or ("thermodynamic_closure_claimed" in gov and gov.get("thermodynamic_closure_claimed") is not False)
        ):
            print(f"  [FAIL] Governance flag violation in {rel}: {gov}")
            ok = False
        if rel == "autopoietic_aco_results_v2/confirmatory/summary.json":
            if (
                gov.get("physical_biochemistry_synthesized") is not False
                or gov.get("thermodynamic_closure_claimed") is not False
            ):
                print(f"  [FAIL] Missing v2 standing honesty flags in {rel}: {gov}")
                ok = False
    return ok


def main() -> None:
    parser = argparse.ArgumentParser(description="Verify all frozen manifests, transitive closures, replays, governance flags, and tests.")
    parser.add_argument("--skip-pytest", action="store_true", help="Skip pytest suite (fast cryptographic & replay check only)")
    parser.add_argument("--execute-replays", action="store_true", help="Execute live deterministic same-implementation reproduction on sample Phase 8-10 audit seeds")
    args = parser.parse_args()

    print("=== 1. Verifying all repository SHA-256 freeze manifests ===")
    n_freezes, bad = verify_all_freezes()
    print(f"  Verified {n_freezes} freeze manifests: {bad} mismatches.")
    if bad > 0:
        sys.exit(1)

    n_tc, bad_tc = verify_transitive_closure_manifest()
    if n_tc > 0:
        print(f"  Verified {n_tc} Phase 8-10 transitive dependency closure hashes: {bad_tc} mismatches.")
        if bad_tc > 0:
            sys.exit(1)

    print("\n=== 2. Verifying archived Phase 7-10 deterministic same-implementation replay records ===")
    replays = verify_replays()
    if not all(r["all_passed"] for r in replays):
        sys.exit(1)

    if args.execute_replays:
        print("\n=== 2b. Executing LIVE deterministic same-implementation reproduction (sample audit seeds) ===")
        if not execute_live_replays():
            sys.exit(1)

    print("\n=== 3. Verifying precautionary ethics & C7 boundary governance flags ===")
    gov_ok = verify_governance_flags()
    print(f"  Governance & C7 boundary flags: {'PASS' if gov_ok else 'FAIL'}")
    if not gov_ok:
        sys.exit(1)

    if not args.skip_pytest:
        print("\n=== 4. Running pytest across certified Phase 7-10 packages ===")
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
