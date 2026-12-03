"""Cross the acquired carrier state and its later reader under fixed power."""

import argparse
import json
from pathlib import Path
from statistics import median

import numpy as np
import torch

import run_p5z_maintainer as prior
import run_p5zl_joint_carrier as acquired
from run_p5u_functional import output_values
from run_p5zb_expanded import BANK
from run_p5zc_decision import fidelity
from tools.provenance import record
from trackc_swap.monitor_forecast import sha

OUT = Path("p5zm_static_transfer/audit")
SOURCE = acquired.OUT / "raw.json"
SOURCES = ("../docs/P5ZM_STATIC_TRANSFER_PROTOCOL.md", "run_p5zm_static_transfer.py",
           "test_p5zm_static_transfer.py", str(SOURCE), *acquired.SOURCES)
CELL_MODES = ("FROZEN", "STATIC")


def energy(values, mask):
    squares = values.square()
    return float(((squares * mask).sum(dim=1) / squares.sum(dim=1).clamp_min(1e-8)).median())


@torch.no_grad()
def measure(r):
    _, _, original, stats, params, source = prior.streaming.load(r["seed"])
    basis, digest = acquired.get_basis(r["seed"])
    if source != r["source"] or digest != r["basis_sha256"]:
        raise ValueError("Source lineage differs")
    models = acquired.reconstruct(r["seed"], original, prior.read_file(r["weights"]))
    world = prior.read_file(r["world"])
    original_record = prior.read_file(r["replay"])
    x, local, p = acquired.data(world["history_audit"], stats, params)
    zeros = x.new_zeros((len(x), prior.WIDTH))
    m1 = models["STATIC"].choose(models["STATIC"].first, zeros)
    m2 = models["STATIC"].choose(models["STATIC"].second, zeros)
    if not torch.all(m1.sum(1) == 6) or not torch.all(m2.sum(1) == 6):
        raise ValueError("Power-budget mismatch")
    rivals = torch.zeros((len(BANK), prior.WIDTH), dtype=x.dtype).scatter_(
        1, torch.from_numpy(BANK.astype(np.int64)), 1.).unsqueeze(1)
    scores, retained = {}, {}
    for state in CELL_MODES:
        h = models[state](x, local, p, basis, first_override=m1)["middle"]
        latent = h @ basis
        retained[state] = energy(latent, m2)
        for reader in CELL_MODES:
            ctrl = models[reader].controller

            def values(mask):
                restored = acquired.wear(latent, mask, 16) @ basis.T
                return output_values(restored, x[:, 6:9], local, ctrl, p).numpy()

            head = values(m2)
            if state == reader == "STATIC" and not np.array_equal(head, original_record["STATIC_head"]):
                raise ValueError("Trained-static readout differs from source")
            primary = fidelity(world, {"head": head})
            alternatives = np.array([fidelity(world, {"head": values(m)}) for m in rivals])
            scores[f"{state}_{reader}"] = {"agreement": primary, "random": alternatives.mean(axis=0).tolist()}
    return {"seed": r["seed"], "energy": retained, "scores": scores}


def effects(row):
    z = {k: v["agreement"][2] for k, v in row["scores"].items()}
    return z["STATIC_FROZEN"] - z["FROZEN_FROZEN"], z["STATIC_STATIC"] - z["STATIC_FROZEN"]


def report(rows):
    lines = ["# P5zm localization of acquired static maintenance", "",
             "| State source | Later reader | Median joint agreement | Median gain over comparison maps |",
             "| --- | --- | ---: | ---: |"]
    for a in CELL_MODES:
        for b in CELL_MODES:
            group = [r["scores"][f"{a}_{b}"] for r in rows]
            values = median(x["agreement"][2] for x in group)
            gain = median(x["agreement"][2] - x["random"][2] for x in group)
            lines.append(f"| {a} | {b} | {values:.2%} | {gain:+.2%} |")
    e = list(map(effects, rows))
    n = len(rows)
    lines.extend(("", f"Stored-state margin {sum(a >= .03 for a, _ in e)}/{n}.",
                  f"Later-cell margin {sum(b >= .03 for _, b in e)}/{n}.",
                  f"Median paired stage gains {median(a for a, _ in e):+.2%} and {median(b for _, b in e):+.2%}.",
                  f"Median protected energy before late wear "
                  f"{median(r['energy']['FROZEN'] for r in rows):.2%} under FROZEN and "
                  f"{median(r['energy']['STATIC'] for r in rows):.2%} under STATIC."))
    return "\n".join(lines) + "\n"


def compute():
    raw = json.loads(SOURCE.read_text(encoding="utf-8"))
    if tuple(r["seed"] for r in raw["runs"]) != acquired.SEEDS or not all(r["valid"] for r in raw["runs"]):
        raise ValueError("Incomplete acquisition archive")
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
            raise ValueError("Crossed stage output differs")
        print("Replayed all crossed state and reader effects exactly")
        return
    provenance = record("run_p5zm_static_transfer")
    if not provenance["tracked_tree_clean"]:
        raise SystemExit("Commit design before scoring")
    rows = compute()
    raw = {"provenance": provenance, "sources": {p: sha(p) for p in SOURCES}, "rows": rows}
    OUT.mkdir(parents=True, exist_ok=False)
    (OUT / "raw.json").write_bytes((json.dumps(raw, indent=2) + "\n").encode())
    (OUT / "REPORT.md").write_bytes(report(rows).encode())
    print(report(rows))


if __name__ == "__main__":
    main()
