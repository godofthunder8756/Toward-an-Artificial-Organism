"""Train one retained scalar to make later integrity measurements useful."""

import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
import json
import multiprocessing
from pathlib import Path
from statistics import median

import numpy as np
import torch
from torch import nn
from torch.nn import functional as F

import run_p6x_paid_maintenance_memory as memory
from tools.provenance import record
from trackc_swap.calibdisc import auc
from trackc_swap.monitor_forecast import SEEDS, sha

ledger, online, dual = memory.ledger, memory.online, memory.dual
OUT = Path("p6y_acquired_maintenance_memory/audit")
SOURCE = memory.OUT / "raw.json"
SOURCES = ("../docs/P6Y_ACQUIRED_MAINTENANCE_MEMORY_PROTOCOL.md", "run_p6y_acquired_maintenance_memory.py",
           "test_p6y_acquired_maintenance_memory.py", str(SOURCE), *memory.SOURCES)
MODES = ("FIXED", "ACTION_ONLY", "ACQUIRED", "RAW")
DETAIL = (*MODES, "ACQUIRED_SWAP", "ACQUIRED_HALT", "FIXED_HALT")


class CodeReader(nn.Module):
    def __init__(self, mode):
        super().__init__()
        self.mode = mode
        self.encoder = nn.Sequential(nn.Linear(12, 16), nn.Tanh(), nn.Linear(16, 1))
        self.reader = nn.Sequential(nn.Linear(4, 16), nn.Tanh(), nn.Linear(16, 1))

    def store(self, early):
        if self.mode == "RAW":
            return early.new_zeros((len(early), 1))
        if self.mode == "FIXED":
            return .55 * (early[:, :3].argmax(dim=1, keepdim=True) - 1).float()
        if self.mode == "ACTION_ONLY":
            early = torch.cat((early[:, :3], torch.zeros_like(early[:, 3:])), dim=1)
        return .55 * torch.tanh(self.encoder(early))

    def assess(self, residual, stored, fresh):
        return self.reader(torch.column_stack((residual, stored, fresh))).flatten()


def acquire(seed, t):
    early, residual, fresh, kind = (torch.from_numpy(t[k]) for k in ("early", "residual", "fresh", "fault"))
    found = {}
    for mode in MODES:
        torch.manual_seed(seed + 85_370)
        net = CodeReader(mode)
        opt = torch.optim.AdamW(net.parameters(), lr=.003)
        batch = torch.Generator().manual_seed(seed + 85_371)
        noise = torch.Generator().manual_seed(seed + 85_372)
        for _ in range(24):
            for j in torch.randperm(len(early), generator=batch).split(192):
                jitter = torch.randn((len(j), 1), generator=noise) * .04
                code = net.store(early[j])
                out = net.assess(residual[j], code if mode == "RAW" else code + jitter, fresh[j])
                loss = F.binary_cross_entropy_with_logits(out, (kind[j] != 0).float())
                opt.zero_grad()
                loss.backward()
                opt.step()
        found[mode] = net.eval()
    return found


def sample(seed, tape, cfg):
    trials = [ledger.uncertainty.sample(seed, tape, cfg, 33_700 + j * 5) for j in range(8)]
    return {"early": np.concatenate([np.column_stack((t["x"][:, 9:12], t["x"][:, :9])) for t in trials]).astype(np.float32),
            "residual": np.concatenate([t["residual"] for t in trials]).astype(np.float32),
            "fresh": np.concatenate([t["x"][:, 12] for t in trials]).astype(np.float32),
            "fault": np.concatenate([t["fault"] for t in trials])}


def reconstruct(seed, tape, cfg, shifted):
    args, axes, _, policy, _, _ = cfg
    stream = 33_500 if shifted else 33_400
    state = dual.prepare(seed, tape, args, axes, stream, shifted)
    action = dual.apply_policy(state, policy)
    noise = np.empty(len(action), dtype=np.float32)
    for b in np.unique(tape["batch"]):
        j = np.flatnonzero(tape["batch"] == b)
        rng = np.random.default_rng(np.random.SeedSequence([seed, int(b), stream, 85361]))
        noise[j] = rng.normal(0., .04, len(j))
    valid = (np.array_equal(action, tape["action"])
             and np.array_equal(memory.decode(.55 * (action - 1), noise, False), tape["decoded"]))
    early = np.column_stack((np.eye(3)[action], state["evidence"], state["hint"])).astype(np.float32)
    return early, noise[:, None], bool(valid)


@torch.no_grad()
def assess(seed, tape, cfg, models, shifted):
    x, jitter, valid = reconstruct(seed, tape, cfg, shifted)
    early, noise = torch.from_numpy(x), torch.from_numpy(jitter)
    residual = torch.from_numpy(tape["residual"])
    fresh = torch.from_numpy(tape["remeasured"].astype(np.float32))
    kind = tape["fault"]
    actual = {a: m.store(early) for a, m in models.items()}
    causal = 2 * tape["action"] + tape["remeasured"]
    partner = ledger.uncertainty.swap(seed, tape["batch"], causal)
    valid &= np.array_equal(causal, causal[partner])
    choices = {a: (m, actual[a] if a == "RAW" else actual[a] + noise) for a, m in models.items()}
    choices |= {"ACQUIRED_SWAP": (models["ACQUIRED"], actual["ACQUIRED"][partner] + noise),
                "ACQUIRED_HALT": (models["ACQUIRED"], actual["ACQUIRED"] + noise / memory.DECAY),
                "FIXED_HALT": (models["FIXED"], actual["FIXED"] + noise / memory.DECAY)}
    readings = {a: m.assess(residual, code, fresh).sigmoid().numpy() for a, (m, code) in choices.items()}
    scores = {a: {"brier": float(np.square(r - (kind != 0)).mean()),
                  "auc": [auc(r[kind == k], r[kind == 0]) for k in (1, 2)]} for a, r in readings.items()}
    value = scores["ACQUIRED"]["brier"]
    gain = min(scores[k]["brier"] - value for k in ("FIXED", "ACTION_ONLY"))
    swap = scores["ACQUIRED_SWAP"]["brier"] - value
    result = {"valid": bool(valid), "gate": bool(gain >= .003 and swap >= .002), "gain": float(gain),
              "swap": float(swap), "scores": scores, "query": float(((tape["answer"] > .5) != tape["target"]).mean()),
              "payoff": float(tape["payoff"].sum(axis=1).mean())}
    return result, readings | {f"{k}_code": v.numpy() for k, v in actual.items()}


def source_rows():
    rows = json.loads(SOURCE.read_text(encoding="utf-8"))["runs"]
    if tuple(r["seed"] for r in rows) != SEEDS or not all(r["valid"] for r in rows):
        raise ValueError("P6x archive incomplete")
    return list(zip(rows, memory.source_rows(), strict=True))


def job(row, directory=None):
    torch.set_num_threads(1)
    world, source = row
    seed = world["seed"]
    cfg, lineage = online.references(source)
    if lineage != world["lineage"]:
        raise ValueError("Maintenance carrier lineage differs")
    read = online.scheduled.live.live.continued.read_file
    train = read(source[1][0]["traces"]["HEALTHY"])
    acquired = acquire(seed, sample(seed, train, cfg))
    found, archive = {}, {}
    for c, shifted in (("MATCHED", False), ("SHIFTED", True)):
        tape = read(world["traces"][f"{c}_ACTIVE"])
        found[c], log = assess(seed, tape, cfg, acquired, shifted)
        archive.update({f"{c}_{k}": v for k, v in log.items()})
    output = {"seed": seed, "valid": all(x["valid"] for x in found.values()), "lineage": lineage, "result": found}
    if directory is not None:
        output["archive"] = online.scheduled.live.live.continued.save_file(directory, seed, "acquired", archive)
        print(f"{seed}: exact record {output['valid']}, shifted coding value {found['SHIFTED']['gate']}", flush=True)
    return output, archive


def report(runs):
    n = len(runs)
    valid = tuple(r["seed"] for r in runs) == SEEDS and all(r["valid"] for r in runs)
    lines = ["# P6y acquired maintenance memory", "", f"Complete and valid {valid}.", ""]
    for c in ("MATCHED", "SHIFTED"):
        rs = [x["result"][c] for x in runs]
        lines += [f"## {c}", "", f"Acquired code gate {sum(r['gate'] for r in rs)}/{n}.",
                  "", "| Reader | Brier | Overwrite / erasure AUROC |", "| --- | ---: | ---: |"]
        for a in DETAIL:
            score = [r["scores"][a] for r in rs]
            au = " / ".join(f"{median(v['auc'][j] for v in score):.4f}" for j in (0, 1))
            lines.append(f"| {a} | {median(v['brier'] for v in score):.5f} | {au} |")
        lines.extend(("", *(f"{k} {median(r[k] for r in rs):+.5f}." for k in ("gain", "swap")), ""))
    return "\n".join(lines)


def verify():
    raw = json.loads((OUT / "raw.json").read_text(encoding="utf-8"))
    if any(sha(p) != h for p, h in (raw["sources"] | raw["provenance"]["modules_sha256"]).items()):
        raise ValueError("Source hash mismatch")
    for source, row in zip(source_rows(), raw["runs"], strict=True):
        r, data = job(source)
        previous = online.scheduled.live.live.continued.read_file(row["archive"])
        if r != {k: v for k, v in row.items() if k != "archive"} or any(
                not np.array_equal(v, previous[k]) for k, v in data.items()):
            raise ValueError("Acquired code or matched readouts differ")
    if (OUT / "REPORT.md").read_text(encoding="utf-8") != report(raw["runs"]):
        raise ValueError("Report differs")
    print("Replayed acquired encodings, live input reconstruction, and paired readout swaps")


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument("--verify", action="store_true")
    if parser.parse_args().verify:
        verify()
        return
    provenance = record("run_p6y_acquired_maintenance_memory")
    if not provenance["tracked_tree_clean"]:
        raise SystemExit("Commit the memory design before scoring the held-out test")
    directory = OUT / "artifacts"
    directory.mkdir(parents=True, exist_ok=False)
    raw = {"provenance": provenance, "sources": {p: sha(p) for p in SOURCES}, "runs": []}
    with ProcessPoolExecutor(max_workers=4, mp_context=multiprocessing.get_context("spawn")) as pool:
        for f in as_completed(pool.submit(job, row, str(directory)) for row in source_rows()):
            raw["runs"].append(f.result()[0])
    raw["runs"].sort(key=lambda r: r["seed"])
    (OUT / "raw.json").write_bytes((json.dumps(raw, indent=2) + "\n").encode())
    (OUT / "REPORT.md").write_bytes(report(raw["runs"]).encode())
    print(report(raw["runs"]))


if __name__ == "__main__":
    main()
