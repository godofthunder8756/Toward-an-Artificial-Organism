"""Keep one learned projection through two recurrent writes at unchanged width and power."""

import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
import json
import multiprocessing
from pathlib import Path
from statistics import median
from unittest.mock import patch

import numpy as np
import torch
from torch.nn import functional as F

import run_p6c_cue_retention_audit as probes
from tools.provenance import record
from trackc_swap.monitor_forecast import SEEDS, sha

paired, continued = probes.paired, probes.continued
OUT = Path("p6d_recurrent_cue_hold/discovery")
OFFSETS = range(3600, 3608)
SOURCE = continued.OUT / "raw.json"
SOURCES = ("../docs/P6D_RECURRENT_CUE_HOLD_PROTOCOL.md", "run_p6d_recurrent_cue_hold.py",
           "test_p6d_recurrent_cue_hold.py", str(SOURCE), *probes.SOURCES)
MODES = ("REFIT", "RANDOM", "TARGET")


def retain(previous, updated, axis):
    return updated + ((previous - updated) @ axis)[:, None] * axis


class HeldConsumers(paired.Consumers):
    def __init__(self, carrier, axis):
        super().__init__(carrier, adapted=False)
        self.register_buffer("axis", axis.clone())

    def carry(self, slots, permit, basis):
        step = 0

        def protect(_, inputs, out):
            nonlocal step
            step += 1
            if step in (5, 6):
                return retain(inputs[1], out, self.axis)
            return out

        with self.carrier.controller.cell.register_forward_hook(protect):
            return super().carry(slots, permit, basis)


def design(seed, source):
    inputs, carrier, basis, p, train, lineage = paired.references(seed)
    if lineage != source["lineage"]:
        raise ValueError("P6b lineage differs")
    original = paired.init(seed, carrier, "ADAPTED").eval()
    weights = continued.read_file(source["weights"])
    original.load_state_dict(original.state_dict() | {k.removeprefix("TEMPORAL_"): torch.from_numpy(v)
                             for k, v in weights.items() if k.startswith("TEMPORAL_")})
    state, cues, _ = probes.capture(seed, train, inputs, original, basis, p, True)
    estimate = paired.previous.witness.fit_logistic(state["ARRIVAL"].numpy(), cues[:, 1].numpy())
    learned = basis @ torch.from_numpy(estimate["weights"] / estimate["scale"]).float()
    random = torch.Generator().manual_seed(seed + 84640)
    sham = torch.randn(learned.shape, generator=random)
    candidates = {"REFIT": torch.zeros_like(learned), "RANDOM": F.normalize(sham, dim=0),
                  "TARGET": F.normalize(learned, dim=0)}
    models = {}
    for a, axis in candidates.items():
        model = HeldConsumers(carrier, axis)
        model.load_state_dict(original.state_dict() | {"axis": axis})
        models[a] = model
    return inputs, basis, p, train, original, models, lineage


def fit(seed, inputs, basis, p, train, models):
    slots, _, _, permits, events, labels = paired.prep(seed, train, inputs, True)
    fault_label = (events["type"] != 0).float()
    histories = {}
    for a, model in models.items():
        with torch.no_grad():
            _, nominal, *_ = model.carry(slots, permits, basis)
            z, e = paired.fault(nominal, events, p)
        optimizer = torch.optim.AdamW([v for v in model.parameters() if v.requires_grad], lr=.002)
        random = torch.Generator().manual_seed(seed + 84641)
        history = []
        for _ in range(28):
            total = 0.
            for rows in torch.randperm(len(z), generator=random).split(192):
                w, s = model(z[rows], e[rows])
                loss = F.binary_cross_entropy_with_logits(w, labels[rows])
                loss = loss + F.binary_cross_entropy_with_logits(s, fault_label[rows])
                optimizer.zero_grad()
                loss.backward()
                torch.nn.utils.clip_grad_norm_(model.parameters(), 1.)
                optimizer.step()
                total += float(loss.detach()) * len(rows)
            history.append(total / len(z))
        model.eval()
        histories[a] = history
    return histories


def summarize(result):
    t = result["TARGET"]
    rivals = [result[a] for a in ("REFIT", "RANDOM")]
    first, fourth = (min(t["world_auc"][i] - a["world_auc"][i] for a in rivals) for i in (0, 1))
    mismatch = np.mean(t["original_head_switch"])
    return {"first_margin": float(first), "fourth_margin": float(fourth),
            "hold_gate": bool(first >= -.02 and fourth >= .10),
            "coexists": bool(mismatch <= .03)}


def evaluate(seed, tape, inputs, basis, p, train, models):
    results, archive, valid = {}, {}, True
    for a, model in models.items():
        comparison = {"FROZEN": models["REFIT"], "ADAPTED": model}
        controls = paired.rivals(seed, train, inputs, basis, p, comparison)
        result, outputs = paired.evaluate(seed, tape, inputs, basis, p, comparison, controls)
        assay = result["arms"]["ADAPTED"]
        results[a] = assay | {"original_head_switch": result["original_head_switch"]}
        valid &= result["valid"]
        archive.update({f"{a}_{k}": v for k, v in outputs.items() if k.startswith("ADAPTED_")})
    return {"valid": valid, "arms": results, **summarize(results)}, archive


def job(row, directory):
    torch.set_num_threads(1)
    seed = row["seed"]
    inputs, basis, p, train, original, models, lineage = design(seed, row)
    loss = fit(seed, inputs, basis, p, train, models)
    with patch.object(paired.previous.worlds, "OFFSETS", OFFSETS):
        tape, ok = paired.previous.worlds.collect(seed, inputs)
    result, arrays = evaluate(seed, tape, inputs, basis, p, train, models)
    with torch.no_grad():
        z, _, _ = probes.capture(seed, tape, inputs, original, basis, p, False)
        # A final, unchanged carrier is the control for intervention arithmetic.
        comparison, _, _ = probes.capture(seed, tape, inputs, models["REFIT"], basis, p, False)
        ok = ok and all(torch.equal(v, comparison[k]) for k, v in z.items())
    stored = {f"{a}_{k}": v.detach().numpy() for a, m in models.items()
              for k, v in m.state_dict().items() if k == "axis" or k.startswith(("world.", "integrity."))}
    print(f"{seed}: hold {result['hold_gate']}; coexistence {result['coexists']}", flush=True)
    save = continued.save_file
    return {"seed": seed, "valid": ok and result["valid"], "lineage": lineage, "result": result, "loss": loss,
            "weights": save(directory, seed, "weights", stored), "outputs": save(directory, seed, "outputs", arrays),
            "world": save(directory, seed, "world", tape)}


def source_rows():
    rows = json.loads(SOURCE.read_text(encoding="utf-8"))["runs"]
    if tuple(r["seed"] for r in rows) != SEEDS or not all(r["valid"] for r in rows):
        raise ValueError("P6b archive incomplete")
    return rows


def report(runs):
    n = len(runs)
    rows = [r["result"] for r in runs]
    valid = tuple(r["seed"] for r in runs) == SEEDS and all(r["valid"] for r in runs)
    lines = ["# P6d rank-one recurrent cue hold", "", f"Complete and valid {valid}.",
             f"Hold gate {sum(r['hold_gate'] for r in rows)}/{n}. Coexistence {sum(r['coexists'] for r in rows)}/{n}. "
             f"Hold and coexistence {sum(r['hold_gate'] and r['coexists'] for r in rows)}/{n}.", "",
             "| Arm | First cue AUROC | Fourth cue AUROC | P6a joint gate | Previous decision mismatch |",
             "| --- | ---: | ---: | ---: | ---: |"]
    for a in MODES:
        v = [r["arms"][a] for r in rows]
        first, fourth = [median(r["world_auc"][i] for r in v) for i in (0, 1)]
        mismatch = median(np.mean(r["original_head_switch"]) for r in v)
        lines.append(f"| {a} | {first:.4f} | {fourth:.4f} | {sum(r['joint'] for r in v)}/{n} | {mismatch:.2%} |")
    return "\n".join(lines) + "\n"


def verify():
    torch.set_num_threads(1)
    raw = json.loads((OUT / "raw.json").read_text(encoding="utf-8"))
    if any(sha(p) != h for p, h in (raw["sources"] | raw["provenance"]["modules_sha256"]).items()):
        raise ValueError("Source hash mismatch")
    for row, saved in zip(source_rows(), raw["runs"], strict=True):
        seed = row["seed"]
        inputs, basis, p, train, _, models, lineage = design(seed, row)
        stored = continued.read_file(saved["weights"])
        for a, model in models.items():
            if not np.array_equal(model.axis.numpy(), stored[f"{a}_axis"]):
                raise ValueError("Learned hold axis differs")
            model.load_state_dict(model.state_dict() | {k.removeprefix(a + "_"): torch.from_numpy(v)
                                  for k, v in stored.items() if k.startswith(a + "_")})
        result, arrays = evaluate(seed, continued.read_file(saved["world"]), inputs, basis, p, train, models)
        original = continued.read_file(saved["outputs"])
        if lineage != saved["lineage"] or result != saved["result"] or any(
                not np.array_equal(v, original[k]) for k, v in arrays.items()):
            raise ValueError("Recalled cue or crossed readout differs")
    if (OUT / "REPORT.md").read_text(encoding="utf-8") != report(raw["runs"]):
        raise ValueError("Report differs")
    print("Replayed learned rank-one hold directions, readouts, interventions, and report exactly")


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument("--verify", action="store_true")
    if parser.parse_args().verify:
        verify()
        return
    prov = record("run_p6d_recurrent_cue_hold")
    if not prov["tracked_tree_clean"]:
        raise SystemExit("Commit design before collecting trials")
    directory = OUT / "artifacts"
    directory.mkdir(parents=True, exist_ok=False)
    raw = {"provenance": prov, "sources": {p: sha(p) for p in SOURCES}, "runs": []}
    with ProcessPoolExecutor(max_workers=4, mp_context=multiprocessing.get_context("spawn")) as pool:
        for f in as_completed(pool.submit(job, row, str(directory)) for row in source_rows()):
            raw["runs"].append(f.result())
    raw["runs"].sort(key=lambda r: r["seed"])
    (OUT / "raw.json").write_bytes((json.dumps(raw, indent=2) + "\n").encode())
    (OUT / "REPORT.md").write_bytes(report(raw["runs"]).encode())
    print(report(raw["runs"]))


if __name__ == "__main__":
    main()
