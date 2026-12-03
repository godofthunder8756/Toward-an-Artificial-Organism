"""Enumerate every legal six-contact restoration when nine contacts are usable."""

import argparse
from itertools import combinations
import json
from pathlib import Path
from statistics import median

import numpy as np
import torch

import run_p5z_maintainer as prior
import run_p5zf_capacity as ceiling
import run_p5zl_joint_carrier as acquired
import run_p5zn_moving_contacts as moving
from run_p5u_functional import output_values
from tools.provenance import record
from trackc_swap.monitor_forecast import SEEDS, sha

OUT = Path("p5zp_feasible_maps/audit")
SOURCE = moving.OUT / "raw.json"
SOURCES = ("../docs/P5ZP_FEASIBLE_LATE_MAPS_PROTOCOL.md", "run_p5zp_feasible_maps.py",
           "test_p5zp_feasible_maps.py", str(SOURCE))
OPTIONS = tuple(combinations(range(9), prior.CONNECTIONS))


def legal_maps(usable):
    addresses = np.where(usable)[1].reshape(len(usable), 9)
    for offsets in OPTIONS:
        mask = np.zeros((len(usable), prior.WIDTH), dtype=np.float32)
        np.put_along_axis(mask, addresses[:, offsets], 1., axis=1)
        yield mask


def agreement(repair, report, intact, clear):
    rp = intact[:, 0] > 0
    column = rp.astype(np.int8) + 1
    rr = (intact[np.arange(len(rp)), column] < np.log(.2 / .8))[clear]
    return (rp[clear, None] == repair[clear]) & (rr[:, None] == report)


@torch.no_grad()
def measure(run):
    _, _, original, stats, params, source = prior.streaming.load(run["seed"])
    basis, digest = acquired.get_basis(run["seed"])
    if (source, digest) != (run["source"], run["basis_sha256"]):
        raise ValueError("Model lineage differs")
    model = moving.reconstruct(run["seed"], original, prior.read_file(run["trained"]))["STATE"]
    world = prior.read_file(run["world"])
    tape = prior.read_file(run["tapes"]["9"])
    x, local, p = acquired.data(world["history_audit"], stats, params)
    after = x[:, 6:9]
    n = len(x)
    row = np.arange(n)
    clear = world["clear"]
    col = (world["head"][:, 0] > 0).astype(np.int8) + 1
    output = {}
    for a, extra in (("STATE", ("STATE",)), ("YOKE", ("YOKE", "RESCUE"))):
        h = torch.from_numpy(tape[f"{a}_middle"]) @ basis
        values = np.empty((n, len(OPTIONS), 3), dtype=np.float32)
        selected = {b: np.full(n, -1, dtype=np.int16) for b in extra}
        for i, masks in enumerate(legal_maps(tape["masks"][:, 1])):
            for b in extra:
                match = (tape[f"{b}_installed"] == masks).all(axis=1)
                selected[b][match] = i
            z = acquired.wear(h, torch.from_numpy(masks), 16) @ basis.T
            values[:, i] = output_values(z, after, local, model.controller, p).numpy()
        for b in extra:
            if (selected[b] < 0).any() or not np.array_equal(values[row, selected[b]], tape[f"{b}_head"]):
                raise ValueError("Installed feasible map did not match its stored readout")
        repair = values[:, :, 0] > 0
        report = (values[row, :, col] < np.log(.2 / .8))[clear]
        matches = agreement(repair, report, world["head"], clear)
        output[a] = ceiling.ceiling(repair, report, clear) | {
            "specific": float(matches[np.arange(clear.sum()), selected[a][clear]].mean()),
            "uniform": float(matches.mean()),
            "hindsight": float(matches.any(axis=1).mean()),
        }
    return {"seed": run["seed"], "states": output, "observed": run["results"]["9"]["chain"]}


def report(rows):
    lines = ["# P5zp feasible late contact sets", "",
             f"Enumerated {len(OPTIONS)} feasible assignments per lifetime and context.", "",
             "| Context | Room for both margins | Median repair ceiling | Median report ceiling | Median realized agreement | Median uniform agreement | Median hindsight agreement |",
             "| --- | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for m in ("STATE", "YOKE"):
        data = [r["states"][m] for r in rows]
        room = sum(r["capacity_repair"] >= .05 and r["capacity_report"] >= .025 for r in data)
        vals = " | ".join(f"{median(r[k] for r in data):.2%}" for k in
                          ("capacity_repair", "capacity_report", "specific", "uniform", "hindsight"))
        lines.append(f"| {m} | {room}/{len(rows)} | {vals} |")
    lines.extend(("", f"Median actual late effect under early yoke "
                  f"{median(r['observed']['repair_flip'] for r in rows):.2%} repair, "
                  f"{median(r['observed']['report_flip'] for r in rows):.2%} report."))
    return "\n".join(lines) + "\n"


def compute():
    raw = json.loads(SOURCE.read_text(encoding="utf-8"))
    if tuple(r["seed"] for r in raw["runs"]) != SEEDS or not all(r["valid"] for r in raw["runs"]):
        raise ValueError("Source experiment is incomplete or unverified")
    return [measure(r) for r in raw["runs"]]


def main():
    torch.set_num_threads(1)
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument("--verify", action="store_true")
    if parser.parse_args().verify:
        raw = json.loads((OUT / "raw.json").read_text(encoding="utf-8"))
        if any(sha(p) != h for p, h in (raw["sources"] | raw["provenance"]["modules_sha256"]).items()):
            raise ValueError("Source hash mismatch")
        rows = compute()
        if rows != raw["rows"] or (OUT / "REPORT.md").read_bytes() != report(rows).encode():
            raise ValueError("Capacity replay differs")
        print("Replayed every feasible late map and capacity bound exactly")
        return
    provenance = record("run_p5zp_feasible_maps")
    if not provenance["tracked_tree_clean"]:
        raise SystemExit("Commit design before analysis")
    rows = compute()
    raw = {"provenance": provenance, "sources": {p: sha(p) for p in SOURCES}, "rows": rows}
    OUT.mkdir(parents=True, exist_ok=False)
    (OUT / "raw.json").write_bytes((json.dumps(raw, indent=2) + "\n").encode())
    (OUT / "REPORT.md").write_bytes(report(rows).encode())
    print(report(rows))


if __name__ == "__main__":
    main()
