"""Maintain two calibration components under one token and independent drift."""

import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
import json
import multiprocessing
from pathlib import Path
from statistics import median

import numpy as np
import torch
from torch.nn import functional as F

import run_p6r_drift_invariant_witness as reduced
from tools.provenance import record
from trackc_swap.calibdisc import auc
from trackc_swap.monitor_forecast import SEEDS, sha

scheduled, timing, calibration, recurrent, paired = reduced.scheduled, reduced.timing, reduced.calibration, reduced.recurrent, reduced.paired
prior = scheduled.prior
OUT = Path("p6s_two_channel_observer/audit")
SOURCE = reduced.OUT / "raw.json"
SOURCES = ("../docs/P6S_TWO_CHANNEL_OBSERVER_PROTOCOL.md", "run_p6s_two_channel_observer.py",
           "test_p6s_two_channel_observer.py", str(SOURCE), *reduced.SOURCES)
ARMS = ("CALIBRATED", "MAX_ERROR", "ALWAYS_WAIT", "HINDSIGHT", "UNCALIBRATED", "CANCEL", "ONE_REFERENCE", "TWO_REFERENCES")


def directions(seed, args):
    a, _ = calibration.axes_and_sensor(seed, args)
    basis, witness = args[2:4]
    gen = torch.Generator().manual_seed(seed + 85_310)
    h = torch.randn(24, generator=gen)
    q = F.normalize(h - a @ (a.T @ h), dim=0)
    a = torch.column_stack((a, q))
    registers = basis.T @ a[:, 2:]
    p, _ = torch.linalg.qr(witness - registers @ (registers.T @ witness))
    return a, p


def remove(state, axes):
    return state - (state @ axes) @ axes.T


def mechanisms(seed, group, stream, shifted):
    ports = timing.opportunity(seed, group, stream, shifted)
    other = timing.opportunity(seed, group, stream + 223, shifted)
    old_a, pulse_a, noise_a, _ = calibration.sensor(seed, group, stream)
    old_b, pulse_b, noise_b, _ = calibration.sensor(seed, group, stream + 223)
    initial = torch.column_stack((pulse_a[:, 1], pulse_b[:, 1])) - .5
    true = torch.column_stack((old_a, old_b)) + torch.from_numpy(np.column_stack((ports["jump"], other["jump"])))
    true = true.clamp(-.85, .85)
    final = true + torch.from_numpy(np.column_stack((ports["pulse_noise"][:, 1], other["pulse_noise"][:, 1])))
    lesion = torch.from_numpy(np.column_stack((ports["lesion"], other["lesion"])))
    predict_noise = torch.column_stack((noise_a[:, 0], noise_b[:, 0]))
    observed_noise = torch.column_stack((noise_a[:, 1], noise_b[:, 1]))
    return ports, initial, true, final, lesion, predict_noise, observed_noise


@torch.no_grad()
def prepare(seed, tape, args, axes, stream, shifted):
    inputs, model, basis, _, _, _ = args
    _, _, _, stats, params = inputs
    x, _, _ = paired.previous.acquired.data(tape["history_audit"], stats, params)
    group = tape["batch"]
    permissions = paired.previous.reserve.tape_permissions(seed, tape)
    early = permissions[:, 0]
    m = model.carrier
    h = x.new_zeros((len(x), 24))
    for j in range(3):
        h = m.controller.cell(x[:, j], h)
    first = paired.contacts.contacts(m.logits(m.first, h, early, torch.zeros_like(early)), early)
    h = m.controller.cell(x[:, 3], paired.previous.acquired.wear(h, first, 4))
    ports, initial, true, fresh, lesion, forecast_noise, local_noise = mechanisms(seed, group, stream, shifted)
    store = axes[:, 2:]
    h = remove(h, store) + initial @ store.T
    h = calibration.route_wear(h, recurrent.payload(first), axes, 4)
    estimates = h @ store
    expected, observed = estimates + forecast_noise, estimates * ~lesion + local_noise
    physical = []
    for j in range(3):
        decision = observed.clone()
        if j < 2:
            decision[:, j] = expected[:, j]
        packed = remove(h, store) + decision @ store.T
        for step in (4, 5):
            if step == 5:
                packed = calibration.route_wear(packed, first, axes, 4)
            hidden = m.controller.cell(x[:, step], remove(packed, store))
            packed = scheduled.live.live.dual.retain_pair(packed, hidden, axes)
        middle = calibration.route_wear(packed, first, axes, 4)
        possible = permissions[:, 1] & ~first.bool()
        last = paired.contacts.contacts(m.logits(m.second, remove(middle, store), possible, early), possible)
        payloads = {n: last * (last.cumsum(dim=1) <= n) for n in (2, 4)}
        late_frame = basis.T @ axes
        if not torch.all(first.sum(1) == 6) or not all(torch.all(v.sum(1) == n) for n, v in payloads.items()):
            raise ValueError("A timing option violated physical capacity")
        four = calibration.route_wear(middle @ basis, payloads[4], late_frame, 16)
        ref_four = calibration.route_wear(middle @ basis, payloads[4], late_frame[:, :2], 16)
        two = calibration.route_wear(middle @ basis, payloads[2], late_frame[:, :2], 16)
        registers = late_frame[:, 2:]
        retained = four @ registers
        if j == 2:
            retained = torch.where(torch.from_numpy(ports["open"])[:, None], fresh, retained)
        physical.append((remove(four, registers), remove(two, registers), retained, remove(ref_four, registers)))
    evidence = np.column_stack(tuple(timing.covariates(expected[:, i].numpy(), observed[:, i].numpy()) for i in range(2)))
    return {"physical": physical, "evidence": evidence, "hint": ports["hint"], "open": ports["open"], "true": true,
            "error": torch.stack([(r - true).square().mean(dim=1) for _, _, r, _ in physical], dim=1).numpy()}


def train_policy(cases):
    x, h, opened, losses = (np.concatenate([v[k] for v in cases]) for k in ("evidence", "hint", "open", "error"))
    access = paired.previous.witness.fit_logistic(h[:, None], opened.astype(float))
    return access, prior.fit(x[~opened], losses[~opened]), prior.fit(x[opened], losses[opened])


def apply_policy(state, models):
    access, closed, opened = models
    x, hint = state["evidence"], state["hint"]
    probability = paired.previous.witness.predict(hint[:, None], access)

    def value(model):
        return ((prior.features(x) - model["center"]) / model["scale"]) @ model["weights"] + model["mean"]

    cost = (1. - probability[:, None]) * value(closed) + probability[:, None] * value(opened)
    return cost.argmin(axis=1)


@torch.no_grad()
def readouts(seed, tape, args, axes, p, state, trained, stream):
    inputs, model, basis, _, _, _ = args
    kind = paired.previous.events_for(seed, tape["batch"], stream + 1)
    ref = paired.previous.events_for(seed, tape["batch"], stream + 2)["witness_noise"]
    jitter = torch.from_numpy(kind["jitter"])
    noise = torch.from_numpy(kind["witness_noise"])
    true = state["true"]
    individual = state["physical"]
    action = {"CALIBRATED": apply_policy(state, trained), "MAX_ERROR": state["evidence"][:, [0, 4]].argmax(axis=1),
              "ALWAYS_WAIT": np.full(len(true), 2), "HINDSIGHT": state["error"].argmin(axis=1)}
    idx = np.arange(len(true))

    def get(choice):
        return tuple(torch.stack([r[i] for r in individual], dim=1)[idx, choice] for i in range(4))

    focal, small, _, ref_four = get(action["CALIBRATED"])
    expected_ref = true + torch.from_numpy(ref)
    target = reduced.legacy.legacy(focal + jitter, tape, model, basis, inputs).numpy()
    donor = (focal + jitter).numpy()
    out = {}
    for a, indices in action.items():
        n, _, estimate, _ = get(indices)
        raw = n @ p + true + noise
        out[a] = (n, raw - estimate, p)
    raw = focal @ p + true + noise
    canceled, summed = reduced.invariant(raw, p)
    out |= {"UNCALIBRATED": (focal, raw, p), "CANCEL": (focal, canceled, summed),
            "REFERENCE_0": (ref_four, ref_four @ p[:, :1] + true[:, :1] + noise[:, :1] - expected_ref[:, :1], p[:, :1]),
            "REFERENCE_1": (ref_four, ref_four @ p[:, 1:] + true[:, 1:] + noise[:, 1:] - expected_ref[:, 1:], p[:, 1:]),
            "TWO_REFERENCES": (small, small @ p + true + noise - expected_ref, p)}
    scored = {}
    for k, (n, expected, q) in out.items():
        observed = recurrent.fault(n, kind, idx, donor)
        res = expected - observed @ q
        repaired = observed + res @ q.T
        if not torch.allclose(repaired @ q, expected, atol=2e-6, rtol=0.):
            raise ValueError("Correction did not reinstate its chosen projections")
        answers = model(repaired, repaired.new_zeros((len(repaired), 2)))[0].numpy()
        h = reduced.legacy.legacy(repaired, tape, model, basis, inputs).numpy()
        y = (answers[idx, tape["query"]] > 0.) != tape["target"]
        old = paired.previous.repair.losses(target, h, tape["clear"]).mean(axis=1)
        scored[k] = {"features": res.abs().numpy(), "query": y, "legacy": old, "joint": (y + old) / 2}
    return scored, kind["type"], action


def fit(seed, train, args, axes, p):
    cs = [prepare(seed, train, args, axes, 30_100 + 5 * i, False) for i in range(8)]
    prediction = train_policy(cs)
    draws = [readouts(seed, train, args, axes, p, c, prediction, 30_100 + 5 * i) for i, c in enumerate(cs[:4])]
    reference = min(("REFERENCE_0", "REFERENCE_1"), key=lambda k: np.mean([d[k]["joint"].mean() for d, _, _ in draws]))
    y = np.concatenate([f != 0 for _, f, _ in draws])
    logistic = paired.previous.witness.fit_logistic
    detectors = {k: logistic(np.concatenate([v[k]["features"] for v, _, _ in draws]), y)
                 for k in draws[0][0] if not k.startswith("REFERENCE_") or k == reference}
    return prediction, detectors, reference


def score(cases, state, kind, actions, detectors, reference):
    values, archive = {}, {"truth": kind}
    for a in ARMS:
        k = reference if a == "ONE_REFERENCE" else a
        data = cases[k]
        f = paired.previous.witness.predict(data["features"], detectors[k])
        values[a] = {c: float(data[c].mean()) for c in ("query", "legacy", "joint")}
        values[a]["auc"] = [auc(f[kind == i], f[kind == 0]) for i in (1, 2)]
        if a in actions:
            values[a]["mse"] = float(state["error"][np.arange(len(f)), actions[a]].mean())
            archive[f"{a}_action"] = actions[a]
        archive[f"{a}_scores"] = f
        archive[f"{a}_query"] = data["query"]
        archive[f"{a}_legacy"] = data["legacy"]
    cal = values["CALIBRATED"]
    m = min(values[a]["mse"] for a in ("MAX_ERROR", "ALWAYS_WAIT")) - cal["mse"]
    other = [values[a] for a in ("UNCALIBRATED", "CANCEL")]
    monitoring = min(min(np.subtract(cal["auc"], z["auc"])) for z in other)
    performance = min(z["joint"] - cal["joint"] for z in other)
    return {"mse_gate": bool(m >= .004), "readout_gate": bool(monitoring >= .03 and performance >= .003),
            "mse_gain": float(m), "detector_gain": float(monitoring), "joint_gain": float(performance), "arms": values}, archive


def source_rows():
    audit = json.loads(SOURCE.read_text(encoding="utf-8"))["runs"]
    if tuple(r["seed"] for r in audit) != SEEDS:
        raise ValueError("P6r archive incomplete")
    return reduced.sources()


def job(row, directory=None):
    torch.set_num_threads(1)
    world, (_, (development, (_, source))) = row
    seed = world["seed"]
    args, lineage = recurrent.references(seed, source)
    if lineage != world["lineage"]:
        raise ValueError("Observer lineage differs")
    read = scheduled.live.live.continued.read_file
    train = read(development["traces"]["HEALTHY"])
    a, p = directions(seed, args)
    policies, detectors, reference = fit(seed, train, args, a, p)
    results, saved = {}, {"axes": a.numpy(), "witness": p.numpy()}
    for c, shifted, stream in (("MATCHED", False, 30_300), ("SHIFTED", True, 30_400)):
        tape = read(world["traces"][f"{c}_HEALTHY"])
        state = prepare(seed, tape, args, a, stream, shifted)
        cases, kind, action = readouts(seed, tape, args, a, p, state, policies, stream)
        results[c], outputs = score(cases, state, kind, action, detectors, reference)
        saved.update({f"{c}_{k}": v for k, v in outputs.items()})
    r = {"seed": seed, "lineage": lineage, "reference": reference, "result": results}
    if directory is not None:
        r["archive"] = scheduled.live.live.continued.save_file(directory, seed, "two_channel", saved)
        print(f"{seed}: shifted timing {results['SHIFTED']['mse_gate']}, shifted measurement {results['SHIFTED']['readout_gate']}", flush=True)
    return r, saved


def report(runs):
    n = len(runs)
    lines = ["# P6s observer upkeep under independent channel offsets", "", f"Audited {n} substrates.", ""]
    for c in ("MATCHED", "SHIFTED"):
        v = [r["result"][c] for r in runs]
        lines += [f"## {c}", "", f"Timing gate {sum(x['mse_gate'] for x in v)}/{n}. "
                  f"Readout gate {sum(x['readout_gate'] for x in v)}/{n}.", "",
                  "| Arm | Calibration MSE | Overwrite / erasure AUROC | Query error | Legacy mismatch | Joint error |",
                  "| --- | ---: | ---: | ---: | ---: | ---: |"]
        for a in ARMS:
            r = [t["arms"][a] for t in v]
            mse = f"{median(x['mse'] for x in r):.5f}" if "mse" in r[0] else "—"
            au = " / ".join(f"{median(x['auc'][i] for x in r):.4f}" for i in (0, 1))
            rest = " | ".join(f"{median(x[w] for x in r):.3%}" for w in ("query", "legacy", "joint"))
            lines.append(f"| {a} | {mse} | {au} | {rest} |")
        lines.append("")
    return "\n".join(lines)


def verify():
    raw = json.loads((OUT / "raw.json").read_text(encoding="utf-8"))
    if any(sha(p) != h for p, h in (raw["sources"] | raw["provenance"]["modules_sha256"]).items()):
        raise ValueError("Source hash mismatch")
    for row, r in zip(source_rows(), raw["runs"], strict=True):
        computed, archive = job(row)
        old = scheduled.live.live.continued.read_file(r["archive"])
        if (computed != {k: v for k, v in r.items() if k != "archive"}
                or any(not np.array_equal(v, old[k]) for k, v in archive.items())):
            raise ValueError("Independent drift or retained calibration replay differs")
    if (OUT / "REPORT.md").read_text(encoding="utf-8") != report(raw["runs"]):
        raise ValueError("Report differs")
    print("Replayed both independent offsets, acquired upkeep, and reference controls")


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument("--verify", action="store_true")
    if parser.parse_args().verify:
        verify()
        return
    provenance = record("run_p6s_two_channel_observer")
    if not provenance["tracked_tree_clean"]:
        raise SystemExit("Commit the two-channel design before the audit")
    directory = OUT / "artifacts"
    directory.mkdir(parents=True, exist_ok=False)
    raw = {"provenance": provenance, "sources": {p: sha(p) for p in SOURCES}, "runs": []}
    with ProcessPoolExecutor(max_workers=4, mp_context=multiprocessing.get_context("spawn")) as pool:
        for f in as_completed(pool.submit(job, row, str(directory)) for row in source_rows()):
            raw["runs"].append(f.result()[0])
    raw["runs"].sort(key=lambda r: r["seed"])
    (OUT / "raw.json").write_bytes((json.dumps(raw, indent=2) + "\n").encode())
    (OUT / "REPORT.md").write_bytes(report(raw["runs"]).encode())
    print(report(raw["runs"]))


if __name__ == "__main__":
    main()
