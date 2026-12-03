"""Deploy learned contact constraints and causal interventions during live behavior."""

import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
import json
import multiprocessing
from pathlib import Path
from statistics import median
import time
from unittest.mock import patch

import numpy as np
import torch

import run_p5s_streaming as streaming
import run_p5z_maintainer as prior
import run_p5zl_joint_carrier as acquired
import run_p5zn_moving_contacts as moving
from run_p5za_recurring import criteria
from tools.provenance import record
from trackc_swap.monitor_forecast import SEEDS, sha

OUT = Path("p5zo_live_moving/discovery")
OFFSETS = range(2400, 2406)
ARMS = {12: (*moving.MODES, "YOKE", "RESCUE", "HALT"), 9: moving.MODES}
SOURCES = ("../docs/P5ZO_LIVE_MOVING_CONTACTS_PROTOCOL.md", "run_p5zo_live_moving.py",
           "test_p5zo_live_moving.py", str(moving.OUT / "raw.json"), *moving.SOURCES)


def fit_for(seed, model):
    raw = json.loads((moving.OUT / "raw.json").read_text(encoding="utf-8"))
    item = next(r["trained"] for r in raw["runs"] if r["seed"] == seed)
    return moving.reconstruct(seed, model, prior.read_file(item)), item["sha256"]


def terminal_wear(h, selected, basis):
    projected = np.einsum("ij,jk->ik", h, basis)
    restored = acquired.wear(torch.from_numpy(projected), torch.from_numpy(selected), 16).numpy()
    return np.einsum("ij,kj->ik", restored, basis)


@torch.no_grad()
def first_map(model, h, available):
    return model.choose(model.first, torch.from_numpy(h), torch.from_numpy(available),
                        torch.from_numpy(np.zeros_like(available))).numpy()


@torch.no_grad()
def second_map(model, h, masks):
    return model.choose(model.second, torch.from_numpy(h), torch.from_numpy(masks[:, 1]),
                        torch.from_numpy(masks[:, 0])).numpy()


def batch(seed, offset, inputs, model, basis, cap, arm, reference=None):
    state, direction, _, stats, params = inputs
    n = streaming.CFG.n_envs
    masks = moving.tape_masks(seed, {"batch": np.full(n, offset)}, cap).numpy()
    before = np.full((n, prior.WIDTH), np.nan, dtype=np.float32)
    middle, late = before.copy(), before.copy()
    early = np.full_like(before, np.nan)
    proposal, installed, paid = early.copy(), early.copy(), early.copy()
    used = np.zeros((n, 2), dtype=np.int16)
    donor = prior.donors(seed, offset, n)
    base = streaming.Carrier
    basis = basis.numpy()

    class MovingCarrier(base):
        @torch.no_grad()
        def observe(self, ids, slot, samples):
            for k in (4, 5, 6, 8):
                rows = ids[slot == k]
                if not len(rows):
                    continue
                h = self.h[rows].numpy().copy()
                if k == 4:
                    before[rows] = h
                    signal = reference["before"][donor[rows]] if arm in ("YOKE", "RESCUE") else h
                    early[rows] = first_map(model, signal, masks[rows, 0])
                h = acquired.wear(torch.from_numpy(h), torch.from_numpy(early[rows]), 4).numpy()
                used[rows, 0] += 4 * prior.CONNECTIONS
                if k == 8:
                    middle[rows] = h
                    proposal[rows] = second_map(model, h, masks[rows])
                    installed[rows] = reference["installed"][rows] if arm == "RESCUE" else proposal[rows]
                    paid[rows] = 0 if arm == "HALT" else installed[rows]
                    h = terminal_wear(h, paid[rows], basis)
                    late[rows] = h
                    used[rows, 1] = paid[rows].sum(axis=1).astype(np.int16) * prior.TICKS
                self.h[rows] = torch.from_numpy(h)
            super().observe(ids, slot, samples)

    with (patch.object(streaming, "Carrier", MovingCarrier),
          patch.object(streaming, "make_runner", prior.independent_runner),
          patch.object(streaming.live, "ConsumerWorld", prior.RowLocalWorld),
          patch.object(torch, "multinomial", prior.categorical)):
        tape, check = streaming.batch_trace(seed, state, direction, model.controller, stats, params, "CARRY", offset)
    if not all(np.isfinite(z).all() for z in (before, middle, late)):
        raise ValueError("Live carrier omitted a maintenance interval")
    head = prior.head_values(late, tape["history_audit"], model.controller, stats, params)
    return {**tape, "before": before, "early": early, "middle": middle, "proposal": proposal,
            "installed": installed, "paid": paid, "late": late, "head": head, "donors": donor,
            "masks": masks, "power": used}, check


@torch.no_grad()
def state_replay(trace, intended, model, stats, params):
    x, _, _ = acquired.data(trace["history_audit"], stats, params)
    h = x.new_zeros((len(x), prior.WIDTH))
    for j in range(3):
        h = model.controller.cell(x[:, j], h)
    before = h.numpy()
    mask = torch.from_numpy(intended)
    for j in range(3, 6):
        h = model.controller.cell(x[:, j], acquired.wear(h, mask, 4))
    return before, acquired.wear(h, mask, 4).numpy()


def audit(seed, intact, all_arms, inputs, models, basis):
    _, _, _, stats, params = inputs
    basis = basis.numpy()
    checks = {"paired_context": True, "legality": True, "power": True, "selectors": True,
              "recurrence_intervention": True, "readout_replay": True, "available_tapes": True,
              "causal_input": True, "recurrent_state": True}
    max_error = 0.
    for cap, traces in all_arms.items():
        masks = moving.tape_masks(seed, intact, cap).numpy()
        ref = traces["STATE"]
        if cap == 12:
            checks["legality"] &= moving.audit(traces, masks)
            yoke, rescue, halt = (traces[a] for a in ("YOKE", "RESCUE", "HALT"))
            checks["causal_input"] &= all(np.array_equal(ref["before"], v["before"]) for v in (yoke, rescue, halt))
            checks["recurrence_intervention"] &= all(np.array_equal(yoke[k], rescue[k]) for k in ("before", "middle", "proposal"))
        for a, t in traces.items():
            model = models[a if a in moving.MODES else "STATE"]
            checks["paired_context"] &= all(np.array_equal(t[k], intact[k]) for k in ("history_audit", "clear", "batch"))
            checks["available_tapes"] &= np.array_equal(t["masks"], masks)
            checks["power"] &= bool(np.all(t["power"] == [96, 0 if a == "HALT" else 96]))
            checks["legality"] &= bool(np.all(t["early"].sum(axis=1) == 6) and not np.any(t["early"][~masks[:, 0]])
                                       and np.all(t["installed"].sum(axis=1) == 6)
                                       and not np.any(t["installed"][~masks[:, 1]]))
            expected_donor = moving.donors(seed, t["batch"])
            checks["causal_input"] &= np.array_equal(t["donors"], expected_donor)
            signal = ref["before"][expected_donor] if a in ("YOKE", "RESCUE") else t["before"]
            early = first_map(model, signal, masks[:, 0])
            proposed = second_map(model, t["middle"], masks)
            installed = ref["installed"] if a == "RESCUE" else proposed
            paid = np.zeros_like(installed) if a == "HALT" else installed
            checks["selectors"] &= all(np.array_equal(t[k], v) for k, v in
                                       (("early", early), ("proposal", proposed), ("installed", installed), ("paid", paid)))
            before, middle = state_replay(t, early, model, stats, params)
            max_error = max(max_error, float(np.abs(t["before"] - before).max()), float(np.abs(t["middle"] - middle).max()))
            z = terminal_wear(t["middle"], paid, basis)
            checks["readout_replay"] &= np.array_equal(t["late"], z)
            for offset in OFFSETS:
                select = t["batch"] == offset
                v = prior.head_values(z[select], t["history_audit"][select], model.controller, stats, params)
                checks["readout_replay"] &= np.array_equal(v, t["head"][select])
    checks["recurrent_state"] = max_error <= 3e-6
    return checks, max_error


def summary(intact, tapes):
    result = {}
    for cap, traces in tapes.items():
        live = {a: streaming.measure(t) for a, t in traces.items()} | {"INTACT": streaming.measure(intact)}
        indices = {a: moving.fidelity(intact, t) for a, t in traces.items()}
        gate = min(live["STATE"]["total"] - live[x]["total"] for x in ("AVAILABLE", "PRIORITY")) >= .01
        if cap == 12:
            out = moving.outcomes(intact, traces, traces["STATE"]["masks"])
        else:
            out = {"agreement": indices,
                   "relative": min(indices["STATE"][2] - indices[n][2] for n in ("AVAILABLE", "PRIORITY")) >= .01}
        result[str(cap)] = out | {"live": live, "live_relative": gate}
    return result


def job(seed, directory):
    torch.set_num_threads(1)
    *inputs, source = streaming.load(seed)
    basis, basis_hash = acquired.get_basis(seed)
    models, fit_hash = fit_for(seed, inputs[2])
    parts, baselines, valid = [], [], []
    for b in OFFSETS:
        intact, check = prior.batch(seed, b, inputs, {"fixed": np.array(0)}, "INTACT")
        baselines.append(intact)
        valid.append(check)
        one = {}
        for cap, arms in ARMS.items():
            for a in arms:
                model = models[a if a in moving.MODES else "STATE"]
                v, check = batch(seed, b, inputs, model, basis, cap, a, one.get((cap, "STATE")))
                one[cap, a] = v
                valid.append(check)
        parts.append(one)
    intact = {k: np.concatenate([t[k] for t in baselines]) for k in baselines[0]}
    tapes = {cap: {a: prior.join(parts, (cap, a)) for a in arms} for cap, arms in ARMS.items()}
    for group in tapes.values():
        for z in group.values():
            z["donors"] += np.repeat(np.arange(len(parts)) * streaming.CFG.n_envs, streaming.CFG.n_envs)
    checks, err = audit(seed, intact, tapes, inputs, models, basis)
    ratio = sum(x[2] for x in valid) / max(1, sum(x[1] for x in valid))
    passed = ratio >= .99 and all(c[0] for c in valid) and all(checks.values())
    print(f"{seed}: live constraint checks {sum(checks.values())}/{len(checks)}, state discrepancy {err:.2g}", flush=True)
    return {"seed": seed, "source": source, "basis_sha256": basis_hash, "fit_sha256": fit_hash,
            "valid": passed, "audit": checks, "state_error": err, "donor_application": ratio,
            "results": summary(intact, tapes),
            "intact": prior.save_file(directory, seed, "INTACT", intact),
            "tapes": {f"{cap}_{a}": prior.save_file(directory, seed, f"{cap}_{a}", v)
                      for cap, arms in tapes.items() for a, v in arms.items()}}


def report(runs):
    n = len(runs)
    valid = tuple(r["seed"] for r in runs) == SEEDS and all(r["valid"] for r in runs)
    lines = ["# P5zo live moving contacts", "", f"Complete and valid {valid}."]
    if not runs:
        return "\n".join(lines) + "\n"
    for cap in ARMS:
        rs = [r["results"][str(cap)] for r in runs]
        lines.extend(("", f"## {cap} usable contacts", "",
                      f"Relative agreement {sum(r['relative'] for r in rs)}/{n}. "
                      f"Joint live payoff {sum(r['live_relative'] for r in rs)}/{n}."))
        if cap == 12:
            values = [median(r["chain"][k] for r in rs) for k in ("second_map_flip", "repair_flip", "report_flip")]
            lines.append(f"Active dependence {sum(r['active'] for r in rs)}/{n}. "
                         f"Recurring cycle {sum(criteria(r['chain']) for r in rs)}/{n}.")
            lines.append(f"Median second map, repair and report change "
                         f"{values[0]:.2%}, {values[1]:.2%}, {values[2]:.2%}.")
        lines.extend(("", "| Arm | Median joint agreement | Median total payoff | Median slot-11 payoff |",
                      "| --- | ---: | ---: | ---: |"))
        for a in (*ARMS[cap], "INTACT"):
            agreement = "Reference" if a == "INTACT" else f"{median(r['agreement'][a][2] for r in rs):.2%}"
            total = median(r["live"][a]["total"] for r in rs)
            release = median(r["live"][a]["report_payoff"] for r in rs)
            lines.append(f"| {a} | {agreement} | {total:.5f} | {release:.5f} |")
    return "\n".join(lines) + "\n"


def verify():
    torch.set_num_threads(1)
    raw = json.loads((OUT / "raw.json").read_text(encoding="utf-8"))
    if any(sha(p) != h for p, h in (raw["sources"] | raw["provenance"]["modules_sha256"]).items()):
        raise ValueError("Source hash mismatch")
    for r in raw["runs"]:
        *inputs, source = streaming.load(r["seed"])
        basis, basis_hash = acquired.get_basis(r["seed"])
        models, fit_hash = fit_for(r["seed"], inputs[2])
        if (source, basis_hash, fit_hash) != (r["source"], r["basis_sha256"], r["fit_sha256"]):
            raise ValueError("Fit or source mismatch")
        baseline = prior.read_file(r["intact"])
        archives = {cap: {a: prior.read_file(r["tapes"][f"{cap}_{a}"]) for a in names}
                    for cap, names in ARMS.items()}
        checks, err = audit(r["seed"], baseline, archives, inputs, models, basis)
        if (checks, err, summary(baseline, archives)) != (r["audit"], r["state_error"], r["results"]):
            raise ValueError("Live evidence replay differs")
    if (OUT / "REPORT.md").read_bytes() != report(raw["runs"]).encode():
        raise ValueError("Report differs")
    print("Replayed all live availability constraints, contact maps, head outputs and payoff scores exactly")


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument("--verify", action="store_true")
    if parser.parse_args().verify:
        verify()
        return
    provenance = record("run_p5zo_live_moving")
    if not provenance["tracked_tree_clean"]:
        raise SystemExit("Commit design before collection")
    directory = OUT / "artifacts"
    directory.mkdir(parents=True, exist_ok=False)
    raw = {"provenance": provenance, "sources": {p: sha(p) for p in SOURCES}, "runs": []}
    start = time.perf_counter()
    with ProcessPoolExecutor(max_workers=4, mp_context=multiprocessing.get_context("spawn")) as pool:
        for future in as_completed([pool.submit(job, s, str(directory)) for s in SEEDS]):
            raw["runs"].append(future.result())
            raw["runs"].sort(key=lambda r: r["seed"])
            raw["wall_seconds"] = time.perf_counter() - start
            for name, value in (("raw.json", json.dumps(raw, indent=2) + "\n"), ("REPORT.md", report(raw["runs"]))):
                dest = OUT / name
                tmp = dest.with_suffix(".tmp")
                tmp.write_bytes(value.encode())
                tmp.replace(dest)
    print(report(raw["runs"]))


if __name__ == "__main__":
    main()
