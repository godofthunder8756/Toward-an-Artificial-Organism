"""Learn three-window calibration upkeep with a replenishing resource balance."""

import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
import json
import multiprocessing
from pathlib import Path
from statistics import median

import numpy as np
import torch

import run_p6y_acquired_maintenance_memory as history
from tools.provenance import record
from trackc_swap.calibdisc import auc
from trackc_swap.monitor_forecast import SEEDS, sha

memory, online, ledger = history.memory, history.online, history.ledger
prior, paired = online.prior, online.paired
OUT = Path("p6z_repeated_observer_upkeep/audit")
SOURCE = history.OUT / "raw.json"
SOURCES = ("../docs/P6Z_REPEATED_OBSERVER_UPKEEP_PROTOCOL.md", "run_p6z_repeated_observer_upkeep.py",
           "test_p6z_repeated_observer_upkeep.py", str(SOURCE), *history.SOURCES)
MODES = ("HORIZON", "GREEDY", "RESERVE", "HIDDEN_BALANCE", "HINDSIGHT")
WEIGHT = (.15, .25, .60)
WAIT = 3


def weather(seed, group, stream, shifted=False):
    n = len(group)
    x = {"hint": np.empty((n, 3)), "port": np.empty((n, 3), dtype=bool),
         "lesion": np.empty((n, 3, 2), dtype=bool), "truth": np.empty((n, 3, 2)),
         "saved": np.empty((n, 2)), "pulse": np.empty((n, 3, 2)), "replenish": np.empty(n, dtype=bool),
         "witness_noise": np.empty((n, 3, 2)), "measurement_noise": np.empty((n, 3, 2))}
    for b in np.unique(group):
        j = np.flatnonzero(group == b)
        rng = np.random.default_rng(np.random.SeedSequence([seed, int(b), stream, 85390]))
        n0 = len(j)
        base = rng.uniform(-.65, .65, (n0, 2))
        regime = rng.permutation(np.arange(n0) % 2)
        actual = base[:, None, :] + rng.normal(0., .18 if shifted else .12, (n0, 3, 2)).cumsum(axis=1)
        actual = actual.clip(-.9, .9)
        x["saved"][j] = base + rng.normal(0., .035, (n0, 2))
        x["hint"][j] = 2 * regime[:, None] - 1 + rng.normal(0., .7, (n0, 3))
        x["port"][j] = rng.random((n0, 3)) < ((.10 if shifted else .20) + .6 * regime[:, None])
        x["lesion"][j] = rng.random((n0, 3, 2)) < (.55 if shifted else .40)
        x["truth"][j] = actual
        x["pulse"][j] = actual + rng.normal(0., .035, (n0, 3, 2))
        x["replenish"][j] = rng.random(n0) < (.50 if shifted else .65)
        for k in ("witness_noise", "measurement_noise"):
            x[k][j] = rng.normal(0., .015, (n0, 3, 2))
    return x


def window(world, stored, balance, step):
    b = balance + world["replenish"] if step == 1 else balance
    expected = stored + world["witness_noise"][:, step]
    seen = stored * ~world["lesion"][:, step] + world["measurement_noise"][:, step]
    available = world["port"][:, step]
    e = np.column_stack((seen, expected, np.abs(expected - seen), available, world["hint"][:, step], b))
    can_spend = b > 0
    legal = np.column_stack((can_spend, can_spend, can_spend & available, np.ones(len(b), bool)))
    c = [seen.copy(), seen.copy(), world["pulse"][:, step], seen]
    c[0][:, 0] = expected[:, 0]
    c[1][:, 1] = expected[:, 1]
    values = np.stack(c, axis=1)
    truth = world["truth"][:, step]
    immediate = np.square(values - truth[:, None, :]).mean(axis=2)
    return e, legal, values, immediate, b


def tree(world):
    n = len(world["saved"])
    frontier = {(): (world["saved"], np.ones(n, dtype=np.int8), np.ones(n, dtype=bool))}
    levels = []
    for step in range(3):
        nodes, following = {}, {}
        for path, (s, balance, reachable) in frontier.items():
            view, legal, values, cost, b = window(world, s, balance, step)
            nodes[path] = {"features": view, "legal": legal, "cost": cost, "reachable": reachable}
            if step < 2:
                for a in range(4):
                    next_balance = b - ((a != WAIT) & legal[:, a])
                    following[path + (a,)] = (values[:, a], next_balance, reachable & legal[:, a])
        frontier = following
        levels.append(nodes)
    return levels


def predict(x, fit):
    z = (prior.features(x) - fit["center"]) / fit["scale"]
    return (z @ fit["weights"] + fit["mean"]).ravel()


def actions(x, legal, model):
    find = np.column_stack([predict(x, f) for f in model])
    return np.where(legal, find, np.inf)


def regress(nodes, future, step, horizon):
    arranged, labels = [[] for _ in range(4)], [[] for _ in range(4)]
    for path, data in nodes.items():
        x, lose, legal, active = (data[k] for k in ("features", "cost", "legal", "reachable"))
        for a in range(4):
            use = legal[:, a] & active
            y = WEIGHT[step] * lose[:, a] if horizon else lose[:, a]
            if future is not None:
                y = y + future[path + (a,)]
            arranged[a].append(x[use])
            labels[a].append(y[use, None])
    return [prior.fit(np.concatenate(x), np.concatenate(y)) for x, y in zip(arranged, labels, strict=True)]


def train(world):
    levels = tree(world)
    horizon, immediate = [], []
    future = None
    for step in reversed(range(3)):
        data = levels[step]
        fitted = regress(data, future, step, True)
        immediate.append(regress(data, None, step, False))
        horizon.append(fitted)
        if step:
            future = {k: actions(v["features"], v["legal"], fitted).min(axis=1).clip(min=0.) for k, v in data.items()}
    return horizon[::-1], immediate[::-1]


def hindsight(world):
    levels = tree(world)
    future, choice = None, {}
    for t in reversed(range(3)):
        values = {}
        for path, node in levels[t].items():
            x = WEIGHT[t] * node["cost"]
            if future is not None:
                x = x + np.column_stack([future[path + (a,)] for a in range(4)])
            x = np.where(node["legal"], x, np.inf)
            choice[path] = x.argmin(axis=1)
            values[path] = x.min(axis=1)
        future = values
    return choice


def run(world, horizon, immediate, mode, penalty=0.):
    n = len(world["saved"])
    ctx = world["saved"].copy()
    balance = np.ones(n, dtype=np.int8)
    path, actual, costs, balances = [], [], [], []
    lookup = hindsight(world) if mode == "HINDSIGHT" else None
    for step in range(3):
        feats, legal, choices, cost, balance = window(world, ctx, balance, step)
        balances.append(balance.copy())
        if lookup is not None:
            selected = np.empty(n, dtype=int)
            if not path:
                selected[:] = lookup[()]
            else:
                p = np.column_stack(path)
                for key in np.unique(p, axis=0):
                    ids = (p == key).all(axis=1)
                    selected[ids] = lookup[tuple(key)][ids]
        else:
            model = horizon[step] if mode in ("HORIZON", "HIDDEN_BALANCE") else immediate[step]
            if mode == "HIDDEN_BALANCE":
                feats[:, -1] = 1.
            v = actions(feats, legal, model)
            if mode in ("GREEDY", "RESERVE"):
                v[:, :3] += penalty
            if mode == "RESERVE" and step < 2:
                v[balance == 1, :3] = np.inf
            selected = v.argmin(axis=1)
        row = np.arange(n)
        if not legal[row, selected].all():
            raise ValueError("A policy used unavailable upkeep")
        ctx = choices[row, selected]
        balance -= selected != WAIT
        path.append(selected)
        costs.append(cost[row, selected])
        actual.append(ctx)
    return {"action": np.column_stack(path), "cost": np.column_stack(costs), "states": np.stack(actual, axis=1),
            "balance": np.column_stack(balances), "unspent": balance}


def select_penalty(world, fitted, mode):
    candidates = (0., .002, .006, .012, .025, .05, .10)
    return min(candidates, key=lambda p: (run(world, *fitted, mode, p)["cost"] @ WEIGHT).mean())


def archived_evidence(seed, tape, p, shifted):
    stream = 33_500 if shifted else 33_400
    _, _, original_bias, _, _, _, _ = memory.dual.mechanisms(seed, tape["batch"], stream, shifted)
    discrepancy = tape["raw"] - tape["current"] @ p.numpy()
    if not np.allclose(np.abs(discrepancy - tape["calibration"]), tape["residual"], atol=1e-6):
        raise ValueError("Archived raw evidence and calibrated discrepancy do not agree")
    return discrepancy - original_bias.numpy()


def detector(tape, cfg, world, policy, sensor_evidence):
    _, _, _, _, readout, _ = cfg
    replacement = world["truth"][:, 2] - policy["states"][:, 2]
    r = np.abs(sensor_evidence + replacement)
    scores = paired.previous.witness.predict(r, readout["CALIBRATED"])
    f = tape["fault"]
    return float(np.square(scores - (f != 0)).mean()), [auc(scores[f == k], scores[f == 0]) for k in (1, 2)]


def evaluate(seed, tape, cfg, learned, penalty, shifted):
    events = weather(seed, tape["batch"], 34_300 if shifted else 34_200, shifted)
    evidence = archived_evidence(seed, tape, cfg[2], shifted)
    v = {k: run(events, *learned, k, penalty.get(k, 0.)) for k in MODES}
    values, archive = {}, {}
    for k, t in v.items():
        brier, accuracy = detector(tape, cfg, events, t, evidence)
        count = (t["action"] != WAIT).sum(axis=1)
        if not np.array_equal(count + t["unspent"], 1 + events["replenish"]):
            raise ValueError("An upkeep policy exceeded the resource ledger")
        values[k] = {"weighted": float((t["cost"] @ WEIGHT).mean()), "final": float(t["cost"][:, 2].mean()),
                     "spent": float(count.mean()), "brier": brier, "auc": accuracy}
        archive.update({f"{k}_{a}": z for a, z in t.items()})
    score = values["HORIZON"]
    other = [values[k] for k in ("GREEDY", "RESERVE")]
    diff = [min(z[k] - score[k] for z in other) for k in ("weighted", "final")]
    if values["HINDSIGHT"]["weighted"] - score["weighted"] > 1e-9:
        raise ValueError("Hindsight did not bound a feasible realized history")
    flip = np.mean(v["HORIZON"]["action"] != v["HIDDEN_BALANCE"]["action"])
    return {"gate": bool(diff[0] >= .004 and diff[1] >= .003), "advantage": diff, "arms": values,
            "balance_flip": float(flip)}, archive


def source_rows():
    rows = json.loads(SOURCE.read_text(encoding="utf-8"))["runs"]
    if tuple(r["seed"] for r in rows) != SEEDS or not all(r["valid"] for r in rows):
        raise ValueError("P6y archive incomplete")
    return history.source_rows()


def job(row, directory=None):
    torch.set_num_threads(1)
    observed, source = row
    seed = observed["seed"]
    cfg, lineage = online.references(source)
    if lineage != observed["lineage"]:
        raise ValueError("Carrier lineage mismatch")
    read = online.scheduled.live.live.continued.read_file
    development = read(source[1][0]["traces"]["HEALTHY"])

    def combine(tags):
        x = [weather(seed, development["batch"], k) for k in tags]
        return {k: np.concatenate([v[k] for v in x]) for k in x[0]}

    learned = train(combine(range(34_100, 34_104)))
    validation = combine(range(34_110, 34_112))
    penalties = {k: select_penalty(validation, learned, k) for k in ("GREEDY", "RESERVE")}
    outcomes, archive = {}, {}
    for c, shifted in (("MATCHED", False), ("SHIFTED", True)):
        tape = read(observed["traces"][f"{c}_ACTIVE"])
        outcomes[c], values = evaluate(seed, tape, cfg, learned, penalties, shifted)
        archive.update({f"{c}_{k}": v for k, v in values.items()})
    for method, fit in zip(("HORIZON", "GREEDY"), learned, strict=True):
        for i, frame in enumerate(fit):
            archive.update({f"{method}_{i}_{j}_{k}": v for j, a in enumerate(frame) for k, v in a.items()})
    r = {"seed": seed, "lineage": lineage, "penalties": penalties, "result": outcomes}
    if directory is not None:
        r["archive"] = online.scheduled.live.live.continued.save_file(directory, seed, "upkeep", archive)
        print(f"{seed}: acquired horizon gain {outcomes['MATCHED']['gate']} / {outcomes['SHIFTED']['gate']}", flush=True)
    return r, archive


def report(runs):
    n = len(runs)
    lines = ["# P6z repeated observer upkeep", "", f"Audited {n} substrates.", ""]
    for c in ("MATCHED", "SHIFTED"):
        v = [r["result"][c] for r in runs]
        lines += [f"## {c}", "", f"Acquired timing gate {sum(r['gate'] for r in v)}/{n}.",
                  "", "| Policy | Weighted MSE | Final MSE | Tokens used | Late detector Brier |",
                  "| --- | ---: | ---: | ---: | ---: |"]
        for a in MODES:
            t = [r["arms"][a] for r in v]
            m = " | ".join(f"{median(r[k] for r in t):.5f}" for k in ("weighted", "final", "spent", "brier"))
            lines.append(f"| {a} | {m} |")
        gain = " / ".join(f"{median(r['advantage'][j] for r in v):+.5f}" for j in range(2))
        lines.extend(("", f"Paired weighted / final advantage {gain}.",
                      f"Balance cue decision change {median(r['balance_flip'] for r in v):.2%}.", ""))
    return "\n".join(lines)


def verify():
    raw = json.loads((OUT / "raw.json").read_text(encoding="utf-8"))
    if any(sha(p) != h for p, h in (raw["sources"] | raw["provenance"]["modules_sha256"]).items()):
        raise ValueError("Source hash mismatch")
    for row, r in zip(source_rows(), raw["runs"], strict=True):
        value, arrays = job(row)
        saved = online.scheduled.live.live.continued.read_file(r["archive"])
        if value != {k: v for k, v in r.items() if k != "archive"} or any(
                not np.array_equal(y, saved[k]) for k, y in arrays.items()):
            raise ValueError("Resource-conserving paths or learned fits differ")
    if (OUT / "REPORT.md").read_text(encoding="utf-8") != report(raw["runs"]):
        raise ValueError("Report differs")
    print("Replayed feasible spending, acquired time horizons, and final sensor quality")


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument("--verify", action="store_true")
    if parser.parse_args().verify:
        verify()
        return
    prov = record("run_p6z_repeated_observer_upkeep")
    if not prov["tracked_tree_clean"]:
        raise SystemExit("Commit the design before evaluating")
    directory = OUT / "artifacts"
    directory.mkdir(parents=True, exist_ok=False)
    raw = {"provenance": prov, "sources": {p: sha(p) for p in SOURCES}, "runs": []}
    with ProcessPoolExecutor(max_workers=4, mp_context=multiprocessing.get_context("spawn")) as pool:
        for f in as_completed(pool.submit(job, d, str(directory)) for d in source_rows()):
            raw["runs"].append(f.result()[0])
    raw["runs"].sort(key=lambda x: x["seed"])
    (OUT / "raw.json").write_bytes((json.dumps(raw, indent=2) + "\n").encode())
    (OUT / "REPORT.md").write_bytes(report(raw["runs"]).encode())
    print(report(raw["runs"]))


if __name__ == "__main__":
    main()
