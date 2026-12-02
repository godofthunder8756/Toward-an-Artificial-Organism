"""P5m admission/trace study of acquired own-memory monitors; no new learner."""
import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
from dataclasses import asdict
import hashlib
import json
import math
import multiprocessing
from pathlib import Path
import time

import numpy as np

from tools.provenance import record as provenance
from trackc_swap.monitor_bridge import (CONDITIONS, Config, FEATURES, LABELS, READOUTS,
                                       checkpoint_blob, run_seed, summarize_trace)

SEEDS = tuple(range(6300, 6308))
OUT = Path("p5m_bridge/discovery")
SOURCES = ("run_p5m_bridge.py", "test_p5m_bridge.py", "trackc_swap/monitor_bridge.py",
           "../docs/P5M_BRIDGE_PROTOCOL.md", "bridge_inputs/p0d/historical_provenance.json")


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _finite(value):
    if value is None:
        return True
    if isinstance(value, dict):
        return all(_finite(v) for v in value.values())
    if isinstance(value, list):
        return all(_finite(v) for v in value)
    if isinstance(value, (float, int)):
        return math.isfinite(value)
    return True


def score(raw):
    rows = []
    technical = True
    for run in sorted(raw["runs"], key=lambda x: x["seed"]):
        cal = run["calibration"]
        technical = technical and run["config"] == asdict(Config()) and cal["fit_ok"] and cal["weights_unchanged"]
        technical = technical and all(cal["clear_group_counts"].get(k, 0) >= 100 for k in ("none", "same", "conflict"))
        complete_conditions = all(k in run["conditions"] for k in CONDITIONS)
        technical = technical and set(run["conditions"]) == set(CONDITIONS)
        if not complete_conditions:
            continue
        for condition in CONDITIONS:
            c = run["conditions"][condition]
            technical = technical and c["all_checks"] and c["donor_success"] >= .99
        s = run["conditions"]["MIXED_CARRY"]["summary"]
        technical = technical and min(s["clear_none_n"], s["clear_conflict_n"]) >= 100
        role = (s["clear_none_candidate_accuracy"] is not None and s["clear_none_candidate_accuracy"] >= .8
                and s["abstain_conflict_minus_none"] is not None and s["abstain_conflict_minus_none"] >= .20
                and s["d_conflict_minus_none"] is not None and s["d_conflict_minus_none"] > 0)
        ready = s["clear_target_n"] >= 500 and min(s["clear_target_errors"], s["clear_target_nonerrors"]) >= 20
        rows.append({"seed": run["seed"], "role_pass": bool(role), "prediction_target_ready": bool(ready), **s,
                     "equal_target_error": run["conditions"]["EQUAL_CARRY"]["summary"]["clear_target_error_rate"],
                     "base_reset_target_error": run["conditions"]["MIXED_BASE_RESET"]["summary"]["clear_target_error_rate"]})
    complete = sorted(r["seed"] for r in raw["runs"]) == list(SEEDS)
    validity = {"technical": bool(technical) and len(rows) == len(SEEDS),
                "finite_values": _finite(raw["runs"]),
                "frozen_config": raw.get("config") == asdict(Config()) and raw.get("seeds") == list(SEEDS)}
    admitted = sum(r["role_pass"] for r in rows) >= 6
    ready = sum(r["prediction_target_ready"] for r in rows) >= 6
    status = "MONITOR_TRANSFER_ADMITTED" if admitted else "MONITOR_TRANSFER_NOT_ESTABLISHED"
    return {"status": (status if all(validity.values()) else "UNDETERMINED") if complete else "INCOMPLETE",
            "validity": validity, "n": len(rows), "role_pass_seeds": sum(r["role_pass"] for r in rows),
            "prediction_ready_seeds": sum(r["prediction_target_ready"] for r in rows),
            "prediction_target_ready": ready if complete and all(validity.values()) else False,
            "readout_d_vs_r_positive": sum(r["readout_eligible_n"] > 0 and r["readout_d_vs_r"] > 1e-8 for r in rows),
            "readout_direction_tag": ("READOUT_DIRECTION_RETAINED" if sum(
                r["readout_eligible_n"] > 0 and r["readout_d_vs_r"] > 1e-8 for r in rows) >= 6
                else "READOUT_DIRECTION_NOT_ESTABLISHED") if complete else "INCOMPLETE",
            "rows": rows}


def report(sc):
    lines = ["# P5m acquired monitor transfer admission", "", f"Status: **{sc['status']}**", "",
             "Frozen actual-memory substrate; no new temporal consumer, maintenance policy or consciousness claim.",
             "Main condition preserves the base GRU state across repair. Base-reset is a separate diagnostic.", "",
             f"Validity: {sc['validity']}",
             f"Role passes: {sc['role_pass_seeds']}/{sc['n']}; future target ready: {sc['prediction_target_ready']}",
              f"Readout-only d-vs-r positive: {sc['readout_d_vs_r_positive']}/{sc['n']} ({sc['readout_direction_tag']}).", "",
             "| Seed | Undamaged accuracy | Abstain conflict-none | d conflict-none | Clear targets | Errors | Readout d-r | Clip d | Clip r | Equal target error | Base-reset target error | Role |",
             "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    def fmt(x):
        return "undefined" if x is None else f"{x:.6f}"
    for r in sc["rows"]:
        lines.append(f"| {r['seed']} | {fmt(r['clear_none_candidate_accuracy'])} | {fmt(r['abstain_conflict_minus_none'])} | "
                     f"{fmt(r['d_conflict_minus_none'])} | {r['clear_target_n']} | {r['clear_target_errors']} | "
                     f"{fmt(r['readout_d_vs_r'])} | {fmt(r['readout_clip_d'])} | {fmt(r['readout_clip_r'])} | "
                     f"{fmt(r['equal_target_error'])} | {fmt(r['base_reset_target_error'])} | {r['role_pass']} |")
    lines += ["", "Readout pushes are computed from the same probe state without changing the trajectory.",
              "Current post-repair neural evidence may already contain pre-repair information.", ""]
    return "\n".join(lines)


def write_scores(raw):
    sc = score(raw)
    (OUT / "scores.json").write_text(json.dumps(sc, indent=2) + "\n", encoding="utf-8")
    (OUT / "REPORT.md").write_text(report(sc), encoding="utf-8")


def verify(raw):
    """Check saved evidence and replay the summaries without running agents."""
    import subprocess

    def require(check, message):
        if not check:
            raise ValueError(message)

    prov = raw["provenance"]
    require(prov["tracked_tree_clean"], "Tracked tree was dirty at collection")
    lab = Path.cwd()
    paths = {**prov["modules_sha256"], **raw["source_sha256"]}
    for name, expected in paths.items():
        path = lab / name
        relative = path.resolve().relative_to(lab.parent).as_posix()
        frozen = subprocess.check_output(["git", "show", prov["git_head"] + ":" + relative])
        current = path.read_bytes()
        require(sha(path) == expected or hashlib.sha256(frozen).hexdigest() == expected,
                f"Source hash mismatch: {name}")
        require(current.replace(b"\r\n", b"\n") == frozen.replace(b"\r\n", b"\n"),
                f"Source differs from design commit: {name}")
    replays = 0
    for run in raw["runs"]:
        _, checkpoint = checkpoint_blob(run["seed"])
        require(checkpoint == run["checkpoint"], f"Checkpoint mismatch: seed {run['seed']}")
        for name, expected in run["artifacts"].items():
            require(sha(name) == expected, f"Artifact hash mismatch: {name}")
        for condition, saved in run["conditions"].items():
            path = OUT / "traces" / f"seed{run['seed']}_{condition}.npz"
            require(str(path) in run["artifacts"], f"Unhashed trace: {path}")
            with np.load(path, allow_pickle=False) as trace:
                require(summarize_trace(trace) == saved["summary"], f"Trace summary mismatch: {path}")
            replays += 1
    scored = score(raw)
    expected_report = report(scored).replace("\n", "\r\n") if (OUT / "REPORT.md").read_bytes().endswith(b"\r\n") else report(scored)
    require((OUT / "REPORT.md").read_bytes() == expected_report.encode("utf-8"), "Report byte mismatch")
    require(json.loads((OUT / "scores.json").read_text(encoding="utf-8")) == scored, "Score mismatch")
    return {"design_commit": prov["git_head"], "sources_checked": len(paths),
            "checkpoint_hashes_checked": len(raw["runs"]), "trace_summaries_replayed": replays,
            "score_equality": True, "report_byte_equality": True}


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument("--score", action="store_true")
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args()
    if args.verify:
        result = verify(json.loads((OUT / "raw.json").read_text(encoding="utf-8")))
        print(json.dumps(result, indent=2))
        return
    if args.score:
        write_scores(json.loads((OUT / "raw.json").read_text()))
        return
    if (OUT / "raw.json").exists():
        raise SystemExit("Existing raw data: use --score; do not overwrite")
    sources = {p: sha(p) for p in SOURCES}
    prov = provenance("run_p5m_bridge")
    if not prov["tracked_tree_clean"]:
        raise SystemExit("Commit protocol, code and tests before collection")
    OUT.mkdir(parents=True, exist_ok=True)
    cfg = Config()
    raw = {"kind": "engineering_admission_trace", "config": asdict(cfg), "seeds": list(SEEDS),
           "source_sha256": sources, "provenance": prov, "workers": 4,
           "feature_columns": FEATURES, "audit_label_columns": LABELS, "readout_columns": READOUTS,
           "runs": [], "wall_seconds": 0.}
    started = time.perf_counter()
    raw_path = OUT / "raw.json"
    raw_path.write_text(json.dumps(raw, indent=2) + "\n")
    with (OUT / "run.log").open("x", encoding="utf-8") as log:
        def logline(message):
            print(message, flush=True); log.write(message + "\n"); log.flush()
        logline("Starting P5m: eight frozen substrates, three trace conditions, four workers; no learning")
        with ProcessPoolExecutor(max_workers=4, mp_context=multiprocessing.get_context("spawn")) as pool:
            futures = {pool.submit(run_seed, s, cfg, str(OUT / "traces")): s for s in SEEDS}
            for future in as_completed(futures):
                seed = futures[future]
                try:
                    run = future.result()
                except BaseException as error:
                    logline(f"ERROR seed {seed}: {type(error).__name__}: {error}")
                    raise
                raw["runs"].append(run); raw["runs"].sort(key=lambda x: x["seed"])
                raw["wall_seconds"] = time.perf_counter() - started
                raw_path.write_text(json.dumps(raw, indent=2) + "\n")
                write_scores(raw)
                logline(f"Completed substrate {seed} ({len(raw['runs'])}/8)")
        if {p: sha(p) for p in SOURCES} != sources:
            raise RuntimeError("Study sources changed during collection")
        raw["wall_seconds"] = time.perf_counter() - started
        raw_path.write_text(json.dumps(raw, indent=2) + "\n")
        logline(f"Completed: {score(raw)['status']}")


if __name__ == "__main__":
    main()
