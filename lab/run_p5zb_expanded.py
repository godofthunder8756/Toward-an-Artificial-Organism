"""Expand topology choices at constant maintenance capacity."""

import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
from contextlib import contextmanager
import json
import multiprocessing
from pathlib import Path
from statistics import median
import time
from unittest.mock import patch

import numpy as np
import torch

import run_p5z_maintainer as prior
from tools.provenance import record
from trackc_swap.monitor_forecast import SEEDS, sha

OUT = Path("p5zb_expanded/discovery")
OFFSETS = range(1400, 1408)
SOURCES = ("../docs/P5ZB_EXPANDED_TOPOLOGY_PROTOCOL.md", "run_p5zb_expanded.py",
           "test_p5zb_expanded.py", *prior.SOURCES)


def library():
    rng = np.random.default_rng(81701)
    maps = [tuple(m) for m in np.arange(prior.WIDTH).reshape(-1, prior.CONNECTIONS)]
    while len(maps) < 32:
        contacts = tuple(sorted(rng.choice(prior.WIDTH, prior.CONNECTIONS, replace=False)))
        if contacts not in maps:
            maps.append(contacts)
    return np.array(maps)


BANK = library()


def expanded_wear(state, first, later, arm):
    h = state.copy()
    spent = np.zeros(len(h), dtype=np.int16)
    if arm == "INTACT":
        return h, h.copy(), spent
    rows = np.arange(len(h))[:, None]
    columns = BANK[first], BANK[later]
    for tick in range(prior.TICKS):
        h *= prior.DECAY
        if arm in prior.PAID:
            h[rows, columns[int(tick > 0)]] /= prior.DECAY
            spent += prior.CONNECTIONS
        if tick == 0:
            first_state = h.copy()
    return h, first_state, spent


@contextmanager
def expanded():
    with (patch.object(prior, "OUT", OUT), patch.object(prior, "OFFSETS", OFFSETS),
          patch.object(prior, "MAPS", len(BANK)), patch.object(prior, "wear", expanded_wear)):
        yield


def ceiling(run):
    _, _, controller, stats, params, _ = prior.streaming.load(run["seed"])
    intact = prior.read_file(run["arms"]["INTACT"])
    full = prior.read_file(run["arms"]["FULL"])
    clear = intact["clear"]
    rows = np.arange(len(clear))
    report_col = (intact["head"][:, 0] > 0).astype(np.int8) + 1
    values = np.empty((len(rows), len(BANK), 3), dtype=np.float32)
    for m in range(len(BANK)):
        contacts = np.full(len(rows), m, dtype=np.int8)
        state, _, _ = expanded_wear(intact["prior"], contacts, contacts, "FIXED")
        for offset in OFFSETS:
            use = intact["batch"] == offset
            values[use, m] = prior.head_values(state[use], intact["history_audit"][use], controller, stats, params)
    if not np.array_equal(values[rows, full["installed"]], full["head"]):
        raise ValueError("Topology ceiling does not replay full-policy logits")
    repair = values[:, :, 0] > 0
    report = (values[rows, :, report_col] < np.log(.2 / .8))[clear]

    def flip_room(choices):
        return float((choices.any(axis=1) != choices.all(axis=1)).mean())

    return {"contiguous": [flip_room(c[:, :4]) for c in (repair, report)],
            "expanded": [flip_room(c) for c in (repair, report)]}


def job(seed, directory):
    with expanded():
        run = prior.job(seed, directory)
    run["ceiling"] = ceiling(run)
    return run


def extra_report(raw):
    runs = raw["runs"]
    if not runs:
        return ""
    old = [r["ceiling"]["contiguous"] for r in runs]
    new = [r["ceiling"]["expanded"] for r in runs]
    eligible = lambda pairs: sum(a >= .05 and b >= .025 for a, b in pairs)
    lines = ["", "## Same-context decision ceilings", "",
             f"Contiguous set room {eligible(old)}/{len(runs)}. Expanded set room {eligible(new)}/{len(runs)}.",
             "", "| Set | Median repair ceiling | Median report ceiling |", "| --- | ---: | ---: |"]
    for label, pairs in (("Contiguous", old), ("Expanded", new)):
        a, b = map(median, zip(*pairs))
        lines.append(f"| {label} | {a:.2%} | {b:.2%} |")
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument("--verify", action="store_true")
    if parser.parse_args().verify:
        with expanded():
            prior.verify()
        raw = json.loads((OUT / "raw.json").read_text(encoding="utf-8"))
        if raw["library"] != BANK.tolist() or any(ceiling(r) != r["ceiling"] for r in raw["runs"]):
            raise ValueError("Topology bank or decision ceiling replay mismatch")
        if (OUT / "CEILING.md").read_bytes() != extra_report(raw).encode():
            raise ValueError("Decision ceiling report replay mismatch")
        print(f"Replayed all {len(BANK)} maps in each substrate and regenerated the ceiling report")
        return
    provenance = record("run_p5zb_expanded")
    if not provenance["tracked_tree_clean"]:
        raise SystemExit("Commit design before collection")
    directory = OUT / "artifacts"
    directory.mkdir(parents=True, exist_ok=False)
    raw = {"provenance": provenance, "sources": {p: sha(p) for p in SOURCES}, "runs": [],
           "library": BANK.tolist()}
    start = time.perf_counter()
    with expanded(), ProcessPoolExecutor(max_workers=4, mp_context=multiprocessing.get_context("spawn")) as pool:
        for future in as_completed([pool.submit(job, seed, str(directory)) for seed in SEEDS]):
            raw["runs"].append(future.result())
            raw["runs"].sort(key=lambda r: r["seed"])
            raw["wall_seconds"] = time.perf_counter() - start
            prior.write(raw)
    (OUT / "CEILING.md").write_bytes(extra_report(raw).encode())
    print(prior.report(prior.score(raw["runs"])))
    print(extra_report(raw))


if __name__ == "__main__":
    torch.set_num_threads(1)
    main()
