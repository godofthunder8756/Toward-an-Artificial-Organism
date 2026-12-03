"""Test a sensor invariant and two local-reference alternatives at equal contact work."""

import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
import json
import multiprocessing
from pathlib import Path
from statistics import median

import numpy as np
import torch

import run_p6q_live_calibration_scheduling as scheduled
import run_p6i_guarded_witness_repair as legacy
from tools.provenance import record
from trackc_swap.calibdisc import auc
from trackc_swap.monitor_forecast import SEEDS, sha

timing, calibration, recurrent, paired = scheduled.timing, scheduled.calibration, scheduled.recurrent, scheduled.paired
OUT = Path("p6r_drift_invariant_witness/audit")
SOURCE = scheduled.OUT / "raw.json"
SOURCES = ("../docs/P6R_DRIFT_INVARIANT_WITNESS_PROTOCOL.md", "run_p6r_drift_invariant_witness.py",
           "test_p6r_drift_invariant_witness.py", str(SOURCE), *scheduled.SOURCES, *legacy.SOURCES)
MODES = ("CALIBRATED", "CANCEL", "REFERENCE", "EXTRA_REFERENCE")


def invariant(raw, p):
    keep = raw.new_tensor([[1.], [1.]]) / 2 ** .5
    return raw @ keep, p @ keep


@torch.no_grad()
def carriers(tape, x, permission, first, state, args, axes):
    _, model, basis, _, _, _ = args
    g = axes[:, 2]
    m = model.carrier
    for j in (4, 5):
        if j == 5:
            state = calibration.route_wear(state, first, axes, 4)
        read = m.controller.cell(x[:, j], calibration.remove(state, g))
        state = scheduled.live.live.dual.retain_pair(state, read, axes)
    middle = calibration.route_wear(state, first, axes, 4)
    possible = permission[:, 1] & ~first.bool()
    installed = paired.contacts.contacts(m.logits(m.second, calibration.remove(middle, g), possible, permission[:, 0]),
                                         possible)
    a = basis.T @ axes
    native = middle @ basis
    g_late = a[:, 2]
    capacity = {k: installed * (installed.cumsum(dim=1) <= k) for k in (3, 4)}
    assert all(torch.all(mask.sum(1) + (6 - k) == 6) for k, mask in capacity.items()), tape["batch"][0]
    outputs = {k: calibration.route_wear(native, mask, a, 16) for k, mask in capacity.items()}
    return {k: calibration.remove(z, g_late) for k, z in outputs.items()}, outputs[4] @ g_late


@torch.no_grad()
def cases(seed, tape, config, models, stream, changed=False):
    args, axes, p, trained, _ = config
    inputs, model, basis, _, _, _ = args
    pulse_fit = trained[0]
    group = tape["batch"]
    old, _, _, _, x, permission, first, early, expected, _ = calibration.prefix(seed, tape, args, axes, pulse_fit, stream)
    s = timing.opportunity(seed, group, stream, changed)
    n = len(group)
    noise = calibration.sensor(seed, group, stream)[2]
    g = axes[:, 2]
    observed = (early @ g) * torch.from_numpy(~s["lesion"]) + noise[:, 1]
    evidence = timing.covariates(expected.numpy(), observed.numpy())
    spent = timing.factored(evidence, s["hint"], models)
    packed = calibration.remove(early, g) + torch.where(torch.from_numpy(spent), expected, observed)[:, None] * g
    nominal, cal = carriers(tape, x, permission, first, packed, args, axes)
    current_offset = (old + torch.from_numpy(s["jump"])).clamp(-.85, .85)
    reference = current_offset[:, None] + current_offset.new_tensor([-1., .5, 1.]) + torch.from_numpy(s["pulse_noise"])
    center, slope, bias = pulse_fit
    fresh = (reference - center) @ slope + bias
    internal = torch.where(torch.from_numpy(~spent & s["open"]), fresh, cal)
    ev = paired.previous.events_for(seed, group, stream + 1)
    ref_noise = paired.previous.events_for(seed, group, stream + 2)["witness_noise"][:, 0]
    jitter = torch.from_numpy(ev["jitter"])
    sensor_noise = torch.from_numpy(ev["witness_noise"])
    offset_signal = current_offset + torch.from_numpy(ref_noise)
    expected_raw = {k: z @ p + current_offset[:, None] * z.new_tensor([1., -1.]) + sensor_noise for k, z in nominal.items()}
    seen = {k: recurrent.fault(z, ev, np.arange(n), (z + jitter).numpy()) for k, z in nominal.items()}
    invariant_measure, invariant_axis = invariant(expected_raw[4], p)
    measurements = {
        "CALIBRATED": (4, calibration.replay_calibration(expected_raw[4], internal), p),
        "CANCEL": (4, invariant_measure, invariant_axis),
        "REFERENCE_0": (4, expected_raw[4][:, :1] - offset_signal[:, None], p[:, :1]),
        "REFERENCE_1": (4, expected_raw[4][:, 1:] + offset_signal[:, None], p[:, 1:]),
        "EXTRA_REFERENCE": (3, calibration.replay_calibration(expected_raw[3], offset_signal), p),
    }
    target = legacy.legacy(nominal[4] + jitter, tape, model, basis, inputs).numpy()
    row, query = np.arange(n), tape["query"]
    kind = ev["type"]
    result = {}
    for a, (k, witness, q) in measurements.items():
        z = seen[k]
        residual = witness - z @ q
        after = z + residual @ q.T
        if not torch.allclose(after @ q, witness, atol=2e-6, rtol=0.):
            raise ValueError("A paid repair did not restore its observation")
        # The old world reader receives the corrected data, with no residual
        # channel from one design favored over another when reporting.
        y = model(after, after.new_zeros((n, 2)))[0].numpy()
        y = y[row, query] > 0.
        h = legacy.legacy(after, tape, model, basis, inputs).numpy()
        loss = paired.previous.repair.losses(target, h, tape["clear"]).mean(axis=1)
        question = y != tape["target"]
        result[a] = {"features": residual.abs().numpy(), "query": question, "legacy": loss,
                     "combined": (question + loss) / 2}
    return result, kind


def fit_detector(seed, tape, config, models):
    v = [cases(seed, tape, config, models, 29_100 + 3 * k) for k in range(4)]
    label = np.concatenate([kind != 0 for _, kind in v])
    allocation = min(("REFERENCE_0", "REFERENCE_1"),
                     key=lambda k: np.concatenate([a[k]["combined"] for a, _ in v]).mean())
    m = {k: paired.previous.witness.fit_logistic(np.concatenate([a[k]["features"] for a, _ in v]), label)
         for k in ("CALIBRATED", "CANCEL", allocation, "EXTRA_REFERENCE")}
    return allocation, m


def gates(values):
    c, d = (values[k] for k in ("CALIBRATED", "CANCEL"))
    acuity = np.subtract(c["auc"], d["auc"])
    difference = d["combined"] - c["combined"]
    return {"superior": bool(min(acuity) >= .03 and difference >= .003),
            "equivalent": bool(max(acuity) <= .02 and difference <= .001),
            "auc_delta": acuity.tolist(), "relative_error": float(difference)}


def score(items, kind, reference, fit):
    out, details = {}, {}
    for a in MODES:
        k = reference if a == "REFERENCE" else a
        summary = items[k]
        f = paired.previous.witness.predict(summary["features"], fit[k])
        ax = [auc(f[kind == j], f[kind == 0]) for j in (1, 2)]
        out[a] = {"auc": ax, **{col: float(summary[col].mean()) for col in ("query", "legacy", "combined")}}
        details.update({f"{a}_{col}": val for col, val in summary.items()})
        details[f"{a}_score"] = f
    return {"arms": out, **gates(out)}, details


def sources():
    rows = json.loads(SOURCE.read_text(encoding="utf-8"))["runs"]
    if tuple(r["seed"] for r in rows) != SEEDS or not all(r["valid"] for r in rows):
        raise ValueError("P6q archive incomplete")
    return list(zip(rows, scheduled.source_rows(), strict=True))


def job(data, directory=None):
    torch.set_num_threads(1)
    world, source = data
    seed = world["seed"]
    config, models, _, lineage = scheduled.references(source)
    if lineage != world["lineage"]:
        raise ValueError("Calibrated baseline lineage differs")
    train = scheduled.live.live.continued.read_file(source[1][0]["traces"]["HEALTHY"])
    reference, fit = fit_detector(seed, train, config, models)
    arms, archive = {}, {}
    for s, changed, tag in (("MATCHED", False, 29_300), ("SHIFTED", True, 29_400)):
        tape = scheduled.live.live.continued.read_file(world["traces"][f"{s}_HEALTHY"])
        found, kind = cases(seed, tape, config, models, tag, changed)
        arms[s], detail = score(found, kind, reference, fit)
        archive.update({f"{s}_{k}": v for k, v in detail.items()})
    archive.update({f"{a}::{k}": v for a, f in fit.items() for k, v in f.items()})
    out = {"seed": seed, "reference": reference, "lineage": lineage, "result": arms}
    if directory is not None:
        out["artifact"] = scheduled.live.live.continued.save_file(directory, seed, "drift", archive)
        print(f"{seed}: matched equivalence {arms['MATCHED']['equivalent']}, shifted equivalence {arms['SHIFTED']['equivalent']}", flush=True)
    return out, archive


def report(runs):
    n = len(runs)
    lines = ["# P6r drift-invariant observer", "", f"Audited {n} substrates.", ""]
    for k in ("MATCHED", "SHIFTED"):
        r = [x["result"][k] for x in runs]
        lines += [f"## {k}", "", f"Calibrated superiority {sum(x['superior'] for x in r)}/{n}. "
                  f"Invariant equivalence {sum(x['equivalent'] for x in r)}/{n}.",
                  "", "| Sensor | Overwrite / erasure AUROC | Query error | Legacy mismatch | Joint error |",
                  "| --- | ---: | ---: | ---: | ---: |"]
        for a in MODES:
            values = [x["arms"][a] for x in r]
            aucs = " / ".join(f"{median(x['auc'][j] for x in values):.4f}" for j in (0, 1))
            loss = " | ".join(f"{median(x[w] for x in values):.3%}" for w in ("query", "legacy", "combined"))
            lines.append(f"| {a} | {aucs} | {loss} |")
        lines.append("")
    return "\n".join(lines)


def verify():
    raw = json.loads((OUT / "raw.json").read_text(encoding="utf-8"))
    if any(sha(p) != h for p, h in (raw["sources"] | raw["provenance"]["modules_sha256"]).items()):
        raise ValueError("Source hash mismatch")
    for row, r in zip(sources(), raw["runs"], strict=True):
        computed, arrays = job(row)
        stored = scheduled.live.live.continued.read_file(r["artifact"])
        if computed != {k: v for k, v in r.items() if k != "artifact"} or any(
                not np.array_equal(v, stored[k]) for k, v in arrays.items()):
            raise ValueError("Measured invariance or repair differs")
    if (OUT / "REPORT.md").read_text(encoding="utf-8") != report(raw["runs"]):
        raise ValueError("Report differs")
    print("Replayed the same-sensor invariant, paid reference alternatives, and all readouts")


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument("--verify", action="store_true")
    if parser.parse_args().verify:
        verify()
        return
    prov = record("run_p6r_drift_invariant_witness")
    if not prov["tracked_tree_clean"]:
        raise SystemExit("Commit design or use the frozen inputs before evaluating")
    directory = OUT / "artifacts"
    directory.mkdir(parents=True, exist_ok=False)
    raw = {"provenance": prov, "sources": {p: sha(p) for p in SOURCES}, "runs": []}
    with ProcessPoolExecutor(max_workers=4, mp_context=multiprocessing.get_context("spawn")) as pool:
        for f in as_completed(pool.submit(job, source, str(directory)) for source in sources()):
            raw["runs"].append(f.result()[0])
    raw["runs"].sort(key=lambda x: x["seed"])
    (OUT / "raw.json").write_bytes((json.dumps(raw, indent=2) + "\n").encode())
    (OUT / "REPORT.md").write_bytes(report(raw["runs"]).encode())
    print(report(raw["runs"]))


if __name__ == "__main__":
    main()
