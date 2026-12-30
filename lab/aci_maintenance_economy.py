"""A1b: bounded, trace-driven maintenance delivery, not a new native controller."""
from __future__ import annotations

from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from fractions import Fraction
import gzip
import hashlib
from itertools import product
import json
from pathlib import Path
from statistics import mean
import sys

import torch

from lab import aci_reuse_screen as reuse

v6 = reuse.v6
SOURCE = Path(__file__).with_name("aci_reuse_screen_results.json.gz")
SEEDS = tuple(v6.PHASES["engineering"])
HORIZONS = (1, 4, 8)
DELAYS = (1, 2, 4, 8)
REGIMES = ("stable", "changing", "masked", "independent")
GAP_COST = 2 * v6.carrier.WRITE
TARGET = .02


def histories(regime):
    if regime == "independent":
        return list(product((0, 1), repeat=8))
    if regime not in REGIMES:
        raise ValueError("Unknown link history")
    switches = range(1, 8) if regime == "changing" else (8,)
    return [tuple(start ^ int(i >= switch) for i in range(8))
            for start in (0, 1) for switch in switches]


def deliver(writes, first, linked, delay, retry=True):
    """Attempt a real buffer read. Only the dispatcher's local gate sees `linked`."""
    if len(writes) != 8 or delay not in DELAYS or first not in (0, 1) or linked not in (0, 1):
        raise ValueError("Invalid write block, route or delay")
    banks = [[], []]
    banks[first].extend(writes[:delay])
    retried = not banks[linked]
    if retried:
        if not retry:
            return None, delay, ()
        first ^= 1
        banks[first].extend(writes[:delay])
    banks[first].extend(writes[delay:])
    return first, delay if retried else 0, tuple(banks[linked])


def trace_costs(seed, source_link, reference):
    """Record actual debits and payloads on the original fixed-sensor trajectory."""
    parent, step = reuse.setup(seed)
    ledger = reuse.Ledger(parent)
    charges, writes = [], []
    balances = []

    def meter(frame, event, result):
        ledger.observe(frame, event, result)
        if event == "return" and frame.f_code is v6.body.step_organism.__code__ and result is not None:
            if v6.BEGIN < frame.f_locals["t"] <= 196:
                charges.append(float(frame.f_locals["cog_paid"].sum()))
                payload = result["intra"][2:].contiguous().numpy().tobytes()
                writes.append(hashlib.sha256(payload).digest())
                if len(writes) % 8 == 0:
                    balances.append(reuse.snapshot(result))

    previous = sys.getprofile()
    sys.setprofile(meter)
    try:
        state, _ = reuse.prepare(parent, step, seed, source_link, "sensor", ledger)
        for n, (_, _, a, b, q, ratios, _, _) in enumerate(v6.probes(seed, "engineering"), 1):
            k = ratios[(a, b)[source_link]]
            state = reuse.advance(state, step, n, q, k, "sensor")
    finally:
        sys.setprofile(previous)
    final = reuse.snapshot(state)
    flows = ledger.record(state)
    if (reference["snapshot"] != final or reference["flows"] != flows or len(charges) != 64
            or len(set(writes)) != 64 or min(charges) < 0):
        raise ValueError("Unmatched historical trajectory or invalid payloads")
    return dict(seed=seed, source_link=source_link, initial=reuse.snapshot(parent),
                balances=balances, final=final, flows=flows, costs=charges,
                payloads=[x.hex() for x in writes])


def probabilities(regime, n):
    """Count wrong first routes, conditioning only on legal receipt histories."""
    paths = histories(regime)
    exposed = regime != "masked"
    counts = []
    for i in range(n):
        cells = {}
        misses = Counter()
        for path in paths:
            prefix = path[:i] if exposed else ()
            cells.setdefault(prefix, Counter())[path[i]] += 1
            last = prefix[-1] if prefix else 0
            misses["fixed"] += path[i] != 0
            misses["last"] += path[i] != last
            misses["stale"] += path[i] != (prefix[0] if prefix else 0)
            misses["inverted"] += path[i] == last
            misses["alternate"] += path[i] != i % 2
        misses["optimal"] = sum(min(c[0], c[1]) for c in cells.values())
        misses["oracle"] = 0
        misses["duplicate"] = len(paths)
        counts.append({k: Fraction(v, len(paths)) for k, v in misses.items()})
    return counts


def evaluate(trace, regime, delay, n):
    if delay not in DELAYS or n not in HORIZONS:
        raise ValueError("Outside finite admission grid")
    prefix = probabilities(regime, n)
    costs = trace["costs"]
    reserve = trace["initial"]["reserve"]
    checkpoint = trace["final"] if n == 8 else trace["balances"][n-1]
    # The measured native reserve already includes each successful write once.
    retry_cost = [sum(costs[i*8:i*8+delay]) for i in range(n)]
    debts = {key: sum(float(p[key])*charge for p, charge in zip(prefix, retry_cost, strict=True))
             for key in prefix[0]}
    debts["duplicate"] = sum(costs[:8*n])
    zero_overhead = debts["optimal"]
    for arm in ("last", "optimal", "inverted", "stale", "oracle"):
        debts[arm] += GAP_COST*(n-1)
    fixed = min(debts[k] for k in ("fixed", "alternate", "duplicate"))
    immediate = sum(costs[0:8*n:8])/2
    return dict(
        regime=regime, delay=delay, n=n, retry_cost=retry_cost, debt=debts,
        balances={k: checkpoint["reserve"]-v for k, v in debts.items()},
        saving=(fixed-debts["last"])/reserve,
        vs_early=(immediate-debts["last"])/reserve,
        oracle_saving=(fixed-debts["oracle"])/reserve,
        free_history_bound=(fixed-zero_overhead)/reserve,
        free_oracle_bound=fixed/reserve,
    )


def replay(trace, regime, delay):
    """Replay the one-bit rule using delivered receipts, without passing it the link."""
    paths = histories(regime)
    paid = []
    success = 0
    min_reserve = trace["initial"]["reserve"]
    for path in paths:
        address = 0
        debt = 0.
        for i, link in enumerate(path):
            start = 8*i
            writes = tuple(trace["payloads"][start:start+8])
            port, extra, received = deliver(writes, address, link, delay)
            if received != writes:
                raise ValueError("Incomplete maintenance")
            success += 1
            debt += sum(trace["costs"][start:start+extra])
            if i < 7:
                debt += GAP_COST
                address = 0 if regime == "masked" else port
            min_reserve = min(min_reserve, trace["balances"][i]["reserve"] - debt)
        min_reserve = min(min_reserve, trace["final"]["reserve"] - debt)
        paid.append(debt)
    return dict(histories=len(paths), delivered=success, min_reserve=min_reserve,
                expected_debt=mean(paid))


def screen(trace):
    if not all(p["viable"] for p in (trace["initial"], *trace["balances"], trace["final"])):
        raise ValueError("Underlying trajectory fails short viability floor")
    # Cover the most expensive redundant delivery even at the smallest measured reserve.
    if min(x["reserve"] for x in trace["balances"]) <= sum(trace["costs"]) + 7*GAP_COST:
        raise ValueError("The reduced reserve cannot cover every legal branch")
    panels = []
    for regime, delay, n in product(REGIMES, DELAYS, HORIZONS):
        row = evaluate(trace, regime, delay, n)
        if n == 8:
            check = replay(trace, regime, delay)
            if abs(row["debt"]["last"] - check["expected_debt"]) > 1e-10 or check["min_reserve"] < 0:
                raise ValueError("Receipt replay mismatch")
            row["replay"] = check
        panels.append(row)
    return dict(trace=trace, panels=panels)


def run_pair(reference):
    seed, link = reference["seed"], reference["link"]
    baseline, = [a for a in reference["trajectories"] if a["plan"] == "sensor" and not a["switch"]]
    return screen(trace_costs(seed, link, baseline["checkpoints"][-1]))


def summarize(rows):
    expected = list(product(SEEDS, (0, 1)))
    if [(r["trace"]["seed"], r["trace"]["source_link"]) for r in rows] != expected:
        raise ValueError("Missing or duplicate engineering start")
    summary = []
    for regime, delay, n in product(REGIMES, DELAYS, HORIZONS):
        group = []
        for r in rows:
            panel, = [p for p in r["panels"] if (p["regime"], p["delay"], p["n"]) == (regime, delay, n)]
            group.append(panel)
        metrics = {k: mean(p[k] for p in group) for k in (
            "saving", "vs_early", "oracle_saving", "free_history_bound", "free_oracle_bound")}
        summary.append(dict(regime=regime, delay=delay, n=n, **metrics))
    primary = [s for s in summary if s["n"] == 8 and s["delay"] == 1
               and s["regime"] in ("stable", "changing")]
    return dict(decision="ADMIT_REDUCED_ONLY" if all(s["saving"] >= TARGET for s in primary) else "NO_GO",
                cells=summary)


def run():
    source = SOURCE.read_bytes()
    digest = hashlib.sha256(source).hexdigest()
    if digest != "cd508f56843d23215e27254b97d4037ad1d2711b548e156d960e38e5aeed1554":
        raise ValueError("Expected the original continuing-path archive")
    with ProcessPoolExecutor(max_workers=4) as pool:
        rows = list(pool.map(run_pair, json.loads(gzip.decompress(source))["rows"]))
    return dict(status="engineering_and_analytic_only", governance=v6.FLAGS, source_sha256=digest,
                rows=rows, summary=summarize(rows))


if __name__ == "__main__":
    print(json.dumps(run(), allow_nan=False, separators=(",", ":")))
