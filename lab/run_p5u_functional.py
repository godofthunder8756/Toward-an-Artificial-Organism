"""Restore a live state using the frozen downstream decisions as teachers."""

import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
import json
import multiprocessing
from pathlib import Path
from statistics import median
import time

import numpy as np
import torch
from torch import nn

import run_p5q_shared as shared
import run_p5s_streaming as streaming
import run_p5t_restore as previous
from tools.provenance import record
from trackc_swap.learned_control import normalize
from trackc_swap.monitor_forecast import SEEDS, sha

OUT = Path("p5u_functional/discovery")
P5T = previous.OUT / "raw.json"
ARMS = ("INTACT", "ERASE", "RIDGE", "RECONSTRUCTION", "FUNCTIONAL")
SOURCES = ("../docs/P5U_BEHAVIOR_RESTORATION_PROTOCOL.md", "run_p5u_functional.py", "test_p5u_functional.py",
           str(P5T), str(streaming.P5R), str(shared.P5P))


def output_values(h, suffix, local, controller, params):
    for t in range(suffix.shape[1]):
        h = controller.cell(suffix[:, t], h)
    value = controller.head(h)
    advantage = value[:, 1] - value[:, 0]
    mu, scale, weights, bias = params
    no_repair = torch.cat((h, local, h.new_zeros((len(h), 1))), dim=1)
    repair = torch.cat((h, local, h.new_ones((len(h), 1))), dim=1)
    p0 = (no_repair - mu) / scale @ weights + bias
    p1 = (repair - mu) / scale @ weights + bias
    return torch.stack((advantage, p0, p1), dim=1)


def fit_function(seed, h, x, suffix, local, controller, params):
    y = torch.from_numpy(np.tile(h, (4, 1)))
    keep = torch.from_numpy(previous.masks(np.random.default_rng(seed + 80420), len(y)))
    damaged = y * keep
    inputs = torch.cat((damaged, keep.float()), dim=1)
    local = torch.from_numpy(local.astype(np.float32))
    params = tuple(torch.as_tensor(p, dtype=torch.float32) for p in params)
    controller.requires_grad_(False)
    with torch.no_grad():
        teacher = output_values(torch.from_numpy(h), suffix, local, controller, params)
        scale = teacher.std(dim=0, unbiased=False).clamp_min(.1)
        teacher = teacher.repeat((4, 1))
    torch.manual_seed(seed + 80430)
    model = previous.net()
    opt = torch.optim.AdamW(model.parameters(), lr=.003, weight_decay=.01)
    for _ in range(12):
        for ids in torch.randperm(len(y)).split(256):
            fill = model(inputs[ids])
            restored = torch.where(keep[ids], damaged[ids], fill)
            positions = ids % len(x)
            recovered = output_values(restored, suffix[positions], local[positions], controller, params)
            readout_err = ((recovered - teacher[ids]) / scale).square().mean()
            raw_err = (fill - y[ids]).square()[~keep[ids]].mean()
            opt.zero_grad()
            (readout_err + .1 * raw_err).backward()
            opt.step()
    return model.eval()


def treatment(arm):
    return "ACTIVE" if arm in ("FUNCTIONAL", "RECONSTRUCTION") else arm


def load_reference(seed):
    raw = json.loads(P5T.read_text(encoding="utf-8"))
    entry = next(x for x in raw["runs"] if x["seed"] == seed)
    ref = entry["trained"]
    if sha(ref["path"]) != ref["sha256"]:
        raise ValueError("Saved reconstruction reference differs")
    data = torch.load(ref["path"], weights_only=True, map_location="cpu")
    model = previous.net().eval()
    model.load_state_dict(data["neural"])
    return model, data["ridge"].numpy(), ref["sha256"]


def job(seed, path):
    torch.set_num_threads(1)
    state, d, controller, stats, params, source = streaming.load(seed)
    raw = json.loads(streaming.P5R.read_text(encoding="utf-8"))
    item = next(r for r in raw["runs"] if r["seed"] == seed)["train"]
    with np.load(item["path"], allow_pickle=False) as z:
        x = z["trace"]
    h = previous.clean_training_states(x, controller, stats)
    encoded = normalize(shared.original_slots(x), *stats)
    functional = fit_function(seed, h, x, encoded[:, 6:9], x[:, 6:].reshape(len(x), 10), controller, params)
    ref, ridge, digest = load_reference(seed)
    path = Path(path)
    file = path / f"{seed}_functional.pt"
    torch.save(functional.state_dict(), file)
    result = {"seed": seed, "source": source, "reference": digest, "weight_file": str(file),
              "weight_sha256": sha(file), "arms": {}}
    for arm in ARMS:
        restorer = functional if arm == "FUNCTIONAL" else ref
        kind = treatment(arm)
        parts, checks = zip(*(previous.simulated_batch(
            seed, state, d, controller, stats, params, kind, restorer, ridge, 100 + b) for b in range(12)))
        z = {k: np.concatenate([p[k] for p in parts]) for k in parts[0]}
        file = path / f"{seed}_{arm}.npz"
        np.savez_compressed(file, **z)
        donor = sum(v[2] for v in checks) / max(1, sum(v[1] for v in checks))
        result["arms"][arm] = {"path": str(file), "sha256": sha(file), "metrics": previous.metrics(kind, z),
                               "valid": all(v[0] for v in checks) and donor >= .99, "donor_application": donor}
    print(f"Completed readout-preserving restoration comparison on {seed}", flush=True)
    return result


def score(runs):
    rows = []
    for r in runs:
        a = {k: v["metrics"] for k, v in r["arms"].items()}
        delta = np.asarray(a["FUNCTIONAL"]["batch_net"]) - a["RECONSTRUCTION"]["batch_net"]
        rows.append({"seed": r["seed"], "damage": a["INTACT"]["net"] - a["ERASE"]["net"],
                     "recovery": a["FUNCTIONAL"]["net"] - a["ERASE"]["net"],
                     "readout_gain": float(delta.mean()), "batch_se": float(delta.std(ddof=1) / np.sqrt(len(delta))),
                     "ridge_gain": a["FUNCTIONAL"]["net"] - a["RIDGE"]["net"],
                     "functional_mse": a["FUNCTIONAL"]["mse_erased"], "state_mse": a["RECONSTRUCTION"]["mse_erased"]})
    room = sum(r["damage"] >= .02 for r in rows)
    joint = sum(min(r["damage"], r["recovery"]) >= .02 and r["readout_gain"] >= .01 for r in rows)
    if tuple(r["seed"] for r in runs) != SEEDS:
        label = "INCOMPLETE"
    elif not all(a["valid"] for r in runs for a in r["arms"].values()):
        label = "UNDETERMINED"
    elif joint >= 6:
        label = "FUNCTIONAL_RESTORATION_DISCOVERY"
    elif room >= 6:
        label = "FUNCTIONAL_RESTORATION_NOT_ESTABLISHED"
    else:
        label = "NO_RESTORATION_ROOM"
    return {"label": label, "room": room, "joint": joint, "rows": rows}


def report(sc):
    lines = ["# P5u restoration trained on downstream readouts", "", f"**{sc['label']}**.", "",
             f"Damage room {sc['room']}/{len(sc['rows'])}. Joint {sc['joint']}/{len(sc['rows'])}.", "",
             "| Seed | Damage loss | Functional gain vs erase | vs reconstruction | SE | vs ridge | Functional MSE | Reconstruction MSE |",
             "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for r in sc["rows"]:
        lines.append(f"| {r['seed']} | {r['damage']:+.4f} | {r['recovery']:+.4f} | {r['readout_gain']:+.4f} | "
                     f"{r['batch_se']:.4f} | {r['ridge_gain']:+.4f} | {r['functional_mse']:.5f} | {r['state_mse']:.5f} |")
    if sc["rows"]:
        lines += ["", f"Median gain over reconstruction {median(r['readout_gain'] for r in sc['rows']):+.5f}."]
    return "\n".join(lines) + "\n"


def write(raw):
    for name, content in (("raw.json", json.dumps(raw, indent=2) + "\n"), ("REPORT.md", report(score(raw["runs"])))):
        path = OUT / name
        tmp = path.with_suffix(".tmp")
        tmp.write_bytes(content.encode())
        tmp.replace(path)


def verify():
    torch.set_num_threads(1)
    raw = json.loads((OUT / "raw.json").read_text(encoding="utf-8"))
    if any(sha(k) != v for k, v in (raw["sources"] | raw["provenance"]["modules_sha256"]).items()):
        raise ValueError("Source hash mismatch")
    n = 0
    for r in raw["runs"]:
        ref, ridge, digest = load_reference(r["seed"])
        if digest != r["reference"] or sha(r["weight_file"]) != r["weight_sha256"]:
            raise ValueError("Model hash mismatch")
        func = previous.net().eval()
        func.load_state_dict(torch.load(r["weight_file"], map_location="cpu", weights_only=True))
        mask = None
        for arm, a in r["arms"].items():
            if sha(a["path"]) != a["sha256"]:
                raise ValueError("Trace hash mismatch")
            with np.load(a["path"], allow_pickle=False) as z:
                h, after, keep = z["before"], z["after"], z["keep"]
                mask = keep.copy() if mask is None else mask
                if not np.array_equal(keep, mask) or not np.array_equal(h[keep], after[keep]):
                    raise ValueError("Mask or survivor check differs")
                kind = treatment(arm)
                reference = h.copy()
                if arm != "INTACT":
                    group = 128 * z["batch"] + z["restore_group"]
                    for g in np.unique(group):
                        on = group == g
                        reference[on] = previous.restore(kind, h[on] * keep[on], keep[on], func if arm == "FUNCTIONAL" else ref, ridge)
                if not np.array_equal(reference, after) or previous.metrics(kind, z) != a["metrics"]:
                    raise ValueError("Restoration or metrics replay differs")
            n += 1
    if (OUT / "REPORT.md").read_bytes() != report(score(raw["runs"])).encode():
        raise ValueError("Report differs")
    print(json.dumps({"arms_replayed": n, "restoration_and_report_exact": True}, indent=2))


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument("--verify", action="store_true")
    if parser.parse_args().verify:
        verify()
        return
    prov = record("run_p5u_functional")
    if not prov["tracked_tree_clean"]:
        raise SystemExit("Commit design before collection")
    OUT.mkdir(parents=True, exist_ok=False)
    (OUT / "artifacts").mkdir()
    raw = {"provenance": prov, "sources": {p: sha(p) for p in SOURCES}, "runs": []}
    write(raw)
    start = time.perf_counter()
    with ProcessPoolExecutor(max_workers=4, mp_context=multiprocessing.get_context("spawn")) as pool:
        for future in as_completed([pool.submit(job, s, str(OUT / "artifacts")) for s in SEEDS]):
            raw["runs"].append(future.result())
            raw["runs"].sort(key=lambda r: r["seed"])
            raw["wall_seconds"] = time.perf_counter() - start
            write(raw)
    print(score(raw["runs"])["label"], flush=True)


if __name__ == "__main__":
    main()
