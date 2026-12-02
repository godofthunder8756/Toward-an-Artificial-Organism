"""Check individual outcome pairing under row-local base-memory erasure."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import json
import multiprocessing
from pathlib import Path
from statistics import median
from unittest.mock import patch

import numpy as np
import torch

import run_p5s_streaming as streaming
import run_p5v_allocation as allocation
from run_p5u_functional import load_reference
from tools.provenance import record
from trackc_swap.monitor_forecast import SEEDS, sha
from trackc_swap.repair_cause import make_runner

OUT = Path("p5w_independent/discovery")
OFFSETS = range(500, 504)
ARMS = (*allocation.ROUTES, "RANDOM")
SOURCES = ("../docs/P5W_INDEPENDENT_DAMAGE_PROTOCOL.md", "run_p5w_independent.py",
           "test_p5w_independent.py", *allocation.SOURCES)


def independent_runner(*args, **kwargs):
    runner = make_runner(*args, **kwargs)
    n, width = runner.tc.n_envs, runner.agent.hidden
    replacement = np.zeros((n, width), dtype=np.float32)
    conflict = np.zeros(n, dtype=bool)

    def events(natural, probe):
        return natural | probe, replacement, conflict

    runner._events = events
    return runner


def categorical(probs, samples, *, generator):
    if samples != 1:
        raise ValueError("Independent action sampler requires one draw per row")
    draw = torch.rand((len(probs), 1), generator=generator, dtype=torch.float64)
    cutoffs = probs.to(torch.float64).cumsum(dim=1)[:, :-1]
    return (draw >= cutoffs).sum(dim=1, keepdim=True)


def outcomes(traces):
    mixed = traces["RANDOM"]
    action = mixed["action"]
    index = (np.arange(len(action)), action)
    fixed = [traces[a] for a in allocation.ROUTES]
    keys = ("before", "keep", "batch", "restore_group")
    same_input = all(np.array_equal(t[k], mixed[k]) for t in fixed for k in keys)
    restore = np.stack([t["after"] for t in fixed], axis=1)[index]
    repair = np.column_stack([t["choice"] for t in fixed])[index]
    payoff = np.stack([t["payoff"] for t in fixed], axis=1)
    restore_error = float(np.abs(restore - mixed["after"]).max())
    payoff_matches = int(np.all(payoff[index] == mixed["payoff"], axis=1).sum())
    repair_matches = int((repair == mixed["choice"]).sum())
    valid = same_input and restore_error <= 1e-6 and payoff_matches == repair_matches == len(action)
    result = {"paired_inputs": same_input, "n": len(action), "payoff_matches": payoff_matches,
              "repair_matches": repair_matches, "restore_max_error": restore_error, "replay": valid}
    if valid:
        net = payoff.sum(axis=2) - allocation.COSTS
        count = (~mixed["keep"]).sum(axis=1)
        strata = [net[count == c] for c in allocation.COUNTS]
        result["hindsight_ceiling"] = [
            float(x.max(axis=1).mean() - x.mean(axis=0).max()) for x in strata]
        result["weighted_ceiling"] = float(np.average(result["hindsight_ceiling"], weights=list(map(len, strata))))
    return result


def job(seed, directory):
    torch.set_num_threads(1)
    *inputs, source = streaming.load(seed)
    neural, ridge, reference = load_reference(seed)
    inputs.extend((neural, ridge))
    traces, artifacts = {}, {}
    with patch.object(streaming, "make_runner", independent_runner), patch.object(torch, "multinomial", categorical):
        for arm in ARMS:
            trace, valid, donor_rate = allocation.collect(seed, inputs, arm, None, OFFSETS)
            traces[arm] = trace
            artifacts[arm] = allocation.save_file(directory, seed, arm, trace) | {
                "valid": valid, "damage_application": donor_rate,
            }
    result = {"seed": seed, "source": source, "reference": reference, "artifacts": artifacts,
              "outcomes": outcomes(traces)}
    print(f"{seed}: {result['outcomes']['payoff_matches']}/{result['outcomes']['n']} matched payoffs", flush=True)
    return result


def report(raw):
    runs = raw["runs"]
    passed = [r["outcomes"]["weighted_ceiling"] for r in runs
              if r["outcomes"]["replay"] and all(a["valid"] for a in r["artifacts"].values())]
    label = "INDEPENDENT_OUTCOME_REPLAY" if len(passed) == len(SEEDS) else "OUTCOME_PAIRING_UNRESOLVED"
    lines = ["# P5w independent base-memory damage", "", f"**{label}**", "",
             "| Seed | Exact repair | Exact payoff | Max restoration delta | Weighted hindsight ceiling |",
             "| --- | ---: | ---: | ---: | ---: |"]
    for run in runs:
        row = run["outcomes"]
        ceiling = f"{row['weighted_ceiling']:.5f}" if "weighted_ceiling" in row else "N/A"
        lines.append(f"| {run['seed']} | {row['repair_matches']}/{row['n']} | "
                     f"{row['payoff_matches']}/{row['n']} | {row['restore_max_error']:.3g} | {ceiling} |")
    if passed:
        lines.extend(("", f"Median empirical ceiling {median(passed):.5f}. "
                      f"Ceiling at least .01 in {sum(v >= .01 for v in passed)}/{len(passed)} valid seeds."))
    return "\n".join(lines) + "\n"


def verify():
    raw = json.loads((OUT / "raw.json").read_text(encoding="utf-8"))
    if any(sha(k) != h for k, h in (raw["sources"] | raw["provenance"]["modules_sha256"]).items()):
        raise ValueError("Source hash mismatch")
    for run in raw["runs"]:
        traces = {k: allocation.read_file(v) for k, v in run["artifacts"].items()}
        if outcomes(traces) != run["outcomes"]:
            raise ValueError("Replay differs")
    if (OUT / "REPORT.md").read_bytes() != report(raw).encode():
        raise ValueError("Report differs")
    print(f"Recomputed {len(raw['runs'])} outcome audits and reproduced the report exactly")


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument("--verify", action="store_true")
    if parser.parse_args().verify:
        verify()
        return
    provenance = record("run_p5w_independent")
    if not provenance["tracked_tree_clean"]:
        raise SystemExit("Commit design before collection")
    directory = OUT / "artifacts"
    directory.mkdir(parents=True, exist_ok=False)
    with ProcessPoolExecutor(max_workers=4, mp_context=multiprocessing.get_context("spawn")) as pool:
        runs = list(pool.map(job, SEEDS, [str(directory)] * len(SEEDS)))
    raw = {"provenance": provenance, "sources": {p: sha(p) for p in SOURCES}, "runs": runs}
    (OUT / "raw.json").write_bytes((json.dumps(raw, indent=2) + "\n").encode())
    (OUT / "REPORT.md").write_bytes(report(raw).encode())
    print(report(raw))


if __name__ == "__main__":
    main()
