"""Train and replay the P5p repeated repair study from lab/."""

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
from trackc_swap.learned_control import (ARMS, MODELS, STAGES, WINDOW, ActionValue, choose,
                                        norm_stats, run_seed, source, summarize)
from trackc_swap.monitor_forecast import SEEDS, sha

OUT = Path("p5p_control/discovery")
SOURCES = ("../docs/P5P_LEARNED_CONTROL_PROTOCOL.md", "run_p5p_control.py", "test_p5p_control.py",
           "trackc_swap/learned_control.py", "p5m_bridge/discovery/raw.json",
           "bridge_inputs/p0d/historical_provenance.json")


def score(runs):
    rows = []
    valid = True
    for r in sorted(runs, key=lambda x: x["seed"]):
        arms = r["arms"]
        full = arms["FULL"]["summary"]
        valid &= (r["train"]["valid"] and r["calibration"]["valid"]
                  and all(abs(p - .5) <= .05 for p in r["train"]["summary"]["rates"])
                  and all(v["valid"] for v in arms.values()))
        deltas = {}
        for arm in ARMS[1:]:
            batch = np.asarray(full["batch_payoffs"]) - arms[arm]["summary"]["batch_payoffs"]
            deltas[arm] = {"gain": float(batch.mean()), "se": float(batch.std(ddof=1) / np.sqrt(len(batch)))}
        best = min(deltas, key=lambda k: deltas[k]["gain"])
        row = {"seed": r["seed"], "deltas": deltas, "best": best, "payoff": full["payoff"],
               "rates": full["rates"], "disagreement": full["disagreement"],
               "sham_rate_gap": float(abs(np.asarray(full["rates"]) - arms["SHAM"]["summary"]["rates"]).max()),
               "use": full["disagreement"] >= .10, "value": deltas[best]["gain"] >= .04}
        rows.append(row)
    n_use = sum(r["use"] for r in rows)
    joint = sum(r["use"] and r["value"] for r in rows)
    if tuple(r["seed"] for r in rows) != SEEDS:
        label = "INCOMPLETE"
    elif not valid:
        label = "UNDETERMINED"
    elif joint >= 6:
        label = "LEARNED_REPEATED_CONTROL"
    elif n_use >= 6:
        label = "LEARNED_CHOICE_WITHOUT_CREDITED_VALUE"
    else:
        label = "NOT_DEMONSTRATED_AT_FIXED_RULE"
    return {"label": label, "use": n_use, "joint": joint, "rows": rows}


def report(sc):
    lines = ["# P5p learning repeated repair", "", f"**{sc['label']}**.", "",
             f"Use {sc['use']}/{len(sc['rows'])}. Joint {sc['joint']}/{len(sc['rows'])}.", "",
             "| Seed | Payoff | Repair rates | Best rival | Gain vs best | Gain vs suffix | Gain vs linear | Gain vs sham | Shadow disagreement |",
             "| --- | ---: | --- | --- | ---: | ---: | ---: | ---: | ---: |"]
    for r in sc["rows"]:
        d = r["deltas"]
        rates = ", ".join(f"{x:.3f}" for x in r["rates"])
        lines.append(f"| {r['seed']} | {r['payoff']:.4f} | {rates} | {r['best']} | "
                     f"{d[r['best']]['gain']:+.4f} | {d['SUFFIX']['gain']:+.4f} | "
                     f"{d['LINEAR']['gain']:+.4f} | {d['SHAM']['gain']:+.4f} | {r['disagreement']:.3f} |")
    if sc["rows"]:
        lines += ["", f"Median gain against best rival {median(r['deltas'][r['best']]['gain'] for r in sc['rows']):+.5f}."]
    return "\n".join(lines) + "\n"


def write(raw):
    sc = score(raw["runs"])
    for filename, text in (("raw.json", json.dumps(raw, indent=2) + "\n"),
                           ("scores.json", json.dumps(sc, indent=2) + "\n"), ("REPORT.md", report(sc))):
        path = OUT / filename
        temp = path.with_suffix(".tmp")
        temp.write_bytes(text.encode("utf-8"))
        temp.replace(path)


def checked(item):
    if sha(item["path"]) != item["sha256"]:
        raise ValueError(f"Hash mismatch: {item['path']}")
    return item["path"]


def verify(raw):
    torch.set_num_threads(1)
    paths = raw["provenance"]["modules_sha256"] | raw["sources"]
    if any(sha(name) != value for name, value in paths.items()):
        raise ValueError("Source hash mismatch")
    replayed = 0
    for r in raw["runs"]:
        _, _, meta = source(r["seed"])
        if meta != r["source"]:
            raise ValueError("Historical inputs differ")
        with np.load(checked(r["train"]), allow_pickle=False) as train:
            stats = norm_stats(train["evidence"])
        weights = torch.load(checked(r["weights"]), weights_only=True, map_location="cpu")
        models = {arm: ActionValue(arm).eval() for arm in MODELS}
        for arm, model in models.items():
            model.load_state_dict(weights[arm])
        for arm, item in [("RANDOM", r["train"]), ("CALIBRATION", r["calibration"]), *r["arms"].items()]:
            rates = np.asarray(r["calibration"]["summary"]["rates"] if arm != "RANDOM" else [.5] * STAGES)
            with np.load(checked(item), allow_pickle=False) as trace:
                batches, evidence = trace["batch"], trace["evidence"]
                when, draws = trace["when"], trace["draws"]
                actual, choice = trace["advantage"], trace["chosen"]
                expected = np.ones_like(trace["observed"])
                expected[:, ::WINDOW] = ~choice
                if not np.array_equal(trace["observed"], expected) or (trace["payoffs"][~expected] != 0).any():
                    raise ValueError("Canceled slot accounting differs")
                replay_arm = "FULL" if arm == "CALIBRATION" else arm
                for batch in np.unique(batches):
                    for k in range(STAGES):
                        for time_at_decision in np.unique(when[batches == batch, k]):
                            on = (batches == batch) & (when[:, k] == time_at_decision)
                            a, act = choose(replay_arm, evidence[on], k, draws[on, k], models, stats, rates)
                            if not np.array_equal(actual[on, k], a) or not np.array_equal(choice[on, k], act):
                                raise ValueError(f"Decision replay differs for {item['path']}")
                if summarize(trace, rates) != item["summary"]:
                    raise ValueError(f"Summary differs for {item['path']}")
            replayed += 1
    sc = score(raw["runs"])
    if json.loads((OUT / "scores.json").read_text(encoding="utf-8")) != sc:
        raise ValueError("Score differs")
    if (OUT / "REPORT.md").read_bytes() != report(sc).encode():
        raise ValueError("Report differs")
    print(json.dumps({"sources_verified": len(paths), "traces_replayed": replayed,
                      "decisions_and_report_exact": True}, indent=2))


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument("--verify", action="store_true")
    if parser.parse_args().verify:
        verify(json.loads((OUT / "raw.json").read_text(encoding="utf-8")))
        return
    provenance = record("run_p5p_control")
    if not provenance["tracked_tree_clean"]:
        raise SystemExit("Commit the P5p design before collection")
    OUT.mkdir(parents=True, exist_ok=False)
    (OUT / "artifacts").mkdir()
    start = time.perf_counter()
    raw = {"provenance": provenance, "sources": {p: sha(p) for p in SOURCES}, "runs": []}
    write(raw)
    with ProcessPoolExecutor(max_workers=4, mp_context=multiprocessing.get_context("spawn")) as executor:
        futures = [executor.submit(run_seed, seed, str(OUT / "artifacts")) for seed in SEEDS]
        for future in as_completed(futures):
            raw["runs"].append(future.result())
            raw["runs"].sort(key=lambda r: r["seed"])
            raw["wall_seconds"] = time.perf_counter() - start
            write(raw)
    print(score(raw["runs"])["label"], flush=True)


if __name__ == "__main__":
    main()
