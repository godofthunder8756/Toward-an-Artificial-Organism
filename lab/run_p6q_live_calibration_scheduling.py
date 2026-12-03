"""Deploy the learned timing token inside live variable-access observer maintenance."""

import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
import json
import multiprocessing
from pathlib import Path
from statistics import median
from unittest.mock import patch

import numpy as np
import torch

import run_p6p_learned_calibration_timing as timing
from tools.provenance import record
from trackc_swap.calibdisc import auc
from trackc_swap.monitor_forecast import SEEDS, sha

live, calibration, recurrent, paired = timing.live, timing.calibration, timing.recurrent, timing.paired
prior, streaming = live.prior, live.streaming
OUT = Path("p6q_live_calibration_scheduling/discovery")
SOURCE = timing.OUT / "raw.json"
OFFSETS = range(4400, 4406)
ARMS = ("HEALTHY", "FACTORED", "THRESHOLD_PAIR", "DAMAGE", "INHERITED", "SWAP_DAMAGE", "SWAP_PORT")
SOURCES = ("../docs/P6Q_LIVE_CALIBRATION_SCHEDULING_PROTOCOL.md", "run_p6q_live_calibration_scheduling.py",
           "test_p6q_live_calibration_scheduling.py", str(SOURCE), *timing.SOURCES)


def references(row):
    config, lineage = live.references(row)
    seed = row[0]["seed"]
    train = live.live.continued.read_file(row[1][0]["traces"]["HEALTHY"])
    samples = [timing.paired_cases(seed, train, config, 28_100 + i * 10) for i in range(8)]
    models, cut = timing.train_policy(samples)
    return config, models, cut, lineage


def route(arm, evidence, hint, original, models, cut):
    if arm == "HEALTHY":
        return np.zeros(len(hint), dtype=bool)
    if arm == "THRESHOLD_PAIR":
        return evidence[:, 0] > cut[(hint >= 0.).astype(np.int8)]
    if arm == "DAMAGE":
        return timing.linear(evidence, models["DAMAGE"]) < 0.
    if arm == "INHERITED":
        return original
    return timing.factored(evidence, hint, models)


def batch(seed, b, config, models, cut, changed, arm, controls):
    args, axes, p, fit, cutoff = config
    inputs, model, basis, _, _, _ = args
    states, direction, _, stats, params = inputs
    m = model.carrier
    center, weight, offset = fit[0]
    old_cutoff, detector = fit[1:3]
    n = streaming.CFG.n_envs
    group = np.full(n, b)
    stream = 28_500 if changed else 28_400
    opportunity = timing.opportunity(seed, group, stream, changed)
    beta, pulse, noise, _ = calibration.sensor(seed, group, stream)
    new_bias = (beta + torch.from_numpy(opportunity["jump"])).clamp(-.85, .85)
    late_pulses = new_bias[:, None] + new_bias.new_tensor([-1., .5, 1.]) + torch.from_numpy(opportunity["pulse_noise"])
    event = paired.previous.events_for(seed, group, stream + 1)
    permits = paired.previous.reserve.tape_permissions(seed, {"batch": group})
    query = np.random.default_rng(np.random.SeedSequence([seed, b, 85107])).integers(0, 2, n)
    swap = timing.shuffled(seed, group)
    g, axes_late = axes[:, 2], basis.T @ axes
    g_late = axes_late[:, 2]
    original = streaming.Carrier
    healthy = arm == "HEALTHY"
    result = {"hint": opportunity["hint"], "port_open": opportunity["open"], "query": query, "bias": new_bias.numpy(),
              "fault": np.zeros(n, dtype=np.int8) if healthy else event["type"],
              "evidence": np.full((n, 4), np.nan, dtype=np.float32),
              "alarm": np.zeros(n, bool), "early": np.zeros(n, bool), "remeasured": np.zeros(n, bool),
              "late_spent": np.zeros(n, bool), "meter": np.zeros((n, 4), dtype=np.int16),
              "cal": np.full(n, np.nan), "answer": np.full(n, np.nan), "score": np.full(n, np.nan),
              "first": np.full((n, 24), np.nan, dtype=np.float32), "map": np.full((n, 24), np.nan, dtype=np.float32),
              "current": np.full((n, 24), np.nan, dtype=np.float32)}

    class Scheduler(original):
        @torch.no_grad()
        def observe(self, ids, slot, samples):
            ret = ids[(slot == 5) | (slot == 6)]
            for k in (4, 5, 6, 8):
                j = ids[slot == k]
                if not len(j):
                    continue
                h = self.h[j]
                permit = permits[j, 0]
                if k == 4:
                    first = paired.contacts.contacts(m.logits(m.first, h, permit, torch.zeros_like(permit)), permit)
                    result["first"][j] = first.numpy()
                    h = paired.previous.acquired.wear(h, first, 4)
                else:
                    first = torch.from_numpy(result["first"][j])
                    if k == 5:
                        estimate = (pulse[j] - center) @ weight + offset
                        h = calibration.remove(h, g) + estimate[:, None] * g
                    h = calibration.route_wear(h, recurrent.payload(first) if k == 5 else first, axes, 4)
                result["meter"][j, 0] += first.sum(dim=1).numpy().astype(np.int16) * 4
                if k == 5:
                    expected = h @ g + noise[j, 0]
                    measured = (h @ g) * (1. if healthy else torch.from_numpy(~opportunity["lesion"][j])) + noise[j, 1]
                    evidence = timing.covariates(expected.numpy(), measured.numpy())
                    result["evidence"][j] = evidence
                    viewed = controls["FACTORED"]["evidence"][swap[j]] if arm == "SWAP_DAMAGE" else evidence
                    hint = opportunity["hint"][swap[j] if arm == "SWAP_PORT" else j]
                    spend = route(arm, viewed, hint, evidence[:, 0] > old_cutoff, models, cut)
                    h = calibration.remove(h, g) + torch.where(torch.from_numpy(spend), expected, measured)[:, None] * g
                    result["early"][j] = spend
                    result["meter"][j, 2] += 3
                    result["meter"][j, 3] += spend
                if k == 8:
                    available = permits[j, 1] & ~first.bool()
                    installed = paired.contacts.contacts(m.logits(m.second, calibration.remove(h, g), available, permit), available)
                    z = calibration.route_wear(h @ basis, recurrent.payload(installed), axes_late, 16)
                    nominal = calibration.remove(z, g_late)
                    saved = ~result["early"][j]
                    remeasure = saved & opportunity["open"][j] & (not healthy)
                    last_cal = z @ g_late
                    if np.any(remeasure):
                        last_cal[remeasure] = (late_pulses[j[remeasure]] - center) @ weight + offset
                    true = nominal @ p + new_bias[j, None] * nominal.new_tensor([1., -1.])
                    true += torch.from_numpy(event["witness_noise"][j])
                    donor = None if healthy else controls["HEALTHY"]["current"]
                    current = recurrent.fault(nominal, event, j, donor)
                    prediction = calibration.replay_calibration(true, last_cal)
                    diff = prediction - current @ p
                    prob = paired.previous.witness.predict(diff.abs().numpy(), detector)
                    alarm = prob > cutoff
                    spend = np.zeros(len(j), dtype=bool) if healthy else (
                        alarm if arm == "FACTORED" else controls["FACTORED"]["late_spent"][j])
                    post = current + (diff * torch.from_numpy(spend)[:, None]) @ p.T
                    world = model(post, (prediction - post @ p).abs())[0].sigmoid()
                    result["answer"][j] = world[torch.arange(len(j)), query[j]].numpy()
                    result["cal"][j], result["alarm"][j], result["score"][j] = last_cal.numpy(), alarm, prob
                    result["remeasured"][j], result["late_spent"][j] = remeasure, spend
                    result["current"][j], result["map"][j] = current.numpy(), installed.numpy()
                    result["meter"][j, 1] += installed.sum(dim=1).numpy().astype(np.int16) * 16
                    result["meter"][j, 2] += 3
                    result["meter"][j, 3] += saved
                    h = post @ basis.T
                self.h[j] = h
            held = self.h[ret].clone()
            self.h[ret] = calibration.remove(held, g)
            super().observe(ids, slot, samples)
            self.h[ret] = live.live.dual.retain_pair(held, self.h[ret], axes)

    with (patch.object(streaming, "Carrier", Scheduler),
          patch.object(streaming, "make_runner", prior.independent_runner),
          patch.object(streaming.live, "ConsumerWorld", prior.RowLocalWorld),
          patch.object(torch, "multinomial", prior.categorical)):
        tape, valid = streaming.batch_trace(seed, states, direction, m.controller, stats, params, "CARRY", b)
    target = tape["history_audit"][np.arange(n), np.asarray(paired.QUERIES)[query], 3].astype(bool)
    check = (np.all(result["meter"] == [96, 96, 6, 1]) and not np.any(result["early"] & result["remeasured"])
             and np.isfinite(result["answer"]).all()
             and not result["first"][~permits[:, 0].numpy()].any()
             and not result["map"][(~permits[:, 1].numpy()) | result["first"].astype(bool)].any())
    return tape | result | {"target": target}, bool(valid[0] and check)


def score(arms):
    own = arms["FACTORED"]
    valid = np.array_equal(own["alarm"], own["late_spent"])
    claims = {}
    for a, t in arms.items():
        valid &= recurrent.same(t, own, ("batch", "first", "bias", "query", "target", "port_open", "meter", "history_audit"))
        if a == "HEALTHY":
            continue
        valid &= recurrent.same(t, own, ("late_spent", "fault", "evidence", "hint"))
        f = t["fault"]
        prob = t["score"]
        claims[a] = {"mse": float(np.square(t["cal"] - t["bias"]).mean()),
                     "auc": [auc(prob[f == v], prob[f == 0]) for v in (1, 2)],
                     "query": float(((t["answer"] > .5) != t["target"]).mean()),
                     "payoff": float(t["payoff"].sum(axis=1).mean()),
                     "early": float(t["early"].mean()), "remeasured": float(t["remeasured"].mean())}
    main = claims["FACTORED"]
    other = [claims[a] for a in ("DAMAGE", "INHERITED")]
    gain = min(t["mse"] - main["mse"] for t in other)
    q = min(t["query"] - main["query"] for t in other)
    p = min(main["payoff"] - t["payoff"] for t in other)
    return {"valid": bool(valid), "mse_gate": bool(gain >= .004), "joint": bool(q >= .005 and p >= .01),
            "swap": {k: float((arms[k]["early"] != own["early"]).mean()) for k in ("SWAP_DAMAGE", "SWAP_PORT")},
            "arms": claims, "mse_gain": float(gain), "query_gain": float(q), "payoff_gain": float(p)}


def execute(seed, config, models, cut, changed, offsets=OFFSETS):
    v, valid = {a: [] for a in ARMS}, True
    for b in offsets:
        states = {}
        for a in ARMS:
            states[a], ok = batch(seed, b, config, models, cut, changed, a, states)
            valid &= ok
            v[a].append(states[a])
    return {a: {k: np.concatenate([x[k] for x in t]) for k in t[0]} for a, t in v.items()}, valid


def source_rows():
    rows = json.loads(SOURCE.read_text(encoding="utf-8"))["runs"]
    if tuple(r["seed"] for r in rows) != SEEDS or not all(r["valid"] for r in rows):
        raise ValueError("P6p archive incomplete")
    return timing.source_rows()


def job(row, directory):
    torch.set_num_threads(1)
    seed = row[0]["seed"]
    config, models, cut, lineage = references(row)
    saved, results, valid = {}, {}, True
    for name, shifted in (("MATCHED", False), ("SHIFTED", True)):
        arrays, ok = execute(seed, config, models, cut, shifted)
        result = score(arrays)
        valid &= ok and result["valid"]
        results[name] = result
        for a, t in arrays.items():
            saved[f"{name}_{a}"] = live.live.continued.save_file(directory, seed, f"{name}_{a}", t)
    print(f"{seed}: match {results['MATCHED']['mse_gate']}, shift {results['SHIFTED']['mse_gate']}", flush=True)
    return {"seed": seed, "lineage": lineage, "valid": bool(valid), "traces": saved, "result": results}


def report(runs):
    n = len(runs)
    good = tuple(r["seed"] for r in runs) == SEEDS and all(r["valid"] for r in runs)
    lines = ["# P6q live calibration scheduling", "", f"Complete and valid {good}.", ""]
    for c in ("MATCHED", "SHIFTED"):
        v = [r["result"][c] for r in runs]
        lines += [f"## {c}", "", f"MSE gate {sum(x['mse_gate'] for x in v)}/{n}. Joint live value {sum(x['joint'] for x in v)}/{n}.",
                  "", "| Policy | Calibration MSE | Overwrite / erasure AUROC | Query error | Original payoff |",
                  "| --- | ---: | ---: | ---: | ---: |"]
        for a in ARMS[1:]:
            t = [x["arms"][a] for x in v]
            accuracy = " / ".join(f"{median(r['auc'][i] for r in t):.4f}" for i in (0, 1))
            lines.append(f"| {a} | {median(r['mse'] for r in t):.5f} | {accuracy} | "
                         f"{median(r['query'] for r in t):.3%} | {median(r['payoff'] for r in t):.5f} |")
        lines.append("")
        for a in ("SWAP_DAMAGE", "SWAP_PORT"):
            lines.append(f"{a} median switches {median(x['swap'][a] for x in v):.2%}.")
        lines.append("")
    return "\n".join(lines)


def verify():
    raw = json.loads((OUT / "raw.json").read_text(encoding="utf-8"))
    if any(sha(p) != h for p, h in (raw["sources"] | raw["provenance"]["modules_sha256"]).items()):
        raise ValueError("Source hash mismatch")
    for d, r in zip(source_rows(), raw["runs"], strict=True):
        if r["seed"] != d[0]["seed"]:
            raise ValueError("Seed mismatch")
        for c in ("MATCHED", "SHIFTED"):
            read = live.live.continued.read_file
            traces = {a: read(r["traces"][f"{c}_{a}"]) for a in ARMS}
            if score(traces) != r["result"][c]:
                raise ValueError("Live calibration timing effects differ")
    if (OUT / "REPORT.md").read_text(encoding="utf-8") != report(raw["runs"]):
        raise ValueError("Report differs")
    print("Replayed live timed calibration interventions and matched later decisions")


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument("--verify", action="store_true")
    if parser.parse_args().verify:
        verify()
        return
    prov = record("run_p6q_live_calibration_scheduling")
    if not prov["tracked_tree_clean"]:
        raise SystemExit("Commit the experiment before running test worlds")
    directory = OUT / "artifacts"
    directory.mkdir(parents=True, exist_ok=False)
    raw = {"provenance": prov, "sources": {p: sha(p) for p in SOURCES}, "runs": []}
    with ProcessPoolExecutor(max_workers=4, mp_context=multiprocessing.get_context("spawn")) as pool:
        for f in as_completed(pool.submit(job, row, str(directory)) for row in source_rows()):
            raw["runs"].append(f.result())
    raw["runs"].sort(key=lambda r: r["seed"])
    (OUT / "raw.json").write_bytes((json.dumps(raw, indent=2) + "\n").encode())
    (OUT / "REPORT.md").write_bytes(report(raw["runs"]).encode())
    print(report(raw["runs"]))


if __name__ == "__main__":
    main()
