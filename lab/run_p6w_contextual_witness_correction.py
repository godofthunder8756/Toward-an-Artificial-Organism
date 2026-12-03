"""Learn bounded correction amplitudes using the observer's actuator context."""

import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
import json
import multiprocessing
from pathlib import Path
from statistics import median

import numpy as np
import torch

import run_p6i_guarded_witness_repair as legacy
import run_p6v_live_ledger_conditioned_observer as conditioned
from tools.provenance import record
from trackc_swap.monitor_forecast import SEEDS, sha

online, paired, prior = conditioned.online, conditioned.paired, conditioned.prior
dual, recurrent = online.dual, online.recurrent
OUT = Path("p6w_contextual_witness_correction/audit")
SOURCE = conditioned.OUT / "raw.json"
SOURCES = ("../docs/P6W_CONTEXTUAL_WITNESS_CORRECTION_PROTOCOL.md", "run_p6w_contextual_witness_correction.py",
           "test_p6w_contextual_witness_correction.py", str(SOURCE), *conditioned.SOURCES, *legacy.SOURCES)
ARMS = ("FULL", "SCALAR", "GLOBAL", "GROUPED", "GROUP_SWAP", "STAY")


def features(residual, group=None):
    base = np.column_stack((residual, np.abs(residual)))
    if group is None:
        return base
    indicator = np.eye(6)[group]
    extra = indicator[:, :, None] * base[:, None, :]
    return np.column_stack((base, extra.reshape(len(base), -1)))


def bound(proposal, residual):
    size = np.linalg.norm(proposal, axis=1, keepdims=True)
    max_size = np.linalg.norm(residual, axis=1, keepdims=True)
    return proposal * np.minimum(1., max_size / np.maximum(size, 1e-8))


@torch.no_grad()
def sample(seed, tape, cfg, stream):
    args, axes, p, policy, _, _ = cfg
    state = dual.prepare(seed, tape, args, axes, stream, False)
    action = dual.apply_policy(state, policy)
    rows = np.arange(len(action))
    nominal, cal = (torch.stack([k[j] for k in state["physical"]], dim=1)[rows, action] for j in (0, 2))
    ev = paired.previous.events_for(seed, tape["batch"], stream + 1)
    healthy = nominal + torch.from_numpy(ev["jitter"])
    current = recurrent.fault(nominal, ev, rows, healthy.numpy())
    raw = nominal @ p + state["true"] + torch.from_numpy(ev["witness_noise"])
    return {"residual": (raw - cal - current @ p).numpy(), "target": ((healthy - current) @ p).numpy(),
            "group": 2 * action + ((action == 2) & state["open"])}


def train(seed, tape, cfg):
    batches = [sample(seed, tape, cfg, 33_100 + i * 5) for i in range(8)]
    r, y, group = (np.concatenate([v[k] for v in batches]) for k in ("residual", "target", "group"))
    scale = float(np.clip((r * y).sum() / np.square(r).sum(), 0., 1.))
    return scale, prior.fit(features(r), y), prior.fit(features(r, group), y)


def predict(x, model):
    d = (prior.features(x) - model["center"]) / model["scale"]
    return d @ model["weights"] + model["mean"]


def update(seed, residual, groups, b, rules):
    scalar, global_rule, grouped_rule = rules
    partner = conditioned.uncertainty.swap(seed, b)
    return {"FULL": residual, "SCALAR": scalar * residual,
            "GLOBAL": bound(predict(features(residual), global_rule), residual),
            "GROUPED": bound(predict(features(residual, groups), grouped_rule), residual),
            "GROUP_SWAP": bound(predict(features(residual, groups[partner]), grouped_rule), residual),
            "STAY": np.zeros_like(residual)}


def gates(outputs):
    target = outputs["GROUPED"]
    alternatives = ("GLOBAL", "FULL")
    head_gain = min(outputs[k]["joint"] - target["joint"] for k in alternatives)
    projection_gain = min(outputs[k]["projection_mse"] - target["projection_mse"] for k in alternatives)
    group_gain = outputs["GROUP_SWAP"]["projection_mse"] - target["projection_mse"]
    return {"observed": bool(group_gain >= .001), "useful": bool(head_gain >= .003 and projection_gain >= .001),
            "joint_gain": float(head_gain), "projection_gain": float(projection_gain), "group_gain": float(group_gain)}


@torch.no_grad()
def evaluate(seed, tapes, cfg, rules, shifted):
    args, _, p, _, _, _ = cfg
    inputs, model, basis, _, _, _ = args
    h, z0, z1 = (tapes[k] for k in ("HEALTHY", "STAY", "STRATIFIED"))
    current = torch.from_numpy(z0["current"])
    truth = torch.from_numpy(z0["bias"])
    calibration = torch.from_numpy(z0["calibration"])
    raw = torch.from_numpy(z0["raw"])
    e = paired.previous.events_for(seed, z0["batch"], (32_500 if shifted else 32_400) + 1)
    clean_projection = raw - truth - torch.from_numpy(e["witness_noise"]) + torch.from_numpy(e["jitter"]) @ p
    reg = 2 * z0["action"] + z0["remeasured"]
    spend = torch.from_numpy(z1["late_spent"])
    q = torch.from_numpy(z0["query"])
    residual = (raw - calibration - current @ p).numpy()
    methods = update(seed, residual, reg, z0["batch"], rules)
    baseline = legacy.legacy(torch.from_numpy(h["current"]), z0, model, basis, inputs).numpy()
    active = z0["fault"] != 0
    valid = recurrent.same(z0, z1, ("current", "raw", "calibration", "residual", "query", "target", "history_audit", "action"))
    outputs, archive = {}, {}
    for k, vector in methods.items():
        move = torch.from_numpy(vector).to(dtype=current.dtype) * spend[:, None]
        fixed = current + move @ p.T
        valid &= bool(torch.allclose((fixed - current) @ p, move, atol=2e-6, rtol=0.)
                      and torch.all(move.norm(dim=1) <= torch.from_numpy(residual).norm(dim=1) + 2e-6))
        y = model(fixed, fixed.new_zeros((len(fixed), 2)))[0][torch.arange(len(q)), q].numpy() > 0.
        head = legacy.legacy(fixed, z0, model, basis, inputs).numpy()
        if k in ("FULL", "STAY"):
            target = z1 if k == "FULL" else z0
            valid &= (np.array_equal(y, target["answer"] > .5) and np.array_equal(head[:, 0] > 0., target["choice"]))
        wrong = paired.previous.repair.losses(baseline, head, z0["clear"]).mean()
        query = float((y != z0["target"]).mean())
        proj_loss = (fixed @ p - clean_projection).square()
        outputs[k] = {"joint": float((query + wrong) / 2), "query": query, "legacy": float(wrong),
                      "projection_mse": float(proj_loss[spend].mean()),
                      "no_fault_write": float(move[~active].square().sum(dim=1).mean())}
        archive.update({f"{k}_{a}": v for a, v in (("write", move.numpy()), ("query", y), ("head", head))})
    return {"valid": bool(valid), "arms": outputs, **gates(outputs)}, archive


def source_rows():
    rows = json.loads(SOURCE.read_text(encoding="utf-8"))["runs"]
    if tuple(r["seed"] for r in rows) != SEEDS or not all(r["valid"] for r in rows):
        raise ValueError("P6v archive incomplete")
    return list(zip(rows, conditioned.source_rows(), strict=True))


def job(row, directory=None):
    torch.set_num_threads(1)
    world, source = row
    seed = world["seed"]
    cfg, lineage = online.references(source)
    if lineage != world["lineage"]:
        raise ValueError("Model lineage differs")
    read = online.scheduled.live.live.continued.read_file
    development = read(source[1][0]["traces"]["HEALTHY"])
    rules = train(seed, development, cfg)
    out, logs = {}, {"scalar": np.array(rules[0])}
    for name, fit in zip(("GLOBAL", "GROUPED"), rules[1:], strict=True):
        logs.update({f"{name}_{k}": v for k, v in fit.items()})
    for k, shifted in (("MATCHED", False), ("SHIFTED", True)):
        records = {a: read(world["traces"][f"{k}_{a}"]) for a in ("HEALTHY", "STAY", "STRATIFIED")}
        out[k], archive = evaluate(seed, records, cfg, rules, shifted)
        logs.update({f"{k}_{name}": v for name, v in archive.items()})
    result = {"seed": seed, "lineage": lineage, "valid": all(r["valid"] for r in out.values()), "result": out}
    if directory is not None:
        result["archive"] = online.scheduled.live.live.continued.save_file(directory, seed, "correction", logs)
        print(f"{seed}: shifted information {out['SHIFTED']['observed']}, repair {out['SHIFTED']['useful']}", flush=True)
    return result, logs


def report(runs):
    n = len(runs)
    good = tuple(r["seed"] for r in runs) == SEEDS and all(r["valid"] for r in runs)
    lines = ["# P6w contextual witness correction", "", f"Complete and valid {good}.", ""]
    for name in ("MATCHED", "SHIFTED"):
        records = [r["result"][name] for r in runs]
        lines += [f"## {name}", "",
                  f"Group information {sum(r['observed'] for r in records)}/{n}. Useful correction {sum(r['useful'] for r in records)}/{n}.",
                  "", "| Update | Projection MSE | Query error | Legacy mismatch | Joint error |",
                  "| --- | ---: | ---: | ---: | ---: |"]
        for a in ARMS:
            values = [r["arms"][a] for r in records]
            mse = median(r["projection_mse"] for r in values)
            line = " | ".join(f"{median(r[k] for r in values):.3%}" for k in ("query", "legacy", "joint"))
            lines.append(f"| {a} | {mse:.5f} | {line} |")
        lines.append("")
        for k in ("joint_gain", "projection_gain", "group_gain"):
            lines.append(f"{k.replace('_', ' ').capitalize()} {median(r[k] for r in records):+.5f}.")
        lines.append("")
    return "\n".join(lines)


def verify():
    raw = json.loads((OUT / "raw.json").read_text(encoding="utf-8"))
    if any(sha(p) != h for p, h in (raw["sources"] | raw["provenance"]["modules_sha256"]).items()):
        raise ValueError("Source hash mismatch")
    for d, r in zip(source_rows(), raw["runs"], strict=True):
        v, trace = job(d)
        old = online.scheduled.live.live.continued.read_file(r["archive"])
        if v != {k: c for k, c in r.items() if k != "archive"} or any(not np.array_equal(y, old[k]) for k, y in trace.items()):
            raise ValueError("Contextual physical corrections differ")
    if (OUT / "REPORT.md").read_text(encoding="utf-8") != report(raw["runs"]):
        raise ValueError("Report differs")
    print("Replayed bounded correction fits and all matched witness-write alternatives")


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument("--verify", action="store_true")
    if parser.parse_args().verify:
        verify()
        return
    prov = record("run_p6w_contextual_witness_correction")
    if not prov["tracked_tree_clean"]:
        raise SystemExit("Commit the study before scoring the independent audit")
    directory = OUT / "artifacts"
    directory.mkdir(parents=True, exist_ok=False)
    raw = {"provenance": prov, "sources": {p: sha(p) for p in SOURCES}, "runs": []}
    with ProcessPoolExecutor(max_workers=4, mp_context=multiprocessing.get_context("spawn")) as pool:
        for f in as_completed(pool.submit(job, z, str(directory)) for z in source_rows()):
            raw["runs"].append(f.result()[0])
    raw["runs"].sort(key=lambda r: r["seed"])
    (OUT / "raw.json").write_bytes((json.dumps(raw, indent=2) + "\n").encode())
    (OUT / "REPORT.md").write_bytes(report(raw["runs"]).encode())
    print(report(raw["runs"]))


if __name__ == "__main__":
    main()
