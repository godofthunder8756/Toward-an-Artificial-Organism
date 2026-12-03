"""Maintain decision-aligned directions of the same shared neural carrier."""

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

import run_p5z_maintainer as prior
import run_p5zd_updates as timing
import run_p5ze_live as reference
import run_p5zh_specialists as study
from run_p5za_recurring import criteria
from run_p5zb_expanded import BANK
from tools.provenance import record
from trackc_swap.monitor_forecast import SEEDS, sha

OUT = Path("p5zj_subspaces/discovery")
OFFSETS = range(2000, 2008)
MODES = ("AXIS", "RANDOM", "FUNCTIONAL")
SOURCES = ("../docs/P5ZJ_MAINTAINED_SUBSPACES_PROTOCOL.md", "run_p5zj_subspaces.py",
           "test_p5zj_subspaces.py", *study.SOURCES)
EPSILON = np.float32(1 / 512)


def canonical(basis):
    index = np.argmax(np.abs(basis), axis=0)
    flip = np.sign(basis[index, np.arange(basis.shape[1])])
    return (basis * flip).astype(np.float32)


def basis_from_derivatives(derivatives):
    g = derivatives.astype(np.float64)
    g /= np.linalg.norm(g, axis=2, keepdims=True).clip(min=1e-6)
    repair = g[:, 0]
    report = g[:, 1:].reshape(-1, g.shape[2])
    balance = repair.T @ repair / len(repair) - report.T @ report / len(report)
    values, basis = np.linalg.eigh(balance)
    return canonical(basis[:, ::-1]), values[::-1].copy()


def sensitivity_basis(seed, inputs, main):
    _, _, model, stats, params = inputs
    archive = json.loads(prior.streaming.P5R.read_text(encoding="utf-8"))["runs"]
    entry = next(r["train"] for r in archive if r["seed"] == seed)
    with np.load(entry["path"], allow_pickle=False) as tape:
        raw = tape["trace"]
    initial, slots = timing.encoded(raw, model, stats)
    h, _ = timing.middle(initial, slots, prior.route(initial, main[0]), "DISTRIBUTED", model)
    fixed = BANK[int(main[2][1])]
    center, _ = study.maintain(h, np.tile(fixed, (len(h), 1)))
    derivative = np.empty((len(h), 3, prior.WIDTH), dtype=np.float32)
    for i in range(prior.WIDTH):
        perturbation = np.zeros(prior.WIDTH, dtype=np.float32)
        perturbation[i] = EPSILON
        plus = prior.head_values(center + perturbation, raw, model, stats, params)
        minus = prior.head_values(center - perturbation, raw, model, stats, params)
        derivative[:, :, i] = (plus - minus) / (2 * EPSILON)
    functional, values = basis_from_derivatives(derivative)
    rng = np.random.default_rng(np.random.SeedSequence([seed, 823]))
    random, _ = np.linalg.qr(rng.standard_normal((prior.WIDTH, prior.WIDTH)))
    return {"AXIS": np.eye(prior.WIDTH, dtype=np.float32), "RANDOM": canonical(random),
            "FUNCTIONAL": functional}, values


def rotated(h, contacts, basis):
    latent = h @ basis
    kept, work = study_maintain(latent, contacts)
    return kept @ basis.T, work


study_maintain = study.maintain


def limits(basis):
    return {"ortho": float(np.abs(basis.T @ basis - np.eye(prior.WIDTH)).max()),
            "width": len(basis)}


def evaluate(seed, inputs, main, tape):
    _, _, model, stats, params = inputs
    bases, eigenvalues = sensitivity_basis(seed, inputs, main)
    saved = {"eigenvalues": eigenvalues}
    summaries, audits = {}, {}
    for mode in MODES:
        basis = bases[mode]
        if mode == "AXIS":
            rules = study.development(seed, inputs, main)
            treatment = study.replay(seed, tape, inputs, main, rules)
        else:
            def maintain(h, addresses):
                return rotated(h, addresses, basis)

            def partition(_):
                return np.arange(prior.WIDTH, dtype=np.int8).reshape(2, 12)

            with patch.object(study, "maintain", maintain), patch.object(study, "banks", partition):
                rules = study.development(seed, inputs, main)
                treatment = study.replay(seed, tape, inputs, main, rules)
            h, _ = study_maintain(treatment["middle"], treatment["CATALOG_contacts"])
            treatment["CATALOG_head"] = prior.head_values(h, tape["history_audit"], model, stats, params)
        summaries[mode] = study.summarize(tape, treatment)
        m = treatment["middle"]
        error = float(np.abs(m - (m @ basis) @ basis.T).max())
        audits[mode] = limits(basis) | {"reconstruction": error}
        saved[f"{mode}_basis"] = basis
        saved.update({f"{mode}_fit_{k}": v for k, v in rules.items()})
        saved.update({f"{mode}_tape_{k}": v for k, v in treatment.items()})
    return saved, summaries, audits


def job(seed, directory):
    torch.set_num_threads(1)
    *inputs, source = prior.streaming.load(seed)
    main, digest = reference.load_rules(seed)
    with patch.object(study, "OFFSETS", OFFSETS):
        tape, valid = study.collect(seed, inputs)
    fitted, outcomes, audits = evaluate(seed, inputs, main, tape)
    valid = valid and all(outcomes[m]["valid"] and audits[m]["reconstruction"] <= 3e-6
                          and audits[m]["ortho"] <= 3e-6 for m in MODES)
    print(f"{seed}: functional draw {outcomes['FUNCTIONAL']['specialist']['pass']}; audit {valid}", flush=True)
    return {"seed": seed, "source": source, "main_sha256": digest, "valid": valid, "audit": audits,
            "tape": prior.save_file(directory, seed, "world", tape),
            "fitted": prior.save_file(directory, seed, "readouts", fitted), "outcomes": outcomes}


def score(runs):
    rows = [r["outcomes"] for r in runs]
    valid = tuple(r["seed"] for r in runs) == SEEDS and all(r["valid"] for r in runs)
    counts = {m: sum(r[m]["specialist"]["pass"] for r in rows) for m in MODES}
    value = sum(min(r["FUNCTIONAL"]["agreement"]["SPLIT"][2] - r[m]["agreement"]["SPLIT"][2]
                    for m in ("AXIS", "RANDOM")) >= .01 for r in rows)
    cycle = {m: sum(criteria(r[m]["chain"]) for r in rows) for m in MODES}
    return {"valid": valid, "specialist": counts, "value": value, "cycle": cycle,
            "organized": valid and counts["FUNCTIONAL"] >= 6 and counts["RANDOM"] <= 2}


def report(runs):
    sc = score(runs)
    lines = ["# P5zj maintained subspaces", "",
             f"Complete and valid {sc['valid']}. Organized selectivity {sc['organized']}.",
             f"Learned-basis value against both basis controls {sc['value']}/{len(runs)}.", "",
             "| Basis | Specialist gate | Recurrence gate | Joint agreement | Repair swap: repair / report | Report swap: repair / report |",
             "| --- | ---: | ---: | ---: | ---: | ---: |"]
    if runs:
        for m in MODES:
            data = [r["outcomes"][m] for r in runs]
            alignment = median(d["agreement"]["SPLIT"][2] for d in data)
            swaps = [" / ".join(f"{median(d['specialist'][a][k] for d in data):.2%}" for k in range(2))
                     for a in ("repair_swap", "report_swap")]
            lines.append(f"| {m} | {sc['specialist'][m]}/{len(runs)} | {sc['cycle'][m]}/{len(runs)} | "
                         f"{alignment:.2%} | {swaps[0]} | {swaps[1]} |")
    return "\n".join(lines) + "\n"


def verify():
    torch.set_num_threads(1)
    raw = json.loads((OUT / "raw.json").read_text(encoding="utf-8"))
    if any(sha(p) != h for p, h in (raw["sources"] | raw["provenance"]["modules_sha256"]).items()):
        raise ValueError("Source hash mismatch")
    for r in raw["runs"]:
        *inputs, source = prior.streaming.load(r["seed"])
        main, digest = reference.load_rules(r["seed"])
        tape = prior.read_file(r["tape"])
        original = prior.read_file(r["fitted"])
        recovered, outcomes, audits = evaluate(r["seed"], inputs, main, tape)
        if (source != r["source"] or digest != r["main_sha256"] or outcomes != r["outcomes"]
                or audits != r["audit"] or any(not np.array_equal(v, original[k]) for k, v in recovered.items())):
            raise ValueError("Basis, contact or held-out readout replay mismatch")
    if (OUT / "REPORT.md").read_bytes() != report(raw["runs"]).encode():
        raise ValueError("Report differs")
    print("Replayed learned directions, contact fits, all interventions and reports exactly")


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument("--verify", action="store_true")
    if parser.parse_args().verify:
        verify()
        return
    provenance = record("run_p5zj_subspaces")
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
