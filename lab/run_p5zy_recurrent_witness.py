"""Test a witness-to-repair-to-wiring path over two upkeep intervals."""

import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
import json
import multiprocessing
from pathlib import Path
from statistics import median
from unittest.mock import patch

import numpy as np
import torch

import run_p5z_maintainer as prior
import run_p5zh_specialists as worlds
import run_p5zl_joint_carrier as acquired
import run_p5zq_contact_reserve as reserve
import run_p5zr_live_reserve as wiring
import run_p5zs_internal_witness as witness
import run_p5zt_witness_repair as repair
import run_p5zu_live_witness as live
from run_p5u_functional import output_values
from tools.provenance import record
from trackc_swap.calibdisc import auc
from trackc_swap.monitor_forecast import SEEDS, sha

OUT = Path("p5zy_recurrent_witness/discovery")
OFFSETS = range(3300, 3308)
SOURCES = ("../docs/P5ZY_RECURRENT_WITNESS_PROTOCOL.md", "run_p5zy_recurrent_witness.py",
           "test_p5zy_recurrent_witness.py", *live.SOURCES)
CROSSES = ("OWN_OWN", "OWN_YOKE", "YOKE_OWN", "YOKE_YOKE")


def wear(state, mask, ticks):
    return acquired.wear(torch.from_numpy(state), torch.from_numpy(mask), ticks).numpy()


def stage(state, mask, projector, events, ticks):
    payload = witness.payload(mask)
    nominal = wear(state, payload, ticks)
    expected = live.read_projection(nominal, projector) + events["witness_noise"]
    return nominal + events["jitter"], expected, (payload.sum(axis=1).astype(np.int16) + 2) * ticks


def damage(healthy, source, events):
    observed = healthy.copy()
    overwrite = np.flatnonzero(events["type"] == 1)
    erase = np.flatnonzero(events["type"] == 2)
    cols = events["coord"][overwrite]
    observed[overwrite[:, None], cols] = source[events["partner"][overwrite, None], cols]
    observed[erase[:, None], events["coord"][erase]] = 0.
    return observed


def discrepancy(state, prediction, projector):
    return np.abs(prediction - live.read_projection(state, projector)).sum(axis=1)


def events_for(seed, group, shift):
    combined = {}
    for b in np.unique(group):
        ids = np.flatnonzero(group == b)
        part = live.faults(seed, int(b) + shift, len(ids))
        part["partner"] = ids[part["partner"]]
        for key, value in part.items():
            if key not in combined:
                combined[key] = np.empty((len(group), *value.shape[1:]), dtype=value.dtype)
            combined[key][ids] = value
    return combined


@torch.no_grad()
def first_state(seed, tape, inputs, model):
    _, _, _, stats, params = inputs
    slots, local, reader = acquired.data(tape["history_audit"], stats, params)
    h = slots.new_zeros((len(slots), prior.WIDTH))
    for j in range(3):
        h = model.controller.cell(slots[:, j], h)
    permits = reserve.tape_permissions(seed, tape).numpy()
    first = wiring.select(model, model.first, h.numpy(), permits[:, 0], np.zeros_like(permits[:, 0]))
    return h.numpy(), first, permits, slots, local, reader


@torch.no_grad()
def advance(state, first, slots, model):
    carried = torch.from_numpy(state)
    mask = torch.from_numpy(first)
    for j in range(3, 6):
        if j > 3:
            carried = acquired.wear(carried, mask, 4)
        carried = model.controller.cell(slots[:, j], carried)
    return acquired.wear(carried, mask, 4).numpy()


def references(seed):
    *inputs, source = prior.streaming.load(seed)
    models, model_hash = wiring.fits(seed, inputs[2])
    basis, basis_hash = acquired.get_basis(seed)
    late_projection, witness_hash = repair.projection_for(seed)
    model = models["STATE"]
    catalog = json.loads(prior.streaming.P5R.read_text(encoding="utf-8"))
    item = next(row["train"] for row in catalog["runs"] if row["seed"] == seed)
    with np.load(item["path"], allow_pickle=False) as saved:
        t = {"history_audit": saved["trace"], "batch": saved["batch"]}
    h, m, _, _, _, _ = first_state(seed, t, inputs, model)
    p = witness.projection(wear(h, witness.payload(m), 4))
    nominal, expected, _ = stage(h, m, p, events_for(seed, t["batch"], 0), 4)
    cutoff = float(np.quantile(discrepancy(nominal, expected, p), .80))
    return inputs, model, basis.numpy(), p, late_projection, cutoff, [source, model_hash, basis_hash, witness_hash]


@torch.no_grad()
def evaluate(seed, tape, inputs, model, basis, p1, p2, cutoff):
    h, first, permits, slots, local, reader = first_state(seed, tape, inputs, model)
    early_event = events_for(seed, tape["batch"], 0)
    late_event = events_for(seed, tape["batch"], 10_000)
    healthy, w1, early_work = stage(h, first, p1, early_event, 4)
    damaged = damage(healthy, healthy, early_event)
    own = discrepancy(damaged, w1, p1) > cutoff
    yoke = own[early_event["partner"]]
    corrected = repair.correct(damaged, w1, p1)
    post = {"HEALTHY": healthy, "OWN": np.where(own[:, None], corrected, damaged),
            "YOKE": np.where(yoke[:, None], corrected, damaged)}
    middle = {k: advance(u, first, slots, model) for k, u in post.items()}
    feasible = permits[:, 1] & ~first.astype(bool)
    maps = {k: wiring.select(model, model.second, z, feasible, permits[:, 0]) for k, z in middle.items()}

    def head(z):
        native = live.read_projection(z, basis.T)
        return output_values(torch.from_numpy(native), slots[:, 6:9], local, model.controller, reader).numpy()

    def late(carrier, contact):
        return stage(live.read_projection(middle[carrier], basis), maps[contact], p2, late_event, 16)

    donor_bank, _, _ = late("HEALTHY", "HEALTHY")
    target = head(donor_bank)
    data = {"early_own": own, "early_yoke": yoke, "first": first, "feasible": feasible, "reference_head": target,
            "early_fault": early_event["type"], "late_fault": late_event["type"]}
    data.update({f"{a}_middle": z for a, z in middle.items()})
    data.update({f"{a}_map": m for a, m in maps.items()})
    for name in CROSSES:
        carrier, contact = name.split("_")
        nominal, w2, paid = late(carrier, contact)
        observed = damage(nominal, donor_bank, late_event)
        restored = repair.correct(observed, w2, p2)
        arrays = {"nominal": nominal, "prediction": w2, "before": observed, "after": restored,
                  "nominal_score": discrepancy(nominal, w2, p2), "fault_score": discrepancy(observed, w2, p2),
                  "unpaid_head": head(observed), "paid_head": head(restored), "work": paid}
        data.update({f"{name}_{k}": v for k, v in arrays.items()})
    data["early_work"] = early_work + first.sum(axis=1).astype(np.int16) * 12
    return data


def summarize(tape, data):
    group, clear, target = tape["batch"], tape["clear"], data["reference_head"]
    m1, m2 = (data[f"{a}_map"] for a in ("OWN", "YOKE"))
    changed = np.any(m1 != m2, axis=1)
    own, yoke = data["early_own"], data["early_yoke"]
    late_fault = data["late_fault"]
    valid = np.array_equal(np.bincount(group, weights=own), np.bincount(group, weights=yoke))
    valid &= bool(np.all(data["early_work"] == 96))
    for a in ("HEALTHY", "OWN", "YOKE"):
        m = data[f"{a}_map"]
        valid &= bool(np.all(m.sum(axis=1) == 6) and not m[~data["feasible"]].any())
    metrics, benefit = {}, {}
    for a in CROSSES:
        z = {k.removeprefix(a + "_"): v for k, v in data.items() if k.startswith(a + "_")}
        valid &= bool(np.all(z["work"] == 96) and np.isfinite(z["paid_head"]).all())
        valid &= bool(np.array_equal(z["before"][late_fault == 0], z["nominal"][late_fault == 0]))
        delta = repair.losses(target, z["unpaid_head"], clear) - repair.losses(target, z["paid_head"], clear)
        benefit[a] = delta
        before = np.square(z["before"] - z["nominal"]).sum(axis=1)
        after = np.square(z["after"] - z["nominal"]).sum(axis=1)
        metrics[a] = {"head_benefit": delta.mean(axis=0).tolist(),
                      "fault_recovery": float(1. - after[late_fault != 0].sum() / before[late_fault != 0].sum()),
                      "auc": [auc(z["fault_score"][late_fault == i], z["nominal_score"][late_fault == i]) for i in (1, 2)]}
    own_carrier = benefit["OWN_OWN"] - benefit["OWN_YOKE"]
    yoked_carrier = benefit["YOKE_OWN"] - benefit["YOKE_YOKE"]
    valid &= not bool(own_carrier[~changed].any() or yoked_carrier[~changed].any())
    mediated_change = (np.abs(own_carrier).mean() + np.abs(yoked_carrier).mean()) / 2
    mediated_gain = (own_carrier.mean() + yoked_carrier.mean()) / 2
    joint = (benefit["OWN_OWN"] - benefit["YOKE_YOKE"]).mean(axis=0)
    return {"valid": bool(valid), "map_flip": float(changed.mean()), "spend": float(own.mean()),
            "spend_disagreement": float((own != yoke).mean()), "crosses": metrics,
            "absolute_map_effect": float(mediated_change), "signed_map_effect": float(mediated_gain),
            "joint_gain": joint.tolist(),
            "map_effect_when_changed": float(mediated_gain / changed.mean()) if changed.any() else None,
            "map_gate": bool(changed.mean() >= .05 and mediated_change >= .002),
            "value_gate": bool(joint.mean() >= .003 and joint.min() > 0 and mediated_gain > 0)}


def job(seed, directory):
    torch.set_num_threads(1)
    *args, lineage = references(seed)
    with patch.object(worlds, "OFFSETS", OFFSETS):
        tape, valid = worlds.collect(seed, args[0])
    archive = evaluate(seed, tape, *args)
    results = summarize(tape, archive)
    print(f"{seed}: audit {results['valid']}, map {results['map_gate']}, value {results['value_gate']}", flush=True)
    return {"seed": seed, "lineage": lineage, "valid": valid and results["valid"], "results": results,
            "world": prior.save_file(directory, seed, "world", tape),
            "intervention": prior.save_file(directory, seed, "intervention", archive)}


def report(runs):
    rows = [r["results"] for r in runs]
    valid = tuple(r["seed"] for r in runs) == SEEDS and all(r["valid"] for r in runs)
    lines = ["# P5zy recurrent witness-guided maintenance", "", f"Complete and valid {valid}.",
             f"Map-path gate {sum(r['map_gate'] for r in rows)}/{len(rows)}. "
             f"Positive benefit gate {sum(r['value_gate'] for r in rows)}/{len(rows)}.", ""]
    for field in ("spend", "spend_disagreement", "map_flip", "absolute_map_effect", "signed_map_effect"):
        label = field.replace("_", " ").capitalize()
        lines.append(f"{label}, median {median(r[field] for r in rows):+.3%}.")
    lines.extend(("", "| Map cross | Repair benefit | Report benefit | Fault MSE recovered |",
                  "| --- | ---: | ---: | ---: |"))
    for a in CROSSES:
        g = [r["crosses"][a] for r in rows]
        v = [median(r["head_benefit"][i] for r in g) for i in (0, 1)]
        lines.append(f"| {a} | {v[0]:+.3%} | {v[1]:+.3%} | {median(r['fault_recovery'] for r in g):+.3%} |")
    joint = [median(r["joint_gain"][i] for r in rows) for i in (0, 1)]
    observed = [r["map_effect_when_changed"] for r in rows if r["map_effect_when_changed"] is not None]
    lines.extend(("", f"Own versus yoked median gains, repair {joint[0]:+.3%}, report {joint[1]:+.3%}."))
    if observed:
        lines.append(f"Paired map effect among map-changing lives, median {median(observed):+.3%}.")
    return "\n".join(lines) + "\n"


def verify():
    torch.set_num_threads(1)
    raw = json.loads((OUT / "raw.json").read_text(encoding="utf-8"))
    if any(sha(p) != h for p, h in (raw["sources"] | raw["provenance"]["modules_sha256"]).items()):
        raise ValueError("Source hash mismatch")
    for r in raw["runs"]:
        *args, lineage = references(r["seed"])
        tape = prior.read_file(r["world"])
        archive = evaluate(r["seed"], tape, *args)
        saved = prior.read_file(r["intervention"])
        if lineage != r["lineage"] or any(not np.array_equal(v, saved[k]) for k, v in archive.items()):
            raise ValueError("Circuit, cross or readout differs")
        if summarize(tape, archive) != r["results"]:
            raise ValueError("Scoring differs")
    if (OUT / "REPORT.md").read_text(encoding="utf-8") != report(raw["runs"]):
        raise ValueError("Report differs")
    print("Replayed both upkeep stages, spending, crossed maps, faults and readouts exactly")


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument("--verify", action="store_true")
    if parser.parse_args().verify:
        verify()
        return
    provenance = record("run_p5zy_recurrent_witness")
    if not provenance["tracked_tree_clean"]:
        raise SystemExit("Commit design before collecting the test")
    directory = OUT / "artifacts"
    directory.mkdir(parents=True, exist_ok=False)
    raw = {"provenance": provenance, "sources": {p: sha(p) for p in SOURCES}, "runs": []}
    with ProcessPoolExecutor(max_workers=4, mp_context=multiprocessing.get_context("spawn")) as pool:
        for future in as_completed(pool.submit(job, seed, str(directory)) for seed in SEEDS):
            raw["runs"].append(future.result())
    raw["runs"].sort(key=lambda r: r["seed"])
    (OUT / "raw.json").write_bytes((json.dumps(raw, indent=2) + "\n").encode())
    (OUT / "REPORT.md").write_bytes(report(raw["runs"]).encode())
    print(report(raw["runs"]))


if __name__ == "__main__":
    main()
