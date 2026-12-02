"""Deploy P5zd's wiring schedules in the live original carrier."""

import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
import json
import multiprocessing
from pathlib import Path
from statistics import median
import time
from unittest.mock import patch

import numpy as np
import torch

import run_p5s_streaming as streaming
import run_p5z_maintainer as prior
import run_p5zd_updates as diagnostic
from run_p5zb_expanded import BANK, expanded_wear
from tools.provenance import record
from trackc_swap.monitor_forecast import SEEDS, sha

OUT = Path("p5ze_live/discovery")
OFFSETS = range(1700, 1706)
SOURCES = ("../docs/P5ZE_LIVE_WIRING_PROTOCOL.md", "run_p5ze_live.py", "test_p5ze_live.py",
           str(diagnostic.OUT / "raw.json"), *diagnostic.SOURCES)
CONDITIONS = tuple((m, a) for m in diagnostic.DYNAMICS for a in diagnostic.ARMS)


def load_rules(seed):
    raw = json.loads((diagnostic.OUT / "raw.json").read_text(encoding="utf-8"))
    r = next(a for a in raw["runs"] if a["seed"] == seed)
    fitted = prior.read_file(r["fitted"])
    routers = tuple({k.removeprefix(p): v for k, v in fitted.items() if k.startswith(p)} for p in ("early_", "late_"))
    return (*routers, fitted["fixed_late"]), r["fitted"]["sha256"]


def connection_masks(selection):
    return np.arange(len(selection))[:, None], BANK[selection]


def first_map(arm, h, early, donor=None):
    if arm == "FIXED":
        return np.full(len(h), early["fixed"], dtype=np.int8)
    return prior.route(h if donor is None else donor, early)


def second_map(arm, h, late, fixed, rescue=None):
    proposal = prior.route(h, late)
    if arm == "FIXED":
        return proposal, np.full(len(h), fixed, dtype=np.int8)
    return proposal, proposal if rescue is None else rescue


def batch(seed, offset, inputs, rules, dynamics, arm, reference=None):
    state, direction, controller, stats, params = inputs
    early, late, fixed = rules
    n = streaming.CFG.n_envs
    initial = np.full((n, prior.WIDTH), np.nan, dtype=np.float32)
    h_middle, h_late = initial.copy(), initial.copy()
    first, proposal, installed = (np.full(n, -1, dtype=np.int8) for _ in range(3))
    work = np.zeros((n, 2), dtype=np.int16)
    yoke = prior.donors(seed, offset, n)
    timing = diagnostic.WEAR_TIMES[dynamics]
    const = fixed[diagnostic.DYNAMICS.index(dynamics)]
    base = streaming.Carrier

    class WiredCarrier(base):
        @torch.no_grad()
        def observe(self, ids, slot, samples):
            pending = []
            for k in (4, 5, 6):
                rows = ids[slot == k]
                if not len(rows):
                    continue
                h = self.h[rows].numpy().copy()
                if k == 4:
                    initial[rows] = h
                    donor = reference["initial"][yoke[rows]] if arm in ("YOKE", "RESCUE") else None
                    first[rows] = first_map(arm, h, early, donor)
                mask = connection_masks(first[rows])
                work[rows, 0] += diagnostic.powered(h, mask, timing[k - 4])
                self.h[rows] = torch.from_numpy(h)
                if dynamics == "GATED":
                    pending.append((rows, h, mask))
            rows = ids[slot == 8]
            if len(rows):
                h = self.h[rows].numpy().copy()
                work[rows, 0] += diagnostic.powered(h, connection_masks(first[rows]), timing[-1])
                h_middle[rows] = h
                rescue = reference["installed"][rows] if arm == "RESCUE" else None
                proposal[rows], installed[rows] = second_map(arm, h, late, const, rescue)
                new, _, used = expanded_wear(h, installed[rows], installed[rows], "FULL")
                h_late[rows], work[rows, 1] = new, used
                self.h[rows] = torch.from_numpy(new)
            super().observe(ids, slot, samples)
            for rows, h, mask in pending:
                candidate = self.h[rows].numpy().copy()
                output = diagnostic.recurrent_write(h, candidate, mask, dynamics)
                self.h[rows] = torch.from_numpy(output)

    with (patch.object(streaming, "Carrier", WiredCarrier),
          patch.object(streaming, "make_runner", prior.independent_runner),
          patch.object(streaming.live, "ConsumerWorld", prior.RowLocalWorld),
          patch.object(torch, "multinomial", prior.categorical)):
        trace, valid = streaming.batch_trace(seed, state, direction, controller, stats, params, "CARRY", offset)
    if not all(np.isfinite(h).all() for h in (initial, h_middle, h_late)):
        raise ValueError("Maintenance interval missing from live trajectory")
    head = prior.head_values(h_late, trace["history_audit"], controller, stats, params)
    return {**trace, "initial": initial, "h": h_middle, "late": h_late, "head": head,
            "early": first, "proposal": proposal, "installed": installed, "work": work.sum(axis=1),
            "per_interval": work, "yoke": yoke}, valid


def audit(seed, traces, intact, rules, inputs):
    early, late, fixed = rules
    controller, stats, params = inputs[2:]
    full = traces[("BURST", "FULL")]
    initial, slots = diagnostic.encoded(intact["history_audit"], controller, stats)
    error = {"initial": 0., "intermediate": 0.}
    checks = {"paired": True, "routes": True, "heads": True, "budget": True, "recurrent": True, "donors": True}
    checks.update(diagnostic.audit(traces))
    for (m, a), t in traces.items():
        ref = traces[(m, "FULL")]
        match = np.array_equal(full["initial"], t["initial"])
        match &= all(np.array_equal(intact[k], t[k]) for k in ("history_audit", "clear", "batch"))
        checks["paired"] &= match
        checks["budget"] &= bool(np.all(t["per_interval"] == prior.TICKS * prior.CONNECTIONS))
        donor = ref["initial"][t["yoke"]] if a in ("YOKE", "RESCUE") else None
        expected = first_map(a, t["initial"], early, donor)
        rescue = ref["installed"] if a == "RESCUE" else None
        const = fixed[diagnostic.DYNAMICS.index(m)]
        proposal, installed = second_map(a, t["h"], late, const, rescue)
        destination, _, _ = expanded_wear(t["h"], installed, installed, "FULL")
        checks["routes"] &= all(np.array_equal(x, t[k]) for k, x in
                               (("early", expected), ("proposal", proposal), ("installed", installed), ("late", destination)))
        replayed, _ = diagnostic.middle(initial, slots, expected, m, controller)
        error["initial"] = max(error["initial"], float(np.abs(t["initial"] - initial).max()))
        error["intermediate"] = max(error["intermediate"], float(np.abs(t["h"] - replayed).max()))
        for i, b in enumerate(OFFSETS):
            use = t["batch"] == b
            v = prior.head_values(destination[use], t["history_audit"][use], controller, stats, params)
            expected_yoke = prior.donors(seed, b, use.sum()) + i * use.sum()
            checks["donors"] &= np.array_equal(expected_yoke, t["yoke"][use])
            checks["heads"] &= np.array_equal(v, t["head"][use])
    checks["recurrent"] = max(error.values()) <= 3e-6
    return checks, error


def measurements(traces, intact):
    result = diagnostic.summarize(traces, intact)
    for mode in diagnostic.DYNAMICS:
        result[mode]["live"] = {a: streaming.measure(t) for (m, a), t in traces.items() if m == mode}
        result[mode]["live"]["INTACT"] = streaming.measure(intact)
    return result


def job(seed, directory):
    torch.set_num_threads(1)
    *inputs, source = streaming.load(seed)
    rules, digest = load_rules(seed)
    parts, intact_batches, checks = [], [], []
    for b in OFFSETS:
        intact, check = prior.batch(seed, b, inputs, {"fixed": np.array(0)}, "INTACT")
        intact_batches.append(intact)
        checks.append(check)
        one = {}
        for m, a in CONDITIONS:
            one[(m, a)], check = batch(seed, b, inputs, rules, m, a, one.get((m, "FULL")))
            checks.append(check)
        parts.append(one)
    intact = {k: np.concatenate([t[k] for t in intact_batches]) for k in intact_batches[0]}
    traces = {k: prior.join(parts, k) for k in CONDITIONS}
    for t in traces.values():
        t["yoke"] += np.repeat(np.arange(len(parts)) * streaming.CFG.n_envs, streaming.CFG.n_envs)
    checked, error = audit(seed, traces, intact, rules, inputs)
    rate = sum(c[2] for c in checks) / max(1, sum(c[1] for c in checks))
    valid = all(checked.values()) and all(c[0] for c in checks) and rate >= .99
    print(f"{seed}: live audits {sum(checked.values())}/{len(checked)}", flush=True)
    return {"seed": seed, "source": source, "router_sha256": digest,
            "recurrent_error": error, "audit": checked, "valid": valid, "damage_application": rate,
            "intact": prior.save_file(directory, seed, "INTACT", intact),
            "arms": {f"{m}_{a}": prior.save_file(directory, seed, f"{m}_{a}", t)
                     for (m, a), t in traces.items()},
            "outcomes": measurements(traces, intact)}


def report(sc):
    description = diagnostic.report(sc).replace("P5zd wiring through recurrent updates", "P5ze live wiring through updates")
    if not sc["rows"]:
        return description
    lines = [description, "## Live paired payoff differences", "",
             "| Dynamics | FULL − own FIXED | FULL − own YOKE | FULL − intact |",
             "| --- | ---: | ---: | ---: |"]
    for m in diagnostic.DYNAMICS:
        live = [a[m]["live"] for a in sc["rows"]]
        d = [median(x["FULL"]["total"] - x[r]["total"] for x in live) for r in ("FIXED", "YOKE", "INTACT")]
        lines.append(f"| {m} | {d[0]:+.5f} | {d[1]:+.5f} | {d[2]:+.5f} |")
    return "\n".join(lines) + "\n"


def verify():
    torch.set_num_threads(1)
    raw = json.loads((OUT / "raw.json").read_text(encoding="utf-8"))
    if any(sha(p) != h for p, h in (raw["sources"] | raw["provenance"]["modules_sha256"]).items()):
        raise ValueError("Source hash mismatch")
    for run in raw["runs"]:
        *inputs, source = streaming.load(run["seed"])
        rules, digest = load_rules(run["seed"])
        if source != run["source"] or digest != run["router_sha256"]:
            raise ValueError("Checkpoint or fit mismatch")
        intact = prior.read_file(run["intact"])
        traces = {(m, a): prior.read_file(run["arms"][f"{m}_{a}"]) for m, a in CONDITIONS}
        checks, error = audit(run["seed"], traces, intact, rules, inputs)
        if checks != run["audit"] or error != run["recurrent_error"] or measurements(traces, intact) != run["outcomes"]:
            raise ValueError("Live and replayed audits differ")
    sc = diagnostic.score(raw["runs"])
    if json.loads((OUT / "scores.json").read_text(encoding="utf-8")) != sc:
        raise ValueError("Score replay mismatch")
    if (OUT / "REPORT.md").read_bytes() != report(sc).encode():
        raise ValueError("Report replay mismatch")
    print("Replayed every live map, head, budget audit, payoff and report")


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument("--verify", action="store_true")
    if parser.parse_args().verify:
        verify()
        return
    provenance = record("run_p5ze_live")
    if not provenance["tracked_tree_clean"]:
        raise SystemExit("Commit design before collection")
    directory = OUT / "artifacts"
    directory.mkdir(parents=True, exist_ok=False)
    raw = {"provenance": provenance, "sources": {p: sha(p) for p in SOURCES}, "runs": []}
    start = time.perf_counter()
    with ProcessPoolExecutor(max_workers=4, mp_context=multiprocessing.get_context("spawn")) as pool:
        for future in as_completed([pool.submit(job, s, str(directory)) for s in SEEDS]):
            raw["runs"].append(future.result())
            raw["runs"].sort(key=lambda r: r["seed"])
            raw["wall_seconds"] = time.perf_counter() - start
            sc = diagnostic.score(raw["runs"])
            for name, value in (("raw.json", json.dumps(raw, indent=2) + "\n"),
                                ("scores.json", json.dumps(sc, indent=2) + "\n"), ("REPORT.md", report(sc))):
                dest = OUT / name
                tmp = dest.with_suffix(".tmp")
                tmp.write_bytes(value.encode())
                tmp.replace(dest)
    print(report(diagnostic.score(raw["runs"])))


if __name__ == "__main__":
    main()
