"""Evaluate shared access in frozen P5p controller states."""

import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
from dataclasses import replace
import json
import multiprocessing
from pathlib import Path
from statistics import median
import time

import numpy as np
import torch
from torch import nn

from tools.provenance import record
from trackc_swap.learned_control import ActionValue, SLOTS, norm_stats, normalize, source
from trackc_swap.monitor_bridge import Config, trace_batch
from trackc_swap.monitor_forecast import P5M, SEEDS, sha

OUT = Path("p5q_shared/discovery")
P5P = Path("p5p_control/discovery/raw.json")
SOURCES = ("../docs/P5Q_SHARED_ACCESS_PROTOCOL.md", "run_p5q_shared.py", "test_p5q_shared.py",
           str(P5P), "p5m_bridge/discovery/raw.json", "bridge_inputs/p0d/historical_provenance.json")
CFG = replace(Config(), batches=48, trace_tag=80000)


def original_slots(probes):
    x = np.zeros((len(probes), SLOTS[-1], 7), dtype=np.float32)
    x[:, :6, :5] = probes[:, :6]
    x[:, 7:9, :5] = probes[:, 6:]
    x[:, :6, 5] = x[:, 7:9, 5] = 1.
    x[:, 6, 6] = 1.
    return x


@torch.no_grad()
def latent(model, x, stats):
    x = normalize(original_slots(x), *stats)
    h = x.new_zeros((len(x), 24))
    for t in range(9):
        if model.arm == "SUFFIX":
            h = h * (1 - x[:, t, 6:7])
        h = model.cell(x[:, t], h)
    return h.numpy().astype(np.float64)


def fit(x, y):
    mu = x.mean(axis=0)
    scale = np.maximum(.001, x.std(axis=0))
    xx, yy = torch.from_numpy((x - mu) / scale), torch.from_numpy(y)
    m = nn.Linear(x.shape[1], 1, dtype=torch.float64)
    with torch.no_grad():
        m.weight.zero_()
        m.bias.zero_()
    opt = torch.optim.LBFGS(m.parameters(), max_iter=80, line_search_fn="strong_wolfe")

    def closure():
        opt.zero_grad()
        loss = nn.functional.binary_cross_entropy_with_logits(m(xx).flatten(), yy)
        loss = loss + .001 * (m.weight ** 2).sum()
        loss.backward()
        return loss

    opt.step(closure)
    return mu, scale, m.weight.detach().numpy().ravel(), float(m.bias.detach())


def predict(x, parameters):
    mu, scale, w, b = parameters
    logit = (x - mu) / scale @ w + b
    return 1 / (1 + np.exp(-np.clip(logit, -700, 700)))


def intervene(h, fit_h, contrast, seed):
    u = contrast / np.linalg.norm(contrast)
    delta = (fit_h @ u).mean() - h @ u
    targeted = h + delta[:, None] * u
    random = np.random.default_rng(seed + 80050).normal(size=(16, h.shape[1]))
    random /= np.linalg.norm(random, axis=1, keepdims=True)
    return targeted, h[None] + delta[None, :, None] * random[:, None, :]


def evaluate(y, forecasts, h, target, sham, contrast, bias):
    brier = {k: float(np.mean((v - y) ** 2)) for k, v in forecasts.items()}
    random_error = brier.pop("random")
    suffix = min(brier["suffix_h"], brier["suffix_x"])
    utility = {k: float(np.mean(np.where(v < .2, 1 - 5 * y, 0)))
               for k, v in forecasts.items() if v.ndim == 1}
    return {"n": len(y), "errors": int(y.sum()), "brier": brier, "random_brier": random_error,
            "suffix_gain": suffix - brier["full_h"],
            "targeted_excess": brier["targeted"] - random_error,
            "targeted_loss": brier["targeted"] - brier["full_h"],
            "raw_full_gain": brier["full_x"] - brier["full_h"],
            "choice_change": float(np.mean((h @ contrast + bias > 0) != (target @ contrast + bias > 0))),
            "target_out_of_range": float((np.abs(target) > 1).any(axis=1).mean()),
            "random_out_of_range": float((np.abs(sham) > 1).any(axis=2).mean()),
            "acceptance_payoff": utility}


def analyze(probes, y, batches, models, stats, seed, parameters=None):
    train = batches < 24
    test = ~train
    full = latent(models["FULL"], probes, stats)
    suffix = latent(models["SUFFIX"], probes, stats)
    local = probes[:, 6:].reshape(len(y), 10).astype(np.float64)
    inputs = {"full_h": np.column_stack((full, local)), "suffix_h": np.column_stack((suffix, local)),
              "suffix_x": local, "full_x": probes.reshape(len(y), 40).astype(np.float64)}
    if parameters is None:
        parameters = {k: fit(v[train], y[train]) for k, v in inputs.items()}
    predictions = {k: predict(v[test], parameters[k]) for k, v in inputs.items()}
    head = models["FULL"].head
    contrast = torch.diff(head.weight.detach(), dim=0).numpy().ravel().astype(np.float64)
    bias = float(torch.diff(head.bias.detach())[0])
    target, sham = intervene(full[test], full[train], contrast, seed)
    predictions["targeted"] = predict(np.column_stack((target, local[test])), parameters["full_h"])
    predictions["random"] = np.stack([predict(np.column_stack((v, local[test])), parameters["full_h"]) for v in sham])
    return evaluate(y[test], predictions, full[test], target, sham, contrast, bias), parameters


def load(seed):
    state, d, meta = source(seed)
    raw = json.loads(P5P.read_text(encoding="utf-8"))
    r = next(row for row in raw["runs"] if row["seed"] == seed)
    for k in ("train", "weights"):
        if sha(r[k]["path"]) != r[k]["sha256"]:
            raise ValueError(f"Archived {k} differs for {seed}")
    if r["source"] != meta:
        raise ValueError(f"Archived base input differs for {seed}")
    with np.load(r["train"]["path"], allow_pickle=False) as a:
        stats = norm_stats(a["evidence"])
    weights = torch.load(r["weights"]["path"], weights_only=True, map_location="cpu")
    models = {a: ActionValue(a).eval() for a in ("FULL", "SUFFIX")}
    for a in models:
        models[a].load_state_dict(weights[a])
    with np.load(P5M / "traces" / f"seed{seed}_directions.npz", allow_pickle=False) as a:
        dirs = dict(a)
    return state, dirs, models, stats, {**meta, "p5p_weights": r["weights"]["sha256"], "p5p_train": r["train"]["sha256"]}


def run_seed(seed, out):
    torch.set_num_threads(1)
    state, dirs, models, stats, meta = load(seed)
    rows = []
    valid, requested, applied = True, 0, 0
    for b in range(CFG.batches):
        trace, audit = trace_batch(seed, state, dirs, CFG, "MIXED_CARRY", b)
        mask = trace["audit_labels"][:, 8, 1] == 1
        rows.append((trace["features"][mask, :8, :5], trace["audit_labels"][mask, 8, 0],
                     np.full(mask.sum(), b)))
        valid &= all(audit["checks"].values())
        requested += audit["donor_requested"]
        applied += audit["donor_applied"]
    probes, y, batches = (np.concatenate(v) for v in zip(*rows))
    metrics, params = analyze(probes, y, batches, models, stats, seed)
    path = Path(out) / f"{seed}.npz"
    np.savez_compressed(path, probes=probes, y=y, batches=batches,
                        **{f"{a}_{i}": v for a, values in params.items() for i, v in enumerate(values)})
    return {"seed": seed, "source": meta, "path": str(path), "sha256": sha(path),
            "valid": bool(valid and applied >= .99 * max(1, requested)), "metrics": metrics}


def score(runs):
    rows = [r["metrics"] for r in runs]
    valid = all(r["valid"] and m["n"] >= 700 and m["errors"] >= 50 and m["n"] - m["errors"] >= 50
                and all(np.isfinite(m[k]) for k in ("suffix_gain", "targeted_excess", "raw_full_gain"))
                for r, m in zip(runs, rows))
    transfer = sum(m["suffix_gain"] >= .00015 for m in rows)
    specific = sum(m["targeted_excess"] >= .0001 for m in rows)
    both = sum(m["suffix_gain"] >= .00015 and m["targeted_excess"] >= .0001 for m in rows)
    if tuple(r["seed"] for r in runs) != SEEDS:
        verdict = "INCOMPLETE"
    elif not valid:
        verdict = "UNDETERMINED"
    elif both >= 6:
        verdict = "SHARED_PREDICTIVE_DIRECTION_DISCOVERY"
    elif transfer >= 6:
        verdict = "LATENT_TRANSFER_WITHOUT_SHARED_DIRECTION_CREDIT"
    else:
        verdict = "NOT_DEMONSTRATED"
    return {"verdict": verdict, "transfer": transfer, "specific": specific, "joint": both, "n": len(rows)}


def report(runs):
    s = score(runs)
    lines = ["# P5q shared access", "", f"**{s['verdict']}**", "",
             f"Transfer {s['transfer']}/{s['n']}. Specificity {s['specific']}/{s['n']}. Joint {s['joint']}/{s['n']}.", "",
             "| Seed | Clear targets | Gain vs suffix | Gain vs full raw | Direction excess loss | Repair change |",
             "| --- | ---: | ---: | ---: | ---: | ---: |"]
    for r in runs:
        m = r["metrics"]
        lines.append(f"| {r['seed']} | {m['n']} | {m['suffix_gain']:+.6f} | {m['raw_full_gain']:+.6f} | "
                     f"{m['targeted_excess']:+.6f} | {m['choice_change']:.3f} |")
    if runs:
        lines += ["", f"Median gain over suffix {median(r['metrics']['suffix_gain'] for r in runs):+.6f}."]
    return "\n".join(lines) + "\n"


def write(raw):
    for name, text in (("raw.json", json.dumps(raw, indent=2) + "\n"),
                       ("REPORT.md", report(raw["runs"]))):
        path = OUT / name
        temp = path.with_suffix(".tmp")
        temp.write_bytes(text.encode("utf-8"))
        temp.replace(path)


def verify():
    torch.set_num_threads(1)
    raw = json.loads((OUT / "raw.json").read_text(encoding="utf-8"))
    assert all(sha(p) == h for p, h in (raw["sources"] | raw["provenance"]["modules_sha256"]).items())
    for r in raw["runs"]:
        assert sha(r["path"]) == r["sha256"]
        _, _, models, stats, meta = load(r["seed"])
        assert meta == r["source"]
        with np.load(r["path"], allow_pickle=False) as a:
            parameters = {k: tuple(a[f"{k}_{i}"] for i in range(4))
                          for k in ("full_h", "suffix_h", "suffix_x", "full_x")}
            m, _ = analyze(a["probes"], a["y"], a["batches"], models, stats, r["seed"], parameters)
        assert m == r["metrics"]
    assert (OUT / "REPORT.md").read_bytes() == report(raw["runs"]).encode("utf-8")
    print(json.dumps({"replayed_substrates": len(raw["runs"]), "source_hashes": True,
                      "metrics_exact": True, "report_exact": True}, indent=2))


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument("--verify", action="store_true")
    if parser.parse_args().verify:
        verify()
        return
    provenance = record("run_p5q_shared")
    if not provenance["tracked_tree_clean"]:
        raise SystemExit("Commit the P5q design before collection")
    OUT.mkdir(parents=True, exist_ok=False)
    start = time.perf_counter()
    raw = {"provenance": provenance, "sources": {p: sha(p) for p in SOURCES}, "runs": []}
    write(raw)
    with ProcessPoolExecutor(max_workers=4, mp_context=multiprocessing.get_context("spawn")) as pool:
        jobs = [pool.submit(run_seed, s, str(OUT)) for s in SEEDS]
        for future in as_completed(jobs):
            result = future.result()
            raw["runs"].append(result)
            raw["runs"].sort(key=lambda r: r["seed"])
            raw["wall_seconds"] = time.perf_counter() - start
            write(raw)
            print(f"Completed seed {result['seed']}", flush=True)
    print(score(raw["runs"])["verdict"], flush=True)


if __name__ == "__main__":
    main()
