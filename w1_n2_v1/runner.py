"""Gate H1 runner: engineering selection (5000..5007), confirmatory (5100..5131), and replay.

Refuses to run engineering or confirmatory seeds unless
``W1_N2_LEARNING_FREEZE_v1.json`` exists with ``human_approved: true`` and
matching SHA-256 hashes of W1_N2_LEARNING_PROTOCOL_v1.md,
W1_ADMISSION_CERTIFICATE_v1.json, and all w1_n2_v1/*.py files.

    python -m w1_n2_v1.runner engineering w1_n2_results_v1/engineering
    python -m w1_n2_v1.runner confirmatory w1_n2_results_v1/confirmatory --engineering w1_n2_results_v1/engineering
    python -m w1_n2_v1.runner replay w1_n2_results_v1/confirmatory --seed 5107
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

ROOT = Path(__file__).resolve().parents[1]
PROTOCOL = "W1_N2_LEARNING_PROTOCOL_v1.md"
FREEZE = "W1_N2_LEARNING_FREEZE_v1.json"
KIND = "W1_N2_LEARNING_V1"

ENGINEERING_SEEDS = tuple(range(5000, 5008))
CONFIRMATORY_SEEDS = tuple(range(5100, 5132))
HIDDEN_GRID = (4, 8)
N_TRAIN = 8192
BATCH_SIZE = 256
EPOCHS = 60
LR = 0.01
WORKERS = 8

# Pre-registered thresholds (W1_N2_LEARNING_PROTOCOL_v1.md section 3)
XOR_TARGET_MAX = 0.222908 - 0.003   # 0.219908
SUM_TARGET_MAX = 0.582388 + 0.005   # 0.587388
I2_COV_XOR_MIN = 0.10
I2_COV_XY_MAX = 0.05
I2_MARG_XY_MIN = 0.15
I2_MARG_XOR_MAX = 0.05
REQUIRED_SEEDS = 23


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def source_hashes() -> dict[str, str]:
    paths = sorted((ROOT / "w1_n2_v1").glob("*.py")) + [ROOT / PROTOCOL, CERT_PATH]
    return {p.relative_to(ROOT).as_posix(): digest(p) for p in paths}


def require_freeze() -> dict[str, object]:
    path = ROOT / FREEZE
    if not path.exists():
        raise RuntimeError("No human-approved W1 N2 freeze record (Gate H1): not authorized")
    record = json.loads(path.read_text(encoding="utf-8"))
    if not record.get("human_approved"):
        raise RuntimeError("W1 N2 freeze record lacks human approval")
    if record.get("source_hashes") != source_hashes():
        raise RuntimeError("W1 N2 protocol/source hashes do not match current files")
    return record


def save_json(path: Path, data: object) -> None:
    with path.open("x", encoding="utf-8", newline="\n") as handle:
        json.dump(data, handle, indent=2, allow_nan=False)
        handle.write("\n")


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
def evaluate_i2_and_probe(model: W1RNN, pop: dict[str, object]) -> dict[str, object]:
    """Evaluate pre-registered N2 selective state-swap interventions (I2) and linear probe."""
    obs_all: Tensor = pop["obs_all"]
    h_all = model.encode(obs_all)          # [256, H]
    preds = model.decode(h_all)            # [256, 3]

    # 1. I2-cov pairs: swap h_7 between histories matching o_7, pX, pY with opposite cov
    cov_pairs: list[tuple[int, int]] = pop["cov_pairs"]
    i_c = torch.tensor([p[0] for p in cov_pairs], dtype=torch.long)
    j_c = torch.tensor([p[1] for p in cov_pairs], dtype=torch.long)
    diff_c = (preds[i_c] - preds[j_c]).abs()  # swapping h_7(a)<->h_7(b) shifts decode(h) by |pred_a - pred_b|
    cov_xor_shift = float(diff_c[:, 2].mean().item())
    cov_xy_shift = float(torch.maximum(diff_c[:, 0], diff_c[:, 1]).mean().item())

    # 2. I2-marg pairs: swap h_7 between histories matching pXOR with distinct pX/pY
    marg_pairs: list[tuple[int, int]] = pop["marg_pairs"]
    i_m = torch.tensor([p[0] for p in marg_pairs], dtype=torch.long)
    j_m = torch.tensor([p[1] for p in marg_pairs], dtype=torch.long)
    diff_m = (preds[i_m] - preds[j_m]).abs()
    marg_xy_shift = float(torch.maximum(diff_m[:, 0], diff_m[:, 1]).mean().item())
    marg_xor_shift = float(diff_m[:, 2].mean().item())

    # 3. Weighted linear probe R^2 for decoding (pX, pY, cov) from h_7
    w = pop["probs"]                       # [256] float64
    sw = torch.sqrt(w).unsqueeze(1)
    X_feat = torch.cat((h_all.double(), torch.ones((h_all.shape[0], 1), dtype=torch.float64)), dim=1)
    Y_true = torch.stack((pop["true_post"][:, 0], pop["true_post"][:, 1], pop["cov"]), dim=1)
    beta = torch.linalg.lstsq(X_feat * sw, Y_true * sw).solution
    Y_hat = X_feat @ beta
    r2 = {}
    for idx_t, name in enumerate(("pX", "pY", "cov")):
        y = Y_true[:, idx_t]
        y_mean = (w * y).sum()
        ss_tot = (w * (y - y_mean).pow(2)).sum()
        ss_res = (w * (y - Y_hat[:, idx_t]).pow(2)).sum()
        r2[name] = float((1.0 - ss_res / ss_tot).item())

    return {
        "i2_cov_pairs": len(cov_pairs),
        "i2_cov_mean_xor_shift": cov_xor_shift,
        "i2_cov_mean_max_xy_shift": cov_xy_shift,
        "i2_cov_pass": cov_xor_shift >= I2_COV_XOR_MIN and cov_xy_shift <= I2_COV_XY_MAX,
        "i2_marg_pairs": len(marg_pairs),
        "i2_marg_mean_max_xy_shift": marg_xy_shift,
        "i2_marg_mean_xor_shift": marg_xor_shift,
        "i2_marg_pass": marg_xy_shift >= I2_MARG_XY_MIN and marg_xor_shift <= I2_MARG_XOR_MAX,
        "linear_probe_r2": r2,
    }


def run_seed(
    seed: int,
    hidden_dim: int,
    pop: dict[str, object],
    *,
    checkpoint_dir: Path | None = None,
) -> dict[str, object]:
    started = time.monotonic()
    torch.manual_seed(seed)
    obs, targets = sample_dataset(seed, N_TRAIN)

    # Candidate: W1-RNN
    torch.manual_seed(seed + 1000)
    cand = W1RNN(hidden_dim)
    _train_model(cand, obs, targets, seed + 1000, use_brier=False)

    # R1: stream-isolated FactorizedRNN (uses Brier loss on (pX, pY, pXOR) or BCE on marginals:
    # train on proper Brier over (X, Y) so marginals are Bayes-optimal!)
    torch.manual_seed(seed + 2000)
    r1 = FactorizedRNN(hidden_dim)
    _train_model(r1, obs, targets, seed + 2000, use_brier=True)

    # R2: memoryless CurrentOnlyModel
    torch.manual_seed(seed + 3000)
    r2 = CurrentOnlyModel()
    _train_model(r2, obs, targets, seed + 3000, use_brier=False)

    # R3: empirical 256-entry direct-history lookup table
    r3_preds = fit_empirical_lookup(obs, targets)

    with torch.no_grad():
        obs_all = pop["obs_all"]
        cand_preds = cand(obs_all)
        r1_preds = r1(obs_all)
        r2_preds = r2(obs_all)

    risks = {
        "w1_rnn": exact_population_brier(cand_preds, pop),
        "factorized_rnn": exact_population_brier(r1_preds, pop),
        "current_only": exact_population_brier(r2_preds, pop),
        "direct_history_empirical": exact_population_brier(r3_preds, pop),
    }
    i2 = evaluate_i2_and_probe(cand, pop)

    criteria = {
        "xor_beats_factorized_query_margin": risks["w1_rnn"]["XOR"] < XOR_TARGET_MAX,
        "sum_within_005_of_bayes": risks["w1_rnn"]["sum"] <= SUM_TARGET_MAX,
        "beats_factorized_rnn_xor": risks["w1_rnn"]["XOR"] < risks["factorized_rnn"]["XOR"],
        "beats_current_only_sum": risks["w1_rnn"]["sum"] < risks["current_only"]["sum"],
        "beats_empirical_table_sum": risks["w1_rnn"]["sum"] < risks["direct_history_empirical"]["sum"],
        "i2_cov_pass": bool(i2["i2_cov_pass"]),
        "i2_marg_pass": bool(i2["i2_marg_pass"]),
    }

    if checkpoint_dir is not None:
        arrays = {k: v.detach().cpu().numpy() for k, v in cand.state_dict().items()}
        np.savez(checkpoint_dir / f"w1_rnn_seed_{seed}_h{hidden_dim}.npz", **arrays)

    return {
        "seed": seed,
        "hidden_dim": hidden_dim,
        "n_train": N_TRAIN,
        "param_count_w1_rnn": sum(p.numel() for p in cand.parameters()),
        "param_count_factorized_rnn": sum(p.numel() for p in r1.parameters()),
        "risks": risks,
        "i2": i2,
        "criteria": criteria,
        "seed_pass": all(criteria.values()),
        "wall_seconds": time.monotonic() - started,
    }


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
        "device": "cpu",
        "n_train": N_TRAIN,
        "epochs": EPOCHS,
        "batch_size": BATCH_SIZE,
        "lr": LR,
        **extra,
    }


def _worker_seed(args: tuple[int, int, str]) -> dict[str, object]:
    seed, hidden_dim, out_dir = args
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    pop = load_population_table()
    return run_seed(seed, hidden_dim, pop, checkpoint_dir=Path(out_dir))


def engineering(output: Path) -> None:
    freeze = require_freeze()
    output.mkdir(parents=True, exist_ok=False)
    save_json(output / "manifest.json", _manifest("engineering", freeze, {
        "seeds": list(ENGINEERING_SEEDS), "hidden_grid": list(HIDDEN_GRID), "workers": WORKERS,
    }))
    jobs = [(s, h_dim, str(output)) for h_dim in HIDDEN_GRID for s in ENGINEERING_SEEDS]
    with mp.get_context("spawn").Pool(min(WORKERS, len(jobs))) as pool:
        all_rows = pool.map(_worker_seed, jobs)
    by_h: dict[int, list[dict[str, object]]] = {h_dim: [] for h_dim in HIDDEN_GRID}
    for r in all_rows:
        h_dim = int(r["hidden_dim"])
        save_json(output / f"seed_{r['seed']}_h{h_dim}.json", r)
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
    save_json(output / "summary.json", {
        "by_hidden_dim": summary_by_h,
        "selected_hidden_dim": selected_h,
        "status": "SELECTED",
    })
    print(json.dumps({"stage": "engineering", "selected_hidden_dim": selected_h, "by_hidden_dim": summary_by_h}, indent=2))


def confirmatory(output: Path, eng_dir: Path) -> None:
    freeze = require_freeze()
    eng_manifest = json.loads((eng_dir / "manifest.json").read_text(encoding="utf-8"))
    if eng_manifest.get("source_hashes") != freeze["source_hashes"]:
        raise RuntimeError("Engineering output hashes do not match current freeze")
    eng_summary = json.loads((eng_dir / "summary.json").read_text(encoding="utf-8"))
    hidden_dim = int(eng_summary["selected_hidden_dim"])

    output.mkdir(parents=True, exist_ok=False)
    save_json(output / "manifest.json", _manifest("confirmatory", freeze, {
        "seeds": list(CONFIRMATORY_SEEDS),
        "hidden_dim": hidden_dim,
        "workers": WORKERS,
        "engineering_summary_sha256": digest(eng_dir / "summary.json"),
    }))
    jobs = [(s, hidden_dim, str(output)) for s in CONFIRMATORY_SEEDS]
    with mp.get_context("spawn").Pool(min(WORKERS, len(jobs))) as pool:
        rows = sorted(pool.map(_worker_seed, jobs), key=lambda x: int(x["seed"]))
    for r in rows:
        save_json(output / f"seed_{r['seed']}_h{hidden_dim}.json", r)

    passed_count = sum(1 for r in rows if r["seed_pass"])
    per_criterion = {
        k: sum(1 for r in rows if r["criteria"][k])
        for k in rows[0]["criteria"]
    }
    medians = {
        arm: {
            t: statistics.median(r["risks"][arm][t] for r in rows)
            for t in ("X", "Y", "XOR", "sum")
        }
        for arm in ("w1_rnn", "factorized_rnn", "current_only", "direct_history_empirical")
    }
    i2_medians = {
        "cov_xor_shift": statistics.median(r["i2"]["i2_cov_mean_xor_shift"] for r in rows),
        "cov_xy_shift": statistics.median(r["i2"]["i2_cov_mean_max_xy_shift"] for r in rows),
        "marg_xy_shift": statistics.median(r["i2"]["i2_marg_mean_max_xy_shift"] for r in rows),
        "marg_xor_shift": statistics.median(r["i2"]["i2_marg_mean_xor_shift"] for r in rows),
        "probe_r2_pX": statistics.median(r["i2"]["linear_probe_r2"]["pX"] for r in rows),
        "probe_r2_pY": statistics.median(r["i2"]["linear_probe_r2"]["pY"] for r in rows),
        "probe_r2_cov": statistics.median(r["i2"]["linear_probe_r2"]["cov"] for r in rows),
    }
    status = "POSITIVE_N2_ACQUIRED" if passed_count >= REQUIRED_SEEDS else "NEGATIVE_N2_FAILED"
    summary = {
        "hidden_dim": hidden_dim,
        "seeds_total": len(rows),
        "seeds_passed": passed_count,
        "required": REQUIRED_SEEDS,
        "per_criterion_counts": per_criterion,
        "median_risks": medians,
        "median_i2": i2_medians,
        "status": status,
    }
    save_json(output / "summary.json", summary)
    print(json.dumps(summary, indent=2))


def replay(directory: Path, seed: int) -> None:
    freeze = require_freeze()
    man = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
    if man.get("source_hashes") != freeze["source_hashes"]:
        raise RuntimeError("Stored output hashes do not match current freeze")
    hidden_dim = int(man["hidden_dim"])
    stored = json.loads((directory / f"seed_{seed}_h{hidden_dim}.json").read_text(encoding="utf-8"))
    pop = load_population_table()

    # Load saved checkpoint without pickle and replay exact population risk + I2 without retraining!
    cand = W1RNN(hidden_dim)
    with np.load(directory / f"w1_rnn_seed_{seed}_h{hidden_dim}.npz", allow_pickle=False) as arc:
        state = {k: torch.from_numpy(arc[k].copy()) for k in arc.files}
    cand.load_state_dict(state)
    with torch.no_grad():
        risks = exact_population_brier(cand(pop["obs_all"]), pop)
    i2 = evaluate_i2_and_probe(cand, pop)
    assert risks == stored["risks"]["w1_rnn"], "W1-RNN risk replay mismatch"
    assert i2 == stored["i2"], "W1-RNN I2 replay mismatch"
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
