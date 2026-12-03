"""Choose the later witness before damage and cross its geometry between early histories."""

import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
import json
import multiprocessing
from pathlib import Path
from statistics import median

import numpy as np
import torch

import run_p6k_late_witness_capacity as bank
from tools.provenance import record
from trackc_swap.monitor_forecast import SEEDS, sha

recurrent, paired, live = bank.recurrent, bank.paired, bank.live
OUT = Path("p6l_prospective_witness_routing/discovery")
OFFSETS = range(4200, 4206)
SOURCE = bank.OUT / "raw.json"
SOURCES = ("../docs/P6L_PROSPECTIVE_WITNESS_ROUTING_PROTOCOL.md", "run_p6l_prospective_witness_routing.py",
           "test_p6l_prospective_witness_routing.py", str(SOURCE), *bank.SOURCES)
MODES = ("LEARNED", "STATIC", "SHUFFLE", "FROZEN")


@torch.no_grad()
def features(nominal, args, projections):
    _, model, basis, _, _, _ = args
    views = [torch.abs(nominal @ p) for p in projections.values()]
    world = model(nominal, nominal.new_zeros((len(nominal), 2)))[0].sigmoid()
    v = model.carrier.controller.head(nominal @ basis.T)
    return torch.column_stack((nominal, *views, (world - .5).abs(), (v[:, 1] - v[:, 0]).abs())).numpy()


@torch.no_grad()
def evaluate_routes(tape, nominal, source, args, projections, stream=20_000):
    inputs, model, basis, inherited, _, _ = args
    group = tape["batch"]
    seed = tape["seed"]
    event = paired.previous.events_for(seed, group, stream)
    noise = torch.from_numpy(event["witness_noise"])
    jitter = torch.from_numpy(event["jitter"])
    source = (source + jitter).numpy()
    observed = recurrent.fault(nominal, event, np.arange(len(group)), source)
    target = bank.guard.legacy(nominal + jitter, tape, model, basis, inputs).numpy()
    clear = tape["clear"]
    labels = tape["history_audit"][:, paired.QUERIES, 3].astype(bool)
    found, valid = {}, True
    if stream == 20_000:
        expected = nominal @ inherited + noise
        h = bank.guard.legacy(observed, tape, model, basis, inputs)
        original = model(observed, (expected - observed @ inherited).abs())[0]
        response = original.numpy()[np.arange(len(group)), tape["query"]] > 0.
        valid = (np.array_equal(response, tape["answer"] > .5) and np.array_equal(h[:, 0].numpy() > 0., tape["choice"])
                 and np.array_equal(observed.numpy(), tape["current"]))
    for name, p in projections.items():
        expected = nominal @ p + noise
        restored = observed + (expected - observed @ p) @ p.T
        valid &= bool(torch.allclose(restored @ p, expected, atol=2e-6, rtol=0.))
        h = bank.guard.legacy(restored, tape, model, basis, inputs).numpy()
        world = model(restored, (expected - restored @ p).abs())[0].numpy() > 0.
        legacy = paired.previous.repair.losses(target, h, clear)
        found[name] = np.column_stack((world != labels, legacy))
    return np.stack(tuple(found.values()), axis=1), bool(valid)


def fit(seed, old, args, projections, healthy):
    x, y = [], []
    donor = torch.from_numpy(healthy["nominal"])
    for tape in old:
        nominal = torch.from_numpy(tape["nominal"])
        tape = tape | {"seed": seed}
        outcomes = np.stack([evaluate_routes(tape, nominal, donor, args, projections, 20_101 + 101 * k)[0]
                             for k in range(8)])
        x.append(features(nominal, args, projections))
        y.append(outcomes.mean(axis=(0, 3)))
    return live.prior.fit(np.concatenate(x), np.concatenate(y))


def choose_geometry(tape, args, projections, rules):
    x = features(torch.from_numpy(tape["nominal"]), args, projections)
    return live.prior.route(x, rules)


def shuffled(seed, groups, route):
    out = np.empty_like(route)
    for b in np.unique(groups):
        rows = np.flatnonzero(groups == b)
        swap = live.prior.donors(seed, int(b) + 85160, len(rows))
        out[rows] = route[rows[swap]]
    return out


def take(query, error, route):
    row = np.arange(len(query))
    selected = error[row, route, :]
    return np.column_stack((selected[row, query], selected[:, 2:]))


def gates(values, route_flip, mediation_gain):
    control = [values[k] for k in ("STATIC", "SHUFFLE")]
    chosen = values["LEARNED"]
    gain = min(c["joint"] - chosen["joint"] for c in control)
    harm = max(chosen[k] - c[k] for k in ("query", "legacy") for c in control)
    return {"verdict": bool(gain >= .003 and harm <= .001),
            "chain": bool(route_flip >= .05 and mediation_gain >= .003),
            "gain_strongest": float(gain), "component_cost": float(harm)}


def compare(seed, args, projections, rules, traces):
    primary = traces["OWN"]
    group, query = primary["batch"], primary["query"]
    routes = {a: choose_geometry(traces[a], args, projections, rules) for a in ("OWN", "YOKE")}
    own, yoke = (routes[a] for a in ("OWN", "YOKE"))
    select = {"LEARNED": own, "STATIC": np.full_like(own, rules["fixed"]),
              "SHUFFLE": shuffled(seed, group, own), "FROZEN": np.zeros_like(own)}
    donor = torch.from_numpy(traces["HEALTHY"]["nominal"])
    arrays, valid = {}, True
    for a in ("OWN", "YOKE"):
        t = traces[a]
        arrays[a], ok = evaluate_routes(t | {"seed": seed}, torch.from_numpy(t["nominal"]), donor, args, projections)
        valid &= ok
    valid &= recurrent.same(primary, traces["YOKE"], ("query", "target", "fault1", "fault2", "first", "history_audit"))
    for b in np.unique(group):
        j = group == b
        valid &= (np.array_equal(np.bincount(own[j], minlength=len(bank.ARMS)),
                                 np.bincount(select["SHUFFLE"][j], minlength=len(bank.ARMS)))
                  and primary["early_spent"][j].sum() == traces["YOKE"]["early_spent"][j].sum())
    values = {}
    for k, route in select.items():
        e = take(query, arrays["OWN"], route)
        q, leg = e[:, 0].mean(), e[:, 1:].mean()
        values[k] = {"query": float(q), "legacy": float(leg), "joint": float((q + leg) / 2)}
    route_flip = float((own != yoke).mean())
    advantage = 0.
    for a in ("OWN", "YOKE"):
        x, y = (take(query, arrays[a], r) for r in (own, yoke))
        gain = y - x
        advantage += float((gain[:, 0].mean() + gain[:, 1:].mean()) / 4)
    all_errors = {k: take(query, arrays["OWN"], np.full_like(own, i)).astype(np.int8)
                  for i, k in enumerate(bank.ARMS)}
    result = {"valid": bool(valid), "values": values, "route_flip": route_flip, "crossed_gain": advantage,
              "room": bank.capacity(all_errors)["room"],
              "shares": {k: float((own == i).mean()) for i, k in enumerate(bank.ARMS)},
              **gates(values, route_flip, advantage)}
    return result, arrays | select | {"yoked_history": yoke}


def collect(seed, args):
    good, parts = True, {k: [] for k in ("HEALTHY", "OWN", "YOKE")}
    for b in OFFSETS:
        healthy, ok_h = recurrent.batch(seed, b, args, "NONE", False)
        own, ok_o = recurrent.batch(seed, b, args, "OWN", False, healthy)
        yoke = live.prior.donors(seed, b + 85140, len(own["batch"]))
        other, ok_y = recurrent.batch(seed, b, args, "YOKE", False, healthy, own["early_spent"][yoke])
        for k, z in zip(parts, (healthy, own, other), strict=True):
            parts[k].append(z)
        good &= ok_h and ok_o and ok_y
    return {a: {k: np.concatenate([z[k] for z in tapes]) for k in tapes[0]} for a, tapes in parts.items()}, good


def references(row):
    world, (development, source) = row
    seed = world["seed"]
    args, lineage = recurrent.references(seed, source)
    if lineage != world["lineage"] or lineage != development["lineage"]:
        raise ValueError("Source lineage differs")
    read = live.continued.read_file
    donors = {a: read(development["traces"][a]) for a in ("STAY", "HEALTHY")}
    views = {a: read(world["traces"][a]) for a in ("OWN_STAY", "YOKE_STAY", "HEALTHY")}
    projections = bank.bases(seed, donors, args)
    learned = fit(seed, (views["OWN_STAY"], views["YOKE_STAY"]), args, projections, views["HEALTHY"])
    return args, projections, learned, lineage


def job(row, directory):
    torch.set_num_threads(1)
    seed = row[0]["seed"]
    args, p, fit, lineage = references(row)
    traces, valid = collect(seed, args)
    result, arrays = compare(seed, args, p, fit, traces)
    save = live.continued.save_file
    print(f"{seed}: valid {result['valid']}, relative {result['verdict']}, cross {result['chain']}", flush=True)
    return {"seed": seed, "lineage": lineage, "valid": bool(valid and result["valid"]), "result": result,
            "fit": save(directory, seed, "fit", fit), "choices": save(directory, seed, "choices", arrays),
            "traces": {k: save(directory, seed, k, v) for k, v in traces.items()}}


def source_rows():
    audit = json.loads(SOURCE.read_text(encoding="utf-8"))["runs"]
    if tuple(r["seed"] for r in audit) != SEEDS or not all(r["valid"] for r in audit):
        raise ValueError("P6k audit incomplete")
    return bank.source_rows()


def report(runs):
    rs = [z["result"] for z in runs]
    n = len(rs)
    good = tuple(r["seed"] for r in runs) == SEEDS and all(r["valid"] for r in runs)
    lines = ["# P6l prospective witness routing", "", f"Complete and valid {good}.",
             f"Prospective value {sum(r['verdict'] for r in rs)}/{n}. "
             f"Beneficial crossed route {sum(r['chain'] for r in rs)}/{n}. Joint hindsight room {sum(r['room'] for r in rs)}/{n}.",
             "", "| Route | Query error | Legacy mismatch | Joint error |", "| --- | ---: | ---: | ---: |"]
    for a in MODES:
        line = " | ".join(f"{median(r['values'][a][k] for r in rs):.3%}" for k in ("query", "legacy", "joint"))
        lines.append(f"| {a} | {line} |")
    for k in ("route_flip", "crossed_gain", "gain_strongest"):
        lines.append(f"{k.replace('_', ' ').capitalize()} {median(r[k] for r in rs):+.4%}.")
    return "\n".join(lines) + "\n"


def verify():
    torch.set_num_threads(1)
    raw = json.loads((OUT / "raw.json").read_text(encoding="utf-8"))
    if any(sha(p) != h for p, h in (raw["sources"] | raw["provenance"]["modules_sha256"]).items()):
        raise ValueError("Source hash mismatch")
    read = live.continued.read_file
    for r, source in zip(raw["runs"], source_rows(), strict=True):
        args, p, fit, lineage = references(source)
        chosen = read(r["choices"])
        saved = read(r["fit"])
        traces = {k: read(v) for k, v in r["traces"].items()}
        score, arrays = compare(r["seed"], args, p, fit, traces)
        if (lineage != r["lineage"] or score != r["result"] or any(not np.array_equal(v, saved[k]) for k, v in fit.items())
                or any(not np.array_equal(v, chosen[k]) for k, v in arrays.items())):
            raise ValueError("Development fits or matched choices differ")
    if (OUT / "REPORT.md").read_text(encoding="utf-8") != report(raw["runs"]):
        raise ValueError("Report differs")
    print("Replayed prospective fits, fixed-spend route selections, and crossed recipient outcomes")


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument("--verify", action="store_true")
    if parser.parse_args().verify:
        verify()
        return
    provenance = record("run_p6l_prospective_witness_routing")
    if not provenance["tracked_tree_clean"]:
        raise SystemExit("Commit design before collecting test worlds")
    directory = OUT / "artifacts"
    directory.mkdir(parents=True, exist_ok=False)
    raw = {"provenance": provenance, "sources": {p: sha(p) for p in SOURCES}, "runs": []}
    with ProcessPoolExecutor(max_workers=4, mp_context=multiprocessing.get_context("spawn")) as pool:
        for f in as_completed(pool.submit(job, row, str(directory)) for row in source_rows()):
            raw["runs"].append(f.result())
    raw["runs"].sort(key=lambda r: r["seed"])
    (OUT / "raw.json").write_bytes((json.dumps(raw, indent=2) + "\n").encode())
    (OUT / "REPORT.md").write_bytes(report(raw["runs"]).encode())
    print(report(raw["runs"]))


if __name__ == "__main__":
    main()
