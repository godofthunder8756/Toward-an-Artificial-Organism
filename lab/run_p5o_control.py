"""P5o forecast-dependent repair discovery and exact decision replay."""

import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
import json
import multiprocessing
from pathlib import Path
from statistics import median
import time

import numpy as np
import torch

from tools.provenance import record
from trackc_swap.forecast_control import ARMS, BATCHES, CFG, inputs, run_seed, summarize, use_rule
from trackc_swap.monitor_forecast import SEEDS, sha

OUT = Path("p5o_control/discovery")
SOURCES = ("../docs/P5O_CONTROL_PROTOCOL.md", "run_p5o_control.py", "test_p5o_control.py",
           "trackc_swap/forecast_control.py", "p5n_forecast/discovery/raw.json",
           "p5m_bridge/discovery/raw.json", "bridge_inputs/p0d/historical_provenance.json")


def score(runs):
    rows = []
    valid = True
    for run in sorted(runs, key=lambda r: r["seed"]):
        arms = run["arms"]
        valid = valid and all(a["valid"] and a["summary"]["n"] == CFG.n_envs * BATCHES
                              for a in arms.values())
        summary = {name: data["summary"] for name, data in arms.items()}
        full = summary["FULL"]
        deltas = {}
        for name in ARMS[1:]:
            scores = summary[name]
            paired = np.asarray(full["batch_payoffs"]) - scores["batch_payoffs"]
            deltas[name] = {"gain": float(paired.mean()),
                            "batch_se": float(paired.std(ddof=1) / np.sqrt(len(paired)))}
        best = min(deltas, key=lambda a: deltas[a]["gain"])
        rates = [summary[name]["repair_rate"] for name in ARMS[:4]]
        spread = max(rates) - min(rates)
        use = full["shadow_disagreement"] >= .10
        value = deltas[best]["gain"] >= .02 and spread <= .06
        rows.append({"seed": run["seed"], "full_payoff": full["payoff"], "full_rate": rates[0],
                     "best_rival": best, "deltas": deltas, "spread": spread,
                     "abs_choice_change": full["shadow_disagreement"], "use": use, "value": value})
    complete = tuple(r["seed"] for r in rows) == SEEDS
    n_use = sum(r["use"] for r in rows)
    joint = sum(r["value"] and r["use"] for r in rows)
    if not complete:
        status = "INCOMPLETE"
    elif not valid:
        status = "UNDETERMINED"
    elif joint >= 6:
        status = "CONTROL_VALUE_DISCOVERY"
    elif n_use >= 6:
        status = "FORECAST_CHANGES_CHOICE_WITHOUT_CREDITED_VALUE"
    else:
        status = "NOT_DEMONSTRATED_AT_FIXED_RULE"
    return {"status": status, "n": len(rows), "n_use": n_use, "joint": joint,
            "n_value": sum(r["value"] for r in rows), "rows": rows}


def report(sc):
    lines = ["# P5o forecast-dependent repair", "", f"**{sc['status']}**.", "",
             f"Use {sc['n_use']}/{sc['n']}. Rate-qualified value {sc['n_value']}/{sc['n']}. "
             f"Joint {sc['joint']}/{sc['n']}.", "",
             "| Seed | FULL payoff | FULL repair rate | Biggest matched rate gap | Best rival | Gain vs best | "
             "Gain vs suffix | Gain vs logistic | Gain vs sham | Same-history choice change |",
             "| --- | ---: | ---: | ---: | --- | ---: | ---: | ---: | ---: | ---: |"]
    for row in sc["rows"]:
        d = row["deltas"]
        lines.append(f"| {row['seed']} | {row['full_payoff']:.5f} | {row['full_rate']:.3f} | "
                     f"{row['spread']:.3f} | {row['best_rival']} | {d[row['best_rival']]['gain']:+.5f} | "
                     f"{d['SUFFIX']['gain']:+.5f} | {d['LOGISTIC']['gain']:+.5f} | {d['SHAM']['gain']:+.5f} | "
                     f"{row['abs_choice_change']:.3f} |")
    if sc["rows"]:
        lines.extend(("", f"Median gain over best rival {median(r['deltas'][r['best_rival']]['gain'] for r in sc['rows']):+.5f}."))
    return "\n".join(lines) + "\n"


def write(raw):
    sc = score(raw["runs"])
    for name, data in (("raw.json", json.dumps(raw, indent=2) + "\n"),
                       ("scores.json", json.dumps(sc, indent=2) + "\n"), ("REPORT.md", report(sc))):
        file = OUT / name
        temp = file.with_suffix(".tmp")
        temp.write_bytes(data.encode("utf-8"))
        temp.replace(file)


def verify(raw):
    torch.set_num_threads(1)
    paths = raw["provenance"]["modules_sha256"] | raw["sources"]
    if any(sha(p) != digest for p, digest in paths.items()):
        raise ValueError("Source hash mismatch")
    checked = 0
    for run in raw["runs"]:
        _, _, bundle, meta = inputs(run["seed"])
        if run["inputs"] != meta:
            raise ValueError(f"Input metadata differs for {run['seed']}")
        for name, arm in run["arms"].items():
            if sha(arm["file"]) != arm["sha256"]:
                raise ValueError(f"Trace hash mismatch: {arm['file']}")
            with np.load(arm["file"], allow_pickle=False) as trace:
                batch, t = trace["batch"], trace["decision_time"]
                history, sham = trace["history"], trace["sham"]
                risk, choice = trace["risk"], trace["choice"]
                for b in range(BATCHES):
                    for time_at_decision in np.unique(t[batch == b]):
                        on = (batch == b) & (t == time_at_decision)
                        rr, cc = use_rule(name, history[on], sham[on], bundle)
                        if not np.array_equal(rr, risk[on]) or not np.array_equal(cc, choice[on]):
                            raise ValueError(f"Decision replay mismatch: {arm['file']}")
                if (not np.array_equal(trace["shadow"], sham > bundle[3]["FULL"])
                        or summarize(trace) != arm["summary"]):
                    raise ValueError(f"Summary replay mismatch: {arm['file']}")
                if not np.array_equal(trace["repairs"], 1 + choice):
                    raise ValueError(f"Repair execution mismatch: {arm['file']}")
            checked += 1
    sc = score(raw["runs"])
    if (OUT / "REPORT.md").read_bytes() != report(sc).encode("utf-8"):
        raise ValueError("Report differs")
    if json.loads((OUT / "scores.json").read_text(encoding="utf-8")) != sc:
        raise ValueError("Score differs")
    print(json.dumps({"sources_verified": len(paths), "arms_replayed": checked,
                      "exact_decisions": True, "exact_report": True}, indent=2))


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args()
    if args.verify:
        verify(json.loads((OUT / "raw.json").read_text(encoding="utf-8")))
        return
    provenance = record("run_p5o_control")
    if not provenance["tracked_tree_clean"]:
        raise SystemExit("Commit design before running the experiment")
    OUT.mkdir(parents=True, exist_ok=False)
    (OUT / "artifacts").mkdir()
    started = time.perf_counter()
    raw = {"provenance": provenance, "sources": {p: sha(p) for p in SOURCES}, "runs": []}
    write(raw)
    with ProcessPoolExecutor(max_workers=4, mp_context=multiprocessing.get_context("spawn")) as pool:
        pending = {pool.submit(run_seed, seed, str(OUT / "artifacts")): seed for seed in SEEDS}
        for future in as_completed(pending):
            raw["runs"].append(future.result())
            raw["runs"].sort(key=lambda r: r["seed"])
            raw["wall_seconds"] = time.perf_counter() - started
            write(raw)
    print(score(raw["runs"])["status"], flush=True)


if __name__ == "__main__":
    main()
