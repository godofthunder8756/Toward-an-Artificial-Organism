"""Find the interval where an external probe loses access to the fourth cue."""

import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
import json
import multiprocessing
from pathlib import Path
from statistics import median

import numpy as np
import torch
from torch import nn
from torch.nn import functional as F

import run_p6b_temporal_cue as continued
from tools.provenance import record
from trackc_swap.calibdisc import auc
from trackc_swap.monitor_forecast import SEEDS, sha

paired = continued.paired
OUT = Path("p6c_cue_retention_audit/audit")
SOURCE = continued.OUT / "raw.json"
SOURCES = ("../docs/P6C_CUE_RETENTION_AUDIT_PROTOCOL.md", "run_p6c_cue_retention_audit.py",
           "test_p6c_cue_retention_audit.py", str(SOURCE), *continued.SOURCES)
TAPS = ("ARRIVAL", "AFTER_SIXTH", "BEFORE_LATE_WEAR", "BEFORE_FAULT", "AFTER_FAULT")


@torch.no_grad()
def capture(seed, tape, inputs, model, basis, p, training):
    slots, _, _, permits, events, labels = paired.prep(seed, tape, inputs, training)
    states = []
    with model.carrier.controller.cell.register_forward_hook(lambda _, _inputs, out: states.append(out)):
        middle, nominal, *_ = model.carry(slots, permits, basis)
    state, residual = paired.fault(nominal, events, p)
    taps = dict(zip(TAPS, (states[3] @ basis, states[5] @ basis, middle @ basis, nominal, state)))
    own = tuple(v.sigmoid().numpy() for v in model(state, residual))
    return taps, labels, own


def probabilities(seed, x, y, test):
    torch.manual_seed(seed + 84630)
    probe = nn.Sequential(nn.Linear(x.shape[1], 32), nn.Tanh(), nn.Linear(32, 2))
    opt = torch.optim.AdamW(probe.parameters(), lr=.003)
    gen = torch.Generator().manual_seed(seed + 84631)
    for _ in range(20):
        for rows in torch.randperm(len(x), generator=gen).split(192):
            loss = F.binary_cross_entropy_with_logits(probe(x[rows]), y[rows])
            opt.zero_grad()
            loss.backward()
            opt.step()
    with torch.no_grad():
        return probe(test).numpy()


def analyze(scores, deployed):
    arrival, sixth, _, prefault, after = (scores[k][1] for k in TAPS)
    return {"arrival": arrival >= .80, "recurrence_loss": arrival >= .80 and arrival - sixth >= .15,
            "wear_loss": sixth >= .80 and sixth - prefault >= .15,
            "unused_late": after >= .80 and after - deployed[1] >= .10}


def job(row):
    torch.set_num_threads(1)
    seed = row["seed"]
    inputs, carrier, basis, p, train, lineage = paired.references(seed)
    if lineage != row["lineage"]:
        raise ValueError("Model/data lineage differs")
    model = paired.init(seed, carrier, "ADAPTED").eval()
    read = continued.read_file
    weights = read(row["weights"])
    model.load_state_dict(model.state_dict() | {k.removeprefix("TEMPORAL_"): torch.from_numpy(v)
                         for k, v in weights.items() if k.startswith("TEMPORAL_")})
    x, y_train, _ = capture(seed, train, inputs, model, basis, p, True)
    test, y_test, own = capture(seed, read(row["world"]), inputs, model, basis, p, False)
    known = read(row["evaluation"])
    if any(not np.array_equal(v, known[f"TEMPORAL_ADAPTED_OWN_{j}"]) for j, v in enumerate(own)):
        raise ValueError("Probe instrumentation changed the model's deployed scores")
    y = y_test.numpy()

    def measures(pred):
        return [auc(pred[y[:, j] == 1, j], pred[y[:, j] == 0, j]) for j in (0, 1)]

    scores = {k: measures(probabilities(seed, h, y_train, test[k])) for k, h in x.items()}
    deployed = measures(own[0])
    return {"seed": seed, "scores": scores, "deployed": deployed, "criteria": analyze(scores, deployed)}


def compute():
    rows = json.loads(SOURCE.read_text(encoding="utf-8"))["runs"]
    if tuple(r["seed"] for r in rows) != SEEDS or not all(r["valid"] for r in rows):
        raise ValueError("P6b archive incomplete")
    with ProcessPoolExecutor(max_workers=4, mp_context=multiprocessing.get_context("spawn")) as pool:
        return sorted((f.result() for f in as_completed(pool.submit(job, row) for row in rows)),
                      key=lambda row: row["seed"])


def report(rows):
    lines = ["# P6c probe audit of world-cue retention", "", "All deployed predictions replayed exactly.", "",
             "| Tap | First cue AUROC | Fourth cue AUROC |", "| --- | ---: | ---: |"]
    for name in TAPS:
        med = [median(r["scores"][name][j] for r in rows) for j in (0, 1)]
        lines.append(f"| {name} | {med[0]:.4f} | {med[1]:.4f} |")
    lines.append("")
    for k in rows[0]["criteria"]:
        lines.append(f"{k.replace('_', ' ').capitalize()} {sum(r['criteria'][k] for r in rows)}/{len(rows)}.")
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument("--verify", action="store_true")
    if parser.parse_args().verify:
        raw = json.loads((OUT / "raw.json").read_text(encoding="utf-8"))
        if any(sha(p) != h for p, h in (raw["sources"] | raw["provenance"]["modules_sha256"]).items()):
            raise ValueError("Source hash mismatch")
        rows = compute()
        if rows != raw["rows"] or (OUT / "REPORT.md").read_text(encoding="utf-8") != report(rows):
            raise ValueError("Probe/readability results differ")
        print("Refitted all probes and reproduced the original and diagnostic scores")
        return
    prov = record("run_p6c_cue_retention_audit")
    if not prov["tracked_tree_clean"]:
        raise SystemExit("Commit design before fitting audit probes")
    OUT.mkdir(parents=True, exist_ok=False)
    rows = compute()
    raw = {"provenance": prov, "sources": {p: sha(p) for p in SOURCES}, "rows": rows}
    (OUT / "raw.json").write_bytes((json.dumps(raw, indent=2) + "\n").encode())
    (OUT / "REPORT.md").write_bytes(report(rows).encode())
    print(report(rows))


if __name__ == "__main__":
    main()
