"""Screen whether an earlier integrity reading predicts a persistent fault footprint."""

import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
import json
import multiprocessing
from pathlib import Path
from statistics import median

import numpy as np
import torch

import run_p6l_prospective_witness_routing as routing
from tools.provenance import record
from trackc_swap.calibdisc import auc
from trackc_swap.monitor_forecast import SEEDS, sha

bank, live, recurrent, paired = routing.bank, routing.live, routing.recurrent, routing.paired
OUT = Path("p6m_persistent_wear_evidence/audit")
SOURCE = routing.OUT / "raw.json"
SOURCES = ("../docs/P6M_PERSISTENT_WEAR_EVIDENCE_PROTOCOL.md", "run_p6m_persistent_wear_evidence.py",
           "test_p6m_persistent_wear_evidence.py", str(SOURCE), *routing.SOURCES)
POLICIES = ("WITNESS", "STATE_ONLY", "STATIC", "SHUFFLED", "KNOWN")


def footprints(geometry):
    rank = (geometry["CUE"].square().sum(1) - geometry["LEGACY"].square().sum(1)).numpy()
    return np.argsort(rank, kind="stable").reshape(2, 12)


def regimes(seed, group, stream):
    out = np.empty(len(group), dtype=np.int8)
    for b in np.unique(group):
        j = np.flatnonzero(group == b)
        rng = np.random.default_rng(np.random.SeedSequence([seed, int(b), stream]))
        out[j] = rng.permutation(np.arange(len(j)) % 2)
    return out


def shifted_events(seed, group, stream, footprint, regime):
    event = paired.previous.events_for(seed, group, stream)
    choices = np.empty((len(group), 6), dtype=np.int64)
    for b in np.unique(group):
        i = np.flatnonzero(group == b)
        rng = np.random.default_rng(np.random.SeedSequence([seed, int(b), stream, 6]))
        locations = rng.random((len(i), 12)).argsort(axis=1, kind="stable")[:, :6]
        choices[i] = footprint[regime[i, None], locations]
    return event | {"coord": choices}


def early_state(seed, tape):
    old = paired.previous.events_for(seed, tape["batch"], 11_000)
    return torch.from_numpy(tape["early_current"] - old["jitter"])


@torch.no_grad()
def evidence(seed, tape, p, footprint, mode, stream):
    group = tape["batch"]
    nominal = early_state(seed, tape)
    event = shifted_events(seed, group, stream, footprint, mode)
    jitter = torch.from_numpy(event["jitter"])
    noise = torch.from_numpy(event["witness_noise"])
    observed = recurrent.fault(nominal, event, np.arange(len(group)), (nominal + jitter).numpy())
    residual = (nominal @ p + noise - observed @ p).abs()
    return {"WITNESS": torch.column_stack((observed, residual)).numpy(), "STATE_ONLY": observed.numpy()}


@torch.no_grad()
def losses(seed, tape, args, geometry, footprint, mode, stream):
    nominal = torch.from_numpy(tape["nominal"])
    event = shifted_events(seed, tape["batch"], stream, footprint, mode)
    jitter = torch.from_numpy(event["jitter"])
    noise = torch.from_numpy(event["witness_noise"])
    observed = recurrent.fault(nominal, event, np.arange(len(mode)), (nominal + jitter).numpy())
    inputs, model, basis, _, _, _ = args
    state_before = nominal + jitter
    target = bank.guard.legacy(state_before, tape, model, basis, inputs).numpy()
    scores = []
    for p in geometry.values():
        expected = nominal @ p + noise
        fixed = observed + (expected - observed @ p) @ p.T
        if not torch.allclose(fixed @ p, expected, atol=2e-6, rtol=0.):
            raise ValueError("A witness did not reinstate its two values")
        w = model(fixed, (expected - fixed @ p).abs())[0].numpy() > 0.
        question = w[np.arange(len(w)), tape["query"]] != tape["target"]
        h = bank.guard.legacy(fixed, tape, model, basis, inputs).numpy()
        legacy = paired.previous.repair.losses(target, h, tape["clear"])
        scores.append((question + legacy.mean(axis=1)) / 2.)
    return np.column_stack(scores)


def fit(seed, healthy, args, geometry, footprint):
    g = healthy["batch"]
    p = args[3]
    cases, labels = [], []
    target = [[], []]
    for i in range(8):
        mode = regimes(seed, g, 85_200 + i)
        cases.append(evidence(seed, healthy, p, footprint, mode, 25_000 + i))
        labels.append(mode)
        for k in (0, 1):
            constant = np.full(len(g), k)
            target[k].append(losses(seed, healthy, args, geometry, footprint, constant, 26_000 + i))
    fitted = {a: paired.previous.witness.fit_logistic(np.concatenate([r[a] for r in cases]), np.concatenate(labels))
              for a in ("WITNESS", "STATE_ONLY")}
    table = np.array([np.concatenate(x).mean(axis=0) for x in target])
    return fitted, table


def select(table, alpha):
    return ((1. - alpha[:, None]) * table[0] + alpha[:, None] * table[1]).argmin(axis=1)


def gates(p, independent):
    a = p["auc"]
    meaningful = a[0] >= .65 and a[0] - a[1] >= .05 and independent["auc"][0] <= .55
    x = p["value"]
    rivals = ("STATE_ONLY", "STATIC", "SHUFFLED")
    delta = min(x[k] - x["WITNESS"] for k in rivals)
    neg = independent["value"]
    useful = delta >= .003 and neg["STATIC"] - neg["WITNESS"] <= .001 and x["STATIC"] - x["KNOWN"] >= .003
    return {"information": bool(meaningful), "value": bool(useful), "relative_gain": float(delta)}


def evaluate(seed, tape, args, geometry, footprint, fitted, table):
    group = tape["batch"]
    truth = regimes(seed, group, 85_240)
    unrelated = np.empty_like(truth)
    for b in np.unique(group):
        j = np.flatnonzero(group == b)
        rng = np.random.default_rng(np.random.SeedSequence([seed, int(b), 85_241]))
        unrelated[j] = rng.permutation(truth[j])
    x = evidence(seed, tape, args[3], footprint, truth, 25_100)
    post = {a: paired.previous.witness.predict(x[a], f) for a, f in fitted.items()}
    shuffle = routing.shuffled(seed, group, post["WITNESS"])
    routes = {"WITNESS": select(table, post["WITNESS"]), "STATE_ONLY": select(table, post["STATE_ONLY"]),
              "STATIC": select(table, np.full(len(group), .5)), "SHUFFLED": select(table, shuffle)}
    results, archive = {}, {"truth": truth, "unrelated": unrelated, **post}
    for name, regime in (("PERSISTENT", truth), ("INDEPENDENT", unrelated)):
        value = np.mean([losses(seed, tape, args, geometry, footprint, regime, 26_100 + j) for j in range(4)], axis=0)
        selected = routes | {"KNOWN": select(table, regime)}
        accuracies = [auc(v[regime == 1], v[regime == 0]) for v in post.values()]
        results[name] = {"auc": accuracies, "value": {a: float(value[np.arange(len(value)), selected[a]].mean())
                                                      for a in POLICIES}}
        archive[f"{name}_loss"] = value
    archive.update({f"{k}_route": v for k, v in routes.items()})
    return results | {"preferred": table.argmin(axis=1).tolist(), **gates(*results.values())}, archive


def source_rows():
    rows = json.loads(SOURCE.read_text(encoding="utf-8"))["runs"]
    if tuple(r["seed"] for r in rows) != SEEDS or not all(r["valid"] for r in rows):
        raise ValueError("P6l archive incomplete")
    return list(zip(rows, bank.source_rows(), strict=True))


def job(row, directory=None):
    torch.set_num_threads(1)
    test, (world, (development, base)) = row
    seed = test["seed"]
    args, lineage = recurrent.references(seed, base)
    if lineage != test["lineage"] or lineage != world["lineage"]:
        raise ValueError("Model lineage differs")
    read = live.continued.read_file
    parent = {a: read(development["traces"][a]) for a in ("STAY", "HEALTHY")}
    geometry = bank.bases(seed, parent, args)
    locations = footprints(geometry)
    training = read(world["traces"]["HEALTHY"])
    fitted, table = fit(seed, training, args, geometry, locations)
    result, archive = evaluate(seed, read(test["traces"]["HEALTHY"]), args, geometry, locations, fitted, table)
    archive |= {"footprints": locations, "opportunity": table}
    for k, f in fitted.items():
        archive.update({f"{k}_{key}": value for key, value in f.items()})
    output = {"seed": seed, "lineage": lineage, "result": result}
    if directory is not None:
        output["archive"] = live.continued.save_file(directory, seed, "regime", archive)
        print(f"{seed}: regime observed {result['information']}, route value {result['value']}", flush=True)
    return output, archive


def report(runs):
    r = [v["result"] for v in runs]
    n = len(r)
    lines = ["# P6m evidence of persistent wear", "",
             f"Information gate {sum(x['information'] for x in r)}/{n}. Routing value {sum(x['value'] for x in r)}/{n}. "
             f"Different preferred bases {sum(len(set(x['preferred'])) == 2 for x in r)}/{n}.", "",
             "| Condition | Witness / state-only AUROC | Witness error | State-only error | Fixed error | Shuffled error | Known-regime error |",
             "| --- | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for a in ("PERSISTENT", "INDEPENDENT"):
        v = [x[a] for x in r]
        m = " / ".join(f"{median(x['auc'][i] for x in v):.4f}" for i in (0, 1))
        values = " | ".join(f"{median(x['value'][k] for x in v):.3%}" for k in POLICIES)
        lines.append(f"| {a} | {m} | {values} |")
    return "\n".join(lines) + "\n"


def verify():
    raw = json.loads((OUT / "raw.json").read_text(encoding="utf-8"))
    if any(sha(p) != h for p, h in (raw["sources"] | raw["provenance"]["modules_sha256"]).items()):
        raise ValueError("Source hash mismatch")
    for source, r in zip(source_rows(), raw["runs"], strict=True):
        result, vals = job(source)
        saved = live.continued.read_file(r["archive"])
        if result != {k: v for k, v in r.items() if k != "archive"} or any(
                not np.array_equal(v, saved[k]) for k, v in vals.items()):
            raise ValueError("Wear evidence replay differs")
    if (OUT / "REPORT.md").read_text(encoding="utf-8") != report(raw["runs"]):
        raise ValueError("Report differs")
    print("Replayed physical footprints, evidence fits, and both persistence conditions")


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument("--verify", action="store_true")
    if parser.parse_args().verify:
        verify()
        return
    provenance = record("run_p6m_persistent_wear_evidence")
    if not provenance["tracked_tree_clean"]:
        raise SystemExit("Commit the hypotheses before collecting data")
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
