"""Test active reconstruction of the live carrier after partial erasure."""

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
from tools.provenance import record
from trackc_swap.learned_control import normalize
from trackc_swap.monitor_forecast import SEEDS, sha

OUT = Path("p5t_restore/discovery")
ARMS = ("INTACT", "ERASE", "RIDGE", "ACTIVE")
COST = .02
SOURCES = ("../docs/P5T_STATE_MAINTENANCE_PROTOCOL.md", "run_p5t_restore.py", "test_p5t_restore.py",
           str(streaming.P5R), str(shared.P5P), "p5m_bridge/discovery/raw.json")


def masks(rng, n):
    order = np.argsort(rng.random((n, 24)), axis=1)
    keep = np.ones((n, 24), dtype=bool)
    np.put_along_axis(keep, order[:, :12], False, axis=1)
    return keep


def encode(damaged, keep):
    return np.column_stack((damaged, keep)).astype(np.float32)


def net():
    return nn.Sequential(nn.Linear(48, 48), nn.Tanh(), nn.Linear(48, 24), nn.Tanh())


@torch.no_grad()
def clean_training_states(raw, model, stats):
    x = normalize(shared.original_slots(raw), *stats)
    h = x.new_zeros((len(x), 24))
    for i in range(6):
        h = model.cell(x[:, i], h)
    return h.numpy()


def train(seed, h):
    y = np.tile(h, (4, 1))
    r = np.random.default_rng(seed + 80420)
    keep = masks(r, len(y))
    x = encode(y * keep, keep)
    ridge_input = np.column_stack((x, np.ones(len(x)))).astype(np.float64)
    ridge = np.empty((49, 24))
    penalty = np.diag(np.r_[np.full(48, .001), 0.])
    for k in range(24):
        missing = ~keep[:, k]
        xx, yy = ridge_input[missing], y[missing, k]
        ridge[:, k] = np.linalg.solve(xx.T @ xx / len(xx) + penalty, xx.T @ yy / len(xx))
    torch.manual_seed(seed + 80430)
    model = net()
    opt = torch.optim.AdamW(model.parameters(), lr=.003, weight_decay=.01)
    xx, yy, missing = torch.from_numpy(x), torch.from_numpy(y), torch.from_numpy(~keep)
    for _ in range(12):
        for ids in torch.randperm(len(x)).split(256):
            loss = ((model(xx[ids]) - yy[ids]) ** 2)[missing[ids]].mean()
            opt.zero_grad()
            loss.backward()
            opt.step()
    return model.eval(), ridge


@torch.no_grad()
def restore(arm, damaged, keep, model, ridge):
    if arm == "ERASE":
        return damaged.copy()
    x = encode(damaged, keep)
    if arm == "RIDGE":
        estimate = np.clip(np.column_stack((x, np.ones(len(x)))) @ ridge, -1, 1)
    else:
        estimate = model(torch.from_numpy(x)).numpy()
    return np.where(keep, damaged, estimate).astype(np.float32)


def simulated_batch(seed, state, d, model, stats, params, arm, restorer, ridge, b):
    keep = masks(np.random.default_rng(np.random.SeedSequence([seed, 80400 + b, 804])), streaming.CFG.n_envs)
    base = streaming.Carrier
    before = np.full_like(keep, np.nan, dtype=np.float32)
    after = np.full_like(before, np.nan)
    when = np.full(len(keep), -1, dtype=np.int16)

    class DamageCarrier(base):
        def __init__(self, n, controller, normalizer, route, readout):
            super().__init__(n, controller, normalizer, "CARRY", readout)
            self.group = 0

        @torch.no_grad()
        def observe(self, ids, slot, samples):
            repair = ids[slot == 8]
            if len(repair):
                prior = self.h[repair].numpy().copy()
                damaged = prior * keep[repair]
                replacement = prior if arm == "INTACT" else restore(arm, damaged, keep[repair], restorer, ridge)
                # The restorer only receives the damaged state and mask. The
                # pre-damage state is written separately to audit telemetry.
                before[repair], after[repair] = prior, replacement
                when[repair] = self.group
                self.h[repair] = torch.from_numpy(replacement)
                self.group += 1
            super().observe(ids, slot, samples)

    streaming.Carrier = DamageCarrier
    try:
        trace, audit = streaming.batch_trace(seed, state, d, model, stats, params, "CARRY", 100 + b)
    finally:
        streaming.Carrier = base
    valid = (audit[0] and np.isfinite(before).all() and np.isfinite(after).all()
             and np.array_equal(before[keep], after[keep]))
    return {**trace, "before": before, "after": after, "keep": keep, "restore_group": when}, (bool(valid), *audit[1:])


def metrics(arm, trace):
    payoff = trace["payoff"].sum(axis=1)
    net_payoff = payoff - (COST if arm in ("RIDGE", "ACTIVE") else 0.)
    missing = ~trace["keep"]
    return {"gross": float(payoff.mean()), "net": float(net_payoff.mean()),
            "mse_erased": float(((trace["before"] - trace["after"]) ** 2)[missing].mean()),
            "repair": float(trace["choice"].mean()),
            "accept_clear": float((trace["risk"][trace["clear"]] < .2).mean()),
            "batch_net": [float(net_payoff[trace["batch"] == b].mean()) for b in np.unique(trace["batch"])]}


def run_seed(seed, out):
    torch.set_num_threads(1)
    state, d, model, stats, params, meta = streaming.load(seed)
    raw = json.loads(streaming.P5R.read_text(encoding="utf-8"))
    train_item = next(r for r in raw["runs"] if r["seed"] == seed)["train"]
    with np.load(train_item["path"], allow_pickle=False) as z:
        h = clean_training_states(z["trace"], model, stats)
    restorer, ridge = train(seed, h)
    fitted = Path(out) / f"{seed}_restorer.pt"
    torch.save({"neural": restorer.state_dict(), "ridge": torch.from_numpy(ridge)}, fitted)
    result = {"seed": seed, "source": meta, "trained": {"path": str(fitted), "sha256": sha(fitted)}, "arms": {}}
    for arm in ARMS:
        parts, audits = zip(*(simulated_batch(seed, state, d, model, stats, params, arm, restorer, ridge, b)
                             for b in range(16)))
        z = {k: np.concatenate([v[k] for v in parts]) for k in parts[0]}
        path = Path(out) / f"{seed}_{arm}.npz"
        np.savez_compressed(path, **z)
        donor = sum(c[2] for c in audits) / max(1, sum(c[1] for c in audits))
        result["arms"][arm] = {"path": str(path), "sha256": sha(path), "metrics": metrics(arm, z),
                               "valid": all(c[0] for c in audits) and donor >= .99, "donor_application": donor}
    print(f"Completed active-restoration comparison on seed {seed}", flush=True)
    return result


def score(runs):
    rows = []
    for r in runs:
        a = {k: v["metrics"] for k, v in r["arms"].items()}
        benefit = np.asarray(a["ACTIVE"]["batch_net"]) - a["ERASE"]["batch_net"]
        rows.append({"seed": r["seed"], "damage": a["INTACT"]["net"] - a["ERASE"]["net"],
                     "recovery": float(benefit.mean()), "se": float(benefit.std(ddof=1) / 4),
                     "over_ridge": a["ACTIVE"]["net"] - a["RIDGE"]["net"],
                     "active_mse": a["ACTIVE"]["mse_erased"], "ridge_mse": a["RIDGE"]["mse_erased"],
                     "erase_mse": a["ERASE"]["mse_erased"]})
    room = sum(r["damage"] >= .02 for r in rows)
    both = sum(min(r["damage"], r["recovery"]) >= .02 for r in rows)
    if tuple(r["seed"] for r in runs) != SEEDS:
        label = "INCOMPLETE"
    elif not all(a["valid"] for r in runs for a in r["arms"].values()):
        label = "UNDETERMINED"
    elif both >= 6:
        label = "PAID_RESTORATION_DISCOVERY"
    elif room >= 6:
        label = "DAMAGE_WITHOUT_CREDITED_RESTORATION"
    else:
        label = "NO_RESTORATION_ROOM"
    return {"label": label, "room": room, "joint": both, "rows": rows}


def report(sc):
    lines = ["# P5t active restoration of erased evidence", "", f"**{sc['label']}**.", "",
             f"Damage room {sc['room']}/{len(sc['rows'])}. Joint recovery {sc['joint']}/{len(sc['rows'])}.", "",
             "| Seed | Damage loss | Net active recovery | Paired SE | Net vs ridge | Active MSE | Ridge MSE | Erasure MSE |",
             "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for r in sc["rows"]:
        lines.append(f"| {r['seed']} | {r['damage']:+.4f} | {r['recovery']:+.4f} | {r['se']:.4f} | "
                     f"{r['over_ridge']:+.4f} | {r['active_mse']:.5f} | {r['ridge_mse']:.5f} | {r['erase_mse']:.5f} |")
    if sc["rows"]:
        lines.extend(("", f"Median active net recovery {median(r['recovery'] for r in sc['rows']):+.5f}."))
    return "\n".join(lines) + "\n"


def write(raw):
    for name, content in (("raw.json", json.dumps(raw, indent=2) + "\n"),
                          ("REPORT.md", report(score(raw["runs"])))):
        path = OUT / name
        tmp = path.with_suffix(".tmp")
        tmp.write_bytes(content.encode())
        tmp.replace(path)


def verify():
    torch.set_num_threads(1)
    raw = json.loads((OUT / "raw.json").read_text(encoding="utf-8"))
    if any(sha(k) != h for k, h in (raw["sources"] | raw["provenance"]["modules_sha256"]).items()):
        raise ValueError("Source hash mismatch")
    n = 0
    for r in raw["runs"]:
        _, _, _, _, _, meta = streaming.load(r["seed"])
        if meta != r["source"] or sha(r["trained"]["path"]) != r["trained"]["sha256"]:
            raise ValueError("Source weights mismatch")
        fitted = torch.load(r["trained"]["path"], map_location="cpu", weights_only=True)
        model = net().eval()
        model.load_state_dict(fitted["neural"])
        ridge = fitted["ridge"].numpy()
        keep_reference = None
        for arm, a in r["arms"].items():
            if sha(a["path"]) != a["sha256"]:
                raise ValueError("Artifact hash mismatch")
            with np.load(a["path"], allow_pickle=False) as tr:
                h, keep, z = tr["before"], tr["keep"], tr["after"]
                if keep_reference is None:
                    keep_reference = keep.copy()
                if not np.array_equal(keep_reference, keep) or not np.array_equal(h[keep], z[keep]):
                    raise ValueError("Mask parity or preserved coordinate check failed")
                groups = tr["batch"] * 128 + tr["restore_group"]
                expected = h.copy()
                if arm != "INTACT":
                    for group in np.unique(groups):
                        on = groups == group
                        expected[on] = restore(arm, h[on] * keep[on], keep[on], model, ridge)
                if not np.array_equal(expected, z) or metrics(arm, tr) != a["metrics"]:
                    raise ValueError("Restoration or metrics replay mismatch")
            n += 1
    if (OUT / "REPORT.md").read_bytes() != report(score(raw["runs"])).encode():
        raise ValueError("Report replay mismatch")
    print(json.dumps({"arms_replayed": n, "mask_parity": True, "restoration_and_report_exact": True}, indent=2))


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument("--verify", action="store_true")
    if parser.parse_args().verify:
        verify()
        return
    provenance = record("run_p5t_restore")
    if not provenance["tracked_tree_clean"]:
        raise SystemExit("Commit design before collection")
    OUT.mkdir(parents=True, exist_ok=False)
    (OUT / "artifacts").mkdir()
    raw = {"provenance": provenance, "sources": {p: sha(p) for p in SOURCES}, "runs": []}
    write(raw)
    start = time.perf_counter()
    with ProcessPoolExecutor(max_workers=4, mp_context=multiprocessing.get_context("spawn")) as pool:
        for future in as_completed([pool.submit(run_seed, s, str(OUT / "artifacts")) for s in SEEDS]):
            raw["runs"].append(future.result())
            raw["runs"].sort(key=lambda r: r["seed"])
            raw["wall_seconds"] = time.perf_counter() - start
            write(raw)
    print(score(raw["runs"])["label"], flush=True)


if __name__ == "__main__":
    main()
