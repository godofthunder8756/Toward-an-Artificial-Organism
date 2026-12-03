"""Repair the internal calibration of a later witness in the maintained carrier."""

import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
import json
import multiprocessing
from pathlib import Path
from statistics import median

import numpy as np
import torch
from torch.nn import functional as F

import run_p6m_persistent_wear_evidence as drift
from tools.provenance import record
from trackc_swap.calibdisc import auc
from trackc_swap.monitor_forecast import SEEDS, sha

routing, live, recurrent, paired = drift.routing, drift.live, drift.recurrent, drift.paired
OUT = Path("p6n_repairable_monitor_calibration/discovery")
SOURCE = drift.OUT / "raw.json"
SOURCES = ("../docs/P6N_REPAIRABLE_MONITOR_CALIBRATION_PROTOCOL.md", "run_p6n_repairable_monitor_calibration.py",
           "test_p6n_repairable_monitor_calibration.py", str(SOURCE), *drift.SOURCES)
ARMS = ("OWN", "YOKE", "OWN_CROSS", "YOKE_CROSS", "ZERO")


def route_wear(z, mask, axes, ticks):
    installed = torch.argsort(mask, dim=1, descending=True, stable=True)[:, :axes.shape[1]]
    fixed = torch.zeros_like(z)
    normals = []
    for j, target in enumerate(installed.T):
        pole = torch.zeros_like(z).scatter_(1, target[:, None], 1.)
        v = axes[:, j].expand_as(z)
        for normal in normals:
            v = live.dual.powered.reflect(v, normal)
        normals.append(F.normalize((v - pole) * (1. - fixed), dim=1))
        fixed = fixed + pole
    for normal in normals:
        z = live.dual.powered.reflect(z, normal)
    z = paired.previous.acquired.wear(z, mask, ticks)
    for normal in reversed(normals):
        z = live.dual.powered.reflect(z, normal)
    return z


def remove(state, axis):
    return state - (state @ axis)[:, None] * axis


def sensor(seed, group, stream):
    n = len(group)
    beta, pulse, noise, lesion = np.empty(n, np.float32), np.empty((n, 3), np.float32), np.empty((n, 2), np.float32), np.empty(n, bool)
    for b in np.unique(group):
        ids = np.flatnonzero(group == b)
        rng = np.random.default_rng(np.random.SeedSequence([seed, int(b), stream]))
        beta[ids] = rng.uniform(-.65, .65, len(ids))
        pulse[ids] = beta[ids, None] + rng.normal(0., .035, (len(ids), 3)) + [-1., .5, 1.]
        noise[ids] = rng.normal(0., .015, (len(ids), 2))
        lesion[ids] = rng.random(len(ids)) < .5
    return tuple(torch.from_numpy(x) for x in (beta, pulse, noise, lesion))


def calibration_fit(beta, pulses):
    x, y = pulses.numpy().astype(np.float64), beta.numpy()
    center = x.mean(0)
    xx = x - center
    w = np.linalg.solve(xx.T @ xx / len(x) + np.eye(3) * .005, xx.T @ (y - y.mean()) / len(x))
    return (torch.from_numpy(center.astype(np.float32)), torch.from_numpy(w.astype(np.float32)),
            torch.tensor(float(y.mean()), dtype=torch.float32))


def replay_calibration(raw, cal):
    return raw - cal[:, None] * raw.new_tensor([1., -1.])


def axes_and_sensor(seed, args):
    _, model, basis, inherited, _, _ = args
    cue = model.directions
    rng = torch.Generator().manual_seed(seed + 85262)
    random = torch.randn(24, generator=rng)
    g = F.normalize(random - cue @ (cue.T @ random), dim=0)
    axes = torch.column_stack((cue, g))
    late_g = basis.T @ g
    p, _ = torch.linalg.qr(inherited - late_g[:, None] * (late_g @ inherited))
    return axes, p


@torch.no_grad()
def prefix(seed, tape, args, axes, pulse_fit, stream):
    inputs, model, _, _, _, _ = args
    _, _, _, stats, params = inputs
    x, _, _ = paired.previous.acquired.data(tape["history_audit"], stats, params)
    group = tape["batch"]
    permits = paired.previous.reserve.tape_permissions(seed, tape)
    early = permits[:, 0]
    m = model.carrier
    h = x.new_zeros((len(x), 24))
    for j in range(3):
        h = m.controller.cell(x[:, j], h)
    first = paired.contacts.contacts(m.logits(m.first, h, early, torch.zeros_like(early)), early)
    h = m.controller.cell(x[:, 3], paired.previous.acquired.wear(h, first, 4))
    beta, pulses, noise, lesion = sensor(seed, group, stream)
    center, weight, bias = pulse_fit
    measured = (pulses - center) @ weight + bias
    plain = (pulses - pulses.new_tensor([-1., .5, 1.])).mean(dim=1)
    g = axes[:, 2]
    packed = remove(h, g) + measured[:, None] * g
    nominal = route_wear(packed, recurrent.payload(first), axes, 4)
    true_g = nominal @ g
    r = true_g + noise[:, 0]
    current = true_g * ~lesion + noise[:, 1]
    return beta, measured, plain, lesion, x, permits, first, nominal, r, current


@torch.no_grad()
def final_carrier(x, permits, first, early, args, axes):
    _, model, basis, _, _, _ = args
    m = model.carrier
    g = axes[:, 2]
    h = early
    for j in (4, 5):
        if j == 5:
            h = route_wear(h, first, axes, 4)
        hidden = m.controller.cell(x[:, j], remove(h, g))
        h = live.dual.retain_pair(h, hidden, axes)
    middle = route_wear(h, first, axes, 4)
    available = permits[:, 1] & ~first.bool()
    late = paired.contacts.contacts(m.logits(m.second, remove(middle, g), available, permits[:, 0]), available)
    final = route_wear(middle @ basis, recurrent.payload(late), basis.T @ axes, 16)
    return remove(final, basis.T @ g), final @ (basis.T @ g), late


@torch.no_grad()
def assemble(seed, tape, args, axes, p, pulse_fit, cutoff, stream):
    beta, learned, plain, _, x, permits, first, nominal, expected, actual = prefix(seed, tape, args, axes, pulse_fit, stream)
    g = axes[:, 2]
    blank = remove(nominal, g)
    local = (expected - actual).abs() > cutoff
    group = tape["batch"]
    yoked_np = routing.shuffled(seed, group, local.numpy())
    yoked = torch.from_numpy(yoked_np)
    early = {k: blank + torch.where(spend, expected, actual)[:, None] * g for k, spend in (("OWN", local), ("YOKE", yoked))}
    circuit = {k: final_carrier(x, permits, first, h, args, axes) for k, h in early.items()}
    ev = paired.previous.events_for(seed, group, stream + 1)
    jitter = torch.from_numpy(ev["jitter"])
    noise = torch.from_numpy(ev["witness_noise"])
    donor = (circuit["OWN"][0] + jitter).numpy()
    seen, valid = {}, True
    for k, other in (("OWN", "YOKE"), ("YOKE", "OWN")):
        z, cal, late = circuit[k]
        raw = z @ p + beta[:, None] * z.new_tensor([1., -1.]) + noise
        altered = recurrent.fault(z, ev, np.arange(len(z)), donor)
        fields = {"raw": raw, "current": altered, "nominal": z + jitter}
        seen[k] = fields | {"calibration": cal}
        seen[k + "_CROSS"] = fields | {"calibration": circuit[other][1]}
        if k == "OWN":
            seen["ZERO"] = fields | {"calibration": torch.zeros_like(cal)}
        valid &= bool(torch.all(first.sum(1) * 16 == 96) and torch.all(late.sum(1) * 16 == 96)
                      and not (late.bool() & (~permits[:, 1] | first.bool())).any()
                      and np.array_equal(np.bincount(group, weights=local.numpy()), np.bincount(group, weights=yoked_np)))
    return seen, beta, learned, plain, ev["type"], bool(valid)


def discrepancy(t, p):
    return (replay_calibration(t["raw"], t["calibration"]) - t["current"] @ p).abs().numpy()


def fit(seed, train, args, axes, p):
    beta, pulses, *_ = sensor(seed, train["batch"], 27_100)
    calibrated = calibration_fit(beta, pulses)
    _, _, _, lesion, *_, expected, actual = prefix(seed, train, args, axes, calibrated, 27_100)
    cutoff = float(np.quantile((expected - actual).abs().numpy()[~lesion.numpy()], .8))
    trials, *_rest, f, valid = assemble(seed, train, args, axes, p, calibrated, cutoff, 27_100)
    if not valid:
        raise ValueError("Development work parity failed")
    t = trials["OWN"]
    labels = (f != 0).astype(np.int8)
    logist = paired.previous.witness.fit_logistic
    return calibrated, cutoff, logist(discrepancy(t, p), labels), logist(t["current"].numpy(), labels)


def gates(scores):
    own, yoke = (scores[k] for k in ("OWN", "YOKE"))
    raw = np.subtract(own["auc"], yoke["auc"])
    mediated = (np.subtract(own["auc"], scores["OWN_CROSS"]["auc"])
                + np.subtract(scores["YOKE_CROSS"]["auc"], yoke["auc"])) / 2
    recover = yoke["cal_mse"] - own["cal_mse"] >= .02
    return {"cal_recovery": bool(recover), "component": bool(recover and np.mean(raw) >= .03 and min(raw) > 0.
                                                               and np.mean(mediated) >= .025),
            "repair_recovery": bool(own["damage_recovered"] - yoke["damage_recovered"] >= .05),
            "auc_gain": raw.tolist(), "crossed_gain": mediated.tolist()}


@torch.no_grad()
def evaluate(seed, tape, args, axes, p, trained):
    calibration, cutoff, fit_own, fit_blind = trained
    arms, beta, learned, plain, kind, valid = assemble(seed, tape, args, axes, p, calibration, cutoff, 27_200)
    model, query = args[1], tape["query"]
    target = tape["target"]
    scores, archive = {}, {}
    take = kind != 0

    def assess(r):
        return [auc(r[kind == k], r[~take]) for k in (1, 2)]

    for k in ARMS:
        t = arms[k]
        current = t["current"]
        residual = replay_calibration(t["raw"], t["calibration"]) - current @ p
        r = paired.previous.witness.predict(residual.abs().numpy(), fit_own)
        repaired = current + residual @ p.T
        pre = model(current, residual.abs())[0][torch.arange(len(query)), query].numpy() > 0.
        post = model(repaired, (replay_calibration(t["raw"], t["calibration"]) - repaired @ p).abs())[0]
        post = post[torch.arange(len(query)), query].numpy() > 0.
        denom = (t["nominal"][take] - current[take]).square().sum()
        after = (t["nominal"][take] - repaired[take]).square().sum()
        scores[k] = {"auc": assess(r), "cal_mse": float((t["calibration"] - beta).square().mean()),
                     "damage_recovered": float(1. - after / denom),
                     "query_gain": float((pre != target).mean() - (post != target).mean())}
        archive.update({f"{k}_{j}": v.numpy() for j, v in t.items()})
        archive[f"{k}_score"] = r
    for k in ("OWN", "YOKE"):
        valid &= all(torch.equal(arms[k][j], arms[k + "_CROSS"][j]) for j in ("current", "raw", "nominal"))
    blind = paired.previous.witness.predict(arms["OWN"]["current"].numpy(), fit_blind)
    estimate = [float((v - beta).square().mean()) for v in (learned, plain)]
    return {"valid": bool(valid), "scores": scores, "blind": assess(blind), "pulse_mse_learned_plain": estimate,
            **gates(scores)}, archive | {"beta": beta.numpy(), "kind": kind}


def source_rows():
    r = json.loads(SOURCE.read_text(encoding="utf-8"))["runs"]
    if tuple(x["seed"] for x in r) != SEEDS:
        raise ValueError("P6m archive incomplete")
    return drift.source_rows()


def job(row, directory=None):
    torch.set_num_threads(1)
    test, (world, (_, source)) = row
    seed = test["seed"]
    args, lineage = recurrent.references(seed, source)
    read = live.continued.read_file
    if lineage != test["lineage"] or lineage != world["lineage"]:
        raise ValueError("Carrier lineage differs")
    axes, p = axes_and_sensor(seed, args)
    trained = fit(seed, read(world["traces"]["HEALTHY"]), args, axes, p)
    result, logs = evaluate(seed, read(test["traces"]["HEALTHY"]), args, axes, p, trained)
    logs |= {"axes": axes.numpy(), "witness": p.numpy(), "cutoff": np.array(trained[1])}
    for key, f in (("WITNESS", trained[2]), ("BLIND", trained[3])):
        logs.update({f"{key}_{k}": v for k, v in f.items()})
    output = {"seed": seed, "lineage": lineage, "valid": result["valid"], "result": result}
    if directory is not None:
        output["archive"] = live.continued.save_file(directory, seed, "calibration", logs)
        print(f"{seed}: calibration {result['cal_recovery']}, crossed observer {result['component']}", flush=True)
    return output, logs


def report(runs):
    r = [x["result"] for x in runs]
    n = len(r)
    valid = tuple(x["seed"] for x in runs) == SEEDS and all(v["valid"] for v in runs)
    lines = ["# P6n repairable observer calibration", "", f"Complete and valid {valid}.",
             f"Calibration recovery {sum(v['cal_recovery'] for v in r)}/{n}. "
             f"Observer gate {sum(v['component'] for v in r)}/{n}. "
             f"Late carrier repair improvement {sum(v['repair_recovery'] for v in r)}/{n}.", "",
             "| Arm | Calibration MSE | Overwrite / erasure AUROC | Carrier error recovered | Query gain |",
             "| --- | ---: | ---: | ---: | ---: |"]
    for k in ARMS:
        a = [x["scores"][k] for x in r]
        au = " / ".join(f"{median(v['auc'][i] for v in a):.4f}" for i in (0, 1))
        lines.append(f"| {k} | {median(v['cal_mse'] for v in a):.5f} | {au} | "
                     f"{median(v['damage_recovered'] for v in a):+.2%} | {median(v['query_gain'] for v in a):+.2%} |")
    for key in ("blind", "auc_gain", "crossed_gain", "pulse_mse_learned_plain"):
        v = " / ".join(f"{median(x[key][i] for x in r):.5f}" for i in (0, 1))
        lines.append(f"{key.replace('_', ' ').capitalize()} {v}.")
    return "\n".join(lines) + "\n"


def verify():
    raw = json.loads((OUT / "raw.json").read_text(encoding="utf-8"))
    if any(sha(p) != h for p, h in (raw["sources"] | raw["provenance"]["modules_sha256"]).items()):
        raise ValueError("Source hash mismatch")
    for source, r in zip(source_rows(), raw["runs"], strict=True):
        result, vals = job(source)
        recorded = live.continued.read_file(r["archive"])
        if result != {k: v for k, v in r.items() if k != "archive"} or any(
                not np.array_equal(v, recorded[k]) for k, v in vals.items()):
            raise ValueError("Calibration or crossed observer differs")
    if (OUT / "REPORT.md").read_text(encoding="utf-8") != report(raw["runs"]):
        raise ValueError("Report differs")
    print("Replayed calibration, both maintenance stages, and fixed-data observer interventions")


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument("--verify", action="store_true")
    if parser.parse_args().verify:
        verify()
        return
    provenance = record("run_p6n_repairable_monitor_calibration")
    if not provenance["tracked_tree_clean"]:
        raise SystemExit("Commit design before audit")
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
