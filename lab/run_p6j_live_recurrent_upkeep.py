"""Cross the later maintainer after a first live witness-guided correction."""

import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
import json
import multiprocessing
from pathlib import Path
from statistics import median
from unittest.mock import patch

import numpy as np
import torch

import run_p6g_live_cue_and_repair as live
from tools.provenance import record
from trackc_swap.calibdisc import auc
from trackc_swap.monitor_forecast import SEEDS, sha

paired, prior, streaming = live.paired, live.prior, live.streaming
OUT = Path("p6j_live_recurrent_upkeep/discovery")
OFFSETS = range(4100, 4106)
SOURCE = live.OUT / "raw.json"
SOURCES = ("../docs/P6J_LIVE_RECURRENT_UPKEEP_PROTOCOL.md", "run_p6j_live_recurrent_upkeep.py",
           "test_p6j_live_recurrent_upkeep.py", str(SOURCE), *live.SOURCES)
CROSSES = ("OWN", "YOKE", "OWN_CROSS", "YOKE_CROSS")


def payload(mask):
    return mask * (mask.cumsum(dim=1) <= 4)


@torch.no_grad()
def references(seed, row):
    inputs, model, basis, p, late_cutoff, lineage = live.references(seed, row)
    train = json.loads(streaming.P5R.read_text(encoding="utf-8"))["runs"]
    item = next(x["train"] for x in train if x["seed"] == seed)
    raw = live.continued.read_file(item)
    t = {"history_audit": raw["trace"], "batch": raw["batch"]}
    slots, _, _, permission, _, _ = paired.prep(seed, t, inputs, True)
    m = model.carrier
    h = slots.new_zeros((len(slots), prior.WIDTH))
    for j in range(3):
        h = m.controller.cell(slots[:, j], h)
    permit = permission[:, 0]
    first = paired.contacts.contacts(m.logits(m.first, h, permit, torch.zeros_like(permit)), permit)
    h = m.controller.cell(slots[:, 3], paired.previous.acquired.wear(h, first, 4))
    z = live.dual.pair_wear(h, payload(first), model.directions, 4) @ basis
    events = paired.previous.events_for(seed, t["batch"], 11_000)
    current = z + torch.from_numpy(events["jitter"])
    expected = z @ p + torch.from_numpy(events["witness_noise"])
    cutoff = float(np.quantile((expected - current @ p).abs().sum(dim=1).numpy(), .80))
    return (inputs, model, basis, p, cutoff, late_cutoff), lineage


def fault(nominal, events, j, donor_bank):
    current = nominal + torch.from_numpy(events["jitter"][j])
    if donor_bank is not None:
        kinds, coord = events["type"][j], events["coord"][j]
        swapped, erased = np.flatnonzero(kinds == 1), np.flatnonzero(kinds == 2)
        donor = events["partner"][j[swapped]]
        current[swapped[:, None], coord[swapped]] = torch.from_numpy(donor_bank[donor[:, None], coord[swapped]])
        current[erased[:, None], coord[erased]] = 0.
    return current


def batch(seed, off, args, first_rule, paid, healthy=None, yoke_spend=None, late_map=None):
    inputs, model, basis, p, cutoff, late_cutoff = args
    state, direction, _, stats, params = inputs
    n = streaming.CFG.n_envs
    group = np.full(n, off)
    permission = paired.previous.reserve.tape_permissions(seed, {"batch": group})
    axes = model.directions
    early_event, late_event = (paired.previous.events_for(seed, group, k) for k in (11_000, 20_000))
    query = np.random.default_rng(np.random.SeedSequence([seed, off, 85107])).integers(0, 2, n)
    trace = {k: np.full((n, w), np.nan, dtype=np.float32) for k, w in
             (("early_current", 24), ("early_prediction", 2), ("middle", 24), ("nominal", 24),
              ("current", 24), ("prediction", 2), ("first", 24), ("map", 24))}
    trace |= {k: np.zeros(n, dtype=bool) for k in ("early_spent", "early_alarm", "late_spent", "late_alarm")}
    trace |= {"work": np.zeros((n, 2), dtype=np.int16), "seen": np.zeros((n, 2), dtype=np.int8),
              "score": np.full(n, np.nan), "answer": np.full(n, np.nan), "query": query,
              "fault1": early_event["type"] if healthy is not None else np.zeros(n, dtype=np.int8),
              "fault2": late_event["type"] if healthy is not None else np.zeros(n, dtype=np.int8)}
    original = streaming.Carrier
    pre_wear = paired.previous.acquired.wear
    physical = model.carrier
    pair_wear = live.dual.pair_wear

    class RecurrentCarrier(original):
        @torch.no_grad()
        def observe(self, ids, slot, samples):
            ret = ids[(slot == 5) | (slot == 6)]
            for k in (4, 5, 6, 8):
                j = ids[slot == k]
                if not len(j):
                    continue
                h = self.h[j]
                early = permission[j, 0]
                if k == 4:
                    first = paired.contacts.contacts(physical.logits(physical.first, h, early, torch.zeros_like(early)), early)
                    trace["first"][j] = first.numpy()
                    h = pre_wear(h, first, 4)
                else:
                    first = torch.from_numpy(trace["first"][j])
                    h = pair_wear(h, payload(first) if k == 5 else first, axes, 4)
                trace["work"][j, 0] += first.sum(dim=1).numpy().astype(np.int16) * 4
                if k == 5:
                    nominal = h @ basis
                    pred = nominal @ p + torch.from_numpy(early_event["witness_noise"][j])
                    observed = fault(nominal, early_event, j, healthy["early_current"] if healthy is not None else None)
                    residual = pred - observed @ p
                    alarm = residual.abs().sum(dim=1) > cutoff
                    if first_rule == "OWN":
                        spend = alarm
                    elif first_rule == "YOKE":
                        spend = torch.from_numpy(yoke_spend[j])
                    else:
                        spend = torch.zeros_like(alarm)
                    h = (observed + (residual * spend[:, None]) @ p.T) @ basis.T
                    trace["early_current"][j], trace["early_prediction"][j] = observed.numpy(), pred.numpy()
                    trace["early_alarm"][j], trace["early_spent"][j] = alarm.numpy(), spend.numpy()
                    trace["seen"][j, 0] += 1
                if k == 8:
                    available = permission[j, 1] & ~first.bool()
                    selected = (paired.contacts.contacts(physical.logits(physical.second, h, available, early), available)
                                if late_map is None else torch.from_numpy(late_map[j]))
                    nominal = pair_wear(h @ basis, payload(selected), basis.T @ axes, 16)
                    pred = nominal @ p + torch.from_numpy(late_event["witness_noise"][j])
                    observed = fault(nominal, late_event, j, healthy["current"] if healthy is not None else None)
                    residual = pred - observed @ p
                    score = model(observed, residual.abs())[1].sigmoid()
                    z = observed + (residual if paid else torch.zeros_like(residual)) @ p.T
                    answer = model(z, (pred - z @ p).abs())[0].sigmoid()[torch.arange(len(j)), query[j]]
                    trace["answer"][j], trace["score"][j] = answer.numpy(), score.numpy()
                    trace["late_alarm"][j], trace["late_spent"][j] = (score > late_cutoff).numpy(), paid
                    trace["seen"][j, 1] += 1
                    trace["work"][j, 1] += selected.sum(dim=1).numpy().astype(np.int16) * 16
                    for key, val in (("middle", h), ("nominal", nominal), ("current", observed),
                                     ("prediction", pred), ("map", selected)):
                        trace[key][j] = val.numpy()
                    h = z @ basis.T
                self.h[j] = h
            worn = self.h[ret].clone()
            super().observe(ids, slot, samples)
            self.h[ret] = live.dual.retain_pair(worn, self.h[ret], axes)

    with (patch.object(streaming, "Carrier", RecurrentCarrier),
          patch.object(streaming, "make_runner", prior.independent_runner),
          patch.object(streaming.live, "ConsumerWorld", prior.RowLocalWorld),
          patch.object(torch, "multinomial", prior.categorical)):
        tape, valid = streaming.batch_trace(seed, state, direction, physical.controller, stats, params, "CARRY", off)
    target = tape["history_audit"][np.arange(n), np.asarray(paired.QUERIES)[query], 3].astype(bool)
    ok = (np.all(trace["work"] == 96) and np.all(trace["seen"] == 1)
          and not trace["first"][~permission[:, 0].numpy()].any()
          and not trace["map"][(~permission[:, 1].numpy()) | trace["first"].astype(bool)].any()
          and np.isfinite(trace["answer"]).all() and np.isfinite(trace["score"]).all())
    return tape | trace | {"target": target}, bool(valid[0] and ok)


def gate(map_motion, alarm_motion, direct_auc, map_auc, query_gain, payoff_gain):
    return {"mediation": bool(map_motion >= .05 and alarm_motion >= .01),
            "beneficial": bool(np.mean(direct_auc) >= .025 and min(direct_auc) > 0.
                               and np.mean(map_auc) >= .015 and query_gain >= .005 and payoff_gain >= 0.)}


def same(left, right, keys, rows=slice(None)):
    return all(np.array_equal(left[k][rows], right[k][rows]) for k in keys)


def score(arms):
    healthy = arms["HEALTHY"]
    base, control = (arms[f"{k}_STAY"] for k in ("OWN", "YOKE"))
    group = base["batch"]
    valid = (np.array_equal(np.bincount(group, weights=base["early_spent"]), np.bincount(group, weights=control["early_spent"]))
             and np.array_equal(base["early_spent"], base["early_alarm"]))
    early = ("early_current", "early_prediction", "early_alarm", "first", "query", "target", "batch", "fault1",
             "fault2", "work", "history_audit", "when")
    locked = (*early, "early_spent", "middle", "map", "current", "nominal", "prediction", "score", "late_alarm")
    valid &= all(same(base, t, early) for k, t in arms.items() if k != "HEALTHY")
    valid &= same(base, healthy, ("first", "query", "batch", "target", "work", "history_audit"))
    flip = np.any(base["map"] != control["map"], axis=1)
    change, by = [], {}
    for a in CROSSES:
        s, p = arms[f"{a}_STAY"], arms[f"{a}_PAID"]
        valid &= same(s, p, locked) and not s["late_spent"].any() and p["late_spent"].all()
        if a.endswith("_CROSS"):
            recipient, donor = (base, control) if a == "OWN_CROSS" else (control, base)
            valid &= same(s, recipient, ("middle", "early_spent"))
            valid &= same(s, donor, ("map",))
            valid &= same(s, recipient, ("nominal", "current", "score", "answer"), ~flip)
            change.append(float(np.mean(s["late_alarm"] != recipient["late_alarm"])))
        f, y, score = s["fault2"], s["target"], s["score"]
        gives = np.mean((s["answer"] > .5) != y) - np.mean((p["answer"] > .5) != y)
        values = p["payoff"].sum(axis=1) - s["payoff"].sum(axis=1)
        by[a] = {"auc": [auc(score[f == k], score[f == 0]) for k in (1, 2)], "query_gain": float(gives),
                 "payoff_gain": float(values.mean()), "cutoff_action": float(s["late_alarm"].mean())}
    direct_auc = np.subtract(by["OWN"]["auc"], by["YOKE"]["auc"])
    map_auc = (np.subtract(by["OWN"]["auc"], by["OWN_CROSS"]["auc"])
               + np.subtract(by["YOKE_CROSS"]["auc"], by["YOKE"]["auc"])) / 2.
    q, p = (by["OWN"][k] - by["YOKE"][k] for k in ("query_gain", "payoff_gain"))
    motion, alarm = float(flip.mean()), float(np.mean(change))
    return {"valid": bool(valid), "map_motion": motion, "alarm_motion": alarm, "auc_gain": direct_auc.tolist(),
            "map_auc": map_auc.tolist(), "query_gain": q, "payoff_gain": p, "arms": by,
            "early_spend": float(base["early_spent"].mean()),
            "early_disagreement": float((base["early_spent"] != control["early_spent"]).mean()),
            **gate(motion, alarm, direct_auc, map_auc, q, p)}


def run_group(seed, offset, args):
    t, ok = batch(seed, offset, args, "NONE", False)
    result = {"HEALTHY": t}
    yoke_spend = None
    for a in CROSSES:
        own = a.startswith("OWN")
        donor = ("YOKE" if own else "OWN") + "_STAY"
        chosen = result[donor]["map"] if a.endswith("CROSS") else None
        for paid in (False, True):
            name = f"{a}_{'PAID' if paid else 'STAY'}"
            result[name], valid = batch(seed, offset, args, "OWN" if own else "YOKE", paid, t, yoke_spend, chosen)
            ok &= valid
            if name == "OWN_STAY":
                partner = prior.donors(seed, offset + 85140, len(t["batch"]))
                yoke_spend = result[name]["early_spent"][partner]
    return result, ok


def source_rows():
    p6g = json.loads(SOURCE.read_text(encoding="utf-8"))["runs"]
    if tuple(r["seed"] for r in p6g) != SEEDS or not all(r["valid"] for r in p6g):
        raise ValueError("P6g archive incomplete")
    return live.source_rows()


def job(row, directory):
    torch.set_num_threads(1)
    seed = row["seed"]
    args, lineage = references(seed, row)
    parts, checks = zip(*(run_group(seed, b, args) for b in OFFSETS))
    arms = {k: {name: np.concatenate([p[k][name] for p in parts]) for name in parts[0][k]} for k in parts[0]}
    result = score(arms)
    save = live.continued.save_file
    print(f"{seed}: matched {result['valid']}, mediator {result['mediation']}, benefit {result['beneficial']}", flush=True)
    return {"seed": seed, "lineage": lineage, "valid": bool(all(checks) and result["valid"]),
            "cutoff": list(args[-2:]), "result": result,
            "traces": {k: save(directory, seed, k, t) for k, t in arms.items()}}


def report(runs):
    rows = [r["result"] for r in runs]
    n = len(rows)
    valid = tuple(r["seed"] for r in runs) == SEEDS and all(r["valid"] for r in runs)
    lines = ["# P6j live recurrent upkeep", "", f"Complete and valid {valid}.",
             f"Map mediation {sum(r['mediation'] for r in rows)}/{n}. "
             f"Beneficial recurrence {sum(r['beneficial'] for r in rows)}/{n}.", "",
             "| Observable | Median |", "| --- | ---: |"]
    for k in ("early_spend", "early_disagreement", "map_motion", "alarm_motion", "query_gain", "payoff_gain"):
        lines.append(f"| {k.replace('_', ' ').capitalize()} | {median(r[k] for r in rows):+.5f} |")
    for k in ("auc_gain", "map_auc"):
        m = " / ".join(f"{median(r[k][i] for r in rows):+.5f}" for i in (0, 1))
        lines.append(f"| {k.replace('_', ' ').capitalize()} overwrite / erasure | {m} |")
    return "\n".join(lines) + "\n"


def verify():
    torch.set_num_threads(1)
    raw = json.loads((OUT / "raw.json").read_text(encoding="utf-8"))
    if any(sha(p) != h for p, h in (raw["sources"] | raw["provenance"]["modules_sha256"]).items()):
        raise ValueError("Source hash mismatch")
    for source, z in zip(source_rows(), raw["runs"], strict=True):
        args, lineage = references(z["seed"], source)
        tapes = {k: live.continued.read_file(v) for k, v in z["traces"].items()}
        if lineage != z["lineage"] or list(args[-2:]) != z["cutoff"] or score(tapes) != z["result"]:
            raise ValueError("Cutoffs, matched arms or score differ")
    if (OUT / "REPORT.md").read_text(encoding="utf-8") != report(raw["runs"]):
        raise ValueError("Report differs")
    print("Replayed early thresholds, crossed-maintainer audits and live outcome contrasts")


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument("--verify", action="store_true")
    if parser.parse_args().verify:
        verify()
        return
    provenance = record("run_p6j_live_recurrent_upkeep")
    if not provenance["tracked_tree_clean"]:
        raise SystemExit("Commit design before collecting trials")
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
