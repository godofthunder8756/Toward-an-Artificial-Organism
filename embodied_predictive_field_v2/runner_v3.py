"""Runner for the reafferent-precision study (PHASE12A_V3_REAFFERENT_PRECISION_PROTOCOL_v1.md). Pure NumPy.

From the repository root:

    python -m embodied_predictive_field_v2.runner_v3 --phase engineering --workers 4
    python -m embodied_predictive_field_v2.runner_v3 --phase engineering --score
    python -m embodied_predictive_field_v2.runner_v3 --phase confirmatory --workers 4   # needs the freeze file
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import hashlib
import json
import math
import time
from pathlib import Path

import numpy as np

from . import np_ecologies_v2 as eco
from . import organism_v2 as o2
from .runner import ENG_SEEDS, KNOWN_FAMILIES, provenance

REPO_ROOT = Path(__file__).resolve().parent.parent
OUT_ROOT = REPO_ROOT / "embodied_predictive_field_results_v3"
V2_ENG_RAW = REPO_ROOT / "embodied_predictive_field_results_v2" / "engineering" / "raw_trials.json"
V2_E1_RAW = REPO_ROOT / "embodied_predictive_field_results_v2" / "engineering_erratum_E1" / "raw_trials.json"
FREEZE_FILE = REPO_ROOT / "PHASE12A_V3_REAFFERENT_PRECISION_FREEZE_v1.json"
CONF_SEEDS: list[int] = list(range(27100, 27116))
ENG2_SEEDS: list[int] = list(range(26200, 26216))
ENG4_SEEDS: list[int] = list(range(26300, 26316))
ENG4_ARMS = ("decoupled_dual", "decoupled_reafferent_gated", "decoupled_sticky", "full_predictive", "oracle")
ENG2_ARMS = ("decoupled_reafferent", "decoupled_fixed_half", "decoupled_no_volatility", "decoupled_sticky", "full_predictive", "oracle")
REA_LEVERS: dict[str, dict[str, float]] = {
    "RA": {"k_rea": 1.0, "e0": 0.05},
    "RB": {"k_rea": 0.3, "e0": 0.05},
    "RC": {"k_rea": 1.0, "e0": 0.15},
}
# Arms reused from the v2 engineering archive (same code path, verified to reproduce exactly).
REUSED_ARMS = ("full_predictive", "no_second_order_pi", "oracle", "decoupled_no_volatility", "decoupled_sticky")
CONF_RIVALS = ("decoupled_reafferent", "decoupled_fixed_half", "decoupled_no_volatility", "decoupled_sticky", "full_predictive", "oracle")
REAFF = ("decoupled_reafferent", "decoupled_reafferent_lean", "decoupled_reafferent_gated")
FREEZE_SOURCES = (
    "embodied_predictive_field_v2/organism_v2.py",
    "embodied_predictive_field_v2/np_ecologies_v1port.py",
    "embodied_predictive_field_v2/np_ecologies_v2.py",
    "embodied_predictive_field_v2/np_topology.py",
    "embodied_predictive_field_v2/runner.py",
    "embodied_predictive_field_v2/runner_v3.py",
    "embodied_predictive_field_v1/reference_solver_numpy.py",
    "PHASE12A_V3_REAFFERENT_PRECISION_PROTOCOL_v1.md",
)


def _worker(job: tuple[str, str, int, str | None, dict[str, float] | None]) -> dict[str, object]:
    family, mode, seed, lever, rea = job
    rec = o2.run_trial(family, mode, seed, rea=rea, ecology=eco)
    rec["lever"] = lever
    rec["arm"] = mode if lever is None else f"{mode}@{lever}"
    return rec


def _run(jobs: list, workers: int, tag: str) -> list[dict[str, object]]:
    t0 = time.time()
    recs: list[dict[str, object]] = []
    with cf.ProcessPoolExecutor(max_workers=workers) as ex:
        futs = [ex.submit(_worker, j) for j in jobs]
        for i, f in enumerate(cf.as_completed(futs), 1):
            recs.append(f.result())
            if i % 20 == 0 or i == len(jobs):
                print(f"[{tag}] {i}/{len(jobs)} trials, {time.time() - t0:.0f}s", flush=True)
    recs.sort(key=lambda r: (r["family"], r["arm"], r["seed"]))
    return recs


def engineering(workers: int) -> None:
    jobs = []
    for fam in KNOWN_FAMILIES:
        for seed in ENG_SEEDS:
            for lv, rea in REA_LEVERS.items():
                jobs.append((fam, "decoupled_reafferent", seed, lv, rea))
            jobs.append((fam, "decoupled_fixed_half", seed, None, None))
    t0 = time.time()
    recs = _run(jobs, workers, "engineering")
    out = OUT_ROOT / "engineering"
    out.mkdir(parents=True, exist_ok=True)
    (out / "raw_trials.json").write_text(json.dumps(
        {"phase": "engineering", "seeds": ENG_SEEDS, "levers": REA_LEVERS, "provenance": provenance(),
         "wall_s": time.time() - t0, "trials": recs}, indent=1, sort_keys=True))


def engineering2(workers: int) -> None:
    """Second discovery (PHASE12A_V3_DISCOVERY2_ADDENDUM_v1.md): unchanged design, lever RA, 16 fresh seeds."""
    rea = REA_LEVERS["RA"]
    jobs = [(fam, m, seed, None, rea if m == "decoupled_reafferent" else None)
            for fam in KNOWN_FAMILIES for seed in ENG2_SEEDS for m in ENG2_ARMS]
    t0 = time.time()
    recs = _run(jobs, workers, "engineering2")
    out = OUT_ROOT / "engineering2"
    out.mkdir(parents=True, exist_ok=True)
    (out / "raw_trials.json").write_text(json.dumps(
        {"phase": "engineering2", "seeds": ENG2_SEEDS, "rea": rea, "provenance": provenance(),
         "wall_s": time.time() - t0, "trials": recs}, indent=1, sort_keys=True))


def lean_engineering(workers: int, mode: str = "decoupled_reafferent_lean", phase: str = "lean_engineering") -> None:
    """v3.1/v3.2 discovery: one reafferent variant on the same 16 seeds as engineering2."""
    rea = REA_LEVERS["RA"]
    jobs = [(fam, mode, seed, None, rea) for fam in KNOWN_FAMILIES for seed in ENG2_SEEDS]
    t0 = time.time()
    recs = _run(jobs, workers, phase)
    out = OUT_ROOT / phase
    out.mkdir(parents=True, exist_ok=True)
    (out / "raw_trials.json").write_text(json.dumps(
        {"phase": phase, "seeds": ENG2_SEEDS, "rea": rea, "provenance": provenance(),
         "wall_s": time.time() - t0, "trials": recs}, indent=1, sort_keys=True))


def score_lean_engineering(mode: str = "decoupled_reafferent_lean", phase: str = "lean_engineering") -> dict[str, object]:
    new = json.loads((OUT_ROOT / phase / "raw_trials.json").read_text())["trials"]
    old = json.loads((OUT_ROOT / "engineering2" / "raw_trials.json").read_text())["trials"]
    if phase != "lean_engineering":
        old += json.loads((OUT_ROOT / "lean_engineering" / "raw_trials.json").read_text())["trials"]
    table = _table(new + old)
    rule = all(table[mode][f]["passed"] >= 13 for f in KNOWN_FAMILIES)
    out = {"table": table, "rule_met": rule}
    (OUT_ROOT / phase / "summary.json").write_text(json.dumps(out, indent=1, sort_keys=True))
    return out


def dual_engineering(workers: int) -> None:
    """v4 discovery (PHASE12A_V4_DUAL_EVIDENCE_PROTOCOL_v1.md) on fresh seeds 26300..26315."""
    rea = REA_LEVERS["RA"]
    jobs = [(fam, m, seed, None, rea if m in REAFF else None)
            for fam in KNOWN_FAMILIES for seed in ENG4_SEEDS for m in ENG4_ARMS]
    t0 = time.time()
    recs = _run(jobs, workers, "dual_engineering")
    out = OUT_ROOT / "dual_engineering"
    out.mkdir(parents=True, exist_ok=True)
    (out / "raw_trials.json").write_text(json.dumps(
        {"phase": "dual_engineering", "seeds": ENG4_SEEDS, "rea": rea, "provenance": provenance(),
         "wall_s": time.time() - t0, "trials": recs}, indent=1, sort_keys=True))


def score_dual_engineering() -> dict[str, object]:
    trials = json.loads((OUT_ROOT / "dual_engineering" / "raw_trials.json").read_text())["trials"]
    table = _table(trials)
    rule = all(table["decoupled_dual"][f]["passed"] >= 13 for f in KNOWN_FAMILIES)
    out = {"table": table, "rule_met": rule}
    (OUT_ROOT / "dual_engineering" / "summary.json").write_text(json.dumps(out, indent=1, sort_keys=True))
    return out


def score_engineering2() -> dict[str, object]:
    trials = json.loads((OUT_ROOT / "engineering2" / "raw_trials.json").read_text())["trials"]
    table = _table(trials)
    rule = all(table["decoupled_reafferent"][f]["passed"] >= 13 for f in KNOWN_FAMILIES)
    single_ckpt = {}
    for r in trials:
        if r["passed"]:
            continue
        lows = [c for c in r["checkpoints"] if c["encl_25"] < 0.45]
        rest_ok = (r["C_final"] >= 10 and r["M_final"] >= 20 and r["final_encl_30"] >= 0.55
                   and r["final_T_in"] <= 0.06 and r["M_init_retention"] < 0.01 and r["M_new_share_of_final"] >= 0.99)
        if len(lows) == 1 and rest_ok:
            single_ckpt[r["arm"]] = single_ckpt.get(r["arm"], 0) + 1
    out = {"table": table, "rule_met": rule, "single_checkpoint_only_failures": single_ckpt}
    (OUT_ROOT / "engineering2" / "summary.json").write_text(json.dumps(out, indent=1, sort_keys=True))
    return out


def _table(trials: list[dict[str, object]]) -> dict[str, dict[str, dict[str, object]]]:
    table: dict[str, dict[str, dict[str, object]]] = {}
    for r in trials:
        table.setdefault(r["arm"], {}).setdefault(r["family"], []).append(r)
    out: dict[str, dict[str, dict[str, object]]] = {}
    for arm, fams in table.items():
        out[arm] = {}
        for fam, rs in fams.items():
            med = lambda k: float(np.median([float(x[k]) for x in rs]))  # noqa: E731
            out[arm][fam] = {
                "n": len(rs), "passed": sum(1 for x in rs if x["passed"]),
                "med_C": med("C_final"), "med_target_w": med("final_target_w_signed"),
                "med_Pi_good": med("final_Pi_good"), "med_Pi_bad": med("final_Pi_bad"),
                "med_cog_S_paid": med("cog_update_S_paid_total"),
            }
    return out


def score_engineering() -> dict[str, object]:
    new = json.loads((OUT_ROOT / "engineering" / "raw_trials.json").read_text())["trials"]
    old = json.loads(V2_ENG_RAW.read_text())["trials"] + json.loads(V2_E1_RAW.read_text())["trials"]
    reused = [r for r in old if r["arm"] in REUSED_ARMS]
    table = _table(new + reused)
    fams = list(KNOWN_FAMILIES)
    rank = {}
    for lv in REA_LEVERS:
        arm = f"decoupled_reafferent@{lv}"
        counts = [table[arm][f]["passed"] for f in fams]
        rank[lv] = {"min": min(counts), "total": sum(counts), "per_family": counts}
    order = sorted(REA_LEVERS, key=lambda lv: (-rank[lv]["min"], -rank[lv]["total"], lv != "RA", lv))
    sel = order[0]
    success = all(table[f"decoupled_reafferent@{sel}"][f]["passed"] >= 7 for f in fams)
    out = {"table": table, "lever_rank": rank, "selected_lever": sel, "discovery_success": success}
    (OUT_ROOT / "engineering" / "summary.json").write_text(json.dumps(out, indent=1, sort_keys=True))
    return out


def fisher_one_sided_greater(a: int, n1: int, b: int, n2: int) -> float:
    """P(X >= a) for the top-left cell of a 2x2 table with fixed margins (hypergeometric)."""
    k = a + b
    N = n1 + n2

    def pmf(x: int) -> float:
        return math.comb(n1, x) * math.comb(n2, k - x) / math.comb(N, k)
    return float(sum(pmf(x) for x in range(a, min(n1, k) + 1)))


def confirmatory(workers: int) -> None:
    if not FREEZE_FILE.exists():
        raise SystemExit("No freeze file: confirmation is not allowed before the freeze commit.")
    frz = json.loads(FREEZE_FILE.read_text())
    for p, h in frz["source_sha256"].items():
        got = hashlib.sha256((REPO_ROOT / p).read_bytes()).hexdigest()
        if got != h:
            raise SystemExit(f"Freeze mismatch: {p}")
    rea = frz["selected_rea"]
    arms = (frz["tested_mode"],) + tuple(frz.get("conf_rivals", CONF_RIVALS))
    jobs = []
    for fam in eco.ALL_FAMILIES:
        for seed in CONF_SEEDS:
            for mode in arms:
                jobs.append((fam, mode, seed, None, rea if mode in REAFF else None))
    t0 = time.time()
    recs = _run(jobs, workers, "confirmatory")
    out = OUT_ROOT / "confirmatory"
    out.mkdir(parents=True, exist_ok=True)
    (out / "raw_trials.json").write_text(json.dumps(
        {"phase": "confirmatory", "seeds": CONF_SEEDS, "selected_rea": rea, "provenance": provenance(),
         "wall_s": time.time() - t0, "trials": recs}, indent=1, sort_keys=True))


def score_confirmatory() -> dict[str, object]:
    raw = json.loads((OUT_ROOT / "confirmatory" / "raw_trials.json").read_text())
    trials = raw["trials"]
    table = _table(trials)
    tested = json.loads(FREEZE_FILE.read_text())["tested_mode"]
    P = lambda arm, fam: table[arm][fam]["passed"]  # noqa: E731
    known = list(KNOWN_FAMILIES)
    unseen = list(eco.NEW_HELDOUT_FAMILIES)
    g1 = {f: P(tested, f) for f in known}
    g2 = {f: {"tested": P(tested, f), "oracle": P("oracle", f)} for f in unseen}
    pool = ["F4_heldout_xor_corrupt", "F5_heldout_double_shift"] + unseen
    n = 16 * len(pool)
    a = sum(P(tested, f) for f in pool)
    g3 = {}
    frz = json.loads(FREEZE_FILE.read_text())
    for rival in frz.get("g3_rivals", ("decoupled_no_volatility", "decoupled_sticky", "decoupled_fixed_half")):
        b = sum(P(rival, f) for f in pool)
        g3[rival] = {"tested": a, "rival": b, "n": n, "p_one_sided": fisher_one_sided_greater(a, n, b, n)}
    ps = sorted(g3.items(), key=lambda kv: kv[1]["p_one_sided"])
    m = len(ps)
    holm_ok = True
    for i, (name, v) in enumerate(ps):
        thr = 0.05 / (m - i)
        v["holm_threshold"] = thr
        v["holm_reject"] = holm_ok and v["p_one_sided"] < thr
        holm_ok = holm_ok and v["holm_reject"]
    g4 = {f: P("full_predictive", f) for f in ("F4_heldout_xor_corrupt", "F5_heldout_double_shift")}
    gates = {
        "G1_known_families": all(v >= 13 for v in g1.values()),
        "G2_unseen_families": all(v["tested"] >= 12 and v["oracle"] >= 12 for v in g2.values()),
        "G2_family_validity": {f: v["oracle"] >= 12 for f, v in g2.items()},
        "G3_rivals_holm": all(v["holm_reject"] for v in g3.values()),
        "G4_families_still_discriminate": all(v <= 6 for v in g4.values()),
    }
    out = {"tested_mode": tested, "table": table, "G1": g1, "G2": g2, "G3": g3, "G4": g4, "gates": gates}
    (OUT_ROOT / "confirmatory" / "summary.json").write_text(json.dumps(out, indent=1, sort_keys=True))
    return out


def replay_check(workers: int, n: int = 10) -> dict[str, object]:
    """G5: re-run n confirmatory lifetimes (deterministic spread over families and arms) and compare state hashes."""
    raw = json.loads((OUT_ROOT / "confirmatory" / "raw_trials.json").read_text())
    trials = raw["trials"]
    rea = raw["selected_rea"]
    step = max(1, len(trials) // n)
    picks = trials[::step][:n]
    jobs = [(r["family"], r["mode"], r["seed"], None, rea if r["mode"] in REAFF else None) for r in picks]
    fresh = _run(jobs, workers, "replay")
    key = lambda r: (r["family"], r["mode"], r["seed"])  # noqa: E731
    fmap = {key(r): r for r in fresh}
    rows = [{"family": r["family"], "mode": r["mode"], "seed": r["seed"],
             "sha_exact": fmap[key(r)]["final_state_sha256"] == r["final_state_sha256"]} for r in picks]
    out = {"n": len(rows), "all_exact": all(x["sha_exact"] for x in rows), "rows": rows}
    (OUT_ROOT / "confirmatory" / "replay_verification.json").write_text(json.dumps(out, indent=1, sort_keys=True))
    return out


def print_table(table: dict[str, dict[str, dict[str, object]]], fams: list[str]) -> None:
    print(f"{'arm':34s} " + " ".join(f"{f[:2]:>6s}" for f in fams))
    for arm in sorted(table):
        row = table[arm]
        print(f"{arm:34s} " + " ".join(f"{row[f]['passed']:>3d}/{row[f]['n']:<2d}" if f in row else "   -  " for f in fams))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--phase", choices=("engineering", "engineering2", "lean_engineering", "gated_engineering", "dual_engineering", "confirmatory"), required=True)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--score", action="store_true")
    a = ap.parse_args()
    if a.phase == "engineering":
        if not a.score:
            engineering(a.workers)
        s = score_engineering()
        print_table(s["table"], list(KNOWN_FAMILIES))
        print("lever rank:", s["lever_rank"], "selected:", s["selected_lever"], "discovery_success:", s["discovery_success"])
    elif a.phase == "dual_engineering":
        if not a.score:
            dual_engineering(a.workers)
        s = score_dual_engineering()
        print_table(s["table"], list(KNOWN_FAMILIES))
        print("rule_met:", s["rule_met"])
    elif a.phase == "gated_engineering":
        if not a.score:
            lean_engineering(a.workers, "decoupled_reafferent_gated", "gated_engineering")
        s = score_lean_engineering("decoupled_reafferent_gated", "gated_engineering")
        print_table(s["table"], list(KNOWN_FAMILIES))
        print("rule_met:", s["rule_met"])
    elif a.phase == "lean_engineering":
        if not a.score:
            lean_engineering(a.workers)
        s = score_lean_engineering()
        print_table(s["table"], list(KNOWN_FAMILIES))
        print("rule_met:", s["rule_met"])
    elif a.phase == "engineering2":
        if not a.score:
            engineering2(a.workers)
        s = score_engineering2()
        print_table(s["table"], list(KNOWN_FAMILIES))
        print("rule_met:", s["rule_met"], "single-checkpoint-only failures:", s["single_checkpoint_only_failures"])
    else:
        if not a.score:
            confirmatory(a.workers)
            replay_check(a.workers)
        s = score_confirmatory()
        rp = OUT_ROOT / "confirmatory" / "replay_verification.json"
        s["gates"]["G5_replay"] = json.loads(rp.read_text())["all_exact"] if rp.exists() else None
        print_table(s["table"], list(eco.ALL_FAMILIES))
        print(json.dumps({k: s[k] for k in ("G1", "G2", "G3", "G4", "gates")}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
