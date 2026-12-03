"""Learn while each early maintenance choice depletes a future reserve."""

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
from torch import nn
from torch.nn import functional as f

import run_p5z_maintainer as prior
import run_p5zh_specialists as worlds
import run_p5zl_joint_carrier as acquired
import run_p5zn_moving_contacts as moving
from run_p5u_functional import output_values
from run_p5za_recurring import criteria
from run_p5zc_decision import fidelity
from tools.provenance import record
from trackc_swap.monitor_forecast import SEEDS, sha

OUT = Path("p5zq_contact_reserve/discovery")
OFFSETS = range(2500, 2508)
SOURCES = ("../docs/P5ZQ_ENDOGENOUS_CONTACT_RESERVE_PROTOCOL.md", "run_p5zq_contact_reserve.py",
           "test_p5zq_contact_reserve.py", *moving.SOURCES)


def permissions(n, gen):
    early = moving.availability(n, 12, gen)[:, 0]
    late = moving.availability(n, 18, gen)[:, 0]
    return torch.stack((early, late), dim=1)


def ordered_sample(scores, allowed, noise):
    keys = (scores.detach() + noise).masked_fill(~allowed, -torch.inf)
    chosen = keys.argsort(dim=1, descending=True, stable=True)[:, :prior.CONNECTIONS]
    remaining = allowed
    logp = scores.new_zeros(len(scores))
    for col in chosen.split(1, dim=1):
        logp = logp + scores.gather(1, col).flatten() - scores.masked_fill(~remaining, -torch.inf).logsumexp(dim=1)
        remaining = remaining.scatter(1, col, False)
    return torch.zeros_like(scores).scatter(1, chosen, 1.), logp


def late_available(permission, depleted):
    return permission & ~depleted.bool()


class ReserveCarrier(moving.ConstrainedCarrier):
    def logits(self, selector, state, available, previous):
        hidden = state if self.mode == "STATE" else torch.zeros_like(state)
        x = torch.cat((hidden, available, previous), dim=1)
        if self.mode == "PRIORITY":
            x = torch.zeros_like(x)
        return (x[:, None, :] * selector.weight[None, :, :]).sum(dim=2) + selector.bias

    def forward(self, x, local, params, basis, permits, donor=None, reserve=None, signal=None, noise=None, halt=False):
        h = x.new_zeros((len(x), prior.WIDTH))
        for t in range(3):
            h = self.controller.cell(x[:, t], h)
        first = permits[:, 0]
        early_scores = self.logits(self.first, h if donor is None else h[donor], first, torch.zeros_like(first))
        if noise is None:
            early = moving.contacts(early_scores, first)
            logp = x.new_zeros(len(x))
        else:
            early, logp = ordered_sample(early_scores, first, noise)
        for t in range(3, 6):
            h = self.controller.cell(x[:, t], acquired.wear(h, early, 4))
        middle = acquired.wear(h, early, 4)
        charge = early if reserve is None else reserve
        effective = late_available(permits[:, 1], charge)
        scores = self.logits(self.second, middle if signal is None else signal, effective, first)
        installed = moving.contacts(scores, effective)
        paid = torch.zeros_like(installed) if halt else installed
        after = acquired.wear(middle @ basis, paid, 16) @ basis.T
        head = output_values(after, x[:, 6:9], local, self.controller, params)
        return {"head": head, "early": early, "middle": middle, "installed": installed,
                "depleted": charge, "effective": effective, "paid": paid, "logp": logp, "late": after}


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
    for mode in moving.MODES:
        model = ReserveCarrier(original, mode, seed)
        params_to_train = [p for p in model.parameters() if p.requires_grad]
        opt = torch.optim.AdamW(params_to_train, lr=.0015, weight_decay=.01)
        order = torch.Generator().manual_seed(seed + 82801)
        damage = torch.Generator().manual_seed(seed + 82802)
        sample = torch.Generator().manual_seed(seed + 82803)
        losses[mode] = []
        for _ in range(24):
            total = 0.
            for ids in torch.randperm(len(x), generator=order).split(192):
                permits = permissions(len(ids), damage)
                uniform = torch.rand((len(ids), prior.WIDTH), generator=sample).clamp(1e-6, 1 - 1e-6)
                u = model(x[ids], local[ids], p, basis, permits, noise=-(-uniform.log()).log())
                z, y = (u["head"] - threshold) / scale, target[ids]
                error = f.binary_cross_entropy_with_logits(z, y.sigmoid(), reduction="none")
                error = error + .25 * f.smooth_l1_loss(z, y, reduction="none")
                anchor = (u["middle"] - middle[ids]).square().mean(dim=1)
                target_loss = (error * weight).sum(dim=1) + .01 * anchor
                centered = target_loss.detach() - target_loss.detach().mean()
                objective = target_loss.mean() + (centered * u["logp"]).mean()
                opt.zero_grad()
                objective.backward()
                nn.utils.clip_grad_norm_(params_to_train, 1.)
                opt.step()
                total += float(target_loss.detach().sum())
            losses[mode].append(total / len(x))
        models[mode] = model.eval()
    return models, losses


def tape_permissions(seed, t):
    result = torch.empty((len(t["batch"]), 2, prior.WIDTH), dtype=torch.bool)
    for b in np.unique(t["batch"]):
        ids = np.flatnonzero(t["batch"] == b)
        rng = torch.Generator().manual_seed(seed * 1_000_000 + int(b) * 100 + 18)
        result[ids] = permissions(len(ids), rng)
    return result


@torch.no_grad()
def evaluate(seed, tape, inputs, basis, models):
    _, _, _, stats, params = inputs
    x, local, p = acquired.data(tape["history_audit"], stats, params)
    permits = tape_permissions(seed, tape)
    arguments = x, local, p, basis, permits
    result = {a: m(*arguments) for a, m in models.items()}
    main = models["STATE"]
    owner = result["STATE"]
    yoke = moving.donors(seed, tape["batch"])
    result["YOKE"] = main(*arguments, donor=yoke)
    result["RESTORE_RESERVE"] = main(*arguments, donor=yoke, reserve=owner["depleted"])
    result["RESTORE_SIGNAL"] = main(*arguments, donor=yoke, signal=owner["middle"])
    result["HALT"] = main(*arguments, halt=True)
    return {a: {k: v.numpy() for k, v in t.items()} for a, t in result.items()}, permits.numpy()


def audit(arms, permits):
    current, late = permits[:, 0], permits[:, 1]
    for a, z in arms.items():
        expected = late & ~z["depleted"].astype(bool)
        if (not np.array_equal(z["effective"], expected) or not np.all(z["depleted"].sum(axis=1) == 6)
                or np.any(z["early"][~current]) or not np.all(z["early"].sum(axis=1) == 6)
                or np.any(z["installed"][~expected]) or not np.all(z["installed"].sum(axis=1) == 6)
                or not np.all(z["paid"].sum(axis=1) == (0 if a == "HALT" else 6))
                or not np.isfinite(z["head"]).all()):
            return False
    yoke, main, reserve, signal, halt = (arms[a] for a in ("YOKE", "STATE", "RESTORE_RESERVE", "RESTORE_SIGNAL", "HALT"))
    return (all(np.array_equal(yoke[k], arms[a][k]) for a in ("RESTORE_RESERVE", "RESTORE_SIGNAL") for k in ("middle", "early"))
            and np.array_equal(main["depleted"], reserve["depleted"])
            and np.array_equal(yoke["effective"], signal["effective"])
            and np.array_equal(main["middle"], halt["middle"]))


def score(t, arms):
    owner, yoke = (arms[a] for a in ("STATE", "YOKE"))
    values = {a: fidelity(t, z) for a, z in arms.items()}
    early_effect = float((owner["early"] != yoke["early"]).any(axis=1).mean())
    store_effect = float(np.square(owner["middle"] - yoke["middle"]).mean())
    row = np.arange(len(t["clear"]))
    col = (t["head"][:, 0] > 0).astype(np.int8) + 1
    cutoff = np.log(.2 / .8)
    a = yoke["head"]
    effects = {}
    for name in ("RESTORE_RESERVE", "RESTORE_SIGNAL"):
        z = arms[name]
        b = z["head"]
        effects[name] = {"first_map_flip": early_effect, "intermediate_mse": store_effect,
                         "second_map_flip": float((z["installed"] != yoke["installed"]).any(axis=1).mean()),
                         "repair_flip": float(((a[:, 0] > 0) != (b[:, 0] > 0)).mean()),
                         "report_flip": float(((a[row, col] < cutoff) != (b[row, col] < cutoff))[t["clear"]].mean())}
    availability = float((owner["effective"] != yoke["effective"]).any(axis=1).mean())
    gain = min(values["STATE"][2] - values[a][2] for a in ("AVAILABLE", "PRIORITY"))
    return {"agreement": values, "effects": effects, "feasible_set_change": availability, "relative": bool(gain >= .01)}


def reconstruct(seed, original, data):
    models = {}
    for m in moving.MODES:
        model = ReserveCarrier(original, m, seed)
        model.load_state_dict({k: torch.from_numpy(data[f"{m}_{k}"]) for k in model.state_dict()})
        models[m] = model.eval()
    return models


def job(seed, directory):
    torch.set_num_threads(1)
    *inputs, source = prior.streaming.load(seed)
    basis, digest = acquired.get_basis(seed)
    models, losses = fit(seed, inputs, basis)
    with patch.object(worlds, "OFFSETS", OFFSETS):
        t, valid = worlds.collect(seed, inputs)
    variations, permits = evaluate(seed, t, inputs, basis, models)
    valid = valid and audit(variations, permits)
    store = {"permissions": permits} | {f"{a}_{k}": v for a, z in variations.items() for k, v in z.items()}
    result = score(t, variations)
    print(f"{seed}: charge constraint audit {valid}, joint relative {result['relative']}", flush=True)
    return {"seed": seed, "source": source, "basis_sha256": digest, "valid": valid, "loss": losses,
            "trained": prior.save_file(directory, seed, "trained", acquired.arrays(models)),
            "world": prior.save_file(directory, seed, "world", t),
            "replay": prior.save_file(directory, seed, "reserve", store), "results": result}


def report(runs):
    n = len(runs)
    valid = tuple(r["seed"] for r in runs) == SEEDS and all(r["valid"] for r in runs)
    rows = [r["results"] for r in runs]
    lines = ["# P5zq endogenous contact reserve", "", f"Complete and valid {valid}.",
             f"Relative retention gate {sum(r['relative'] for r in rows)}/{n}.", ""]
    if rows:
        lines.extend((f"Median feasibility change under the early input swap "
                      f"{median(r['feasible_set_change'] for r in rows):.2%}.", "",
                      "| Intervention | Cycle gate | Median second map change | Median repair flip | Median report flip |",
                      "| --- | ---: | ---: | ---: | ---: |"))
        for a in ("RESTORE_RESERVE", "RESTORE_SIGNAL"):
            group = [r["effects"][a] for r in rows]
            v = " | ".join(f"{median(r[k] for r in group):.2%}" for k in ("second_map_flip", "repair_flip", "report_flip"))
            lines.append(f"| {a} | {sum(criteria(r) for r in group)}/{n} | {v} |")
        lines.extend(("", "| Arm | Median joint agreement |", "| --- | ---: |"))
        for a in (*moving.MODES, "HALT", "YOKE", "RESTORE_RESERVE", "RESTORE_SIGNAL"):
            lines.append(f"| {a} | {median(r['agreement'][a][2] for r in rows):.2%} |")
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
        t, saved = prior.read_file(r["world"]), prior.read_file(r["replay"])
        arms, permits = evaluate(r["seed"], t, inputs, basis, models)
        if not audit(arms, permits) or not np.array_equal(permits, saved["permissions"]):
            raise ValueError("Invalid reserve replay")
        if any(not np.array_equal(v, saved[f"{a}_{k}"]) for a, z in arms.items() for k, v in z.items()):
            raise ValueError("Reserve intervention differs")
        if score(t, arms) != r["results"]:
            raise ValueError("Result replay differs")
    if (OUT / "REPORT.md").read_bytes() != report(raw["runs"]).encode():
        raise ValueError("Report differs")
    print("Replayed charged contacts, mediator interventions, readouts and report exactly")


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument("--verify", action="store_true")
    if parser.parse_args().verify:
        verify()
        return
    provenance = record("run_p5zq_contact_reserve")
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
