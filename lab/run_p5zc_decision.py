"""Train expanded maintenance routing to preserve intact decisions."""

import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
from contextlib import contextmanager
import json
import multiprocessing
from pathlib import Path
from statistics import median
import time
from unittest.mock import patch

import numpy as np
import torch

import run_p5zb_expanded as expanded
import run_p5z_maintainer as prior
from tools.provenance import record
from trackc_swap.monitor_forecast import SEEDS, sha

OUT = Path("p5zc_decision/discovery")
OFFSETS = range(1500, 1508)
SOURCES = ("../docs/P5ZC_DECISION_ROUTER_PROTOCOL.md", "run_p5zc_decision.py",
           "test_p5zc_decision.py", *expanded.SOURCES)
ORIGINAL_TRAINING = prior.development
ORIGINAL_QUALITY = prior.quality
CUTOFFS = np.array([0., np.log(.2 / .8), np.log(.2 / .8)])


def decision_quality(actual, intact, scale):
    repair = (actual[:, 0] > 0.) != (intact[:, 0] > 0.)
    reports = (actual[:, 1:] < CUTOFFS[1:]) != (intact[:, 1:] < CUTOFFS[1:])
    hard = np.column_stack((repair, reports.mean(axis=1)))
    return hard + .05 * ORIGINAL_QUALITY(actual, intact, scale).clip(max=1.)


def training(seed, controller, stats, params):
    with patch.object(prior, "quality", decision_quality):
        return ORIGINAL_TRAINING(seed, controller, stats, params)


@contextmanager
def configured():
    with (expanded.expanded(), patch.object(prior, "OUT", OUT), patch.object(prior, "OFFSETS", OFFSETS),
          patch.object(prior, "development", training)):
        yield


def fidelity(intact, candidate):
    clear = intact["clear"]
    rows = np.arange(len(clear))
    repair = intact["head"][:, 0] > 0
    column = repair.astype(np.int8) + 1
    rp = (candidate["head"][:, 0] > 0) == repair
    report = (candidate["head"][rows, column] < CUTOFFS[1]) == (intact["head"][rows, column] < CUTOFFS[1])
    return [float(rp.mean()), float(report[clear].mean()), float((rp & report)[clear].mean())]


def compare(run):
    a = run["arms"]
    intact = prior.read_file(a["INTACT"])
    baseline = prior.read_file(run["logit"])
    same = all(np.array_equal(intact[k], baseline[k]) for k in ("prior", "history_audit", "batch", "clear"))
    cost = np.all(baseline["spent"] == prior.CONNECTIONS * prior.TICKS)
    gain = {arm: fidelity(intact, prior.read_file(a[arm])) for arm in ("FULL", "FIXED", "YOKE")}
    gain["LOGIT"] = fidelity(intact, baseline)
    full, base = gain["FULL"], gain["LOGIT"]
    delta = full[2] - base[2]
    best = min(full[2] - gain[a][2] for a in ("FIXED", "YOKE"))
    ok = delta >= .01 and best >= .01 and min(full[j] - base[j] for j in range(2)) >= -.01
    return {"valid": bool(same and cost), "agreement": gain, "delta": delta, "vs_fixed_yoke": best,
            "criterion": bool(ok), "logit_payoff": float(baseline["payoff"].sum(axis=1).mean())}


def job(seed, directory):
    with configured():
        run = prior.job(seed, directory)
        *inputs, _ = prior.streaming.load(seed)
        logit_rule = ORIGINAL_TRAINING(seed, *inputs[2:])
        batches, checks = zip(*(prior.batch(seed, b, inputs, logit_rule, "FULL") for b in OFFSETS))
    z = {k: np.concatenate([t[k] for t in batches]) for k in batches[0]}
    run["logit"] = prior.save_file(directory, seed, "LOGIT", z)
    run["logit_rules"] = prior.save_file(directory, seed, "logit_fit", logit_rule)
    rate = sum(c[2] for c in checks) / max(1, sum(c[1] for c in checks))
    run["logit_valid"] = rate >= .99 and all(c[0] for c in checks)
    run["decisions"] = compare(run)
    run["valid"] = run["valid"] and run["logit_valid"] and run["decisions"]["valid"]
    return run


def agreement_report(raw):
    runs = raw["runs"]
    n = sum(r["decisions"]["criterion"] for r in runs)
    valid = all(r["valid"] for r in runs)
    lines = ["# P5zc decision-target comparison", "",
             f"Hard-decision agreement gate {n}/{len(runs)}. Validity {valid}.", "",
             "| Seed | Joint agreement, decision target | Joint agreement, logit target | Gain over strongest fixed/yoke |",
             "| --- | ---: | ---: | ---: |"]
    for r in runs:
        d = r["decisions"]
        lines.append(f"| {r['seed']} | {d['agreement']['FULL'][2]:.2%} | {d['agreement']['LOGIT'][2]:.2%} | "
                     f"{d['vs_fixed_yoke']:+.2%} |")
    if runs:
        lines.extend(("", f"Median agreement change {median(r['decisions']['delta'] for r in runs):+.2%}."))
    return "\n".join(lines) + "\n"


def verify_extra(raw):
    for run in raw["runs"]:
        _, _, controller, stats, params, _ = prior.streaming.load(run["seed"])
        rules = prior.read_file(run["logit_rules"])
        if any(not np.array_equal(a, rules[k]) for k, a in ORIGINAL_TRAINING(run["seed"], controller, stats, params).items()):
            raise ValueError("Logit-only fit replay mismatch")
        trace = prior.read_file(run["logit"])
        maps = prior.route(trace["prior"], rules)
        after, _, _ = expanded.expanded_wear(trace["prior"], maps, maps, "FULL")
        if not np.array_equal(after, trace["late"]) or not np.array_equal(maps, trace["installed"]):
            raise ValueError("Logit-only routing replay mismatch")
        for b in OFFSETS:
            use = trace["batch"] == b
            v = prior.head_values(after[use], trace["history_audit"][use], controller, stats, params)
            if not np.array_equal(v, trace["head"][use]):
                raise ValueError("Logit-only head replay mismatch")
        if compare(run) != run["decisions"]:
            raise ValueError("Agreement replay mismatch")
    if (OUT / "AGREEMENT.md").read_bytes() != agreement_report(raw).encode():
        raise ValueError("Agreement report replay mismatch")


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument("--verify", action="store_true")
    if parser.parse_args().verify:
        with configured():
            prior.verify()
            verify_extra(json.loads((OUT / "raw.json").read_text(encoding="utf-8")))
        print("Replayed logit reference fits and matched-decision comparisons exactly")
        return
    provenance = record("run_p5zc_decision")
    if not provenance["tracked_tree_clean"]:
        raise SystemExit("Commit design before collection")
    directory = OUT / "artifacts"
    directory.mkdir(parents=True, exist_ok=False)
    raw = {"provenance": provenance, "sources": {p: sha(p) for p in SOURCES}, "runs": []}
    start = time.perf_counter()
    with configured(), ProcessPoolExecutor(max_workers=4, mp_context=multiprocessing.get_context("spawn")) as pool:
        for future in as_completed([pool.submit(job, seed, str(directory)) for seed in SEEDS]):
            raw["runs"].append(future.result())
            raw["runs"].sort(key=lambda r: r["seed"])
            raw["wall_seconds"] = time.perf_counter() - start
            prior.write(raw)
    (OUT / "AGREEMENT.md").write_bytes(agreement_report(raw).encode())
    print(prior.report(prior.score(raw["runs"])))
    print(agreement_report(raw))


if __name__ == "__main__":
    torch.set_num_threads(1)
    main()
