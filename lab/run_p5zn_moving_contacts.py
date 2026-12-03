"""Train carrier-dependent and matched constrained contact selectors."""

import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
import copy
import json
import multiprocessing
from pathlib import Path
from statistics import median
import time
from unittest.mock import patch

import numpy as np
import torch
from torch import nn
from torch.nn import functional as f

import run_p5z_maintainer as prior
import run_p5zh_specialists as worlds
import run_p5zl_joint_carrier as acquired
from run_p5u_functional import output_values
from run_p5za_recurring import criteria
from run_p5zc_decision import fidelity
from tools.provenance import record
from trackc_swap.monitor_forecast import SEEDS, sha

OUT = Path("p5zn_moving_contacts/discovery")
OFFSETS = range(2300, 2308)
MODES = ("STATE", "AVAILABLE", "PRIORITY")
CAPACITIES = (12, 9)
SOURCES = ("../docs/P5ZN_MOVING_CONTACTS_PROTOCOL.md", "run_p5zn_moving_contacts.py",
           "test_p5zn_moving_contacts.py", *acquired.SOURCES)


def availability(n, count, gen):
    order = torch.rand((n, 2, prior.WIDTH), generator=gen).argsort(dim=2)
    masks = torch.zeros_like(order, dtype=torch.bool)
    return masks.scatter(2, order[:, :, :count], True)


def tape_masks(seed, trace, count):
    available = torch.empty((len(trace["batch"]), 2, prior.WIDTH), dtype=torch.bool)
    for offset in np.unique(trace["batch"]):
        rows = np.flatnonzero(trace["batch"] == offset)
        gen = torch.Generator().manual_seed(seed * 1_000_000 + int(offset) * 100 + count)
        available[rows] = availability(len(rows), count, gen)
    return available


def contacts(scores, eligible):
    constrained = scores.masked_fill(~eligible, -torch.inf)
    indices = torch.argsort(constrained.detach(), dim=1, descending=True, stable=True)[:, :prior.CONNECTIONS]
    paid = torch.zeros_like(scores).scatter(1, indices, 1.)
    if scores.requires_grad:
        threshold = constrained.gather(1, indices[:, -1:]).detach()
        soft = torch.sigmoid((constrained - threshold) / .5)
        paid = paid + (soft - soft.detach())
    return paid


class ConstrainedCarrier(nn.Module):
    def __init__(self, controller, mode, seed):
        super().__init__()
        self.controller = copy.deepcopy(controller)
        self.controller.requires_grad_(False)
        self.controller.cell.requires_grad_(True)
        self.mode = mode
        torch.manual_seed(seed + 82600)
        self.first = nn.Linear(prior.WIDTH * 3, prior.WIDTH)
        self.second = nn.Linear(prior.WIDTH * 3, prior.WIDTH)

    def choose(self, router, h, now, previous):
        x = torch.cat((h if self.mode == "STATE" else torch.zeros_like(h), now, previous), dim=1)
        if self.mode == "PRIORITY":
            x = torch.zeros_like(x)
        # Stable numerical reduction per row, including single-event live groups.
        scores = (x[:, None, :] * router.weight[None, :, :]).sum(dim=2) + router.bias
        return contacts(scores, now)

    def forward(self, x, local, params, basis, masks, donor=None, rescue=None, halt=False):
        h = x.new_zeros((len(x), prior.WIDTH))
        for t in range(3):
            h = self.controller.cell(x[:, t], h)
        first, second = masks[:, 0], masks[:, 1]
        early = self.choose(self.first, h if donor is None else h[donor], first, torch.zeros_like(first))
        for t in range(3, 6):
            h = self.controller.cell(x[:, t], acquired.wear(h, early, 4))
        middle = acquired.wear(h, early, 4)
        proposal = self.choose(self.second, middle, second, first)
        installed = proposal if rescue is None else rescue
        paid = torch.zeros_like(installed) if halt else installed
        later = acquired.wear(middle @ basis, paid, 16) @ basis.T
        head = output_values(later, x[:, 6:9], local, self.controller, params)
        return {"head": head, "early": early, "middle": middle, "proposal": proposal,
                "installed": installed, "paid": paid, "late": later}


def fit(seed, inputs, basis):
    _, _, original, stats, params = inputs
    d = json.loads(prior.streaming.P5R.read_text(encoding="utf-8"))
    item = next(r["train"] for r in d["runs"] if r["seed"] == seed)
    with np.load(item["path"], allow_pickle=False) as source:
        x, local, p = acquired.data(source["trace"], stats, params)
    with torch.no_grad():
        middle = x.new_zeros((len(x), prior.WIDTH))
        for t in range(6):
            middle = original.cell(x[:, t], middle)
        teacher = output_values(middle, x[:, 6:9], local, original, p)
    threshold = x.new_tensor([0., np.log(.2 / .8), np.log(.2 / .8)])
    weight = x.new_tensor([.5, .25, .25])
    scale = teacher.std(dim=0, unbiased=False).clamp_min(.1)
    target = (teacher - threshold) / scale
    models, losses = {}, {}
    for mode in MODES:
        model = ConstrainedCarrier(original, mode, seed)
        params_to_train = [p for p in model.parameters() if p.requires_grad]
        opt = torch.optim.AdamW(params_to_train, lr=.0015, weight_decay=.01)
        order = torch.Generator().manual_seed(seed + 82601)
        failure = torch.Generator().manual_seed(seed + 82602)
        losses[mode] = []
        for _ in range(24):
            total = 0.
            for ids in torch.randperm(len(x), generator=order).split(192):
                mask = availability(len(ids), 12, failure)
                u = model(x[ids], local[ids], p, basis, mask)
                z, y = (u["head"] - threshold) / scale, target[ids]
                teacher_loss = f.binary_cross_entropy_with_logits(z, y.sigmoid(), reduction="none")
                teacher_loss = teacher_loss + .25 * f.smooth_l1_loss(z, y, reduction="none")
                loss = (teacher_loss * weight).sum(dim=1).mean() + .01 * f.mse_loss(u["middle"], middle[ids])
                opt.zero_grad()
                loss.backward()
                nn.utils.clip_grad_norm_(params_to_train, 1.)
                opt.step()
                total += float(loss.detach()) * len(ids)
            losses[mode].append(total / len(x))
        models[mode] = model.eval()
    return models, losses


def donors(seed, batch):
    donor = np.empty(len(batch), dtype=np.int64)
    for b in np.unique(batch):
        rows = np.flatnonzero(batch == b)
        donor[rows] = rows[prior.donors(seed, int(b), len(rows))]
    return donor


@torch.no_grad()
def evaluate(seed, tape, inputs, basis, models, count):
    _, _, _, stats, params = inputs
    x, local, p = acquired.data(tape["history_audit"], stats, params)
    mask = tape_masks(seed, tape, count)
    arguments = x, local, p, basis, mask
    state = models["STATE"]
    results = {a: model(*arguments) for a, model in models.items()}
    donor = donors(seed, tape["batch"])
    results["YOKE"] = state(*arguments, donor=donor)
    results["RESCUE"] = state(*arguments, donor=donor, rescue=results["STATE"]["installed"])
    results["HALT"] = state(*arguments, halt=True)
    return {a: {k: v.numpy() for k, v in s.items()} for a, s in results.items()}, mask.numpy()


def audit(arms, masks):
    def legal(x, allowed, count):
        return bool(np.all((x == 0) | (x == 1)) and np.all(x.sum(axis=1) == count) and not np.any(x[~allowed]))

    first, last = masks[:, 0], masks[:, 1]
    checked = all(legal(z["early"], first, 6) and legal(z["installed"], last, 6)
                  and legal(z["paid"], last, 0 if name == "HALT" else 6)
                  and np.isfinite(z["head"]).all() for name, z in arms.items())
    yoke, rescue, normal, halt = (arms[n] for n in ("YOKE", "RESCUE", "STATE", "HALT"))
    return (checked and all(np.array_equal(yoke[k], rescue[k]) for k in ("middle", "early", "proposal"))
            and np.array_equal(rescue["installed"], normal["installed"])
            and all(np.array_equal(normal[k], halt[k]) for k in ("middle", "early", "installed")))


def outcomes(t, arms, masks):
    result = {a: fidelity(t, z) for a, z in arms.items()}
    yoke, rescue, normal = (arms[a] for a in ("YOKE", "RESCUE", "STATE"))
    row = np.arange(len(t["clear"]))
    col = (t["head"][:, 0] > 0).astype(np.int8) + 1
    a, b = yoke["head"], rescue["head"]
    clear = t["clear"]
    boundary = np.log(.2 / .8)
    chain = {"first_map_flip": float((normal["early"] != yoke["early"]).any(axis=1).mean()),
             "intermediate_mse": float(np.square(normal["middle"] - yoke["middle"]).mean()),
             "second_map_flip": float((normal["installed"] != yoke["installed"]).any(axis=1).mean()),
             "repair_flip": float(((a[:, 0] > 0) != (b[:, 0] > 0)).mean()),
             "report_flip": float(((a[row, col] < boundary) != (b[row, col] < boundary))[clear].mean())}
    active = np.subtract(result["STATE"], result["HALT"])
    return {"agreement": result, "chain": chain,
            "changed_availability": float((masks[:, 0] != masks[:, 1]).any(axis=1).mean()),
            "relative": bool(min(result["STATE"][2] - result[x][2] for x in ("AVAILABLE", "PRIORITY")) >= .01),
            "active": bool(min(active[:2]) >= .005 and active[2] >= .01)}


def reconstruct(seed, controller, store):
    modes = {}
    for a in MODES:
        m = ConstrainedCarrier(controller, a, seed)
        m.load_state_dict({k: torch.from_numpy(store[f"{a}_{k}"]) for k in m.state_dict()})
        modes[a] = m.eval()
    return modes


def job(seed, directory):
    torch.set_num_threads(1)
    *inputs, source = prior.streaming.load(seed)
    basis, digest = acquired.get_basis(seed)
    models, losses = fit(seed, inputs, basis)
    with patch.object(worlds, "OFFSETS", OFFSETS):
        t, valid = worlds.collect(seed, inputs)
    scores, store = {}, {}
    for count in CAPACITIES:
        key = str(count)
        arms, masks = evaluate(seed, t, inputs, basis, models, count)
        valid = valid and audit(arms, masks)
        scores[key] = outcomes(t, arms, masks)
        store[key] = prior.save_file(directory, seed, f"contacts_{count}", {"masks": masks} | {
            f"{a}_{k}": x for a, z in arms.items() for k, x in z.items()})
    print(f"{seed}: relative agreement {scores['12']['relative']}, feasibility audit {valid}", flush=True)
    return {"seed": seed, "source": source, "basis_sha256": digest, "valid": valid, "loss": losses,
            "trained": prior.save_file(directory, seed, "trained", acquired.arrays(models)),
            "world": prior.save_file(directory, seed, "world", t), "tapes": store, "results": scores}


def report(runs):
    n = len(runs)
    valid = tuple(r["seed"] for r in runs) == SEEDS and all(r["valid"] for r in runs)
    lines = ["# P5zn moving contact availability", "", f"Complete and valid {valid}."]
    if not runs:
        return "\n".join(lines) + "\n"
    for cap in CAPACITIES:
        rs = [r["results"][str(cap)] for r in runs]
        lines.extend(("", f"## {cap} usable contacts", "",
                      f"Relative {sum(r['relative'] for r in rs)}/{n}. Active {sum(r['active'] for r in rs)}/{n}. "
                      f"Joint recurrence {sum(criteria(r['chain']) for r in rs)}/{n}.", "",
                      "| Arm | Median repair agreement | Median clear report agreement | Median both |",
                      "| --- | ---: | ---: | ---: |"))
        for a in (*MODES, "HALT", "YOKE", "RESCUE"):
            v = " | ".join(f"{median(r['agreement'][a][i] for r in rs):.2%}" for i in range(3))
            lines.append(f"| {a} | {v} |")
        k = [median(r["chain"][a] for r in rs) for a in ("second_map_flip", "repair_flip", "report_flip")]
        lines.extend(("", f"Median intervention effects on the second map, repair, and report "
                      f"{k[0]:.2%}, {k[1]:.2%}, {k[2]:.2%}."))
    return "\n".join(lines) + "\n"


def verify():
    torch.set_num_threads(1)
    raw = json.loads((OUT / "raw.json").read_text(encoding="utf-8"))
    if any(sha(p) != h for p, h in (raw["sources"] | raw["provenance"]["modules_sha256"]).items()):
        raise ValueError("Source hash mismatch")
    for r in raw["runs"]:
        *inputs, source = prior.streaming.load(r["seed"])
        basis, digest = acquired.get_basis(r["seed"])
        if (source, digest) != (r["source"], r["basis_sha256"]):
            raise ValueError("Reference differs")
        models = reconstruct(r["seed"], inputs[2], prior.read_file(r["trained"]))
        tape = prior.read_file(r["world"])
        for cap in CAPACITIES:
            a, masks = evaluate(r["seed"], tape, inputs, basis, models, cap)
            saved = prior.read_file(r["tapes"][str(cap)])
            if not np.array_equal(masks, saved["masks"]) or not audit(a, masks):
                raise ValueError("Availability or resource replay differs")
            if any(not np.array_equal(x, saved[f"{m}_{k}"]) for m, values in a.items() for k, x in values.items()):
                raise ValueError("Fitted assignments differ")
            if outcomes(tape, a, masks) != r["results"][str(cap)]:
                raise ValueError("Score replay differs")
    if (OUT / "REPORT.md").read_bytes() != report(raw["runs"]).encode():
        raise ValueError("Report differs")
    print("Replayed capacity, selector inputs, interventions, decisions, and report exactly")


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument("--verify", action="store_true")
    if parser.parse_args().verify:
        verify()
        return
    provenance = record("run_p5zn_moving_contacts")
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
