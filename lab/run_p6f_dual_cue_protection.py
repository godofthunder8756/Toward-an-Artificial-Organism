"""Maintain two cue directions and adapt the separate rank-two integrity witness."""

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
from torch import nn
from torch.nn import functional as F

import run_p5zw_task_aligned_witness as orthogonal
import run_p6e_paid_cue_protection as powered
from tools.provenance import record
from trackc_swap.monitor_forecast import SEEDS, sha

hold, paired, continued = powered.hold, powered.paired, powered.continued
OUT = Path("p6f_dual_cue_protection/discovery")
OFFSETS = range(3800, 3808)
SOURCES = ("../docs/P6F_DUAL_CUE_PROTECTION_PROTOCOL.md", "run_p6f_dual_cue_protection.py",
           "test_p6f_dual_cue_protection.py", *powered.SOURCES)
MODES = ("SINGLE", "RANDOM_SECOND", "PAIR", "PAIR_ADAPT")


def pair_wear(state, mask, axes, ticks):
    selected = torch.argsort(mask, descending=True, stable=True, dim=1)[:, :2]
    first, second = (torch.zeros_like(state).scatter_(1, k[:, None], 1.) for k in selected.T)
    first_normal = F.normalize(axes[:, 0] - first, dim=1)
    mapped = powered.reflect(axes[:, 1].expand_as(state), first_normal)
    second_normal = F.normalize((mapped - second) * (1. - first), dim=1)
    aligned = powered.reflect(powered.reflect(state, first_normal), second_normal)
    worn = paired.previous.acquired.wear(aligned, mask, ticks)
    return powered.reflect(powered.reflect(worn, second_normal), first_normal)


def retain_pair(before, after, axes):
    return after + ((before - after) @ axes) @ axes.T


class PairConsumers(paired.Consumers):
    def __init__(self, model, directions):
        super().__init__(model.carrier, adapted=False)
        self.load_state_dict({k: v for k, v in model.state_dict().items() if k in self.state_dict()})
        self.register_buffer("directions", directions.clone())

    def carry(self, slots, permit, basis):
        m = self.carrier
        a = self.directions
        h = slots.new_zeros((len(slots), 24))
        for j in range(3):
            h = m.controller.cell(slots[:, j], h)
        early = permit[:, 0]
        first = paired.contacts.contacts(m.logits(m.first, h, early, torch.zeros_like(early)).detach(), early)
        h = m.controller.cell(slots[:, 3], paired.previous.acquired.wear(h, first, 4))
        for j in (4, 5):
            before = pair_wear(h, first, a, 4)
            h = retain_pair(before, m.controller.cell(slots[:, j], before), a)
        middle = pair_wear(h, first, a, 4)
        feasible = permit[:, 1] & ~first.bool()
        k = paired.contacts.contacts(m.logits(m.second, middle, feasible, early).detach(), feasible)
        payload = k * (k.cumsum(dim=1) <= 4)
        return middle, pair_wear(middle @ basis, payload, basis.T @ a, 16), first, k, payload


@torch.no_grad()
def design(seed, row):
    inputs, basis, p, train, inherited, lineage = powered.design(seed, row)
    original = inherited["REFIT"]
    taps, cues, _ = hold.probes.capture(seed, train, inputs, original, basis, p, True)
    estimate = paired.previous.witness.fit_logistic(taps["ARRIVAL"].numpy(), cues[:, 0].numpy())
    first = basis @ torch.from_numpy(estimate["weights"] / estimate["scale"]).float()
    fourth = inherited["SHARED"].axis
    generator = torch.Generator().manual_seed(seed + 84650)
    random = torch.randn(24, generator=generator)

    def directions(second):
        return torch.stack((fourth, F.normalize(second - (second @ fourth) * fourth, dim=0)), dim=1)

    models = {"SINGLE": inherited["SHARED"], "RANDOM_SECOND": PairConsumers(original, directions(random)),
              "PAIR": PairConsumers(original, directions(first))}
    models["PAIR_ADAPT"] = copy.deepcopy(models["PAIR"])
    return inputs, basis, p, train, original, models, lineage


def adapted_fit(seed, inputs, basis, p, train, model):
    slots, _, _, permit, events, labels = paired.prep(seed, train, inputs, True)
    with torch.no_grad():
        _, nominal, *_ = model.carry(slots, permit, basis)
        state, _ = paired.fault(nominal, events, p)
    direction = nn.Parameter(p.clone())
    opt = torch.optim.AdamW([direction, *(x for x in model.parameters() if x.requires_grad)], lr=.002)
    rng = torch.Generator().manual_seed(seed + 84641)
    target = (events["type"] != 0).float()
    for _ in range(28):
        for j in torch.randperm(len(state), generator=rng).split(192):
            q = orthogonal.orthogonal(direction)
            expected = nominal[j] @ q + events["witness_noise"][j]
            error = (state[j] @ q - expected).abs()
            w, s = model(state[j], error)
            loss = F.binary_cross_entropy_with_logits(w, labels[j])
            loss += F.binary_cross_entropy_with_logits(s, target[j])
            opt.zero_grad()
            loss.backward()
            nn.utils.clip_grad_norm_([direction, *model.parameters()], 1.)
            opt.step()
    model.eval()
    with torch.no_grad():
        return orthogonal.orthogonal(direction).detach()


def gates(arms):
    p = arms["PAIR"]
    a = arms["PAIR_ADAPT"]
    rivals = [arms[k] for k in ("SINGLE", "RANDOM_SECOND")]
    margins = [min(p["world_auc"][i] - v["world_auc"][i] for v in rivals) for i in (0, 1)]
    integrity = np.subtract(a["integrity_auc"], p["integrity_auc"])
    return {"pair": bool(margins[0] >= .02 and margins[1] >= -.02 and min(p["world_auc"]) >= .90),
            "adapt": bool(integrity[1] >= .03 and integrity[0] >= -.02),
            "coexists": bool(np.mean(a["original_head_switch"]) <= .03)}


@torch.no_grad()
def evaluate(seed, tape, inputs, basis, p, new, train, base, models):
    arms, archive, valid = {}, {}, True
    for name, model in models.items():
        projector = new if name == "PAIR_ADAPT" else p
        compare = {"FROZEN": base, "ADAPTED": model}
        controls = paired.rivals(seed, train, inputs, basis, projector, compare)
        r, y = paired.evaluate(seed, tape, inputs, basis, projector, compare, controls)
        valid &= r["valid"]
        arms[name] = r["arms"]["ADAPTED"] | {"original_head_switch": r["original_head_switch"]}
        archive.update({f"{name}_{k}": v for k, v in y.items() if k.startswith("ADAPTED_")})
    for k in ("state", "first", "map", "head"):
        valid &= np.array_equal(archive[f"PAIR_ADAPTED_{k}"], archive[f"PAIR_ADAPT_ADAPTED_{k}"])
    return {"valid": bool(valid), "arms": arms, **gates(arms)}, archive


def job(row, directory):
    torch.set_num_threads(1)
    seed = row["seed"]
    inputs, basis, p, train, base, models, lineage = design(seed, row)
    hold.fit(seed, inputs, basis, p, train, {k: models[k] for k in MODES[:-1]})
    new = adapted_fit(seed, inputs, basis, p, train, models["PAIR_ADAPT"])
    with patch.object(paired.previous.worlds, "OFFSETS", OFFSETS):
        tape, ok = paired.previous.worlds.collect(seed, inputs)
    result, archive = evaluate(seed, tape, inputs, basis, p, new, train, base, models)
    weights = {f"{a}::{k}": v.detach().numpy() for a, m in models.items() for k, v in m.state_dict().items()
               if k == "directions" or k.startswith(("world.", "integrity."))}
    save = continued.save_file
    print(f"{seed}: second direction {result['pair']}, new witness {result['adapt']}, joint {result['arms']['PAIR_ADAPT']['joint']}",
          flush=True)
    return {"seed": seed, "valid": ok and result["valid"], "lineage": lineage, "result": result,
            "weights": save(directory, seed, "weights", weights | {"witness": new.numpy()}),
            "output": save(directory, seed, "output", archive), "world": save(directory, seed, "world", tape)}


def report(runs):
    rows = [r["result"] for r in runs]
    n = len(rows)
    valid = tuple(r["seed"] for r in runs) == SEEDS and all(r["valid"] for r in runs)
    lines = ["# P6f dual cue protection", "", f"Complete and valid {valid}.", "",
             "| Arm | First / fourth cue AUROC | Overwrite / erasure AUROC | P6a joint gate | Legacy mismatch |",
             "| --- | ---: | ---: | ---: | ---: |"]
    for a in MODES:
        v = [r["arms"][a] for r in rows]
        columns = [" / ".join(f"{median(x[k][i] for x in v):.4f}" for i in (0, 1))
                   for k in ("world_auc", "integrity_auc")]
        lines.append(f"| {a} | {' | '.join(columns)} | {sum(x['joint'] for x in v)}/{n} | "
                     f"{median(np.mean(x['original_head_switch']) for x in v):.2%} |")
    lines.extend(("", *(f"{k.capitalize()} {sum(x[k] for x in rows)}/{n}." for k in ("pair", "adapt", "coexists"))))
    return "\n".join(lines) + "\n"


def verify():
    torch.set_num_threads(1)
    raw = json.loads((OUT / "raw.json").read_text(encoding="utf-8"))
    if any(sha(p) != h for p, h in (raw["sources"] | raw["provenance"]["modules_sha256"]).items()):
        raise ValueError("Source hash mismatch")
    read = continued.read_file
    for row, r in zip(hold.source_rows(), raw["runs"], strict=True):
        seed = row["seed"]
        inputs, basis, p, train, base, models, lineage = design(seed, row)
        weights = read(r["weights"])
        for k, m in models.items():
            stored = {key.removeprefix(k + "::"): torch.from_numpy(v) for key, v in weights.items()
                      if key.startswith(k + "::")}
            if "directions" in stored and not torch.equal(stored["directions"], m.directions):
                raise ValueError("Protected directions differ")
            m.load_state_dict(m.state_dict() | stored)
        u = torch.from_numpy(weights["witness"])
        r2, archive = evaluate(seed, read(r["world"]), inputs, basis, p, u, train, base, models)
        saved = read(r["output"])
        if lineage != r["lineage"] or r2 != r["result"] or any(not np.array_equal(v, saved[k]) for k, v in archive.items()):
            raise ValueError("Paired readouts differ")
    if (OUT / "REPORT.md").read_text(encoding="utf-8") != report(raw["runs"]):
        raise ValueError("Report differs")
    print("Replayed both protected directions, witness substitution, and joint readouts")


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument("--verify", action="store_true")
    if parser.parse_args().verify:
        verify()
        return
    prov = record("run_p6f_dual_cue_protection")
    if not prov["tracked_tree_clean"]:
        raise SystemExit("Commit design before trial collection")
    directory = OUT / "artifacts"
    directory.mkdir(parents=True, exist_ok=False)
    raw = {"provenance": prov, "sources": {p: sha(p) for p in SOURCES}, "runs": []}
    with ProcessPoolExecutor(max_workers=4, mp_context=multiprocessing.get_context("spawn")) as pool:
        for f in as_completed(pool.submit(job, row, str(directory)) for row in hold.source_rows()):
            raw["runs"].append(f.result())
    raw["runs"].sort(key=lambda r: r["seed"])
    (OUT / "raw.json").write_bytes((json.dumps(raw, indent=2) + "\n").encode())
    (OUT / "REPORT.md").write_bytes(report(raw["runs"]).encode())
    print(report(raw["runs"]))


if __name__ == "__main__":
    main()
