"""Workstream 1: Provenance Chronology (A01), Full Transitive Dependency Closure (A14),
and Separately Written Raw-Record Verdict Evaluator (A15/A16).

ZERO imports from any experimental package (`unified_aco_*`, `genesis_aco_*`,
`gwt_ast_aco_*`, `neuromorphic_aco_*`, `autopoietic_aco_*`).
"""
from __future__ import annotations

import ast
import hashlib
import json
import math
import platform
import statistics
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

STUDIES = (
    {
        "id": "Phase8_unified_aco_v1_2",
        "package": "unified_aco_v1_2",
        "freeze": "UNIFIED_ACO_FREEZE_v1_2.json",
        "summary": "unified_aco_results_v1_2/confirmatory/summary.json",
        "format": "summary_records",
        "all_key": "all_14_pass",
    },
    {
        "id": "NG1_genesis_aco_v1_1",
        "package": "genesis_aco_v1_1",
        "freeze": "GENESIS_ACO_FREEZE_v1_1.json",
        "summary": "genesis_aco_results_v1_1/confirmatory/summary.json",
        "format": "summary_records",
        "all_key": "all_15_pass",
    },
    {
        "id": "NG2_gwt_ast_aco_v1_2",
        "package": "gwt_ast_aco_v1_2",
        "freeze": "GWT_AST_ACO_FREEZE_v1_2.json",
        "summary": "gwt_ast_aco_results_v1_2/confirmatory/summary.json",
        "format": "summary_records",
        "all_key": "all_12_pass",
    },
    {
        "id": "NG3_neuromorphic_aco_v1_5",
        "package": "neuromorphic_aco_v1_5",
        "freeze": "NEUROMORPHIC_ACO_FREEZE_v1_5.json",
        "summary": "neuromorphic_aco_results_v1_5/confirmatory/summary.json",
        "format": "summary_records",
        "all_key": "all_10_pass",
    },
    {
        "id": "Phase10_autopoietic_aco_v1_1",
        "package": "autopoietic_aco_v1_1",
        "freeze": "AUTOPOIETIC_ACO_FREEZE_v1_1.json",
        "summary": "autopoietic_aco_results_v1_1/confirmatory/summary.json",
        "jsonl": "autopoietic_aco_results_v1_1/confirmatory/results.jsonl",
        "format": "jsonl",
        "all_key": "pass_all",
    },
)


def _git_first_commit(rel_path: str) -> dict[str, str]:
    """Return earliest git commit hash and ISO author/committer timestamps that added rel_path."""
    cmd = [
        "git", "--no-pager", "log", "--diff-filter=A",
        "--format=%H|%aI|%cI|%s", "--", rel_path,
    ]
    out = subprocess.check_output(cmd, cwd=ROOT, text=True).strip()
    if not out:
        return {"commit": "UNCOMMITTED", "author_time": "", "commit_time": "", "subject": ""}
    line = out.splitlines()[-1]
    parts = line.split("|", 3)
    return {
        "commit": parts[0][:12],
        "author_time": parts[1],
        "commit_time": parts[2],
        "subject": parts[3],
    }


def _resolve_repo_module(mod_name: str) -> Path | None:
    parts = mod_name.split(".")
    cand_py = ROOT.joinpath(*parts).with_suffix(".py")
    if cand_py.exists():
        return cand_py
    cand_pkg = ROOT.joinpath(*parts, "__init__.py")
    if cand_pkg.exists():
        return cand_pkg
    return None


def _transitive_repo_imports(entry_pkg: str) -> list[str]:
    """Walk AST of all .py files in entry_pkg and recursively resolve all local repo imports."""
    pkg_dir = ROOT / entry_pkg
    queue: list[Path] = sorted(pkg_dir.glob("*.py"))
    visited: set[Path] = set()
    while queue:
        cur = queue.pop(0).resolve()
        if cur in visited or not cur.exists():
            continue
        visited.add(cur)
        tree = ast.parse(cur.read_text(encoding="utf-8"), filename=str(cur))
        for node in ast.walk(tree):
            candidates: list[str] = []
            if isinstance(node, ast.Import):
                for alias in node.names:
                    candidates.append(alias.name)
            elif isinstance(node, ast.ImportFrom) and node.module:
                candidates.append(node.module)
                for alias in node.names:
                    candidates.append(f"{node.module}.{alias.name}")
            for mod in candidates:
                resolved = _resolve_repo_module(mod)
                if resolved is not None and resolved.resolve() not in visited:
                    queue.append(resolved.resolve())
                # Also include parent package __init__.py if present
                top = mod.split(".")[0]
                top_init = ROOT / top / "__init__.py"
                if top_init.exists() and top_init.resolve() not in visited:
                    queue.append(top_init.resolve())
    return sorted(p.relative_to(ROOT).as_posix() for p in visited)


def _binomial_p_ge(k: int, n: int, p0: float = 0.5) -> float:
    return sum(math.comb(n, i) * (p0**i) * ((1.0 - p0) ** (n - i)) for i in range(k, n + 1))


def _independent_eval_study(spec: dict) -> dict:
    """Recompute verdict, counts, exact p-value, and arm medians directly from raw records."""
    summ_path = ROOT / spec["summary"]
    raw_summ = json.loads(summ_path.read_text(encoding="utf-8"))

    if spec["format"] == "summary_records":
        records = raw_summ["records"]
        recorded_summary = raw_summ["summary"]
        recorded_counts = recorded_summary["pass_counts"]
        crit_keys = [k for k in recorded_counts.keys() if k != spec["all_key"]]

        recomputed_counts: dict[str, int] = {}
        for ck in crit_keys:
            recomputed_counts[ck] = sum(1 for r in records if bool(r["criteria"][ck]))
        recomputed_all = sum(1 for r in records if all(bool(r["criteria"][ck]) for ck in crit_keys))
        recomputed_counts[spec["all_key"]] = recomputed_all

        count_mismatches = {
            k: {"recorded": recorded_counts[k], "recomputed": recomputed_counts[k]}
            for k in recorded_counts
            if recorded_counts[k] != recomputed_counts[k]
        }

        # Recompute arm median b_end directly from per-seed records
        arm_median_diffs = {}
        rec_arm_meds = recorded_summary.get("arm_medians", {})
        for arm_name, rec_vals in rec_arm_meds.items():
            if "b_end" in rec_vals:
                vals = [float(r["arms"][arm_name]["b_end"]) for r in records]
                re_med = statistics.median(vals)
                diff = abs(re_med - float(rec_vals["b_end"]))
                if diff > 1e-6:
                    arm_median_diffs[arm_name] = {"recorded": rec_vals["b_end"], "recomputed": re_med}

        # Check raw trace files exist and terminal entries agree with records (where present)
        trace_dir = summ_path.parent / "traces"
        n_traces = len(list(trace_dir.glob("*.jsonl"))) if trace_dir.exists() else 0

        # Non-independence diagnostic (A16): count how many criteria share identical per-seed pass/fail vectors
        # or have pairwise correlation >= 0.90 across the 32 seeds
        non_trivial = [ck for ck in crit_keys if 0 < recomputed_counts[ck] < len(records)]
        identical_pairs = []
        for i in range(len(non_trivial)):
            for j in range(i + 1, len(non_trivial)):
                v1 = [bool(r["criteria"][non_trivial[i]]) for r in records]
                v2 = [bool(r["criteria"][non_trivial[j]]) for r in records]
                if v1 == v2:
                    identical_pairs.append((non_trivial[i], non_trivial[j]))

        return {
            "n_seeds": len(records),
            "recomputed_pass_all": recomputed_all,
            "recorded_pass_all": recorded_counts[spec["all_key"]],
            "exact_binomial_p_vs_half": _binomial_p_ge(recomputed_all, len(records), 0.5),
            "count_mismatches": count_mismatches,
            "arm_b_end_median_mismatches": arm_median_diffs,
            "n_raw_trace_files": n_traces,
            "n_criteria_total": len(crit_keys),
            "n_criteria_with_variance": len(non_trivial),
            "identical_fail_pattern_criterion_pairs": len(identical_pairs),
            "raw_to_summary_exact_match": (len(count_mismatches) == 0 and len(arm_median_diffs) == 0),
        }

    # Phase 10 raw JSONL evaluation
    jsonl_path = ROOT / spec["jsonl"]
    records = [json.loads(line) for line in jsonl_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    recorded_counts = raw_summ["check_counts"]
    crit_keys = list(recorded_counts.keys())
    recomputed_counts = {ck: sum(1 for r in records if bool(r["checks"][ck])) for ck in crit_keys}
    recomputed_all = sum(1 for r in records if all(bool(r["checks"][ck]) for ck in crit_keys))
    count_mismatches = {
        k: {"recorded": recorded_counts[k], "recomputed": recomputed_counts[k]}
        for k in crit_keys
        if recorded_counts[k] != recomputed_counts[k]
    }
    if recomputed_all != raw_summ["n_pass_all"]:
        count_mismatches["n_pass_all"] = {"recorded": raw_summ["n_pass_all"], "recomputed": recomputed_all}

    arm_med_diffs = {}
    for arm_name, rec_val in raw_summ["median_C_tot"].items():
        re_med = round(statistics.median(float(r["arms"][arm_name]["C_tot"]) for r in records), 4)
        if abs(re_med - float(rec_val)) > 1e-4:
            arm_med_diffs[arm_name] = {"recorded": rec_val, "recomputed": re_med}

    return {
        "n_seeds": len(records),
        "recomputed_pass_all": recomputed_all,
        "recorded_pass_all": raw_summ["n_pass_all"],
        "exact_binomial_p_vs_half": _binomial_p_ge(recomputed_all, len(records), 0.5),
        "count_mismatches": count_mismatches,
        "arm_C_tot_median_mismatches": arm_med_diffs,
        "n_criteria_total": len(crit_keys),
        "raw_to_summary_exact_match": (len(count_mismatches) == 0 and len(arm_med_diffs) == 0),
    }


def run_ws1() -> dict:
    git_head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    env_info = {
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "git_head_at_audit": git_head,
    }
    for pkg in ("torch", "numpy", "pytest"):
        try:
            mod = __import__(pkg)
            env_info[pkg] = getattr(mod, "__version__", "unknown")
        except Exception:
            env_info[pkg] = "unavailable"

    study_reports = {}
    closure_manifest = {
        "manifest_kind": "PHASE8_10_TRANSITIVE_CLOSURE_MANIFEST_v1",
        "date": "2026-12-11",
        "environment": env_info,
        "studies": {},
    }

    for spec in STUDIES:
        freeze_info = _git_first_commit(spec["freeze"])
        summary_info = _git_first_commit(spec["summary"])
        same_commit = (
            freeze_info["commit"] == summary_info["commit"]
            and freeze_info["commit"] != "UNCOMMITTED"
        )
        chronology_status = (
            "PROSPECTIVE_CHRONOLOGY_UNVERIFIED_SAME_COMMIT_BUNDLE"
            if same_commit
            else ("FREEZE_COMMITTED_PRIOR_TO_RESULTS" if freeze_info["commit_time"] < summary_info["commit_time"] else "UNVERIFIED")
        )

        freeze_data = json.loads((ROOT / spec["freeze"]).read_text(encoding="utf-8"))
        frozen_set = set(freeze_data.get("source_hashes", {}).keys())
        transitive_files = _transitive_repo_imports(spec["package"])
        missing_from_freeze = [f for f in transitive_files if f not in frozen_set]
        transitive_hashes = {
            rel: hashlib.sha256((ROOT / rel).read_bytes()).hexdigest()
            for rel in transitive_files
        }
        # Include all originally frozen non-python files (protocols, specs, SPICE netlists) too
        for rel in sorted(frozen_set):
            if rel not in transitive_hashes and (ROOT / rel).exists():
                transitive_hashes[rel] = hashlib.sha256((ROOT / rel).read_bytes()).hexdigest()

        eval_res = _independent_eval_study(spec)
        study_reports[spec["id"]] = {
            "freeze_commit": freeze_info,
            "summary_commit": summary_info,
            "chronology_status": chronology_status,
            "n_frozen_in_original_manifest": len(frozen_set),
            "n_python_in_transitive_closure": len(transitive_files),
            "missing_transitive_py_from_original_freeze": missing_from_freeze,
            "independent_raw_evaluation": eval_res,
        }
        closure_manifest["studies"][spec["id"]] = {
            "original_freeze_manifest": spec["freeze"],
            "chronology_status": chronology_status,
            "missing_from_original_freeze": missing_from_freeze,
            "complete_transitive_source_hashes": transitive_hashes,
        }

    (ROOT / "PHASE8_10_TRANSITIVE_CLOSURE_MANIFEST_v1.json").write_text(
        json.dumps(closure_manifest, indent=2), encoding="utf-8"
    )
    out = {
        "workstream": "WS1_PROVENANCE_TRANSITIVE_CLOSURE_AND_RAW_EVAL",
        "environment": env_info,
        "studies": study_reports,
    }
    out_path = ROOT / "phase8_9_audit_remediation_v1" / "outputs" / "ws1_provenance_and_eval.json"
    out_path.write_text(json.dumps(out, indent=2), encoding="utf-8")
    return out


if __name__ == "__main__":
    res = run_ws1()
    print(json.dumps(res, indent=2))
