"""Carry the identity of a past repair through paid wear inside the live carrier."""

import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
import json
import multiprocessing
from pathlib import Path
from statistics import median
from unittest.mock import patch

import numpy as np
import torch
from torch.nn import functional as F

import run_p6v_live_ledger_conditioned_observer as ledger
from tools.provenance import record
from trackc_swap.calibdisc import auc
from trackc_swap.monitor_forecast import SEEDS, sha

carrier, online, paired, prior = ledger.carrier, ledger.online, ledger.paired, ledger.prior
dual, recurrent, calibration, streaming = carrier.dual, carrier.recurrent, carrier.calibration, carrier.streaming
OUT = Path("p6x_paid_maintenance_memory/discovery")
SOURCE = ledger.OUT / "raw.json"
OFFSETS = range(4700, 4706)
SOURCES = ("../docs/P6X_PAID_MAINTENANCE_MEMORY_PROTOCOL.md", "run_p6x_paid_maintenance_memory.py",
           "test_p6x_paid_maintenance_memory.py", str(SOURCE), *ledger.SOURCES)
ARMS = ("HEALTHY", "STAY", "PAID", "ACTIVE", "HALT")
DETECTORS = ("ACTIVE", "HALT_COMP", "LATCH", "BALANCE", "RAW")
DECAY = float(prior.DECAY) ** 8


def memory_axis(seed, axes):
    rng = torch.Generator().manual_seed(seed + 85360)
    raw = torch.randn(axes.shape[0], generator=rng)
    return F.normalize(raw - axes @ (axes.T @ raw), dim=0)


def retained_wear(h, mask, axes, halt):
    if not halt:
        return calibration.route_wear(h, mask, axes, 4)
    # Build the physical frame from the full installed mask, then
    # send the fifth contact's power to a dummy.
    permutation = torch.argsort(mask, descending=True, stable=True, dim=1)[:, :axes.shape[1]]
    fixed = torch.zeros_like(h)
    normals = []
    for i, idx in enumerate(permutation.T):
        pole = torch.zeros_like(h).scatter_(1, idx[:, None], 1.)
        direction = axes[:, i].expand_as(h)
        for normal in normals:
            direction = online.scheduled.live.live.dual.powered.reflect(direction, normal)
        normals.append(F.normalize((direction - pole) * (1. - fixed), dim=1))
        fixed = fixed + pole
    for normal in normals:
        h = online.scheduled.live.live.dual.powered.reflect(h, normal)
    h = paired.previous.acquired.wear(h, mask.scatter(1, permutation[:, -1:], 0.), 4)
    for normal in reversed(normals):
        h = online.scheduled.live.live.dual.powered.reflect(h, normal)
    return h


def decode(signal, reading_noise, halted):
    value = (signal + reading_noise) / (DECAY if halted else 1.)
    return np.clip(np.rint(value / .55) + 1., 0, 2).astype(np.int8)


def batch(seed, off, cfg, grouped, fits, threshold, shifted, arm, donor=None):
    args, axes, p, policy, _, _ = cfg
    inputs, model, basis, _, _, _ = args
    state, direction, _, stats, params = inputs
    phys = model.carrier
    n = streaming.CFG.n_envs
    group = np.full(n, off)
    stream = 33_500 if shifted else 33_400
    port, initial, true, future, lesion, prediction_noise, local_noise = dual.mechanisms(seed, group, stream, shifted)
    event = paired.previous.events_for(seed, group, stream + 1)
    permit = paired.previous.reserve.tape_permissions(seed, {"batch": group})
    q = np.random.default_rng(np.random.SeedSequence([seed, off, 85107])).integers(0, 2, n)
    noise = np.random.default_rng(np.random.SeedSequence([seed, off, stream, 85361])).normal(0., .04, n).astype(np.float32)
    ledger_axis = memory_axis(seed, axes)
    early_axes = torch.column_stack((axes, ledger_axis))
    g = axes[:, 2:]
    erased = early_axes[:, 2:]
    late_axes = basis.T @ axes
    late_g = late_axes[:, 2:]
    healthy, halt = arm == "HEALTHY", arm == "HALT"
    base = streaming.Carrier
    t = {"action": np.full(n, -1, dtype=np.int8), "decoded": np.full(n, -1, dtype=np.int8), "reserved": np.zeros(n, bool),
         "remeasured": np.zeros(n, bool), "alarm": np.zeros(n, bool), "spent": np.zeros(n, bool),
         "work": np.zeros((n, 4), dtype=np.int16), "seen": np.zeros(n, dtype=np.int8), "query": q,
         "fault": np.zeros(n, dtype=np.int8) if healthy else event["type"],
         "score": np.full(n, np.nan), "answer": np.full(n, np.nan)}
    t.update({k: np.full((n, d), np.nan, dtype=np.float32) for k, d in
              (("first", 24), ("map", 24), ("raw", 2), ("residual", 2), ("current", 24), ("calibration", 2))})

    class Carrier(base):
        @torch.no_grad()
        def observe(self, ids, slots, observations):
            held_rows = ids[(slots == 5) | (slots == 6)]
            for k in (4, 5, 6, 8):
                j = ids[slots == k]
                if not len(j):
                    continue
                h = self.h[j]
                early = permit[j, 0]
                if k == 4:
                    first = paired.contacts.contacts(phys.logits(phys.first, h, early, torch.zeros_like(early)), early)
                    t["first"][j] = first.numpy()
                    h = paired.previous.acquired.wear(h, first, 4)
                else:
                    first = torch.from_numpy(t["first"][j])
                    if k == 5:
                        h = dual.remove(h, erased) + initial[j] @ g.T
                        h = calibration.route_wear(h, recurrent.payload(first), axes, 4)
                    else:
                        h = retained_wear(h, first, early_axes, halt)
                t["work"][j, 0] += first.sum(1).numpy().astype(np.int16) * 4
                if k == 5:
                    physical = h @ g
                    expected = physical + prediction_noise[j]
                    alive = torch.ones_like(lesion[j]) if healthy else ~lesion[j]
                    measured = physical * alive + local_noise[j]
                    v = np.column_stack([dual.timing.covariates(expected[:, i].numpy(), measured[:, i].numpy()) for i in range(2)])
                    action = online.choose("HEALTHY" if healthy else "LEARNED", v, port["hint"][j], policy)
                    register = online.reinstate(measured, expected, action)
                    code = .55 * torch.from_numpy(action.astype(np.float32) - 1.)
                    h = dual.remove(h, erased) + register @ g.T + code[:, None] * ledger_axis
                    t["action"][j], t["reserved"][j] = action, action == 2
                    t["work"][j, 2] += 3
                    t["work"][j, 3] += action < 2
                if k == 8:
                    decoded = decode((h @ ledger_axis).numpy(), noise[j], halt)
                    here = dual.remove(h, ledger_axis[:, None])
                    possible = permit[j, 1] & ~first.bool()
                    installed = paired.contacts.contacts(phys.logits(phys.second, dual.remove(here, g), possible, early),
                                                         possible)
                    z = calibration.route_wear(here @ basis, recurrent.payload(installed), late_axes, 16)
                    cal = z @ late_g
                    nominal = dual.remove(z, late_g)
                    reserve = t["reserved"][j]
                    fresh = reserve & port["open"][j]
                    cal[fresh] = future[j[fresh]]
                    raw = nominal @ p + true[j] + torch.from_numpy(event["witness_noise"][j])
                    current = recurrent.fault(nominal, event, j, donor)
                    error = raw - cal - current @ p
                    evidence, _ = ledger.probabilities(error.abs().numpy(), 2 * decoded + fresh, fits, grouped)
                    alarm = evidence > threshold
                    spent = (alarm if arm == "ACTIVE" else np.full(len(j), arm == "PAID"))
                    new = current + (error * torch.from_numpy(spent)[:, None]) @ p.T
                    answers = model(new, new.new_zeros((len(j), 2)))[0].sigmoid()
                    t["answer"][j] = answers[torch.arange(len(j)), q[j]].numpy()
                    t["decoded"][j], t["alarm"][j], t["spent"][j], t["remeasured"][j] = decoded, alarm, spent, fresh
                    t["score"][j], t["map"][j], t["current"][j], t["raw"][j] = evidence, installed.numpy(), current.numpy(), raw.numpy()
                    t["residual"][j], t["calibration"][j] = error.abs().numpy(), cal.numpy()
                    t["work"][j, 1] += installed.sum(1).numpy().astype(np.int16) * 16
                    t["work"][j, 2] += 3
                    t["work"][j, 3] += reserve
                    t["seen"][j] += 1
                    h = new @ basis.T
                self.h[j] = h
            before = self.h[held_rows].clone()
            self.h[held_rows] = dual.remove(before, erased)
            super().observe(ids, slots, observations)
            self.h[held_rows] = online.scheduled.live.live.dual.retain_pair(before, self.h[held_rows], early_axes)

    with (patch.object(streaming, "Carrier", Carrier), patch.object(streaming, "make_runner", prior.independent_runner),
          patch.object(streaming.live, "ConsumerWorld", prior.RowLocalWorld),
          patch.object(torch, "multinomial", prior.categorical)):
        tape, valid = streaming.batch_trace(seed, state, direction, phys.controller, stats, params, "CARRY", off)
    valid_work = (np.all(t["work"] == [96, 96, 6, 1]) and np.all(t["seen"] == 1)
                  and not t["first"][~permit[:, 0].numpy()].any()
                  and not t["map"][(~permit[:, 1].numpy()) | t["first"].astype(bool)].any())
    target = tape["history_audit"][np.arange(n), np.asarray(paired.QUERIES)[q], 3].astype(bool)
    return tape | t | {"target": target}, bool(valid[0] and valid_work)


def modal_paid_channel(seed, cfg, source):
    read = online.scheduled.live.live.continued.read_file
    world = read(source[1][0]["traces"]["HEALTHY"])
    c = conditioned_sample(seed, cfg, world)
    count = np.bincount(c[c < 2], minlength=2)
    return int(count.argmax())


def conditioned_sample(seed, cfg, world):
    uncertainty = ledger.uncertainty
    groups = [uncertainty.sample(seed, world, cfg, 32_100 + j * 5)["group"] // 2 for j in range(8)]
    return np.concatenate(groups)


def measure(arms, fits, grouped, threshold, modal):
    a, control, stay, paid = (arms[k] for k in ("ACTIVE", "HALT", "STAY", "PAID"))
    f, group = a["fault"], a["batch"]
    valid = np.array_equal(a["action"], control["action"]) and np.array_equal(a["remeasured"], control["remeasured"])
    fixed = ("action", "decoded", "remeasured", "residual", "score", "calibration", "raw", "fault", "current", "work",
             "batch", "query", "history_audit", "target", "map")
    valid &= recurrent.same(a, stay, fixed) and recurrent.same(a, paid, fixed)
    valid &= np.array_equal(a["spent"], a["alarm"]) and not stay["spent"].any() and paid["spent"].all()
    for k in ("payoff", "answer", "choice", "risk", "live_state", "clear"):
        valid &= np.array_equal(ledger.choose(stay[k], paid[k], a["spent"]), a[k])
    actual = {"ACTIVE": a["decoded"], "HALT_COMP": control["decoded"], "LATCH": a["action"],
              "BALANCE": np.where(a["reserved"], 2, modal)}
    f0, f1 = ((x["answer"] > .5) != a["target"] for x in (stay, paid))
    p0, p1 = (x["payoff"].sum(axis=1) for x in (stay, paid))
    probabilities = {k: ledger.probabilities(a["residual"], 2 * v + a["remeasured"], fits, grouped)[0]
                     for k, v in actual.items()}
    probabilities["RAW"] = ledger.probabilities(a["residual"], 2 * a["action"] + a["remeasured"], fits, grouped)[1]
    selections = {k: np.zeros_like(a["spent"]) for k in DETECTORS[1:]}
    for b in np.unique(group):
        j = np.flatnonzero(group == b)
        count = a["spent"][j].sum()
        for k, choice in selections.items():
            selected = np.argsort(-probabilities[k][j], kind="stable")[:count]
            choice[j[selected]] = True
    selections["ACTIVE"] = a["spent"]
    valid &= np.array_equal(probabilities["ACTIVE"] > threshold, a["spent"])
    values = {}
    for k, p in probabilities.items():
        chose = selections[k]
        values[k] = {"brier": float(np.square(p - (f != 0)).mean()),
                     "auc": [auc(p[f == j], p[f == 0]) for j in (1, 2)],
                     "query": float(ledger.choose(f0, f1, chose).mean()),
                     "payoff": float(ledger.choose(p0, p1, chose).mean())}
        if k != "RAW":
            values[k]["action_accuracy"] = float((actual[k] == a["action"]).mean())
    ac, hal = (values[k] for k in ("ACTIVE", "HALT_COMP"))
    improvement = min(values[k]["brier"] - ac["brier"] for k in ("RAW", "HALT_COMP"))
    gain_q = min(values[k]["query"] - ac["query"] for k in ("RAW", "HALT_COMP"))
    gain_p = min(ac["payoff"] - values[k]["payoff"] for k in ("RAW", "HALT_COMP"))
    return {"valid": bool(valid), "values": values,
            "record": bool(ac["action_accuracy"] >= .95 and ac["action_accuracy"] - hal["action_accuracy"] >= .20
                           and improvement >= .005 and ac["brier"] - values["LATCH"]["brier"] <= .002),
            "joint": bool(gain_q >= .005 and gain_p >= .01),
            "alarm_flip": float(((probabilities["HALT_COMP"] > threshold) != a["alarm"]).mean()),
            "brier_gain": float(improvement), "q_gain": float(gain_q), "p_gain": float(gain_p)}


def execute(seed, cfg, grouped, fits, threshold, shifted, offsets=OFFSETS):
    outcomes, valid = {k: [] for k in ARMS}, True
    for off in offsets:
        donors = None
        for a in ARMS:
            t, okay = batch(seed, off, cfg, grouped, fits, threshold, shifted, a, donors)
            valid &= okay
            outcomes[a].append(t)
            if a == "HEALTHY":
                donors = t["current"]
    return {a: {k: np.concatenate([t[k] for t in z]) for k in z[0]} for a, z in outcomes.items()}, valid


def source_rows():
    rows = json.loads(SOURCE.read_text(encoding="utf-8"))["runs"]
    if tuple(r["seed"] for r in rows) != SEEDS or not all(r["valid"] for r in rows):
        raise ValueError("P6v archive incomplete")
    return ledger.source_rows()


def job(source, directory):
    torch.set_num_threads(1)
    seed = source[0]["seed"]
    cfg, group, fits, threshold, lineage = ledger.references(source)
    modal = modal_paid_channel(seed, cfg, source)
    data, records, valid = {}, {}, True
    for k, shift in (("MATCHED", False), ("SHIFTED", True)):
        t, ok = execute(seed, cfg, group, fits, threshold, shift)
        records[k] = measure(t, fits, group, threshold, modal)
        valid &= ok and records[k]["valid"]
        data.update({f"{k}_{a}": online.scheduled.live.live.continued.save_file(directory, seed, f"{k}_{a}", z)
                     for a, z in t.items()})
    print(f"{seed}: retained {records['SHIFTED']['record']}, audit {valid}, late benefit {records['SHIFTED']['joint']}", flush=True)
    return {"seed": seed, "lineage": lineage, "modal": modal, "valid": bool(valid), "traces": data, "result": records}


def report(runs):
    n = len(runs)
    valid = tuple(r["seed"] for r in runs) == SEEDS and all(r["valid"] for r in runs)
    lines = ["# P6x paid maintenance memory", "", f"Complete and valid {valid}.", ""]
    for c in ("MATCHED", "SHIFTED"):
        v = [r["result"][c] for r in runs]
        lines += [f"## {c}", "", f"Record gate {sum(x['record'] for x in v)}/{n}. Joint value {sum(x['joint'] for x in v)}/{n}.",
                  "", "| Readout | Action decoding accuracy | Fault Brier | Query error | Original payoff |",
                  "| --- | ---: | ---: | ---: | ---: |"]
        for a in DETECTORS:
            values = [r["values"][a] for r in v]
            acc = f"{median(x['action_accuracy'] for x in values):.2%}" if a != "RAW" else "—"
            lines.append(f"| {a} | {acc} | {median(x['brier'] for x in values):.5f} | "
                         f"{median(x['query'] for x in values):.3%} | {median(x['payoff'] for x in values):.5f} |")
        for k in ("alarm_flip", "brier_gain", "q_gain", "p_gain"):
            lines.append(f"{k.replace('_', ' ').capitalize()} {median(x[k] for x in v):+.5f}.")
        lines.append("")
    return "\n".join(lines)


def verify():
    torch.set_num_threads(1)
    raw = json.loads((OUT / "raw.json").read_text(encoding="utf-8"))
    if any(sha(p) != h for p, h in (raw["sources"] | raw["provenance"]["modules_sha256"]).items()):
        raise ValueError("Source hash mismatch")
    for source, r in zip(source_rows(), raw["runs"], strict=True):
        cfg, grouped, fits, threshold, lineage = ledger.references(source)
        modal = modal_paid_channel(r["seed"], cfg, source)
        if lineage != r["lineage"] or modal != r["modal"]:
            raise ValueError("Reader lineage differs")
        read = online.scheduled.live.live.continued.read_file
        for c in ("MATCHED", "SHIFTED"):
            t = {a: read(r["traces"][f"{c}_{a}"]) for a in ARMS}
            if measure(t, fits, grouped, threshold, modal) != r["result"][c]:
                raise ValueError("Neural record or matched late outcomes differ")
    if (OUT / "REPORT.md").read_text(encoding="utf-8") != report(raw["runs"]):
        raise ValueError("Report differs")
    print("Replayed neural records, detector controls, and paired late outcomes")


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument("--verify", action="store_true")
    if parser.parse_args().verify:
        verify()
        return
    prov = record("run_p6x_paid_maintenance_memory")
    if not prov["tracked_tree_clean"]:
        raise SystemExit("Commit the design before running the worlds")
    directory = OUT / "artifacts"
    directory.mkdir(parents=True, exist_ok=False)
    raw = {"provenance": prov, "sources": {p: sha(p) for p in SOURCES}, "runs": []}
    with ProcessPoolExecutor(max_workers=4, mp_context=multiprocessing.get_context("spawn")) as pool:
        for f in as_completed(pool.submit(job, s, str(directory)) for s in source_rows()):
            raw["runs"].append(f.result())
    raw["runs"].sort(key=lambda r: r["seed"])
    (OUT / "raw.json").write_bytes((json.dumps(raw, indent=2) + "\n").encode())
    (OUT / "REPORT.md").write_bytes(report(raw["runs"]).encode())
    print(report(raw["runs"]))


if __name__ == "__main__":
    main()
