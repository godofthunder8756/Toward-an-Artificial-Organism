"""Deploy both decisions without reconstructing state from the stored prefix."""

import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
import json
import multiprocessing
from pathlib import Path
from statistics import median
import time

import numpy as np
import torch

import run_p5q_shared as shared
import run_p5r_consumers as live
from tools.provenance import record
from trackc_swap.env import A_REP0, A_REP1, WorldConfig
from trackc_swap.monitor_bridge import Config, state_digest
from trackc_swap.monitor_forecast import SEEDS, sha
from trackc_swap.repair_cause import make_runner
from trackc_swap.train import TrainConfig

OUT = Path("p5s_streaming/discovery")
P5R = live.OUT / "raw.json"
ARMS = ("CARRY", "RESET", "SKIP")
CFG = Config()
SOURCES = ("../docs/P5S_STREAMING_PROTOCOL.md", "run_p5s_streaming.py", "test_p5s_streaming.py",
           str(P5R), str(shared.P5P), "p5m_bridge/discovery/raw.json")


def repair_advance(cell, h, mode):
    if mode == "SKIP":
        return h
    token = h.new_zeros((len(h), 7))
    token[:, 6] = 1.
    return cell(token, torch.zeros_like(h) if mode == "RESET" else h)


class Carrier:
    """The live controller retains its current state and two recent probes."""

    def __init__(self, n, model, stats, route, params):
        self.model, self.stats, self.route, self.params = model, stats, route, params
        self.h = torch.zeros(n, 24)
        self.shadow = torch.zeros_like(self.h)
        self.local = np.zeros((n, 2, 5), dtype=np.float32)

    @torch.no_grad()
    def observe(self, ids, slot, samples):
        repair = ids[slot == 8]
        self.h[repair] = repair_advance(self.model.cell, self.h[repair], self.route)
        self.shadow[repair] = repair_advance(self.model.cell, self.shadow[repair], "RESET")
        mu, scale = self.stats
        active = torch.zeros(len(ids), 7)
        active[:, :5] = torch.from_numpy(((samples - mu) / scale).astype(np.float32))
        active[:, 5] = 1.
        self.h[ids] = self.model.cell(active, self.h[ids])
        post = slot >= 8
        later = ids[post]
        self.local[later, slot[post] - 8] = samples[post]
        self.shadow[later] = self.model.cell(active[post], self.shadow[later])

    @torch.no_grad()
    def read(self, ids):
        full_logits = self.model.head(self.h[ids]).numpy()
        reset_logits = self.model.head(self.shadow[ids]).numpy()
        repair = full_logits[:, 1] > full_logits[:, 0]
        shadow_repair = reset_logits[:, 1] > reset_logits[:, 0]
        context = self.local[ids].reshape(len(ids), 10)
        risk = shared.predict(np.column_stack((self.h[ids].numpy(), context, repair)), self.params)
        shadow_risk = shared.predict(np.column_stack((self.shadow[ids].numpy(), context, repair)), self.params)
        return repair, risk, shadow_repair, shadow_risk


def load(seed):
    state, d, models, stats, meta = live.load(seed)
    raw = json.loads(P5R.read_text(encoding="utf-8"))
    entry = next(r for r in raw["runs"] if r["seed"] == seed)
    train = entry["train"]
    if sha(train["path"]) != train["sha256"] or meta != entry["source"]:
        raise ValueError("P5r source mismatch")
    with np.load(train["path"], allow_pickle=False) as z:
        p = tuple(z[f"shared_{i}"] for i in range(4))
    return state, d, models["FULL"], stats, p, {**meta, "readout_sha256": train["sha256"]}


def batch_trace(seed, state, d, model, stats, params, arm, b):
    tag = 80300 + b
    wc = WorldConfig(horizon=CFG.horizon, wear=CFG.body_wear)
    tc = TrainConfig(n_envs=CFG.n_envs, rollout=CFG.rollout)
    runner = make_runner(seed, wc, tc, CFG.pay, state, tag)
    w = live.ConsumerWorld(CFG.n_envs, wc, np.random.SeedSequence([seed, tag, 31]), pay=CFG.pay)
    runner.world = w
    runner.agent.wref = w
    runner.obs = torch.from_numpy(w.reset())
    runner.h = runner.agent.init_state(w.n)
    runner.base_on, runner.mode = True, None
    w.force = ("one_optional",)
    w.gate_on = True
    carry = Carrier(w.n, model, stats, arm, params)
    raw_audit = np.full((w.n, 8, 5), np.nan, dtype=np.float32)
    when = np.full(w.n, -1, dtype=np.int16)
    risk = np.full(w.n, np.nan)
    shadow_risk = np.full(w.n, np.nan)
    shadow_repair = np.zeros(w.n, dtype=bool)
    clear = np.zeros(w.n, dtype=bool)
    requested, applied = 0, 0
    original_step, original_events = runner.agent.step, runner._events
    frozen = state_digest(runner.agent)

    def events(nat, forced):
        nonlocal requested, applied
        over, donor, conflict = original_events(nat, forced)
        requested += int(nat.sum())
        applied += int((over & nat).sum())
        return over, donor, conflict

    def step(obs, h, over=None, donor=None, mask=None):
        logits, value, hidden = original_step(obs, h, over, donor, mask)
        slots = w.original_slots[w.t]
        active = w.probe[w.t] & w.active
        ids = np.flatnonzero(active & (slots <= 9))
        if len(ids):
            raw = logits[ids]
            prob = torch.softmax(raw, -1).numpy()
            features = np.column_stack((
                hidden[ids].numpy() @ d, (raw[:, A_REP1] - raw[:, A_REP0]).abs().numpy(),
                1 - prob[:, A_REP0] - prob[:, A_REP1], w.unclear[ids],
                np.full(len(ids), w.t / wc.horizon))).astype(np.float32)
            ss = slots[ids]
            carry.observe(ids, ss, features)
            # Telemetry is written here and is not read by either live consumer.
            raw_audit[ids, np.where(ss <= 6, ss - 1, ss - 2)] = features
            chosen = ids[ss == 9]
            if len(chosen):
                w.recommend[chosen], risk[chosen], shadow_repair[chosen], shadow_risk[chosen] = carry.read(chosen)
                w.accept[chosen] = risk[chosen] < .2
                when[chosen] = w.t
        ids = np.flatnonzero(active & (slots == 11))
        if len(ids):
            w.candidate[ids] = np.where((logits[ids, A_REP1] > logits[ids, A_REP0]).numpy(), A_REP1, A_REP0)
            clear[ids] = ~w.unclear[ids]
        return logits, value, hidden

    runner.agent.step, runner._events = step, events
    for _ in range(CFG.max_steps // CFG.rollout):
        runner.rollout(None, learn=False)
        if w.observed_window[:, -1].all():
            break
    expected = np.ones_like(w.observed_window)
    expected[:, 0] = ~w.recommend
    valid = (np.array_equal(w.observed_window, expected) and (w.decision_count == 1).all()
             and (w.n_repairs == 1 + w.recommend).all() and (w.gate_seen == clear).all()
             and np.isfinite(risk).all() and np.isfinite(raw_audit).all()
             and (w.return_window[~expected] == 0).all() and state_digest(runner.agent) == frozen)
    return {"history_audit": raw_audit, "live_state": carry.h.numpy(), "when": when,
            "choice": w.recommend, "clear": clear, "risk": risk, "shadow_choice": shadow_repair,
            "shadow_risk": shadow_risk, "payoff": w.return_window, "batch": np.full(w.n, b)}, (
                bool(valid), requested, applied)


def measure(trace):
    clear = trace["clear"]
    payoff = trace["payoff"].sum(1)
    choice = trace["choice"]
    return {"total": float(payoff.mean()), "report_payoff": float(trace["payoff"][:, 1].mean()),
            "repair": float(choice.mean()), "accept": float((trace["risk"][clear] < .2).mean()),
            "repair_flip": float(np.mean(choice != trace["shadow_choice"])),
            "report_flip": float(np.mean((trace["risk"][clear] < .2) != (trace["shadow_risk"][clear] < .2))),
            "batch_payoffs": [float(payoff[trace["batch"] == b].mean()) for b in np.unique(trace["batch"])]}


@torch.no_grad()
def replay_check(trace, model, stats, params):
    x, batch, when = trace["history_audit"], trace["batch"], trace["when"]
    error = 0.
    changed = 0
    for b in np.unique(batch):
        for t in np.unique(when[batch == b]):
            on = (batch == b) & (when == t)
            h = shared.latent(model, x[on], stats)
            error = max(error, float(np.max(np.abs(h - trace["live_state"][on]))))
            v = model.head(torch.as_tensor(h, dtype=torch.float32)).numpy()
            choice = v[:, 1] > v[:, 0]
            risk = shared.predict(np.column_stack((h, x[on, 6:].reshape(len(h), 10), choice)), params)
            changed += int(np.sum(choice != trace["choice"][on]))
            changed += int(np.sum((risk < .2) != (trace["risk"][on] < .2)))
    return error, changed


def job(seed, path):
    torch.set_num_threads(1)
    state, d, model, stats, params, source = load(seed)
    result = {"seed": seed, "source": source, "arms": {}}
    for arm in ARMS:
        parts, checks = zip(*(batch_trace(seed, state, d, model, stats, params, arm, b) for b in range(12)))
        tr = {k: np.concatenate([x[k] for x in parts]) for k in parts[0]}
        donor = sum(x[2] for x in checks) / max(1, sum(x[1] for x in checks))
        f = Path(path) / f"{seed}_{arm}.npz"
        np.savez_compressed(f, **tr)
        out = {"valid": all(x[0] for x in checks) and donor >= .99, "donor_application": donor,
               "metrics": measure(tr), "path": str(f), "sha256": sha(f)}
        if arm == "CARRY":
            error, changed = replay_check(tr, model, stats, params)
            out["replay_max"], out["replay_changes"] = error, changed
            out["valid"] &= error <= 2e-6 and changed == 0
        result["arms"][arm] = out
    print(f"Completed live-carrier interventions on seed {seed}", flush=True)
    return result


def score(runs):
    valid = all(a["valid"] for r in runs for a in r["arms"].values())
    rows = []
    for r in runs:
        a = {k: v["metrics"] for k, v in r["arms"].items()}
        c = a["CARRY"]
        d = np.asarray(c["batch_payoffs"]) - a["RESET"]["batch_payoffs"]
        use = min(c["repair_flip"], c["report_flip"]) >= .025
        rows.append({"seed": r["seed"], "use": use, "value": bool(use and d.mean() >= .01),
                     "reset_gain": float(d.mean()), "se": float(d.std(ddof=1) / np.sqrt(len(d))),
                     "skip_gain": c["total"] - a["SKIP"]["total"],
                     "repair_flip": c["repair_flip"], "report_flip": c["report_flip"]})
    uses = sum(r["use"] for r in rows)
    values = sum(r["value"] for r in rows)
    if tuple(r["seed"] for r in runs) != SEEDS:
        label = "INCOMPLETE"
    elif not valid:
        label = "UNDETERMINED"
    elif values >= 6:
        label = "STREAMING_HISTORY_VALUE"
    elif uses >= 6:
        label = "STREAMING_HISTORY_USE_ONLY"
    else:
        label = "NOT_DEMONSTRATED"
    return {"label": label, "uses": uses, "values": values, "rows": rows}


def report(sc):
    lines = ["# P5s live recurrent carry", "", f"**{sc['label']}**.", "",
             f"Dual choice dependence {sc['uses']}/{len(sc['rows'])}. Joint value {sc['values']}/{len(sc['rows'])}.", "",
             "| Seed | Repair flip | Report flip | CARRY payoff gain vs RESET | Paired SE | Gain vs SKIP |",
             "| --- | ---: | ---: | ---: | ---: | ---: |"]
    for r in sc["rows"]:
        lines.append(f"| {r['seed']} | {r['repair_flip']:.4f} | {r['report_flip']:.4f} | "
                     f"{r['reset_gain']:+.4f} | {r['se']:.4f} | {r['skip_gain']:+.4f} |")
    if sc["rows"]:
        lines.extend(("", f"Median gain over RESET {median(r['reset_gain'] for r in sc['rows']):+.5f}."))
    return "\n".join(lines) + "\n"


def write(raw):
    for name, content in (("raw.json", json.dumps(raw, indent=2) + "\n"),
                          ("REPORT.md", report(score(raw["runs"])))):
        p = OUT / name
        t = p.with_suffix(".tmp")
        t.write_bytes(content.encode())
        t.replace(p)


def verify():
    torch.set_num_threads(1)
    raw = json.loads((OUT / "raw.json").read_text(encoding="utf-8"))
    if any(sha(k) != h for k, h in (raw["sources"] | raw["provenance"]["modules_sha256"]).items()):
        raise ValueError("Source hash mismatch")
    n = 0
    for r in raw["runs"]:
        _, _, model, stats, params, meta = load(r["seed"])
        if meta != r["source"]:
            raise ValueError("Historical source mismatch")
        for arm, a in r["arms"].items():
            if sha(a["path"]) != a["sha256"]:
                raise ValueError("Trace hash mismatch")
            with np.load(a["path"], allow_pickle=False) as tr:
                if measure(tr) != a["metrics"]:
                    raise ValueError("Metrics differ")
                if arm == "CARRY" and replay_check(tr, model, stats, params) != (a["replay_max"], a["replay_changes"]):
                    raise ValueError("Original replay differs")
            n += 1
    if (OUT / "REPORT.md").read_bytes() != report(score(raw["runs"])).encode():
        raise ValueError("Report differs")
    print(json.dumps({"arms_verified": n, "original_replay_and_report_exact": True}, indent=2))


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument("--verify", action="store_true")
    if parser.parse_args().verify:
        verify()
        return
    prov = record("run_p5s_streaming")
    if not prov["tracked_tree_clean"]:
        raise SystemExit("Commit study design before collection")
    OUT.mkdir(parents=True, exist_ok=False)
    (OUT / "artifacts").mkdir()
    raw = {"provenance": prov, "sources": {p: sha(p) for p in SOURCES}, "runs": []}
    write(raw)
    start = time.perf_counter()
    with ProcessPoolExecutor(max_workers=4, mp_context=multiprocessing.get_context("spawn")) as pool:
        for future in as_completed([pool.submit(job, s, str(OUT / "artifacts")) for s in SEEDS]):
            raw["runs"].append(future.result())
            raw["runs"].sort(key=lambda row: row["seed"])
            raw["wall_seconds"] = time.perf_counter() - start
            write(raw)
    print(score(raw["runs"])["label"], flush=True)


if __name__ == "__main__":
    main()
