"""Deploy the learned physical reserve and split its two causal mediators."""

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
import run_p5zo_live_moving as live
import run_p5zq_contact_reserve as reserve
from run_p5za_recurring import criteria
from tools.provenance import record
from trackc_swap.monitor_forecast import SEEDS, sha

OUT = Path("p5zr_live_reserve/discovery")
OFFSETS = range(2600, 2606)
ARMS = (*moving.MODES, "YOKE", "RESTORE_RESERVE", "RESTORE_SIGNAL", "HALT")
ALTERED = ("YOKE", "RESTORE_RESERVE", "RESTORE_SIGNAL")
SOURCES = ("../docs/P5ZR_LIVE_CONTACT_RESERVE_PROTOCOL.md", "run_p5zr_live_reserve.py",
           "test_p5zr_live_reserve.py", str(reserve.OUT / "raw.json"), *reserve.SOURCES)


def fits(seed, model):
    raw = json.loads((reserve.OUT / "raw.json").read_text(encoding="utf-8"))
    item = next(r["trained"] for r in raw["runs"] if r["seed"] == seed)
    return reserve.reconstruct(seed, model, prior.read_file(item)), item["sha256"]


@torch.no_grad()
def select(model, selector, h, available, previous):
    state, feasible, prior_mask = (torch.from_numpy(a) for a in (h, available, previous))
    return moving.contacts(model.logits(selector, state, feasible, prior_mask), feasible).numpy()


def late_inputs(arm, h, early, permission, owner, rows):
    signal = owner["middle"][rows] if arm == "RESTORE_SIGNAL" else h
    depleted = owner["depleted"][rows] if arm == "RESTORE_RESERVE" else early
    return signal, depleted, permission & ~depleted.astype(bool)


def batch(seed, offset, inputs, model, basis, arm, owner):
    state, d, _, stats, params = inputs
    n = streaming.CFG.n_envs
    permits = reserve.tape_permissions(seed, {"batch": np.full(n, offset)}).numpy()
    donor = prior.donors(seed, offset, n)
    initial = np.full((n, prior.WIDTH), np.nan, dtype=np.float32)
    middle, late, early, depleted, installed, paid = (initial.copy() for _ in range(6))
    usable = np.zeros_like(initial, dtype=bool)
    power = np.zeros((n, 2), dtype=np.int16)
    base = streaming.Carrier
    basis = basis.numpy()

    class ReservedCarrier(base):
        @torch.no_grad()
        def observe(self, ids, slot, samples):
            for k in (4, 5, 6, 8):
                j = ids[slot == k]
                if not len(j):
                    continue
                h = self.h[j].numpy().copy()
                if k == 4:
                    initial[j] = h
                    signal = owner["before"][donor[j]] if arm in ALTERED else h
                    early[j] = select(model, model.first, signal, permits[j, 0], np.zeros_like(permits[j, 0]))
                h = acquired.wear(torch.from_numpy(h), torch.from_numpy(early[j]), 4).numpy()
                power[j, 0] += 24
                if k == 8:
                    middle[j] = h
                    signal, depleted[j], usable[j] = late_inputs(arm, h, early[j], permits[j, 1], owner, j)
                    installed[j] = select(model, model.second, signal, usable[j], permits[j, 0])
                    paid[j] = 0 if arm == "HALT" else installed[j]
                    h = live.terminal_wear(h, paid[j], basis)
                    late[j] = h
                    power[j, 1] = paid[j].sum(axis=1).astype(np.int16) * 16
                self.h[j] = torch.from_numpy(h)
            super().observe(ids, slot, samples)

    with (patch.object(streaming, "Carrier", ReservedCarrier),
          patch.object(streaming, "make_runner", prior.independent_runner),
          patch.object(streaming.live, "ConsumerWorld", prior.RowLocalWorld),
          patch.object(torch, "multinomial", prior.categorical)):
        tape, valid = streaming.batch_trace(seed, state, d, model.controller, stats, params, "CARRY", offset)
    if not all(np.isfinite(z).all() for z in (initial, middle, late)):
        raise ValueError("A live reserve interval did not execute")
    head = prior.head_values(late, tape["history_audit"], model.controller, stats, params)
    return {**tape, "before": initial, "early": early, "middle": middle, "late": late,
            "depleted": depleted, "installed": installed, "effective": usable, "paid": paid,
            "head": head, "donors": donor, "permission": permits, "power": power}, valid


def audit(seed, t, arms, inputs, models, basis):
    _, _, _, stats, params = inputs
    permits = reserve.tape_permissions(seed, t).numpy()
    donor = moving.donors(seed, t["batch"])
    owner = arms["STATE"]
    rows = np.arange(len(donor))
    checked = {"physical": reserve.audit(arms, permits), "permissions": True, "input": True, "work": True,
               "paths": True, "state": True, "heads": True, "causal_pair": True}
    max_error = 0.
    for a, z in arms.items():
        model = models[a if a in moving.MODES else "STATE"]
        checked["permissions"] &= np.array_equal(z["permission"], permits) and np.array_equal(z["donors"], donor)
        checked["input"] &= all(np.array_equal(t[k], z[k]) for k in ("history_audit", "batch", "clear"))
        checked["work"] &= bool(np.all(z["power"] == [96, 0 if a == "HALT" else 96]))
        cue = owner["before"][donor] if a in ALTERED else z["before"]
        early = select(model, model.first, cue, permits[:, 0], np.zeros_like(permits[:, 0]))
        signal, depleted, possible = late_inputs(a, z["middle"], early, permits[:, 1], owner, rows)
        installed = select(model, model.second, signal, possible, permits[:, 0])
        paid = np.zeros_like(installed) if a == "HALT" else installed
        checked["paths"] &= all(np.array_equal(z[k], v) for k, v in
                                (("early", early), ("depleted", depleted), ("effective", possible),
                                 ("installed", installed), ("paid", paid)))
        reconstructed_before, reconstructed_middle = live.state_replay(z, early, model, stats, params)
        max_error = max(max_error, float(np.abs(reconstructed_before - z["before"]).max()),
                        float(np.abs(reconstructed_middle - z["middle"]).max()))
        after = live.terminal_wear(z["middle"], paid, basis.numpy())
        checked["state"] &= np.array_equal(after, z["late"])
        for b in OFFSETS:
            use = z["batch"] == b
            head = prior.head_values(after[use], z["history_audit"][use], model.controller, stats, params)
            checked["heads"] &= np.array_equal(head, z["head"][use])
    checked["causal_pair"] = (all(np.array_equal(owner["before"], arms[a]["before"]) for a in (*ALTERED, "HALT"))
                              and max_error <= 3e-6)
    return checked, max_error


def summary(intact, arms):
    scores = reserve.score(intact, arms)
    live_scores = {a: streaming.measure(t) for a, t in arms.items()} | {"INTACT": streaming.measure(intact)}
    effect = scores["effects"]
    propagation = effect["RESTORE_RESERVE"]["second_map_flip"] - effect["RESTORE_SIGNAL"]["second_map_flip"] >= .05
    benefit = all(live_scores["STATE"]["total"] - live_scores[a]["total"] >= .01 for a in ("AVAILABLE", "PRIORITY"))
    return scores | {"live": live_scores, "propagation": propagation, "benefit": benefit}


def job(seed, directory):
    torch.set_num_threads(1)
    *inputs, source = streaming.load(seed)
    basis, basis_hash = acquired.get_basis(seed)
    models, fit_hash = fits(seed, inputs[2])
    bases, slices, checked = [], [], []
    for b in OFFSETS:
        t, ok = prior.batch(seed, b, inputs, {"fixed": np.array(0)}, "INTACT")
        bases.append(t)
        checked.append(ok)
        group = {}
        for a in ARMS:
            model = models[a if a in moving.MODES else "STATE"]
            group[a], ok = batch(seed, b, inputs, model, basis, a, group.get("STATE"))
            checked.append(ok)
        slices.append(group)
    intact = {k: np.concatenate([t[k] for t in bases]) for k in bases[0]}
    arms = {a: prior.join(slices, a) for a in ARMS}
    for t in arms.values():
        t["donors"] += np.repeat(np.arange(len(slices)) * streaming.CFG.n_envs, streaming.CFG.n_envs)
    audit_values, gap = audit(seed, intact, arms, inputs, models, basis)
    fraction = sum(c[2] for c in checked) / max(1, sum(c[1] for c in checked))
    valid = fraction >= .99 and all(c[0] for c in checked) and all(audit_values.values())
    print(f"{seed}: live reserve audit {valid}, maximum state difference {gap:.2g}", flush=True)
    return {"seed": seed, "source": source, "basis_sha256": basis_hash, "fit_sha256": fit_hash, "valid": valid,
            "audit": audit_values, "state_error": gap, "outcomes": summary(intact, arms),
            "intact": prior.save_file(directory, seed, "INTACT", intact),
            "arms": {a: prior.save_file(directory, seed, a, z) for a, z in arms.items()}}


def report(runs):
    n = len(runs)
    valid = tuple(r["seed"] for r in runs) == SEEDS and all(r["valid"] for r in runs)
    rows = [r["outcomes"] for r in runs]
    lines = ["# P5zr live contact reserve", "", f"Complete and valid {valid}.",
             f"Reserve propagation {sum(r['propagation'] for r in rows)}/{n}. "
             f"Relative agreement {sum(r['relative'] for r in rows)}/{n}. "
             f"Live payoff {sum(r['benefit'] for r in rows)}/{n}.", ""]
    if n:
        lines.extend(("| Path | Joint cycle | Median map change | Median repair flip | Median report flip |",
                      "| --- | ---: | ---: | ---: | ---: |"))
        for a in ("RESTORE_RESERVE", "RESTORE_SIGNAL"):
            values = [r["effects"][a] for r in rows]
            medians = " | ".join(f"{median(z[k] for z in values):.2%}" for k in
                                 ("second_map_flip", "repair_flip", "report_flip"))
            lines.append(f"| {a} | {sum(criteria(v) for v in values)}/{n} | {medians} |")
        lines.extend(("", "| Rival | Median paired STATE joint agreement difference | Median payoff difference |",
                      "| --- | ---: | ---: |"))
        for a in ("AVAILABLE", "PRIORITY", "HALT", "RESTORE_RESERVE", "RESTORE_SIGNAL", "INTACT"):
            gain = median(z["live"]["STATE"]["total"] - z["live"][a]["total"] for z in rows)
            agreement = f"{median(z['agreement']['STATE'][2] - z['agreement'][a][2] for z in rows):+.2%}" if a != "INTACT" else "Reference"
            lines.append(f"| {a} | {agreement} | {gain:+.5f} |")
    return "\n".join(lines) + "\n"


def verify():
    torch.set_num_threads(1)
    raw = json.loads((OUT / "raw.json").read_text(encoding="utf-8"))
    if any(sha(p) != h for p, h in (raw["sources"] | raw["provenance"]["modules_sha256"]).items()):
        raise ValueError("Source hash mismatch")
    for r in raw["runs"]:
        *inputs, source = streaming.load(r["seed"])
        basis, basis_hash = acquired.get_basis(r["seed"])
        models, fit_hash = fits(r["seed"], inputs[2])
        if (source, basis_hash, fit_hash) != (r["source"], r["basis_sha256"], r["fit_sha256"]):
            raise ValueError("Reference model mismatch")
        t, arms = prior.read_file(r["intact"]), {a: prior.read_file(v) for a, v in r["arms"].items()}
        checks, err = audit(r["seed"], t, arms, inputs, models, basis)
        if (checks, err, summary(t, arms)) != (r["audit"], r["state_error"], r["outcomes"]):
            raise ValueError("Live reserve replay differs")
    if (OUT / "REPORT.md").read_bytes() != report(raw["runs"]).encode():
        raise ValueError("Report differs")
    print("Replayed live reserve states, masks, budget paths, readouts and payoff exactly")


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument("--verify", action="store_true")
    if parser.parse_args().verify:
        verify()
        return
    provenance = record("run_p5zr_live_reserve")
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
