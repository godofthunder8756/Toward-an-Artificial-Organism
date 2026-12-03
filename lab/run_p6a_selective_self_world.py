"""Acquire separate world-memory and self-integrity consumers of a maintained carrier."""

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

import run_p5zy_recurrent_witness as previous
import run_p5zn_moving_contacts as contacts
from tools.provenance import record
from trackc_swap.calibdisc import auc
from trackc_swap.monitor_forecast import SEEDS, sha

OUT = Path("p6a_selective_self_world/discovery")
OFFSETS = range(3400, 3408)
SOURCES = ("../docs/P6A_SELECTIVE_SELF_WORLD_PROTOCOL.md", "run_p6a_selective_self_world.py",
           "test_p6a_selective_self_world.py", *previous.SOURCES)
ARMS = ("FROZEN", "ADAPTED")
QUERIES = (0, 3)


class Consumers(nn.Module):
    def __init__(self, carrier, adapted):
        super().__init__()
        self.carrier = copy.deepcopy(carrier)
        self.carrier.requires_grad_(False)
        self.carrier.controller.cell.requires_grad_(adapted)
        self.world = nn.Sequential(nn.Linear(26, 32), nn.Tanh(), nn.Linear(32, 2))
        self.integrity = nn.Sequential(nn.Linear(26, 32), nn.Tanh(), nn.Linear(32, 1))

    def carry(self, slots, permit, basis):
        m = self.carrier
        h = slots.new_zeros((len(slots), 24))
        for j in range(3):
            h = m.controller.cell(slots[:, j], h)
        early_permit = permit[:, 0]
        first = contacts.contacts(m.logits(m.first, h, early_permit, torch.zeros_like(early_permit)).detach(),
                                  early_permit)
        for j in range(3, 6):
            h = m.controller.cell(slots[:, j], previous.acquired.wear(h, first, 4))
        middle = previous.acquired.wear(h, first, 4)
        feasible = permit[:, 1] & ~first.bool()
        k = contacts.contacts(m.logits(m.second, middle, feasible, early_permit).detach(), feasible)
        payload = k * (k.cumsum(dim=1) <= 4)
        nominal = previous.acquired.wear(middle @ basis, payload, 16)
        return middle, nominal, first, k, payload

    def forward(self, carried, discrepancy):
        shared = torch.cat((carried, discrepancy), dim=1)
        return self.world(shared), self.integrity(shared).flatten()


def prep(seed, tape, inputs, training):
    _, _, _, stats, params = inputs
    x = tape["history_audit"]
    slots, local, reader = previous.acquired.data(x, stats, params)
    permit = previous.reserve.tape_permissions(seed, tape)
    events = previous.events_for(seed, tape["batch"], 20_000)
    if training:
        events["type"][events["type"] == 2] = 1
    labels = torch.from_numpy(x[:, QUERIES, 3].copy())
    return slots, local, reader, permit, {k: torch.from_numpy(v) for k, v in events.items()}, labels


def fault(nominal, events, p):
    healthy = nominal + events["jitter"]
    row = torch.arange(len(nominal))
    coords = events["coord"]
    donor = healthy[events["partner"][:, None], coords]
    good = healthy[row[:, None], coords]
    insert = torch.where(events["type"][:, None] == 1, donor,
                         torch.where(events["type"][:, None] == 2, 0., good))
    current = healthy.scatter(1, coords, insert)
    expected = nominal @ p + events["witness_noise"]
    delta = (current @ p - expected).abs()
    return current, delta


def swerve(z, discrepancy, partner):
    """Separate interventions on the jointly available readout features."""
    return {"OWN": (z, discrepancy), "CARRIER_SWAP": (z[partner], discrepancy),
            "WITNESS_SWAP": (z, discrepancy[partner])}


def init(seed, carrier, variant):
    torch.manual_seed(seed + 84600)
    return Consumers(carrier, variant == "ADAPTED")


def fit(seed, carrier, basis, p, train, inputs):
    slots, _, _, permits, events, labels = prep(seed, train, inputs, True)
    models = {k: init(seed, carrier, k) for k in ARMS}
    with torch.no_grad():
        clean = models["FROZEN"].carry(slots, permits, basis)[0]
    trained, history = {}, {}
    for key, module in models.items():
        optimizer = torch.optim.AdamW([x for x in module.parameters() if x.requires_grad], lr=.002)
        rng = torch.Generator().manual_seed(seed + 84601)
        history[key] = []
        for _ in range(28):
            total = 0.
            # Compute local donor insertions on complete matched batches, then
            # train on disjoint groups of environment rows.
            for rows in torch.randperm(len(slots), generator=rng).split(192):
                donor_rows = events["partner"][rows]
                ids = torch.cat((rows, donor_rows))
                middle, nominal, _, _, _ = module.carry(slots[ids], permits[ids], basis)
                local = {k: torch.cat((v[rows], v[donor_rows])) for k, v in events.items() if k != "partner"}
                partner = torch.arange(len(rows))
                local["partner"] = torch.cat((partner + len(rows), partner))
                carried, d = fault(nominal, local, p)
                w, s = module(carried[:len(rows)], d[:len(rows)])
                world_loss = F.binary_cross_entropy_with_logits(w, labels[rows])
                self_loss = F.binary_cross_entropy_with_logits(s, (events["type"][rows] != 0).float())
                anchor = F.mse_loss(middle[:len(rows)], clean[rows])
                loss = world_loss + self_loss + .05 * anchor
                optimizer.zero_grad()
                loss.backward()
                nn.utils.clip_grad_norm_(module.parameters(), 1.)
                optimizer.step()
                total += float(loss.detach()) * len(rows)
            history[key].append(total / len(slots))
        trained[key] = module.eval()
    return trained, history


def world_features(tape):
    return tape["history_audit"][:, 6:].reshape(len(tape["batch"]), 10)


@torch.no_grad()
def rivals(seed, train, inputs, basis, p, models):
    slots, _, _, permits, events, y = prep(seed, train, inputs, True)
    f = previous.witness.fit_logistic
    suffix = [f(world_features(train), label) for label in y.numpy().T]
    integrity = {}
    for a, model in models.items():
        _, nominal, _, _, _ = model.carry(slots, permits, basis)
        current, _ = fault(nominal, events, p)
        integrity[a] = f(current.numpy(), (events["type"] != 0).numpy())
    return suffix, integrity


def analyze(y, fault_type, controls, preds):
    active = fault_type != 0
    own_w, own_s = preds["OWN"]
    w_auc = lambda w: [auc(f[t == 1], f[t == 0]) for t, f in zip(y.T, w.T)]
    s_auc = lambda s: [auc(s[fault_type == k], s[~active]) for k in (1, 2)]
    world_auc, self_auc = w_auc(own_w), s_auc(own_s)
    w_control, s_control = w_auc(controls[0]), s_auc(controls[1])
    own_losses = np.square(own_w - y).mean(), np.square(own_s - active).mean()
    swap = {a: (np.array([np.square(w - y).mean(), np.square(s - active).mean()]) - own_losses).tolist()
            for a, (w, s) in preds.items() if a != "OWN"}
    cx, wx = swap["CARRIER_SWAP"], swap["WITNESS_SWAP"]
    world = min(world_auc) >= .70 and np.min(np.subtract(world_auc, w_control)) >= .08
    internal = min(self_auc) >= .75 and np.min(np.subtract(self_auc, s_control)) >= .075
    selective = cx[0] >= .04 and wx[1] >= .03 and abs(cx[1]) <= .03 and abs(wx[0]) <= .03
    return {"world_auc": world_auc, "integrity_auc": self_auc, "suffix_auc": w_control,
            "state_auc": s_control, "swap": swap, "world": bool(world), "integrity": bool(internal),
            "selective": bool(selective), "joint": bool(world and internal and selective)}


@torch.no_grad()
def evaluate(seed, tape, inputs, basis, p, models, controls):
    slots, local, reader, permit, events, y = prep(seed, tape, inputs, False)
    prediction = previous.witness.predict
    suffix = np.column_stack([prediction(world_features(tape), f) for f in controls[0]])
    swap_events = previous.events_for(seed, tape["batch"], 30_000)
    partner = swap_events["partner"]
    valid = bool((tape["batch"] == tape["batch"][partner]).all() and np.all(partner != np.arange(len(y))))
    results, archive, heads = {}, {}, {}
    for a, model in models.items():
        _, nominal, first, selected, payload = model.carry(slots, permit, basis)
        z, e = fault(nominal, events, p)
        parts = swerve(z, e, partner)
        preds = {kind: tuple(part.sigmoid().numpy() for part in model(*t)) for kind, t in parts.items()}
        baseline = prediction(z.numpy(), controls[1][a])
        result = analyze(y.numpy(), events["type"].numpy(), (suffix, baseline), preds)
        heads[a] = previous.output_values(z @ basis.T, slots[:, 6:9], local, model.carrier.controller, reader).numpy()
        valid &= bool(torch.all(first.sum(1) * 16 == 96) and torch.all((payload.sum(1) + 2) * 16 == 96)
                      and torch.all(selected.sum(1) == 6) and not (selected.bool() & (~permit[:, 1] | first.bool())).any()
                      and torch.equal(parts["CARRIER_SWAP"][1], e) and torch.equal(parts["WITNESS_SWAP"][0], z)
                      and np.isfinite(heads[a]).all())
        results[a] = result
        archive.update({f"{a}_{k}_{j}": v for k, pair in preds.items() for j, v in enumerate(pair)})
        archive.update({f"{a}_head": heads[a], f"{a}_state": z.numpy(), f"{a}_evidence": e.numpy(),
                        f"{a}_first": first.numpy(), f"{a}_map": selected.numpy(), f"{a}_state_control": baseline})
    switched = previous.repair.losses(heads["FROZEN"], heads["ADAPTED"], tape["clear"]).mean(axis=0)
    return {"valid": valid, "arms": results, "original_head_switch": switched.tolist()}, archive | {"suffix": suffix}


def references(seed):
    *inputs, source = previous.prior.streaming.load(seed)
    models, carrier_hash = previous.wiring.fits(seed, inputs[2])
    basis, basis_hash = previous.acquired.get_basis(seed)
    proj, witness_hash = previous.repair.projection_for(seed)
    dataset = json.loads(previous.prior.streaming.P5R.read_text(encoding="utf-8"))["runs"]
    item = next(v["train"] for v in dataset if v["seed"] == seed)
    raw = previous.prior.read_file(item)
    return inputs, models["STATE"], basis, torch.from_numpy(proj), {"history_audit": raw["trace"], "batch": raw["batch"]}, [
        source, carrier_hash, basis_hash, witness_hash, item["sha256"]]


def job(seed, directory):
    torch.set_num_threads(1)
    inputs, carrier, basis, p, train, lineage = references(seed)
    models, history = fit(seed, carrier, basis, p, train, inputs)
    controls = rivals(seed, train, inputs, basis, p, models)
    with patch.object(previous.worlds, "OFFSETS", OFFSETS):
        tape, good = previous.worlds.collect(seed, inputs)
    result, archive = evaluate(seed, tape, inputs, basis, p, models, controls)
    weights = {f"{a}_{k}": v.detach().numpy() for a, m in models.items()
               for k, v in m.state_dict().items() if v.is_floating_point()}
    print(f"{seed}: {[(a, result['arms'][a]['joint']) for a in ARMS]}", flush=True)
    save = previous.prior.save_file
    return {"seed": seed, "valid": good and result["valid"], "lineage": lineage, "train_loss": history,
            "result": result, "weights": save(directory, seed, "weights", weights),
            "evaluation": save(directory, seed, "evaluation", archive), "world": save(directory, seed, "world", tape)}


def report(runs):
    n = len(runs)
    ok = tuple(r["seed"] for r in runs) == SEEDS and all(r["valid"] for r in runs)
    lines = ["# P6a selective self and world consumers", "", f"Complete and valid {ok}.", "",
             "| Mode | World gate | Integrity gate | Selective swaps | Joint gate |",
             "| --- | ---: | ---: | ---: | ---: |"]
    for a in ARMS:
        rows = [r["result"]["arms"][a] for r in runs]
        table = " | ".join(f"{sum(r[k] for r in rows)}/{n}" for k in ("world", "integrity", "selective", "joint"))
        lines.append(f"| {a} | {table} |")
    for a in ARMS:
        rows = [r["result"]["arms"][a] for r in runs]
        lines.extend(("", f"{a} paired median Brier deterioration (world, integrity) after each swap."))
        for condition in ("CARRIER_SWAP", "WITNESS_SWAP"):
            values = ", ".join(f"{median(row['swap'][condition][j] for row in rows):+.4f}" for j in (0, 1))
            lines.append(f"- {condition}: {values}")
        for m in ("world_auc", "suffix_auc", "integrity_auc", "state_auc"):
            values = ", ".join(f"{median(row[m][j] for row in rows):.4f}" for j in (0, 1))
            lines.append(f"- {m}: {values}")
    return "\n".join(lines) + "\n"


def verify():
    torch.set_num_threads(1)
    raw = json.loads((OUT / "raw.json").read_text(encoding="utf-8"))
    if any(sha(p) != h for p, h in (raw["sources"] | raw["provenance"]["modules_sha256"]).items()):
        raise ValueError("Source hash mismatch")
    for r in raw["runs"]:
        seed = r["seed"]
        inputs, carrier, basis, p, train, lineage = references(seed)
        models = {a: init(seed, carrier, a).eval() for a in ARMS}
        read = previous.prior.read_file
        weights = read(r["weights"])
        for a, m in models.items():
            m.load_state_dict(m.state_dict() | {k.removeprefix(a + "_"): torch.from_numpy(v)
                                                for k, v in weights.items() if k.startswith(a + "_")})
        result, archive = evaluate(seed, read(r["world"]), inputs, basis, p, models,
                                   rivals(seed, train, inputs, basis, p, models))
        saved = read(r["evaluation"])
        if lineage != r["lineage"] or result != r["result"] or any(
                not np.array_equal(v, saved[k]) for k, v in archive.items()):
            raise ValueError("Acquired model or intervention differs")
    if (OUT / "REPORT.md").read_text(encoding="utf-8") != report(raw["runs"]):
        raise ValueError("Report differs")
    print("Replayed frozen and adapted models, both crossed readouts, and report exactly")


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument("--verify", action="store_true")
    if parser.parse_args().verify:
        verify()
        return
    prov = record("run_p6a_selective_self_world")
    if not prov["tracked_tree_clean"]:
        raise SystemExit("Commit design before collecting the test")
    directory = OUT / "artifacts"
    directory.mkdir(parents=True, exist_ok=False)
    data = {"provenance": prov, "sources": {p: sha(p) for p in SOURCES}, "runs": []}
    with ProcessPoolExecutor(max_workers=4, mp_context=multiprocessing.get_context("spawn")) as pool:
        for f in as_completed(pool.submit(job, seed, str(directory)) for seed in SEEDS):
            data["runs"].append(f.result())
    data["runs"].sort(key=lambda r: r["seed"])
    (OUT / "raw.json").write_bytes((json.dumps(data, indent=2) + "\n").encode())
    (OUT / "REPORT.md").write_bytes(report(data["runs"]).encode())
    print(report(data["runs"]))


if __name__ == "__main__":
    main()
