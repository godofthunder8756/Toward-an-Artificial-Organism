"""Compare cues supervised during recurrence with equally weighted final supervision."""

import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
import copy
import json
import multiprocessing
from pathlib import Path
from statistics import median
from unittest.mock import patch

import numpy as np
import torch
from torch.nn import functional as F

import run_p6a_selective_self_world as paired
from tools.provenance import record
from trackc_swap.monitor_forecast import SEEDS, sha

OUT = Path("p6b_temporal_cue/discovery")
OFFSETS = range(3500, 3508)
SOURCE = paired.OUT / "raw.json"
SOURCES = ("../docs/P6B_TEMPORAL_CUE_TRAINING_PROTOCOL.md", "run_p6b_temporal_cue.py",
           "test_p6b_temporal_cue.py", str(SOURCE), *paired.SOURCES)
MODES = ("CONTINUE", "REWEIGHT", "TEMPORAL")
EVAL = ("INHERITED", *MODES)
read_file = paired.previous.prior.read_file
save_file = paired.previous.prior.save_file


def models_from(seed, carrier, row):
    stored = read_file(row["weights"])
    models = {a: paired.init(seed, carrier, a) for a in paired.ARMS}
    for a, model in models.items():
        model.load_state_dict(model.state_dict() | {k.removeprefix(a + "_"): torch.from_numpy(v)
                           for k, v in stored.items() if k.startswith(a + "_")})
    return models["FROZEN"], models["ADAPTED"]


def teacher_head(model, current, basis, slots, local, reader):
    return paired.previous.output_values(current @ basis.T, slots[:, 6:9], local,
                                         model.carrier.controller, reader)


def moved_loss(mode, model, snapshots, basis, world, label):
    if mode == "CONTINUE":
        return world.new_zeros(())
    if mode == "REWEIGHT":
        return F.binary_cross_entropy_with_logits(world[:, 1], label)
    losses = []
    for step in (3, 5):
        state = snapshots[step][:len(world)] @ basis
        late = model.world(torch.cat((state, state.new_zeros((len(state), 2))), dim=1))
        losses.append(F.binary_cross_entropy_with_logits(late[:, 1], label))
    return torch.stack(losses).mean()


def fit(seed, refs, teacher, original):
    inputs, _, basis, p, tape, _ = refs
    slots, local, reader, permits, events, labels = paired.prep(seed, tape, inputs, True)
    with torch.no_grad():
        middle, nominal, *_ = teacher.carry(slots, permits, basis)
        current, _ = paired.fault(nominal, events, p)
        target = teacher_head(teacher, current, basis, slots, local, reader)
        scale = target.std(dim=0, unbiased=False).clamp_min(.1)
    fitted, history = {}, {}
    for mode in MODES:
        module = copy.deepcopy(original)
        optimizer = torch.optim.AdamW([v for v in module.parameters() if v.requires_grad], lr=.002)
        rng = torch.Generator().manual_seed(seed + 84620)
        history[mode] = []
        for _ in range(28):
            total = 0.
            for rows in torch.randperm(len(slots), generator=rng).split(192):
                n = len(rows)
                donor_rows = events["partner"][rows]
                ids = torch.cat((rows, donor_rows))
                snapshots = []
                if mode == "TEMPORAL":
                    with module.carrier.controller.cell.register_forward_hook(
                            lambda _, _inputs, out: snapshots.append(out)):
                        h, z, *_ = module.carry(slots[ids], permits[ids], basis)
                else:
                    h, z, *_ = module.carry(slots[ids], permits[ids], basis)
                ev = {k: v[ids] for k, v in events.items() if k != "partner"}
                order = torch.arange(n)
                ev["partner"] = torch.cat((order + n, order))
                c, e = paired.fault(z, ev, p)
                c, e = c[:n], e[:n]
                world, integrity = module(c, e)
                wloss = F.binary_cross_entropy_with_logits(world, labels[rows])
                iloss = F.binary_cross_entropy_with_logits(integrity, (events["type"][rows] != 0).float())
                earlier = moved_loss(mode, module, snapshots, basis, world, labels[rows, 1])
                head = teacher_head(module, c, basis, slots[rows], local[rows], reader)
                preserve = F.smooth_l1_loss(head / scale, target[rows] / scale)
                anchor = F.mse_loss(h[:n], middle[rows])
                loss = wloss + iloss + .35 * earlier + .6 * preserve + .05 * anchor
                optimizer.zero_grad()
                loss.backward()
                torch.nn.utils.clip_grad_norm_(module.parameters(), 1.)
                optimizer.step()
                total += float(loss.detach()) * n
            history[mode].append(total / len(slots))
        fitted[mode] = module.eval()
    return fitted, history


def summarize(result):
    t = result["arms"]["TEMPORAL"]
    comparisons = [result["arms"][k] for k in ("CONTINUE", "REWEIGHT")]
    c1, c4 = (min(t["world_auc"][j] - c["world_auc"][j] for c in comparisons) for j in (0, 1))
    a, b, c = (np.mean(result["task_switch"][k]) for k in ("TEMPORAL", "INHERITED", "REWEIGHT"))
    return {"first_margin": float(c1), "fourth_margin": float(c4),
            "original_preserved": bool(b - a >= .05 and a - c <= .02),
            "training_gate": bool(c1 >= -.02 and c4 >= .05)}


def evaluate(seed, tape, refs, teacher, models):
    inputs, _, basis, p, train, _ = refs
    observations, store, valid = {}, {}, True
    for mode, model in models.items():
        comparison = {"FROZEN": teacher, "ADAPTED": model}
        controls = paired.rivals(seed, train, inputs, basis, p, comparison)
        result, arrays = paired.evaluate(seed, tape, inputs, basis, p, comparison, controls)
        valid &= result["valid"]
        observations[mode] = result
        store.update({f"{mode}_{k}": v for k, v in arrays.items() if k.startswith("ADAPTED_")})
    out = {"valid": valid, "arms": {a: r["arms"]["ADAPTED"] for a, r in observations.items()},
           "task_switch": {a: r["original_head_switch"] for a, r in observations.items()}}
    return out | summarize(out), store


def source_rows():
    rows = json.loads(SOURCE.read_text(encoding="utf-8"))["runs"]
    if tuple(r["seed"] for r in rows) != SEEDS or not all(r["valid"] for r in rows):
        raise ValueError("P6a archive incomplete")
    return rows


def job(row, directory):
    torch.set_num_threads(1)
    seed = row["seed"]
    refs = paired.references(seed)
    if refs[-1] != row["lineage"]:
        raise ValueError("P6a lineage mismatch")
    teacher, inherited = models_from(seed, refs[1], row)
    adapted, losses = fit(seed, refs, teacher, inherited)
    with patch.object(paired.previous.worlds, "OFFSETS", OFFSETS):
        tape, valid = paired.previous.worlds.collect(seed, refs[0])
    models = {"INHERITED": inherited, **adapted}
    result, arrays = evaluate(seed, tape, refs, teacher, models)
    weights = {f"{a}_{k}": v.detach().numpy() for a, m in adapted.items()
               for k, v in m.state_dict().items() if v.is_floating_point()}
    print(f"{seed}: training {result['training_gate']} preservation {result['original_preserved']}", flush=True)
    return {"seed": seed, "valid": valid and result["valid"], "lineage": refs[-1], "loss": losses, "result": result,
            "weights": save_file(directory, seed, "weights", weights),
            "evaluation": save_file(directory, seed, "evaluation", arrays), "world": save_file(directory, seed, "world", tape)}


def report(runs):
    n = len(runs)
    rows = [r["result"] for r in runs]
    valid = tuple(r["seed"] for r in runs) == SEEDS and all(r["valid"] for r in runs)
    lines = ["# P6b temporal cue supervision", "", f"Complete and valid {valid}.",
             f"Training gate {sum(r['training_gate'] for r in rows)}/{n}. "
             f"Preservation gate {sum(r['original_preserved'] for r in rows)}/{n}. "
             f"Joint training and preservation {sum(r['training_gate'] and r['original_preserved'] for r in rows)}/{n}.",
             "", "| Arm | First query AUROC | Fourth query AUROC | P6a joint gate | Original decision mismatch |",
             "| --- | ---: | ---: | ---: | ---: |"]
    for a in EVAL:
        w = [median(r["arms"][a]["world_auc"][j] for r in rows) for j in (0, 1)]
        gates = sum(r["arms"][a]["joint"] for r in rows)
        mismatch = median(np.mean(r["task_switch"][a]) for r in rows)
        lines.append(f"| {a} | {w[0]:.4f} | {w[1]:.4f} | {gates}/{n} | {mismatch:.2%} |")
    return "\n".join(lines) + "\n"


def verify():
    torch.set_num_threads(1)
    raw = json.loads((OUT / "raw.json").read_text(encoding="utf-8"))
    if any(sha(p) != h for p, h in (raw["sources"] | raw["provenance"]["modules_sha256"]).items()):
        raise ValueError("Source hash mismatch")
    for r, row in zip(raw["runs"], source_rows(), strict=True):
        refs = paired.references(r["seed"])
        teacher, inherited = models_from(r["seed"], refs[1], row)
        weights = read_file(r["weights"])
        models = {"INHERITED": inherited}
        for a in MODES:
            model = copy.deepcopy(inherited)
            model.load_state_dict(model.state_dict() | {k.removeprefix(a + "_"): torch.from_numpy(v)
                                  for k, v in weights.items() if k.startswith(a + "_")})
            models[a] = model
        result, arrays = evaluate(r["seed"], read_file(r["world"]), refs, teacher, models)
        saved = read_file(r["evaluation"])
        if refs[-1] != r["lineage"] or result != r["result"] or any(
                not np.array_equal(v, saved[k]) for k, v in arrays.items()):
            raise ValueError("Readouts or archived result differs")
    if (OUT / "REPORT.md").read_text(encoding="utf-8") != report(raw["runs"]):
        raise ValueError("Report differs")
    print("Replayed warmed and additionally trained carriers, both cue queries, and integrity interventions")


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument("--verify", action="store_true")
    if parser.parse_args().verify:
        verify()
        return
    prov = record("run_p6b_temporal_cue")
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
