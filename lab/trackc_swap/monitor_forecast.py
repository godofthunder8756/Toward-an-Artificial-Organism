"""Forecast a frozen P0d agent's next memory error from earlier probe outputs."""

from dataclasses import replace
import hashlib
import json
from pathlib import Path

import numpy as np
import torch
from torch import nn

from .monitor_bridge import Config, load_checkpoint, trace_batch

CONDITIONS = ("MIXED_CARRY", "EQUAL_CARRY")
SEEDS = tuple(range(6300, 6308))
TRACE_CONFIG = replace(Config(), batches=80, trace_tag=76000)
SUFFIX_RIVALS = ("suffix_gru", "suffix_mlp", "suffix_logistic", "prevalence")
MODELS = ("full", "confidence", "suffix_gru", "suffix_mlp", "suffix_logistic", "full_logistic")
P5M = Path("p5m_bridge/discovery")


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def select_rows(trace):
    labels = trace["audit_labels"][:, 8]
    clear = labels[:, 1] == 1
    return (trace["features"][clear, :8, :5].astype(np.float32),
            labels[clear, 0].astype(np.float32), trace["ids"][clear, 0])


def collect(seed, state, directions, condition):
    rows = []
    checks, applied, requested = True, 0, 0
    for batch in range(TRACE_CONFIG.batches):
        trace, info = trace_batch(seed, state, directions, TRACE_CONFIG, condition, batch)
        checks = checks and all(info["checks"].values())
        applied += info["donor_applied"]
        requested += info["donor_requested"]
        rows.append(select_rows(trace))
        if (batch + 1) % 20 == 0:
            print(f"Seed {seed} {condition} collected {batch + 1}/80 batches", flush=True)
    x, y, batches = (np.concatenate(columns) for columns in zip(*rows))
    return {"x": x, "y": y, "batches": batches}, {
        "batch_checks": checks, "donor_application": applied / max(1, requested),
        "donor_requested": requested, "donor_applied": applied}


def partitions(batch):
    return batch < 40, (batch >= 40) & (batch < 52), batch >= 52


class Forecast(nn.Module):
    def __init__(self, arm):
        super().__init__()
        self.arm = arm
        if arm in ("full", "confidence", "suffix_gru"):
            self.gru = nn.GRU(6, 24, batch_first=True)
            self.head = nn.Linear(24, 1)
        elif arm == "suffix_mlp":
            self.head = nn.Sequential(nn.Linear(10, 32), nn.Tanh(), nn.Linear(32, 1))
        else:
            self.head = nn.Linear(50 if arm == "full_logistic" else 10, 1)

    def forward(self, seq):
        if self.arm in ("full", "confidence", "suffix_gru"):
            repair = torch.zeros_like(seq[:, :, :1])
            repair[:, 6] = 1.
            seq = torch.cat((seq, repair), dim=2)
            if self.arm == "suffix_gru":
                seq = seq[:, 6:]
            elif self.arm == "confidence":
                seq[:, :6, 0] = 0.
            states, _ = self.gru(seq)
            inputs = states[:, -1]
        elif self.arm == "full_logistic":
            prefix = seq[:, :6]
            inputs = torch.cat((seq.flatten(1), prefix.mean(1), prefix.std(1, unbiased=False)), dim=1)
        else:
            inputs = seq[:, 6:].flatten(1)
        return self.head(inputs).squeeze(1)


def fit(arm, seed, x, y):
    torch.manual_seed(seed + 81000)
    model = Forecast(arm)
    optim = torch.optim.AdamW(model.parameters(), lr=.003, weight_decay=.01)
    order_rng = torch.Generator().manual_seed(seed + 82000)
    for _ in range(40):
        order = torch.randperm(len(y), generator=order_rng)
        for idx in order.split(256):
            loss = nn.functional.binary_cross_entropy_with_logits(model(x[idx]), y[idx])
            optim.zero_grad()
            loss.backward()
            optim.step()
    return model.eval()


def donors(x, batches, seed):
    suffix = x[:, 6:].reshape(len(x), -1).astype(np.float64)
    flat_norm = np.sum(suffix ** 2, axis=1)
    rng = np.random.default_rng(seed + 83000)
    chosen = np.empty(len(x), dtype=np.int64)
    distances = np.empty(len(x))
    for start in range(0, len(x), 128):
        stop = min(len(x), start + 128)
        delta = flat_norm[start:stop, None] + flat_norm[None, :] - 2 * suffix[start:stop] @ suffix.T
        delta[batches[start:stop, None] == batches[None, :]] = np.inf
        near = np.argsort(delta, axis=1, kind="stable")[:, :8]
        if not np.isfinite(np.take_along_axis(delta, near, axis=1)).all():
            raise ValueError("Fewer than eight eligible cross-batch donors")
        local = np.arange(stop - start)
        picked = near[local, rng.integers(0, 8, stop - start)]
        chosen[start:stop] = picked
        distances[start:stop] = np.sqrt(np.maximum(0., delta[local, picked]))
    return chosen, distances


def transplant(x, donor_indices):
    changed = x.clone()
    changed[:, :6, :4] = x[donor_indices, :6, :4]
    return changed


@torch.no_grad()
def probabilities(model, x):
    return torch.cat([torch.sigmoid(model(part)) for part in x.split(256)]).numpy()


def predictions(data, weights, seed):
    x, y, batches = (data[name] for name in ("x", "y", "batches"))
    train, validation, test = partitions(batches)
    mu = x[train].mean(axis=(0, 1), dtype=np.float64)
    scale = np.maximum(.001, x[train].std(axis=(0, 1), dtype=np.float64))
    normalized = torch.from_numpy(((x - mu) / scale).astype(np.float32))
    donor_indices, distances = donors(normalized[test].numpy(), batches[test], seed)
    output = {"validation_y": y[validation], "test_y": y[test], "test_batch": batches[test],
              "donor_indices": donor_indices, "donor_distances": distances}
    for arm in (*MODELS, "prevalence"):
        model = None
        if arm != "prevalence":
            if weights is None:
                raise ValueError("Fitted weights required")
            model = Forecast(arm)
            model.load_state_dict(weights[arm])
            model.eval()
        for name, mask in (("validation", validation), ("test", test)):
            output[f"{name}_{arm}"] = (probabilities(model, normalized[mask]) if model is not None
                                       else np.full(mask.sum(), float(y[train].mean())))
        if arm == "full":
            output["test_transplant"] = probabilities(model, transplant(normalized[test], donor_indices))
    return output


def measure(p):
    validation = {name: float(np.mean((p[f"validation_{name}"].astype(float) - p["validation_y"]) ** 2))
                  for name in (*MODELS, "prevalence")}
    rival = min(SUFFIX_RIVALS, key=validation.__getitem__)
    test = {name: (p[f"test_{name}"].astype(float) - p["test_y"]) ** 2
            for name in (*MODELS, "prevalence", "transplant")}
    delta = test[rival] - test["full"]
    groups = np.unique(p["test_batch"])
    batch_gain = [float(delta[p["test_batch"] == group].mean()) for group in groups]
    y = p["test_y"]
    return {"suffix_rival": rival, "validation": validation, "test": {k: float(v.mean()) for k, v in test.items()},
            "history_gain": float(delta.mean()),
            "batch_mean_gain_se": float(np.std(batch_gain, ddof=1) / np.sqrt(len(groups))),
            "transplant_loss": float((test["transplant"] - test["full"]).mean()),
            "confidence_gain": float((test["confidence"] - test["full"]).mean()),
            "statistical_gain": float((test["full_logistic"] - test["full"]).mean()),
            "mean_match_distance": float(p["donor_distances"].mean()), "n": len(y), "errors": int(y.sum()),
            "test_batches": len(groups),
            "finite_predictions": all(np.isfinite(values).all() for values in p.values())}


def run_seed(seed, out):
    torch.set_num_threads(1)
    state, checkpoint = load_checkpoint(seed)
    filename = P5M / "traces" / f"seed{seed}_directions.npz"
    historical = json.loads((P5M / "raw.json").read_text(encoding="utf-8"))
    record = next(r for r in historical["runs"] if r["seed"] == seed)
    if sha(filename) != record["artifacts"][str(filename)] or record["checkpoint"] != checkpoint:
        raise ValueError(f"Historical evidence mismatch for {seed}")
    with np.load(filename, allow_pickle=False) as arrays:
        directions = dict(arrays)
    result = {"seed": seed, "checkpoint": checkpoint, "direction_hash": sha(filename), "conditions": {}}
    for condition in CONDITIONS:
        data, checks = collect(seed, state, directions, condition)
        if not checks["batch_checks"] or checks["donor_application"] < .99:
            raise ValueError(f"Invalid trace for {seed} {condition}: {checks}")
        train, _, _ = partitions(data["batches"])
        x = data["x"][train]
        mu = x.mean(axis=(0, 1), dtype=np.float64)
        scale = np.maximum(.001, x.std(axis=(0, 1), dtype=np.float64))
        x = torch.from_numpy(((x - mu) / scale).astype(np.float32))
        y = torch.from_numpy(data["y"][train])
        weights = {arm: fit(arm, seed, x, y).state_dict() for arm in MODELS}
        p = predictions(data, weights, seed)
        prefix = Path(out) / f"{seed}_{condition}"
        data_path, weights_path, pred_path = (prefix.with_suffix(s) for s in (".npz", ".pt", ".pred.npz"))
        np.savez_compressed(data_path, **data)
        torch.save(weights, weights_path)
        np.savez_compressed(pred_path, **p)
        result["conditions"][condition] = {**checks, "metrics": measure(p),
                                           "artifacts": {str(f): sha(f) for f in (data_path, weights_path, pred_path)}}
        print(f"Seed {seed} {condition} forecast complete", flush=True)
    return result
