"""Deploy the learned contact controllers in the live streaming carrier."""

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
import run_p5zd_updates as timing
import run_p5ze_live as foundation
import run_p5zh_specialists as study
from run_p5zb_expanded import BANK
from tools.provenance import record
from trackc_swap.monitor_forecast import SEEDS, sha

OUT = Path("p5zi_live_specialists/discovery")
OFFSETS = range(1900, 1906)
ARMS = (*study.ARMS, "HALT_LATE")
SOURCES = ("../docs/P5ZI_LIVE_SPECIALIST_CONTACTS_PROTOCOL.md", "run_p5zi_live_specialists.py",
           "test_p5zi_live_specialists.py", str(study.OUT / "raw.json"), *study.SOURCES)
SHARED = ("SHARED", "SHARED_REPAIR_SWAP", "SHARED_REPORT_SWAP")
YOKED_EARLY = ("YOKE_EARLY", "RESCUE")


def rules_for(seed):
    records = json.loads((study.OUT / "raw.json").read_text(encoding="utf-8"))["runs"]
    fit = next(r["fitted"] for r in records if r["seed"] == seed)
    return prior.read_file(fit), fit["sha256"]


def assigned(arm, h, rules, main, reference, rows, yoke):
    if arm == "CATALOG":
        return BANK[prior.route(h, main[1])]
    if arm == "FIXED":
        return np.tile(rules["fixed_contacts"], (len(h), 1))
    if arm == "RESCUE":
        return reference["contacts"][rows].copy()
    mode = "SHARED" if arm in SHARED else "POOL" if arm == "POOL" else "SPLIT"
    chosen = study.choose(study.contact_scores(h, rules), rules["partition"], mode)
    if arm.endswith("REPAIR_SWAP"):
        chosen[:, :3] = reference["contacts"][yoke[rows], :3]
    if arm.endswith("REPORT_SWAP"):
        chosen[:, 3:] = reference["contacts"][yoke[rows], 3:]
    return chosen


def late_step(h, contacts, arm):
    if arm == "HALT_LATE":
        late = h.copy()
        for _ in range(prior.TICKS):
            late *= prior.DECAY
        return late, 0
    return study.maintain(h, contacts)


def batch(seed, offset, inputs, main, rules, arm, ref):
    state, direction, controller, stats, params = inputs
    n = streaming.CFG.n_envs
    initial = np.full((n, prior.WIDTH), np.nan, dtype=np.float32)
    middle, late = initial.copy(), initial.copy()
    first = np.full(n, -1, dtype=np.int8)
    contacts = np.full((n, prior.CONNECTIONS), -1, dtype=np.int8)
    writes = np.zeros((n, 2), dtype=np.int16)
    yoke = prior.donors(seed, offset, n)
    base = streaming.Carrier

    class SpecialistCarrier(base):
        @torch.no_grad()
        def observe(self, ids, slot, samples):
            for k in (4, 5, 6, 8):
                rows = ids[slot == k]
                if not len(rows):
                    continue
                h = self.h[rows].numpy().copy()
                if k == 4:
                    initial[rows] = h
                    signal = ref["initial"][yoke[rows]] if arm in YOKED_EARLY else h
                    first[rows] = prior.route(signal, main[0])
                writes[rows, 0] += timing.powered(h, foundation.connection_masks(first[rows]), 4)
                if k == 8:
                    middle[rows] = h
                    chosen = assigned(arm, h, rules, main, ref, rows, yoke)
                    contacts[rows] = chosen
                    h, cost = late_step(h, chosen, arm)
                    late[rows], writes[rows, 1] = h, cost
                self.h[rows] = torch.from_numpy(h)
            super().observe(ids, slot, samples)

    with (patch.object(streaming, "Carrier", SpecialistCarrier),
          patch.object(streaming, "make_runner", prior.independent_runner),
          patch.object(streaming.live, "ConsumerWorld", prior.RowLocalWorld),
          patch.object(torch, "multinomial", prior.categorical)):
        trace, valid = streaming.batch_trace(seed, state, direction, controller, stats, params, "CARRY", offset)
    if not all(np.isfinite(x).all() for x in (initial, middle, late)):
        raise ValueError("Live carrier did not reach both maintenance intervals")
    head = prior.head_values(late, trace["history_audit"], controller, stats, params)
    return {**trace, "initial": initial, "middle": middle, "late": late, "head": head, "early": first,
            "contacts": contacts, "writes": writes, "yoke": yoke}, valid


def ref_arm(a):
    return "SHARED" if a in SHARED else "SPLIT"


def measurement(seed, intact, traces, inputs, main, rules):
    _, _, controller, stats, params = inputs
    baseline, altered = traces["SPLIT"], traces["YOKE_EARLY"]
    saved = {"first": baseline["early"], "middle": baseline["middle"],
             "altered": altered["middle"], "yoke": baseline["yoke"]}
    initial, slots = timing.encoded(intact["history_audit"], controller, stats)
    err = {"first": 0., "middle": 0.}
    checks = {"context": True, "map": True, "budget": True, "donors": True, "heads": True, "intermediate": True}
    for a in ARMS:
        t = traces[a]
        ref = traces[ref_arm(a)]
        rows = np.arange(len(t["head"]))
        signal = ref["initial"][t["yoke"]] if a in YOKED_EARLY else t["initial"]
        early = prior.route(signal, main[0])
        expected = assigned(a, t["middle"], rules, main, ref, rows, t["yoke"])
        expected_late, work = late_step(t["middle"], expected, a)
        replayed, _ = timing.middle(initial, slots, early, "DISTRIBUTED", controller)
        err["first"] = max(err["first"], float(np.abs(t["initial"] - initial).max()))
        err["middle"] = max(err["middle"], float(np.abs(t["middle"] - replayed).max()))
        checks["context"] &= np.array_equal(t["initial"], baseline["initial"])
        checks["context"] &= all(np.array_equal(t[k], intact[k]) for k in ("history_audit", "batch", "clear"))
        checks["map"] &= all(np.array_equal(x, t[k]) for x, k in
                             ((early, "early"), (expected, "contacts"), (expected_late, "late")))
        checks["map"] &= bool(np.all(np.diff(np.sort(expected, axis=1), axis=1) > 0))
        checks["budget"] &= bool(np.all(t["writes"] == [96, work]))
        for i, b in enumerate(OFFSETS):
            use = t["batch"] == b
            donor = prior.donors(seed, b, use.sum()) + i * use.sum()
            checks["donors"] &= np.array_equal(t["yoke"][use], donor)
            values = prior.head_values(expected_late[use], t["history_audit"][use], controller, stats, params)
            checks["heads"] &= np.array_equal(t["head"][use], values)
        saved[f"{a}_head"], saved[f"{a}_contacts"] = t["head"], t["contacts"]
    checks["intermediate"] = max(err.values()) <= 3e-6 and np.array_equal(altered["middle"], traces["RESCUE"]["middle"])
    d = study.summarize(intact, saved)
    d["live"] = {a: streaming.measure(t) for a, t in traces.items()} | {"INTACT": streaming.measure(intact)}
    d["payoff_pass"] = all(d["live"]["SPLIT"]["total"] - d["live"][a]["total"] >= .01 for a in ("FIXED", "CATALOG"))
    return d, checks, err


def job(seed, directory):
    torch.set_num_threads(1)
    *inputs, source = streaming.load(seed)
    main, main_hash = foundation.load_rules(seed)
    rules, digest = rules_for(seed)
    parts, baselines, audits = [], [], []
    for b in OFFSETS:
        intact, valid = prior.batch(seed, b, inputs, {"fixed": np.array(0)}, "INTACT")
        audits.append(valid)
        baselines.append(intact)
        one = {}
        for a in ARMS:
            one[a], valid = batch(seed, b, inputs, main, rules, a, one.get(ref_arm(a)))
            audits.append(valid)
        parts.append(one)
    intact = {k: np.concatenate([t[k] for t in baselines]) for k in baselines[0]}
    live = {a: prior.join(parts, a) for a in ARMS}
    for t in live.values():
        t["yoke"] += np.repeat(np.arange(len(parts)) * streaming.CFG.n_envs, streaming.CFG.n_envs)
    outcomes, audit, error = measurement(seed, intact, live, inputs, main, rules)
    ratio = sum(a[2] for a in audits) / max(1, sum(a[1] for a in audits))
    valid = ratio >= .99 and all(a[0] for a in audits) and all(audit.values()) and outcomes["valid"]
    print(f"{seed}: live audit {sum(audit.values())}/{len(audit)} (donor application {ratio:.4f})", flush=True)
    return {"seed": seed, "valid": valid, "audit": audit, "live_replay_error": error, "source": source,
            "main_sha256": main_hash, "specialists_sha256": digest, "outcomes": outcomes,
            "intact": prior.save_file(directory, seed, "INTACT", intact),
            "arms": {a: prior.save_file(directory, seed, a, t) for a, t in live.items()}}


def report(runs):
    readout = study.report(runs).replace("# P5zh specialist maintenance contacts", "# P5zi live maintenance contacts")
    if not runs:
        return readout
    rows = [r["outcomes"] for r in runs]
    n = len(rows)
    valid = n == len(SEEDS) and all(r["valid"] for r in runs)
    distinct = sum(r["specialist"]["pass"] for r in rows) >= 6 and sum(r["shared"]["pass"] for r in rows) <= 2
    lines = [readout, f"Distinctive live selectivity {bool(valid and distinct)}.",
             f"Joint live payoff criterion {sum(v['payoff_pass'] for v in rows)}/{n}.", "",
             "| Rival | Median SPLIT payoff difference | Positive seeds |", "| --- | ---: | ---: |"]
    for a in ("FIXED", "CATALOG", "POOL", "SHARED", "INTACT", "HALT_LATE"):
        d = [r["live"]["SPLIT"]["total"] - r["live"][a]["total"] for r in rows]
        lines.append(f"| {a} | {median(d):+.5f} | {sum(x > 0 for x in d)}/{n} |")
    return "\n".join(lines) + "\n"


def verify():
    torch.set_num_threads(1)
    raw = json.loads((OUT / "raw.json").read_text(encoding="utf-8"))
    if any(sha(p) != h for p, h in (raw["sources"] | raw["provenance"]["modules_sha256"]).items()):
        raise ValueError("Source hash mismatch")
    for r in raw["runs"]:
        *inputs, source = streaming.load(r["seed"])
        main, main_hash = foundation.load_rules(r["seed"])
        rules, digest = rules_for(r["seed"])
        if source != r["source"] or main_hash != r["main_sha256"] or digest != r["specialists_sha256"]:
            raise ValueError("Model lineage mismatch")
        intact = prior.read_file(r["intact"])
        live = {a: prior.read_file(r["arms"][a]) for a in ARMS}
        outcomes, checks, err = measurement(r["seed"], intact, live, inputs, main, rules)
        if outcomes != r["outcomes"] or checks != r["audit"] or err != r["live_replay_error"]:
            raise ValueError("Live-contact replay differs")
    if (OUT / "REPORT.md").read_bytes() != report(raw["runs"]).encode():
        raise ValueError("Report differs")
    print("Replayed the live contacts, power, heads, payoff, and report exactly")


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument("--verify", action="store_true")
    if parser.parse_args().verify:
        verify()
        return
    provenance = record("run_p5zi_live_specialists")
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
            for name, value in (("raw.json", json.dumps(raw, indent=2) + "\n"), ("REPORT.md", report(raw["runs"]))):
                dest = OUT / name
                tmp = dest.with_suffix(".tmp")
                tmp.write_bytes(value.encode())
                tmp.replace(dest)
    print(report(raw["runs"]))


if __name__ == "__main__":
    main()
