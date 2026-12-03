"""Use a learned timing token to maintain two independent observer calibrations live."""

import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
import json
import multiprocessing
from pathlib import Path
from statistics import median
from unittest.mock import patch

import numpy as np
import torch

import run_p6s_two_channel_observer as dual
from tools.provenance import record
from trackc_swap.calibdisc import auc
from trackc_swap.monitor_forecast import SEEDS, sha

scheduled, calibration, recurrent, paired = dual.scheduled, dual.calibration, dual.recurrent, dual.paired
prior, streaming = scheduled.prior, scheduled.streaming
OUT = Path("p6t_live_two_channel_upkeep/discovery")
SOURCE = dual.OUT / "raw.json"
OFFSETS = range(4500, 4506)
ARMS = ("HEALTHY", "LEARNED", "MAX_ERROR", "ALWAYS_WAIT", "CALIBRATION_CROSS", "DIRECT")
SOURCES = ("../docs/P6T_LIVE_TWO_CHANNEL_UPKEEP_PROTOCOL.md", "run_p6t_live_two_channel_upkeep.py",
           "test_p6t_live_two_channel_upkeep.py", str(SOURCE), *dual.SOURCES)


def references(row):
    world, (_, (development, (_, source))) = row
    seed = world["seed"]
    args, lineage = recurrent.references(seed, source)
    if lineage != world["lineage"]:
        raise ValueError("Observer lineage differs")
    read = scheduled.live.live.continued.read_file
    train = read(development["traces"]["HEALTHY"])
    axes, p = dual.directions(seed, args)
    fitted, detectors, _ = dual.fit(seed, train, args, axes, p)
    state = dual.prepare(seed, train, args, axes, 30_100, False)
    data, kind, _ = dual.readouts(seed, train, args, axes, p, state, fitted, 30_100)
    healthy = data["CALIBRATED"]["features"][kind == 0]
    score = paired.previous.witness.predict(healthy, detectors["CALIBRATED"])
    return (args, axes, p, fitted, detectors, float(np.quantile(score, .8))), lineage


def choose(arm, e, hint, model):
    if arm in ("LEARNED", "CALIBRATION_CROSS"):
        return dual.apply_policy({"evidence": e, "hint": hint}, model)
    if arm == "MAX_ERROR":
        return e[:, [0, 4]].argmax(axis=1)
    return np.full(len(e), 2)


def reinstate(observed, expected, pick):
    out = observed.clone()
    index = np.flatnonzero(pick < 2)
    out[index, pick[index]] = expected[index, pick[index]]
    return out


def batch(seed, b, config, shifted, arm, previous):
    args, axes, p, policy, detector, late_cutoff = config
    inputs, model, basis, _, _, _ = args
    state, direction, _, stats, params = inputs
    phys = model.carrier
    n = streaming.CFG.n_envs
    group = np.full(n, b)
    stream = 31_400 if shifted else 31_300
    port, initial, true, future, lesion, prediction_noise, local_noise = dual.mechanisms(seed, group, stream, shifted)
    ev = paired.previous.events_for(seed, group, stream + 1)
    ref = torch.from_numpy(paired.previous.events_for(seed, group, stream + 2)["witness_noise"])
    permission = paired.previous.reserve.tape_permissions(seed, {"batch": group})
    q = np.random.default_rng(np.random.SeedSequence([seed, b, 85107])).integers(0, 2, n)
    g = axes[:, 2:]
    late_axes = basis.T @ axes
    late_g = late_axes[:, 2:]
    healthy = arm == "HEALTHY"
    ref_only = arm == "DIRECT"
    base = streaming.Carrier
    t = {"seen": np.zeros((n, 2), dtype=np.int8), "work": np.zeros((n, 4), dtype=np.int16),
         "early": np.full(n, -1, dtype=np.int8), "late_spent": np.zeros(n, bool), "alarm": np.zeros(n, bool),
         "query": q, "opened": port["open"], "hint": port["hint"],
         "fault": np.zeros(n, dtype=np.int8) if healthy else ev["type"], "bias": true.numpy(),
         "answer": np.full(n, np.nan), "score": np.full(n, np.nan)}
    t |= {k: np.full((n, size), np.nan, dtype=np.float32) for k, size in
          (("early_readings", 8), ("calibration", 2), ("first", 24), ("map", 24), ("payload", 24), ("current", 24), ("raw", 2))}

    class DualCarrier(base):
        @torch.no_grad()
        def observe(self, ids, slot, samples):
            replaced = ids[(slot == 5) | (slot == 6)]
            for k in (4, 5, 6, 8):
                j = ids[slot == k]
                if not len(j):
                    continue
                h = self.h[j]
                permit = permission[j, 0]
                if k == 4:
                    first = paired.contacts.contacts(phys.logits(phys.first, h, permit, torch.zeros_like(permit)), permit)
                    t["first"][j] = first.numpy()
                    h = paired.previous.acquired.wear(h, first, 4)
                else:
                    first = torch.from_numpy(t["first"][j])
                    if k == 5:
                        h = dual.remove(h, g)
                        if not ref_only:
                            h = h + initial[j] @ g.T
                    h = calibration.route_wear(h, recurrent.payload(first) if k == 5 else first, axes, 4)
                t["work"][j, 0] += first.sum(dim=1).numpy().astype(np.int16) * 4
                if k == 5:
                    loc = h @ g
                    expected = loc + prediction_noise[j]
                    is_healthy = torch.ones_like(lesion[j]) if healthy else ~lesion[j]
                    observed = loc * is_healthy + local_noise[j]
                    evidence = np.column_stack([dual.timing.covariates(expected[:, i].numpy(), observed[:, i].numpy()) for i in range(2)])
                    action = choose(arm, evidence, port["hint"][j], policy)
                    if ref_only:
                        action = previous["LEARNED"]["early"][j]
                        h = dual.remove(h, g)
                    else:
                        restoration = reinstate(observed, expected, action)
                        h = dual.remove(h, g) + restoration @ g.T
                    t["seen"][j, 0] += 1
                    t["early"][j], t["early_readings"][j] = action, evidence
                    t["work"][j, 2] += 3
                    t["work"][j, 3] += (action < 2)
                if k == 8:
                    feasible = permission[j, 1] & ~first.bool()
                    last = paired.contacts.contacts(phys.logits(phys.second, dual.remove(h, g), feasible, permit), feasible)
                    reference = port["open"][j] if ref_only else np.zeros(len(j), bool)
                    limit = torch.from_numpy(np.where(reference, 2, 4))
                    mask = last * (last.cumsum(dim=1) <= limit[:, None])
                    if ref_only:
                        z = calibration.route_wear(h @ basis, mask, late_axes[:, :2], 16)
                    else:
                        z = calibration.route_wear(h @ basis, mask, late_axes, 16)
                    cal = z @ late_g
                    nominal = dual.remove(z, late_g)
                    reserved = t["early"][j] == 2
                    sample = reserved & port["open"][j] & (not ref_only)
                    if np.any(sample):
                        cal[sample] = future[j[sample]]
                    if ref_only:
                        cal = torch.where(torch.from_numpy(reference[:, None]), true[j] + ref[j], torch.zeros_like(cal))
                    if arm == "CALIBRATION_CROSS":
                        cal = torch.from_numpy(previous["MAX_ERROR"]["calibration"][j])
                    raw = nominal @ p + true[j] + torch.from_numpy(ev["witness_noise"][j])
                    donor = None if healthy else previous["HEALTHY"]["current"]
                    current = recurrent.fault(nominal, ev, j, donor)
                    residual = raw - cal - current @ p
                    use = residual.abs().numpy()
                    predict = paired.previous.witness.predict
                    score = predict(use, detector["CALIBRATED"])
                    if ref_only:
                        score[reference] = predict(use[reference], detector["TWO_REFERENCES"])
                        score[~reference] = predict(use[~reference], detector["UNCALIBRATED"])
                    alarm = score > late_cutoff
                    paid = np.zeros(len(j), dtype=bool) if healthy else (
                        alarm if arm == "LEARNED" else previous["LEARNED"]["late_spent"][j])
                    after = current + (residual * torch.from_numpy(paid)[:, None]) @ p.T
                    y = model(after, after.new_zeros((len(j), 2)))[0].sigmoid()
                    t["answer"][j] = y[torch.arange(len(j)), q[j]].numpy()
                    t["score"][j], t["alarm"][j], t["late_spent"][j] = score, alarm, paid
                    t["calibration"][j], t["current"][j], t["raw"][j] = cal.numpy(), current.numpy(), raw.numpy()
                    t["map"][j], t["payload"][j] = last.numpy(), mask.numpy()
                    t["seen"][j, 1] += 1
                    t["work"][j, 1] += last.sum(dim=1).numpy().astype(np.int16) * 16
                    t["work"][j, 2] += 3
                    t["work"][j, 3] += reserved
                    h = after @ basis.T
                self.h[j] = h
            before = self.h[replaced].clone()
            self.h[replaced] = dual.remove(before, g)
            super().observe(ids, slot, samples)
            self.h[replaced] = scheduled.live.live.dual.retain_pair(before, self.h[replaced], axes)

    with (patch.object(streaming, "Carrier", DualCarrier), patch.object(streaming, "make_runner", prior.independent_runner),
          patch.object(streaming.live, "ConsumerWorld", prior.RowLocalWorld),
          patch.object(torch, "multinomial", prior.categorical)):
        trace, valid = streaming.batch_trace(seed, state, direction, phys.controller, stats, params, "CARRY", b)
    target = trace["history_audit"][np.arange(n), np.asarray(paired.QUERIES)[q], 3].astype(bool)
    expected_width = np.where(port["open"], 2, 4) if ref_only else 4
    parity = (np.all(t["work"] == [96, 96, 6, 1]) and np.all(t["seen"] == 1)
              and np.all(t["payload"].sum(axis=1) == expected_width)
              and not t["first"][~permission[:, 0].numpy()].any()
              and not t["map"][(~permission[:, 1].numpy()) | t["first"].astype(bool)].any())
    return trace | t | {"target": target}, bool(valid[0] and parity)


def score(arms):
    a, crossed, max_error = (arms[k] for k in ("LEARNED", "CALIBRATION_CROSS", "MAX_ERROR"))
    valid = (recurrent.same(a, crossed, ("current", "raw", "map", "early"))
             and np.array_equal(crossed["calibration"], max_error["calibration"])
             and np.array_equal(a["alarm"], a["late_spent"]))
    fault = a["fault"]
    opened = a["opened"]
    results = {}
    for k, r in arms.items():
        valid &= recurrent.same(a, r, ("batch", "bias", "query", "target", "first", "hint", "opened", "work", "history_audit"))
        if k == "HEALTHY":
            continue
        valid &= recurrent.same(a, r, ("late_spent", "fault"))
        f = r["score"]

        def accuracy(use):
            return [auc(f[use & (fault == j)], f[use & (fault == 0)]) for j in (1, 2)]

        results[k] = {"mse": float(np.square(r["calibration"] - r["bias"]).mean()),
                      "auc": accuracy(np.ones(len(f), bool)), "closed_auc": accuracy(~opened), "open_auc": accuracy(opened),
                      "query": float(((r["answer"] > .5) != r["target"]).mean()),
                      "payoff": float(r["payoff"].sum(axis=1).mean()),
                      "distribution": (np.bincount(r["early"], minlength=3) / len(f)).tolist()}
    own = results["LEARNED"]
    fixed = [results[k] for k in ("MAX_ERROR", "ALWAYS_WAIT")]
    first_gain = min(r["mse"] - own["mse"] for r in fixed)
    d = np.subtract(own["closed_auc"], results["DIRECT"]["closed_auc"])
    effect = np.subtract(own["auc"], results["CALIBRATION_CROSS"]["auc"])
    flip = float(np.mean(a["alarm"] != crossed["alarm"]))
    q = min(r["query"] - own["query"] for r in fixed)
    p = min(own["payoff"] - r["payoff"] for r in fixed)
    return {"valid": bool(valid), "arms": results, "timing_gate": bool(first_gain >= .004),
            "closed_gate": bool(min(d) >= .03), "chain_gate": bool(np.mean(effect) >= .025 and flip >= .03),
            "joint": bool(q >= .005 and p >= .01), "mse_gain": float(first_gain), "closed_gain": d.tolist(),
            "cross_gain": effect.tolist(), "alarm_flip": flip, "query_gain": float(q), "payoff_gain": float(p)}


def execute(seed, cfg, shifted, offsets=OFFSETS):
    collected = {k: [] for k in ARMS}
    valid = True
    for b in offsets:
        traces = {}
        for a in ARMS:
            traces[a], ok = batch(seed, b, cfg, shifted, a, traces)
            collected[a].append(traces[a])
            valid &= ok
    return {a: {k: np.concatenate([v[k] for v in rows]) for k in rows[0]} for a, rows in collected.items()}, valid


def source_rows():
    rows = json.loads(SOURCE.read_text(encoding="utf-8"))["runs"]
    if tuple(r["seed"] for r in rows) != SEEDS:
        raise ValueError("P6s archive incomplete")
    return dual.source_rows()


def job(row, directory):
    torch.set_num_threads(1)
    seed = row[0]["seed"]
    cfg, origin = references(row)
    saved, results, valid = {}, {}, True
    for name, shifted in (("MATCHED", False), ("SHIFTED", True)):
        rows, ok = execute(seed, cfg, shifted)
        r = score(rows)
        valid &= ok and r["valid"]
        results[name] = r
        for a, v in rows.items():
            saved[f"{name}_{a}"] = scheduled.live.live.continued.save_file(directory, seed, f"{name}_{a}", v)
    print(f"{seed}: matched {results['MATCHED']['timing_gate']}, shifted {results['SHIFTED']['timing_gate']}, "
          f"shifted observer {results['SHIFTED']['chain_gate']}", flush=True)
    return {"seed": seed, "lineage": origin, "valid": bool(valid), "traces": saved, "result": results}


def report(runs):
    n = len(runs)
    valid = tuple(r["seed"] for r in runs) == SEEDS and all(r["valid"] for r in runs)
    lines = ["# P6t live independent-channel calibration", "", f"Complete and valid {valid}.", ""]
    for c in ("MATCHED", "SHIFTED"):
        rs = [r["result"][c] for r in runs]
        lines += [f"## {c}", "", " | ".join(f"{k} {sum(r[k] for r in rs)}/{n}"
                  for k in ("timing_gate", "closed_gate", "chain_gate", "joint")), "",
                  "| Policy | Calibration MSE | Overwrite / erasure AUROC | Closed-port AUROC | Query error | Payoff |",
                  "| --- | ---: | ---: | ---: | ---: | ---: |"]
        for a in ARMS[1:]:
            s = [r["arms"][a] for r in rs]
            p, q = (" / ".join(f"{median(r[k][i] for r in s):.4f}" for i in (0, 1)) for k in ("auc", "closed_auc"))
            lines.append(f"| {a} | {median(r['mse'] for r in s):.5f} | {p} | {q} | "
                         f"{median(r['query'] for r in s):.3%} | {median(r['payoff'] for r in s):.5f} |")
        lines.extend(("", *(f"{k} {median(r[k] for r in rs):+.5f}." for k in ("mse_gain", "alarm_flip", "query_gain", "payoff_gain")), ""))
    return "\n".join(lines)


def verify():
    raw = json.loads((OUT / "raw.json").read_text(encoding="utf-8"))
    if any(sha(p) != h for p, h in (raw["sources"] | raw["provenance"]["modules_sha256"]).items()):
        raise ValueError("Source hash mismatch")
    for r in raw["runs"]:
        for c in ("MATCHED", "SHIFTED"):
            read = scheduled.live.live.continued.read_file
            t = {a: read(r["traces"][f"{c}_{a}"]) for a in ARMS}
            if score(t) != r["result"][c]:
                raise ValueError("Live resource matching or effects differ")
    if (OUT / "REPORT.md").read_text(encoding="utf-8") != report(raw["runs"]):
        raise ValueError("Report differs")
    print("Replayed both-port access laws, calibration-only swaps, and live decisions")


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument("--verify", action="store_true")
    if parser.parse_args().verify:
        verify()
        return
    prov = record("run_p6t_live_two_channel_upkeep")
    if not prov["tracked_tree_clean"]:
        raise SystemExit("Commit the design before running the test")
    directory = OUT / "artifacts"
    directory.mkdir(parents=True, exist_ok=False)
    raw = {"provenance": prov, "sources": {p: sha(p) for p in SOURCES}, "runs": []}
    with ProcessPoolExecutor(max_workers=4, mp_context=multiprocessing.get_context("spawn")) as pool:
        for f in as_completed(pool.submit(job, z, str(directory)) for z in source_rows()):
            raw["runs"].append(f.result())
    raw["runs"].sort(key=lambda r: r["seed"])
    (OUT / "raw.json").write_bytes((json.dumps(raw, indent=2) + "\n").encode())
    (OUT / "REPORT.md").write_bytes(report(raw["runs"]).encode())
    print(report(raw["runs"]))


if __name__ == "__main__":
    main()
