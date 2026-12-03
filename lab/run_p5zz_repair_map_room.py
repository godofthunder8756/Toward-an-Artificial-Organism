"""Enumerate the immediate feasible neighborhood of the second upkeep map."""

import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
import json
import multiprocessing
from pathlib import Path
from statistics import median

import numpy as np
import torch

import run_p5z_maintainer as prior
import run_p5zy_recurrent_witness as recurrent
from tools.provenance import record
from trackc_swap.monitor_forecast import SEEDS, sha

OUT = Path("p5zz_repair_map_room/audit")
SOURCE = recurrent.OUT / "raw.json"
SOURCES = ("../docs/P5ZZ_REPAIR_MAP_ROOM_PROTOCOL.md", "run_p5zz_repair_map_room.py",
           "test_p5zz_repair_map_room.py", str(SOURCE), *recurrent.SOURCES)


def neighbors(mask, feasible):
    n, width = mask.shape
    rows = np.arange(n)
    installed = np.where(mask)[1].reshape(n, prior.CONNECTIONS)
    free = feasible & ~mask.astype(bool)
    choices = np.argsort(~free, axis=1, kind="stable")
    size = free.sum(axis=1)
    yield mask, np.ones(n, dtype=bool)
    for drop in installed.T:
        for index in range(int(size.max())):
            m = mask.copy()
            use = size > index
            m[rows[use], drop[use]] = 0
            m[rows[use], choices[use, index]] = 1
            yield m, use


def stats(base, clean, minimum, maximum, benefit_span, joint, clear, counts):
    def rates(d):
        return [float(d[:, 0].mean()), float(d[clear, 1].mean())]

    gain = rates(base - minimum)
    joint_gain = float((base.mean(axis=1) - joint).mean())
    return {"gain": gain, "joint_gain": joint_gain, "span": rates(maximum - minimum),
            "base_error": rates(base), "exact_carrier_gain": rates(clean), "repair_benefit_span": rates(benefit_span),
            "options_median": float(np.median(counts)), "options_min": int(counts.min()),
            "options_max": int(counts.max()), "room": min(*gain, joint_gain) >= .005}


@torch.no_grad()
def audit_row(row):
    torch.set_num_threads(1)
    seed = row["seed"]
    inputs, model, basis, _, p, _, lineage = recurrent.references(seed)
    if lineage != row["lineage"]:
        raise ValueError("P5zy model lineage differs")
    tape = prior.read_file(row["world"])
    data = prior.read_file(row["intervention"])
    _, _, _, slots, local, reader = recurrent.first_state(seed, tape, inputs, model)
    events = recurrent.events_for(seed, tape["batch"], 10_000)
    live = recurrent.live
    fault_bank = recurrent.stage(live.read_projection(data["HEALTHY_middle"], basis),
                                 data["HEALTHY_map"], p, events, 16)[0]
    latent = live.read_projection(data["OWN_middle"], basis)
    target, clear = data["reference_head"], tape["clear"]

    def read(z):
        return recurrent.output_values(torch.from_numpy(live.read_projection(z, basis.T)),
                                       slots[:, 6:9], local, model.controller, reader).numpy()

    def mismatch(z):
        return recurrent.repair.losses(target, z, clear)

    feasible, mask = data["feasible"], data["OWN_map"]
    counts = np.zeros(len(mask), dtype=np.int16)
    base = mismatch(data["OWN_OWN_paid_head"])
    minimum, maximum, joint = base.copy(), base.copy(), base.mean(axis=1)
    uncorrected = mismatch(data["OWN_OWN_unpaid_head"])
    clean = uncorrected - mismatch(read(data["OWN_OWN_nominal"]))
    least, most = (uncorrected - base).copy(), (uncorrected - base).copy()
    for i, (candidate, use) in enumerate(neighbors(mask, feasible)):
        nominal, witness, work = recurrent.stage(latent, candidate, p, events, 16)
        observed = recurrent.damage(nominal, fault_bank, events)
        unpaid = read(observed)
        head = read(recurrent.repair.correct(observed, witness, p))
        if (candidate[~feasible].any() or not np.all(work == 96)
                or not np.all(candidate.sum(axis=1) == prior.CONNECTIONS)
                or (i and not np.all(np.count_nonzero(candidate[use] != mask[use], axis=1) == 2))):
            raise ValueError("Illegal contact or mismatched work")
        if i == 0 and (not np.array_equal(head, data["OWN_OWN_paid_head"])
                       or not np.array_equal(unpaid, data["OWN_OWN_unpaid_head"])):
            raise ValueError("Deployed map counterfactuals differ")
        value = mismatch(head)
        benefit = mismatch(unpaid) - value
        minimum[use] = np.minimum(minimum[use], value[use])
        maximum[use] = np.maximum(maximum[use], value[use])
        least[use] = np.minimum(least[use], benefit[use])
        most[use] = np.maximum(most[use], benefit[use])
        joint[use] = np.minimum(joint[use], value[use].mean(axis=1))
        counts += use
    if not np.array_equal(counts, 1 + prior.CONNECTIONS * (feasible.sum(axis=1) - prior.CONNECTIONS)):
        raise ValueError("Incomplete contact enumeration")
    return {"seed": seed, **stats(base, clean, minimum, maximum, most - least, joint, clear, counts)}


def compute():
    previous = json.loads(SOURCE.read_text(encoding="utf-8"))["runs"]
    if tuple(r["seed"] for r in previous) != SEEDS or not all(r["valid"] for r in previous):
        raise ValueError("P5zy archive incomplete")
    with ProcessPoolExecutor(max_workers=4, mp_context=multiprocessing.get_context("spawn")) as pool:
        return sorted((f.result() for f in as_completed(pool.submit(audit_row, row) for row in previous)),
                      key=lambda row: row["seed"])


def report(rows):
    n = len(rows)
    lines = ["# P5zz second-maintainer repair map room", "",
             f"All {n} audited. Room in {sum(r['room'] for r in rows)}/{n} substrates.", "",
             "| Measure | Repair | Available report |", "| --- | ---: | ---: |"]
    for a in ("base_error", "span", "repair_benefit_span", "gain", "exact_carrier_gain"):
        vals = " | ".join(f"{median(r[a][j] for r in rows):+.3%}" for j in (0, 1))
        lines.append(f"| {a.replace('_', ' ').capitalize()} | {vals} |")
    lines.extend(("", f"Joint hindsight gain {median(r['joint_gain'] for r in rows):+.3%}.",
                  f"Median candidate count {median(r['options_median'] for r in rows):g}."))
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument("--verify", action="store_true")
    if parser.parse_args().verify:
        raw = json.loads((OUT / "raw.json").read_text(encoding="utf-8"))
        if any(sha(p) != h for p, h in (raw["sources"] | raw["provenance"]["modules_sha256"]).items()):
            raise ValueError("Source hash mismatch")
        rows = compute()
        if rows != raw["rows"] or report(rows) != (OUT / "REPORT.md").read_text(encoding="utf-8"):
            raise ValueError("Neighborhood result differs")
        print("Replayed the complete one-exchange neighborhood and both deployed heads exactly")
        return
    prov = record("run_p5zz_repair_map_room")
    if not prov["tracked_tree_clean"]:
        raise SystemExit("Commit design before computing ceilings")
    OUT.mkdir(parents=True, exist_ok=False)
    rows = compute()
    raw = {"provenance": prov, "sources": {p: sha(p) for p in SOURCES}, "rows": rows}
    (OUT / "raw.json").write_bytes((json.dumps(raw, indent=2) + "\n").encode())
    (OUT / "REPORT.md").write_bytes(report(rows).encode())
    print(report(rows))


if __name__ == "__main__":
    main()
