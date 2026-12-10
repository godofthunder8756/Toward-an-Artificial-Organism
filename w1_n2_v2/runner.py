"""Gate H1 v1.1 runner: W1 N2 learning on fresh disjoint seeds (5200..5207, 5300..5331)
with Bayes-relative I2 off-target leakage bounds and N_train = 16,384.

Imports frozen ``w1_n2_v1.data`` and ``w1_n2_v1.models`` read-only without modifying
any v1 file. Requires ``W1_N2_LEARNING_FREEZE_v2.json`` with ``human_approved: true``.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import multiprocessing as mp
import platform
import statistics
import subprocess
import time
from pathlib import Path

import numpy as np
import torch
from torch import Tensor
from torch.nn import functional as F

from w1_n2_v1.data import (
    CERT_PATH, exact_population_brier, load_population_table, sample_dataset,
)
from w1_n2_v1.models import CurrentOnlyModel, FactorizedRNN, W1RNN, fit_empirical_lookup
from w1_n2_v1 import runner as v1

ROOT = Path(__file__).resolve().parents[1]
PROTOCOL = "W1_N2_LEARNING_PROTOCOL_v2.md"
FREEZE = "W1_N2_LEARNING_FREEZE_v2.json"
KIND = "W1_N2_LEARNING_V2_BAYES_RELATIVE_I2"

ENGINEERING_SEEDS = tuple(range(5200, 5208))
CONFIRMATORY_SEEDS = tuple(range(5300, 5332))
HIDDEN_GRID = (4, 8)
N_TRAIN = 16384
BATCH_SIZE = 256
EPOCHS = 60
LR = 0.01
WORKERS = 8

XOR_TARGET_MAX = v1.XOR_TARGET_MAX
SUM_TARGET_MAX = v1.SUM_TARGET_MAX
I2_COV_XOR_MIN = 0.10
I2_COV_EXCESS_MAX = 0.04
I2_COV_SELECTIVITY_MIN = 2.0
I2_MARG_XY_MIN = 0.15
I2_MARG_EXCESS_MAX = 0.04
I2_MARG_SELECTIVITY_MIN = 5.0
REQUIRED_SEEDS = 23


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def source_hashes() -> dict[str, str]:
    paths = sorted((ROOT / "w1_n2_v2").glob("*.py"))
    paths += [ROOT / "w1_n2_v1" / "data.py", ROOT / "w1_n2_v1" / "models.py", ROOT / PROTOCOL, CERT_PATH]
    return {p.relative_to(ROOT).as_posix(): digest(p) for p in paths}


def require_freeze() -> dict[str, object]:
    path = ROOT / FREEZE
    if not path.exists():
        raise RuntimeError("No human-approved Gate H1 v1.1 freeze record: not authorized")
    record = json.loads(path.read_text(encoding="utf-8"))
    if not record.get("human_approved"):
        raise RuntimeError("Gate H1 v1.1 freeze record lacks human approval")
    if record.get("source_hashes") != source_hashes():
        raise RuntimeError("Gate H1 v1.1 protocol/source hashes do not match current files")
    return record


def bayes_i2_floors(pop: dict[str, object]) -> dict[str, float]:
    p = pop["true_post"]
    ic = torch.tensor([x[0] for x in pop["cov_pairs"]], dtype=torch.long)
    jc = torch.tensor([x[1] for x in pop["cov_pairs"]], dtype=torch.long)
    dc = (p[ic] - p[jc]).abs()
    im = torch.tensor([x[0] for x in pop["marg_pairs"]], dtype=torch.long)
    jm = torch.tensor([x[1] for x in pop["marg_pairs"]], dtype=torch.long)
    dm = (p[im] - p[jm]).abs()
    return {
        "cov_xor": float(dc[:, 2].mean().item()),
        "cov_xy_floor": float(torch.maximum(dc[:, 0], dc[:, 1]).mean().item()),
        "marg_xy": float(torch.maximum(dm[:, 0], dm[:, 1]).mean().item()),
        "marg_xor_floor": float(dm[:, 2].mean().item()),
    }


def _train_model(model: torch.nn.Module, obs: Tensor, targets: Tensor, seed: int, *, use_brier: bool = False) -> None:
    opt = torch.optim.Adam(model.parameters(), lr=LR)
    gen = torch.Generator().manual_seed(seed + 10000)
    n = obs.shape[0]
    for _ in range(EPOCHS):
        perm = torch.randperm(n, generator=gen)
        for start in range(0, n, BATCH_SIZE):
            idx = perm[start : start + BATCH_SIZE]
            xb, yb = obs[idx], targets[idx]
            opt.zero_grad()
            if use_brier:
                preds = model(xb)
                loss = (preds - yb).pow(2).sum(dim=1).mean()
            else:
                logits = model.forward_logits(xb)
                loss = F.binary_cross_entropy_with_logits(logits, yb, reduction="none").sum(dim=1).mean()
            loss.backward()
            opt.step()


@torch.no_grad()
def evaluate_i2_v2(model: W1RNN, pop: dict[str, object], floors: dict[str, float]) -> dict[str, object]:
    base = v1.evaluate_i2_and_probe(model, pop)
    cov_xor = float(base["i2_cov_mean_xor_shift"])
    cov_xy = float(base["i2_cov_mean_max_xy_shift"])
    marg_xy = float(base["i2_marg_mean_max_xy_shift"])
    marg_xor = float(base["i2_marg_mean_xor_shift"])

    cov_sel = cov_xor / max(cov_xy, 1e-12)
    marg_sel = marg_xy / max(marg_xor, 1e-12)
    cov_max = floors["cov_xy_floor"] + I2_COV_EXCESS_MAX
    marg_max = floors["marg_xor_floor"] + I2_MARG_EXCESS_MAX
    return {
        **base,
        "bayes_cov_xy_floor": floors["cov_xy_floor"],
        "bayes_marg_xor_floor": floors["marg_xor_floor"],
        "cov_xy_excess_over_bayes": cov_xy - floors["cov_xy_floor"],
        "marg_xor_excess_over_bayes": marg_xor - floors["marg_xor_floor"],
        "cov_selectivity_ratio": cov_sel,
        "marg_selectivity_ratio": marg_sel,
        "i2_cov_pass_v2": cov_xor >= I2_COV_XOR_MIN and cov_xy <= cov_max and cov_sel >= I2_COV_SELECTIVITY_MIN,
        "i2_marg_pass_v2": marg_xy >= I2_MARG_XY_MIN and marg_xor <= marg_max and marg_sel >= I2_MARG_SELECTIVITY_MIN,
    }


def run_seed(seed: int, hidden_dim: int, pop: dict[str, object], *, checkpoint_dir: Path | None = None) -> dict[str, object]:
    started = time.monotonic()
    floors = bayes_i2_floors(pop)
    torch.manual_seed(seed)
    obs, targets = sample_dataset(seed, N_TRAIN)

    torch.manual_seed(seed + 1000)
    cand = W1RNN(hidden_dim)
    _train_model(cand, obs, targets, seed + 1000, use_brier=False)

    torch.manual_seed(seed + 2000)
    r1 = FactorizedRNN(hidden_dim)
    _train_model(r1, obs, targets, seed + 2000, use_brier=True)

    torch.manual_seed(seed + 3000)
    r2 = CurrentOnlyModel()
    _train_model(r2, obs, targets, seed + 3000, use_brier=False)

    r3_preds = fit_empirical_lookup(obs, targets)

    with torch.no_grad():
        obs_all = pop["obs_all"]
        risks = {
            "w1_rnn": exact_population_brier(cand(obs_all), pop),
            "factorized_rnn": exact_population_brier(r1(obs_all), pop),
            "current_only": exact_population_brier(r2(obs_all), pop),
            "direct_history_empirical": exact_population_brier(r3_preds, pop),
        }
    i2 = evaluate_i2_v2(cand, pop, floors)

    criteria = {
        "xor_beats_factorized_query_margin": risks["w1_rnn"]["XOR"] < XOR_TARGET_MAX,
        "sum_within_005_of_bayes": risks["w1_rnn"]["sum"] <= SUM_TARGET_MAX,
        "beats_factorized_rnn_xor": risks["w1_rnn"]["XOR"] < risks["factorized_rnn"]["XOR"],
        "beats_current_only_sum": risks["w1_rnn"]["sum"] < risks["current_only"]["sum"],
        "beats_empirical_table_sum": risks["w1_rnn"]["sum"] < risks["direct_history_empirical"]["sum"],
        "i2_cov_pass_v2": bool(i2["i2_cov_pass_v2"]),
        "i2_marg_pass_v2": bool(i2["i2_marg_pass_v2"]),
    }

    if checkpoint_dir is not None:
        arrays = {k: v.detach().cpu().numpy() for k, v in cand.state_dict().items()}
        np.savez(checkpoint_dir / f"w1_rnn_seed_{seed}_h{hidden_dim}.npz", **arrays)

    return {
        "seed": seed,
        "hidden_dim": hidden_dim,
        "n_train": N_TRAIN,
        "param_count_w1_rnn": sum(p.numel() for p in cand.parameters()),
        "risks": risks,
        "i2": i2,
        "criteria": criteria,
        "seed_pass": all(criteria.values()),
        "wall_seconds": time.monotonic() - started,
    }


def _worker(args: tuple[int, int, str]) -> dict[str, object]:
    seed, hidden_dim, out_dir = args
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    pop = load_population_table()
    return run_seed(seed, hidden_dim, pop, checkpoint_dir=Path(out_dir))


def _manifest(stage: str, freeze: dict[str, object], extra: dict[str, object]) -> dict[str, object]:
    return {
        "kind": KIND,
        "stage": stage,
        "head": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
        "freeze_sha256": digest(ROOT / FREEZE),
        "source_hashes": freeze["source_hashes"],
        "python": platform.python_version(),
        "torch": torch.__version__,
        "numpy": np.__version__,
        "workers": WORKERS,
        "device": "cpu",
        "n_train": N_TRAIN,
        "epochs": EPOCHS,
        "batch_size": BATCH_SIZE,
        "lr": LR,
        **extra,
    }


def engineering(output: Path) -> None:
    freeze = require_freeze()
    output.mkdir(parents=True, exist_ok=False)
    v1.save_json(output / "manifest.json", _manifest("engineering", freeze, {
        "seeds": list(ENGINEERING_SEEDS), "hidden_grid": list(HIDDEN_GRID),
    }))
    jobs = [(s, h_dim, str(output)) for h_dim in HIDDEN_GRID for s in ENGINEERING_SEEDS]
    with mp.get_context("spawn").Pool(min(WORKERS, len(jobs))) as pool:
        all_rows = pool.map(_worker, jobs)
    by_h: dict[int, list[dict[str, object]]] = {h_dim: [] for h_dim in HIDDEN_GRID}
    for r in all_rows:
        h_dim = int(r["hidden_dim"])
        v1.save_json(output / f"seed_{r['seed']}_h{h_dim}.json", r)
        by_h[h_dim].append(r)
    summary_by_h = {
        str(h_dim): {
            "mean_sum_brier": statistics.mean(r["risks"]["w1_rnn"]["sum"] for r in rows),
            "mean_xor_brier": statistics.mean(r["risks"]["w1_rnn"]["XOR"] for r in rows),
            "seeds_passing_all": sum(1 for r in rows if r["seed_pass"]),
        }
        for h_dim, rows in by_h.items()
    }
    selected_h = min(HIDDEN_GRID, key=lambda h: summary_by_h[str(h)]["mean_sum_brier"])
    out = {"by_hidden_dim": summary_by_h, "selected_hidden_dim": selected_h, "status": "SELECTED"}
    v1.save_json(output / "summary.json", out)
    print(json.dumps(out, indent=2))


def confirmatory(output: Path, eng_dir: Path) -> None:
    freeze = require_freeze()
    eng_man = json.loads((eng_dir / "manifest.json").read_text(encoding="utf-8"))
    if eng_man.get("source_hashes") != freeze["source_hashes"]:
        raise RuntimeError("Engineering hashes do not match current freeze")
    hidden_dim = int(json.loads((eng_dir / "summary.json").read_text(encoding="utf-8"))["selected_hidden_dim"])

    output.mkdir(parents=True, exist_ok=False)
    v1.save_json(output / "manifest.json", _manifest("confirmatory", freeze, {
        "seeds": list(CONFIRMATORY_SEEDS), "hidden_dim": hidden_dim,
        "engineering_summary_sha256": digest(eng_dir / "summary.json"),
    }))
    jobs = [(s, hidden_dim, str(output)) for s in CONFIRMATORY_SEEDS]
    with mp.get_context("spawn").Pool(min(WORKERS, len(jobs))) as pool:
        rows = sorted(pool.map(_worker, jobs), key=lambda x: int(x["seed"]))
    for r in rows:
        v1.save_json(output / f"seed_{r['seed']}_h{hidden_dim}.json", r)

    passed_count = sum(1 for r in rows if r["seed_pass"])
    per_criterion = {k: sum(1 for r in rows if r["criteria"][k]) for k in rows[0]["criteria"]}
    medians = {
        arm: {t: statistics.median(r["risks"][arm][t] for r in rows) for t in ("X", "Y", "XOR", "sum")}
        for arm in ("w1_rnn", "factorized_rnn", "current_only", "direct_history_empirical")
    }
    i2_med = {
        "cov_xor_shift": statistics.median(r["i2"]["i2_cov_mean_xor_shift"] for r in rows),
        "cov_xy_shift": statistics.median(r["i2"]["i2_cov_mean_max_xy_shift"] for r in rows),
        "cov_xy_excess_over_bayes": statistics.median(r["i2"]["cov_xy_excess_over_bayes"] for r in rows),
        "cov_selectivity": statistics.median(r["i2"]["cov_selectivity_ratio"] for r in rows),
        "marg_xy_shift": statistics.median(r["i2"]["i2_marg_mean_max_xy_shift"] for r in rows),
        "marg_xor_shift": statistics.median(r["i2"]["i2_marg_mean_xor_shift"] for r in rows),
        "marg_xor_excess_over_bayes": statistics.median(r["i2"]["marg_xor_excess_over_bayes"] for r in rows),
        "marg_selectivity": statistics.median(r["i2"]["marg_selectivity_ratio"] for r in rows),
    }
    status = "POSITIVE_N2_ACQUIRED" if passed_count >= REQUIRED_SEEDS else "NEGATIVE_N2_FAILED"
    summary = {
        "hidden_dim": hidden_dim,
        "seeds_total": len(rows),
        "seeds_passed": passed_count,
        "required": REQUIRED_SEEDS,
        "per_criterion_counts": per_criterion,
        "median_risks": medians,
        "median_i2": i2_med,
        "status": status,
    }
    v1.save_json(output / "summary.json", summary)
    print(json.dumps(summary, indent=2))


def replay(directory: Path, seed: int) -> None:
    freeze = require_freeze()
    man = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
    if man.get("source_hashes") != freeze["source_hashes"]:
        raise RuntimeError("Stored hashes do not match current freeze")
    hidden_dim = int(man["hidden_dim"])
    stored = json.loads((directory / f"seed_{seed}_h{hidden_dim}.json").read_text(encoding="utf-8"))
    pop = load_population_table()
    floors = bayes_i2_floors(pop)
    cand = W1RNN(hidden_dim)
    with np.load(directory / f"w1_rnn_seed_{seed}_h{hidden_dim}.npz", allow_pickle=False) as arc:
        cand.load_state_dict({k: torch.from_numpy(arc[k].copy()) for k in arc.files})
    with torch.no_grad():
        risks = exact_population_brier(cand(pop["obs_all"]), pop)
    i2 = evaluate_i2_v2(cand, pop, floors)
    assert risks == stored["risks"]["w1_rnn"]
    assert i2 == stored["i2"]
    print(json.dumps({"replay_exact_without_retraining": True, "seed": seed, "hidden_dim": hidden_dim}))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=("engineering", "confirmatory", "replay"))
    parser.add_argument("output", type=Path)
    parser.add_argument("--engineering", type=Path)
    parser.add_argument("--seed", type=int)
    args = parser.parse_args()
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    if args.stage == "engineering":
        engineering(args.output)
    elif args.stage == "confirmatory":
        confirmatory(args.output, args.engineering)
    else:
        replay(args.output, args.seed)


if __name__ == "__main__":
    main()
