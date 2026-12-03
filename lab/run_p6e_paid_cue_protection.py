"""Spend an installed upkeep contact on a retained direction of the live carrier."""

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

import run_p6d_recurrent_cue_hold as hold
from tools.provenance import record
from trackc_swap.monitor_forecast import SEEDS, sha

paired, continued = hold.paired, hold.continued
OUT = Path("p6e_paid_cue_protection/discovery")
OFFSETS = range(3700, 3708)
SOURCES = ("../docs/P6E_PAID_CUE_PROTECTION_PROTOCOL.md", "run_p6e_paid_cue_protection.py",
           "test_p6e_paid_cue_protection.py", *hold.SOURCES)
FIT = ("REFIT", "WRITE", "RANDOM", "SHARED", "REGISTER")
EVAL = (*FIT, "HALT")


def reflect(state, normal):
    return state - 2. * (state * normal).sum(dim=1, keepdim=True) * normal


def directional_wear(state, mask, axis, ticks, halted=False):
    """Map one installed address onto an axis and apply the original wear law."""
    slot = mask.argmax(dim=1, keepdim=True)
    pole = torch.zeros_like(state).scatter_(1, slot, 1.)
    delta = axis - pole
    normal = nn.functional.normalize(delta, dim=1)
    actual = mask.scatter(1, slot, 0.) if halted else mask
    worn = paired.previous.acquired.wear(reflect(state, normal), actual, ticks)
    return reflect(worn, normal)


class PoweredConsumers(paired.Consumers):
    def __init__(self, carrier, axis, threshold, levels, register=False):
        super().__init__(carrier, adapted=False)
        self.register_buffer("axis", axis.clone())
        self.register_buffer("threshold", threshold.clone())
        self.register_buffer("levels", levels.clone())
        self.register = register
        self.halted = False

    def _carry(self, slots, permit, basis, halted=False, late_override=None):
        m = self.carrier
        h = slots.new_zeros((len(slots), 24))
        for j in range(3):
            h = m.controller.cell(slots[:, j], h)
        early = permit[:, 0]
        first = paired.contacts.contacts(m.logits(m.first, h, early, torch.zeros_like(early)).detach(), early)
        wear = paired.previous.acquired.wear
        h = m.controller.cell(slots[:, 3], wear(h, first, 4))
        if self.register:
            value = self.levels[(slots[:, 3, 3] > self.threshold).long()]
            h = h + (value - h @ self.axis)[:, None] * self.axis
        for j in (4, 5):
            before = directional_wear(h, first, self.axis, 4, halted)
            h = hold.retain(before, m.controller.cell(slots[:, j], before), self.axis)
        middle = directional_wear(h, first, self.axis, 4, halted)
        feasible = permit[:, 1] & ~first.bool()
        late = (paired.contacts.contacts(m.logits(m.second, middle, feasible, early).detach(), feasible)
                if late_override is None else late_override)
        payload = late * (late.cumsum(dim=1) <= 4)
        nominal = directional_wear(middle @ basis, payload, basis.T @ self.axis, 16, halted)
        return middle, nominal, first, late, payload

    def carry(self, slots, permit, basis):
        if not self.halted:
            return self._carry(slots, permit, basis)
        # The assay reinstalls the powered arm's map, so only its upkeep is cut.
        installed = self._carry(slots, permit, basis)[3]
        return self._carry(slots, permit, basis, True, installed)


@torch.no_grad()
def design(seed, row):
    inputs, basis, p, train, original, inherited, lineage = hold.design(seed, row)
    slots, _, _, _, _, labels = paired.prep(seed, train, inputs, True)
    taps, _, _ = hold.probes.capture(seed, train, inputs, original, basis, p, True)
    axis = inherited["TARGET"].axis
    cue = labels[:, 1].bool()
    observed = slots[:, 3, 3]
    threshold = (observed[cue].mean() + observed[~cue].mean()) / 2
    if not torch.equal(observed > threshold, cue):
        raise ValueError("Register source is not the observed fourth probe cue")
    projection = taps["ARRIVAL"] @ (basis.T @ axis)
    levels = torch.stack((projection[~cue].mean(), projection[cue].mean()))
    models = {"REFIT": inherited["REFIT"], "WRITE": inherited["TARGET"]}
    for mode, direction in (("RANDOM", inherited["RANDOM"].axis), ("SHARED", axis), ("REGISTER", axis)):
        model = PoweredConsumers(original.carrier, direction, threshold, levels, mode == "REGISTER")
        model.load_state_dict(model.state_dict() | original.state_dict())
        models[mode] = model
    return inputs, basis, p, train, models, lineage


def gates(arms):
    own = arms["SHARED"]
    other = [arms[a] for a in ("WRITE", "RANDOM")]
    first, fourth = (min(own["world_auc"][j] - a["world_auc"][j] for a in other) for j in (0, 1))
    loss = own["world_auc"][1] - arms["HALT"]["world_auc"][1]
    register = own["world_auc"][1] - arms["REGISTER"]["world_auc"][1]
    return {"first_margin": float(first), "fourth_margin": float(fourth), "halt_loss": float(loss),
            "relative_register": float(register), "equivalent": bool(abs(register) <= .02),
            "protection": bool(first >= -.02 and fourth >= .10 and own["world_auc"][1] >= .80),
            "coexists": bool(np.mean(own["original_head_switch"]) <= .03), "active": bool(loss >= .15)}


@torch.no_grad()
def evaluate(seed, tape, inputs, basis, p, train, models):
    halted = copy.deepcopy(models["SHARED"])
    halted.halted = True
    arms, archive, valid = {}, {}, True
    for mode, model in (models | {"HALT": halted}).items():
        comparison = {"FROZEN": models["REFIT"], "ADAPTED": model}
        controls = paired.rivals(seed, train, inputs, basis, p, comparison)
        r, output = paired.evaluate(seed, tape, inputs, basis, p, comparison, controls)
        valid &= r["valid"]
        arms[mode] = r["arms"]["ADAPTED"] | {"original_head_switch": r["original_head_switch"]}
        archive.update({f"{mode}_{k}": v for k, v in output.items() if k.startswith("ADAPTED_")})
    for key in ("first", "map"):
        valid &= np.array_equal(archive[f"SHARED_ADAPTED_{key}"], archive[f"HALT_ADAPTED_{key}"])
    return {"valid": bool(valid), "arms": arms, **gates(arms)}, archive


def job(row, directory):
    torch.set_num_threads(1)
    seed = row["seed"]
    inputs, basis, p, train, models, lineage = design(seed, row)
    losses = hold.fit(seed, inputs, basis, p, train, models)
    with patch.object(paired.previous.worlds, "OFFSETS", OFFSETS):
        tape, valid = paired.previous.worlds.collect(seed, inputs)
    result, output = evaluate(seed, tape, inputs, basis, p, train, models)
    weights = {f"{a}_{k}": v.detach().numpy() for a, m in models.items() for k, v in m.state_dict().items()
               if k in ("axis", "threshold", "levels") or k.startswith(("world.", "integrity."))}
    save = continued.save_file
    print(f"{seed}: protection {result['protection']}, power {result['active']}, coexistence {result['coexists']}", flush=True)
    return {"seed": seed, "valid": valid and result["valid"], "lineage": lineage, "loss": losses, "result": result,
            "weights": save(directory, seed, "weights", weights), "output": save(directory, seed, "output", output),
            "world": save(directory, seed, "world", tape)}


def report(runs):
    rows = [r["result"] for r in runs]
    n = len(rows)
    ok = tuple(r["seed"] for r in runs) == SEEDS and all(r["valid"] for r in runs)
    lines = ["# P6e paid directional protection", "", f"Complete and valid {ok}.", "",
             "| Arm | First cue AUROC | Fourth cue AUROC | Integrity overwrite / erasure AUROC | Joint P6a gate | Old decision mismatch |",
             "| --- | ---: | ---: | ---: | ---: | ---: |"]
    for a in EVAL:
        v = [r["arms"][a] for r in rows]
        world = " | ".join(f"{median(w['world_auc'][q] for w in v):.4f}" for q in (0, 1))
        check = " / ".join(f"{median(w['integrity_auc'][q] for w in v):.4f}" for q in (0, 1))
        mismatch = median(np.mean(w["original_head_switch"]) for w in v)
        lines.append(f"| {a} | {world} | {check} | {sum(w['joint'] for w in v)}/{n} | {mismatch:.2%} |")
    lines.append("")
    for key in ("protection", "coexists", "active", "equivalent"):
        lines.append(f"{key.capitalize()} {sum(r[key] for r in rows)}/{n}.")
    lines.append(f"Protection plus coexistence and active dependence {sum(r['protection'] and r['coexists'] and r['active'] for r in rows)}/{n}.")
    lines.append(f"Median paired change versus direct storage {median(r['relative_register'] for r in rows):+.4f} AUROC.")
    return "\n".join(lines) + "\n"


def verify():
    torch.set_num_threads(1)
    raw = json.loads((OUT / "raw.json").read_text(encoding="utf-8"))
    if any(sha(p) != h for p, h in (raw["sources"] | raw["provenance"]["modules_sha256"]).items()):
        raise ValueError("Source hash mismatch")
    for base, r in zip(hold.source_rows(), raw["runs"], strict=True):
        seed = base["seed"]
        inputs, basis, p, train, models, lineage = design(seed, base)
        read = continued.read_file
        stored = read(r["weights"])
        for a, m in models.items():
            params = {k.removeprefix(a + "_"): torch.from_numpy(v) for k, v in stored.items() if k.startswith(a + "_")}
            for key in ("axis", "threshold", "levels"):
                if key in params and not torch.equal(getattr(m, key), params[key]):
                    raise ValueError("A protection parameter differs")
            m.load_state_dict(m.state_dict() | params)
        result, output = evaluate(seed, read(r["world"]), inputs, basis, p, train, models)
        saved = read(r["output"])
        if lineage != r["lineage"] or result != r["result"] or any(not np.array_equal(v, saved[k]) for k, v in output.items()):
            raise ValueError("A protected route or probe differs")
    if (OUT / "REPORT.md").read_text(encoding="utf-8") != report(raw["runs"]):
        raise ValueError("Report differs")
    print("Replayed paid directional protection, matched power cut, readouts, and report")


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument("--verify", action="store_true")
    if parser.parse_args().verify:
        verify()
        return
    prov = record("run_p6e_paid_cue_protection")
    if not prov["tracked_tree_clean"]:
        raise SystemExit("Commit design before collecting trials")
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
