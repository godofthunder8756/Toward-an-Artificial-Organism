"""Co-train the recurrent carrier and its two six-contact maintenance routers."""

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

import run_p5q_shared as shared
import run_p5z_maintainer as prior
import run_p5zh_specialists as worlds
import run_p5zj_subspaces as subspaces
import run_p5zk_live_subspaces as reference
from run_p5u_functional import output_values
from run_p5za_recurring import criteria
from run_p5zc_decision import fidelity
from tools.provenance import record
from trackc_swap.learned_control import normalize
from trackc_swap.monitor_forecast import SEEDS, sha

OUT = Path("p5zl_joint_carrier/discovery")
OFFSETS = range(2200, 2208)
MODES = ("COUPLED", "FROZEN", "STATIC")
SOURCES = ("../docs/P5ZL_JOINT_CARRIER_PROTOCOL.md", "run_p5zl_joint_carrier.py",
           "test_p5zl_joint_carrier.py", str(subspaces.OUT / "raw.json"), *worlds.SOURCES)


def contact_mask(scores):
    selected = torch.topk(scores, prior.CONNECTIONS, dim=1)
    paid = torch.zeros_like(scores).scatter(1, selected.indices, 1.)
    if scores.requires_grad:
        soft = torch.sigmoid((scores - selected.values[:, -1:].detach()) / .5)
        paid = paid + (soft - soft.detach())
    return paid


def wear(state, mask, ticks):
    decay = float(prior.DECAY) ** ticks
    return state * (decay + (1. - decay) * mask)


class RoutedCarrier(nn.Module):
    def __init__(self, controller, mode, seed):
        super().__init__()
        self.controller = copy.deepcopy(controller)
        self.controller.requires_grad_(False)
        if mode != "FROZEN":
            self.controller.cell.requires_grad_(True)
        self.static = mode == "STATIC"
        torch.manual_seed(seed + 82500)
        self.first = nn.Linear(prior.WIDTH, prior.WIDTH)
        self.second = nn.Linear(prior.WIDTH, prior.WIDTH)

    def choose(self, router, h):
        return contact_mask(router(torch.zeros_like(h) if self.static else h))

    def forward(self, slots, local, readout, basis, first_override=None, second_override=None, halt=False):
        h = slots.new_zeros((len(slots), prior.WIDTH))
        for t in range(3):
            h = self.controller.cell(slots[:, t], h)
        m1 = self.choose(self.first, h) if first_override is None else first_override
        for t in range(3, 6):
            h = self.controller.cell(slots[:, t], wear(h, m1, 4))
        middle = wear(h, m1, 4)
        m2 = self.choose(self.second, middle)
        installed = m2 if second_override is None else second_override
        used = torch.zeros_like(installed) if halt else installed
        after = wear(middle @ basis, used, 16) @ basis.T
        head = output_values(after, slots[:, 6:9], local, self.controller, readout)
        return {"head": head, "early": m1, "proposal": m2, "installed": installed, "middle": middle,
                "paid": used, "late": after}


def data(raw, stats, params):
    x = normalize(shared.original_slots(raw), *stats)
    local = torch.from_numpy(raw[:, 6:].reshape(len(raw), 10).astype(np.float32))
    p = tuple(torch.as_tensor(a, dtype=torch.float32) for a in params)
    return x, local, p


def development(seed, inputs, basis):
    _, _, controller, stats, params = inputs
    d = json.loads(prior.streaming.P5R.read_text(encoding="utf-8"))
    r = next(v["train"] for v in d["runs"] if v["seed"] == seed)
    with np.load(r["path"], allow_pickle=False) as z:
        raw = z["trace"]
    x, local, p = data(raw, stats, params)
    with torch.no_grad():
        middle = x.new_zeros((len(x), prior.WIDTH))
        for t in range(6):
            middle = controller.cell(x[:, t], middle)
        head = output_values(middle, x[:, 6:9], local, controller, p)
    threshold = x.new_tensor([0., np.log(.2 / .8), np.log(.2 / .8)])
    weight = x.new_tensor([.5, .25, .25])
    scale = head.std(dim=0, unbiased=False).clamp_min(.1)
    target = (head - threshold) / scale
    models, losses = {}, {}
    for mode in MODES:
        model = RoutedCarrier(controller, mode, seed)
        opt = torch.optim.AdamW([p for p in model.parameters() if p.requires_grad], lr=.0015, weight_decay=.01)
        gen = torch.Generator().manual_seed(seed + 82501)
        losses[mode] = []
        for _ in range(24):
            total = 0.
            for inds in torch.randperm(len(x), generator=gen).split(192):
                result = model(x[inds], local[inds], p, basis)
                z, y = (result["head"] - threshold) / scale, target[inds]
                imitation = f.binary_cross_entropy_with_logits(z, y.sigmoid(), reduction="none")
                imitation = imitation + .25 * f.smooth_l1_loss(z, y, reduction="none")
                penalty = .01 * f.mse_loss(result["middle"], middle[inds])
                loss = (imitation * weight).sum(dim=1).mean() + penalty
                opt.zero_grad()
                loss.backward()
                nn.utils.clip_grad_norm_(model.parameters(), 1.)
                opt.step()
                total += float(loss.detach()) * len(inds)
            losses[mode].append(total / len(x))
        models[mode] = model.eval()
    return models, losses


def get_basis(seed):
    _, matrices, digest = reference.fits(seed)
    return torch.from_numpy(matrices["FUNCTIONAL"]), digest


@torch.no_grad()
def evaluate(seed, t, inputs, basis, models):
    _, _, _, stats, params = inputs
    x, local, p = data(t["history_audit"], stats, params)
    raw = {a: model(x, local, p, basis) for a, model in models.items()}
    model = models["COUPLED"]
    yoke = np.empty(len(x), dtype=np.int64)
    for b in np.unique(t["batch"]):
        rows = np.flatnonzero(t["batch"] == b)
        yoke[rows] = rows[prior.donors(seed, int(b), len(rows))]
    home = raw["COUPLED"]
    donor = home["early"][yoke]
    raw["HALT"] = model(x, local, p, basis, halt=True)
    raw["YOKE"] = model(x, local, p, basis, first_override=donor)
    raw["RESCUE"] = model(x, local, p, basis, first_override=donor, second_override=home["installed"])
    return {a: {k: v.numpy() for k, v in z.items()} for a, z in raw.items()}


def summaries(t, arms):
    v = {m: fidelity(t, u) for m, u in arms.items()}
    r, s, calm = (arms[a] for a in ("YOKE", "RESCUE", "COUPLED"))
    clear = t["clear"]
    rows = np.arange(len(clear))
    col = (t["head"][:, 0] > 0).astype(np.int8) + 1
    a, b = r["head"], s["head"]
    lim = np.log(.2 / .8)
    chain = {"first_map_flip": float((calm["early"] != r["early"]).any(axis=1).mean()),
             "intermediate_mse": float(np.square(r["middle"] - calm["middle"]).mean()),
             "second_map_flip": float((calm["proposal"] != r["proposal"]).any(axis=1).mean()),
             "repair_flip": float(((a[:, 0] > 0) != (b[:, 0] > 0)).mean()),
             "report_flip": float(((a[rows, col] < lim) != (b[rows, col] < lim))[clear].mean())}
    meaningful = np.subtract(v["COUPLED"], v["HALT"])
    gain = min(v["COUPLED"][2] - v[a][2] for a in ("FROZEN", "STATIC"))
    return {"agreement": v, "recurrence": chain, "relative_pass": bool(gain >= .01),
            "active_pass": bool(min(meaningful[:2]) >= .005 and meaningful[2] >= .01)}


def audit(arms):
    def paid(mask, expected):
        return bool(np.all((mask == 0.) | (mask == 1.)) and np.all(mask.sum(axis=1) == expected))

    valid = all(paid(z["early"], 6) and paid(z["installed"], 6) and paid(z["paid"], 0 if a == "HALT" else 6)
                and np.isfinite(z["head"]).all() for a, z in arms.items())
    return (valid and np.array_equal(arms["YOKE"]["middle"], arms["RESCUE"]["middle"])
            and np.array_equal(arms["YOKE"]["proposal"], arms["RESCUE"]["proposal"])
            and np.array_equal(arms["RESCUE"]["installed"], arms["COUPLED"]["installed"])
            and np.array_equal(arms["HALT"]["middle"], arms["COUPLED"]["middle"])
            and np.array_equal(arms["HALT"]["installed"], arms["COUPLED"]["installed"]))


def arrays(models):
    return {f"{a}_{k}": v.detach().numpy().copy() for a, model in models.items() for k, v in model.state_dict().items()}


def reconstruct(seed, controller, archive):
    models = {}
    for a in MODES:
        m = RoutedCarrier(controller, a, seed)
        m.load_state_dict({k: torch.from_numpy(archive[f"{a}_{k}"]) for k in m.state_dict()}, strict=True)
        models[a] = m.eval()
    return models


def job(seed, directory):
    torch.set_num_threads(1)
    *inputs, source = prior.streaming.load(seed)
    basis, digest = get_basis(seed)
    models, training = development(seed, inputs, basis)
    with patch.object(worlds, "OFFSETS", OFFSETS):
        t, valid = worlds.collect(seed, inputs)
    result = evaluate(seed, t, inputs, basis, models)
    valid = valid and audit(result)
    print(f"{seed}: jointly trained carrier, audits {valid}", flush=True)
    packed = {f"{a}_{k}": v for a, z in result.items() for k, v in z.items()}
    return {"seed": seed, "source": source, "basis_sha256": digest, "valid": valid, "training_loss": training,
            "weights": prior.save_file(directory, seed, "weights", arrays(models)),
            "world": prior.save_file(directory, seed, "world", t),
            "replay": prior.save_file(directory, seed, "replay", packed), "outcomes": summaries(t, result)}


def report(runs):
    valid = tuple(r["seed"] for r in runs) == SEEDS and all(r["valid"] for r in runs)
    n = len(runs)
    rows = [r["outcomes"] for r in runs]
    lines = ["# P5zl joint carrier and maintenance acquisition", "", f"Complete and valid {valid}.", "",
             f"Relative joint agreement gate {sum(r['relative_pass'] for r in rows)}/{n}.",
             f"Late active dependence gate {sum(r['active_pass'] for r in rows)}/{n}.",
             f"Recurrence gate {sum(criteria(r['recurrence']) for r in rows)}/{n}.", "",
             "| Regime | Median repair agreement | Median report agreement | Median joint agreement |",
             "| --- | ---: | ---: | ---: |"]
    if n:
        for a in (*MODES, "HALT", "YOKE", "RESCUE"):
            v = " | ".join(f"{median(r['agreement'][a][i] for r in rows):.2%}" for i in range(3))
            lines.append(f"| {a} | {v} |")
        chain = {k: median(r["recurrence"][k] for r in rows) for k in ("second_map_flip", "repair_flip", "report_flip")}
        lines.extend(("", "Median effects after the first intervention.",
                      f"Second contact set {chain['second_map_flip']:.2%}; repair {chain['repair_flip']:.2%}; "
                      f"report {chain['report_flip']:.2%}."))
    return "\n".join(lines) + "\n"


def verify():
    torch.set_num_threads(1)
    raw = json.loads((OUT / "raw.json").read_text(encoding="utf-8"))
    if any(sha(p) != h for p, h in (raw["sources"] | raw["provenance"]["modules_sha256"]).items()):
        raise ValueError("Source hash mismatch")
    for r in raw["runs"]:
        *inputs, source = prior.streaming.load(r["seed"])
        basis, digest = get_basis(r["seed"])
        weights = prior.read_file(r["weights"])
        models = reconstruct(r["seed"], inputs[2], weights)
        for key, value in inputs[2].cell.state_dict().items():
            if not np.array_equal(weights[f"FROZEN_controller.cell.{key}"], value.detach().numpy()):
                raise ValueError("Frozen carrier changed")
        tape = prior.read_file(r["world"])
        recovered = evaluate(r["seed"], tape, inputs, basis, models)
        original = prior.read_file(r["replay"])
        if source != r["source"] or digest != r["basis_sha256"] or not audit(recovered):
            raise ValueError("Reference or intervention differs")
        if any(not np.array_equal(v, original[f"{a}_{k}"]) for a, z in recovered.items() for k, v in z.items()):
            raise ValueError("Fitted choices or outputs differ")
        if summaries(tape, recovered) != r["outcomes"]:
            raise ValueError("Score replay differs")
    if (OUT / "REPORT.md").read_bytes() != report(raw["runs"]).encode():
        raise ValueError("Report differs")
    print("Replayed all fitted states, budgets, causal overrides, readouts, and scores exactly")


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument("--verify", action="store_true")
    if parser.parse_args().verify:
        verify()
        return
    provenance = record("run_p5zl_joint_carrier")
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
