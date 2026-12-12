"""One-command full-program integrity, freeze-manifest, replay, and test verifier (`verify_all.py`).

Run from repository root:
    python verify_all.py
    python verify_all.py --skip-pytest   # Fast SHA-256 + audit-replay + governance verification (~2s)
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
        print(f"  [{tag}] {rel}: {n_rep}/{n_aud} exact replays{err_s}")
        out.append({"path": rel, "exists": True, "all_passed": ok, "n_replays": n_rep, "n_audits": n_aud})
    return out


def verify_governance_flags() -> bool:
    ok = True
    for rel in (
        "l6_valence_continuity_results_v1/confirmatory/summary.json",
        "unified_aco_results_v1_2/confirmatory/summary.json",
        "genesis_aco_results_v1_1/confirmatory/summary.json",
        "gwt_ast_aco_results_v1_2/confirmatory/summary.json",
        "neuromorphic_aco_results_v1_5/confirmatory/summary.json",
        "autopoietic_aco_results_v1_1/confirmatory/summary.json",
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
        ):
            print(f"  [FAIL] Governance flag violation in {rel}: {gov}")
            ok = False
    return ok


def main() -> None:
    parser = argparse.ArgumentParser(description="Verify all frozen manifests, audit replays, governance flags, and tests.")
    parser.add_argument("--skip-pytest", action="store_true", help="Skip pytest suite (fast cryptographic & replay check only)")
    args = parser.parse_args()

    print("=== 1. Verifying all repository SHA-256 freeze manifests ===")
    n_freezes, bad = verify_all_freezes()
    print(f"  Verified {n_freezes} freeze manifests: {bad} mismatches.")
    if bad > 0:
        sys.exit(1)

    print("\n=== 2. Verifying certified Phase 7-10 independent audit/replay records ===")
    replays = verify_replays()
    if not all(r["all_passed"] for r in replays):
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

    print("\nALL VERIFICATION CHECKS PASSED (c7_phenomenal_claim_made = False).")


if __name__ == "__main__":
    main()
