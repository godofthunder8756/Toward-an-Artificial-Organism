"""Two live consumers of a frozen repair state and intact-state swaps."""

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
from tools.provenance import record
from trackc_swap.env import A_REP0, A_REP1, A_STAY, WorldConfig
from trackc_swap.forecast_control import ControlWorld
from trackc_swap.learned_control import ActionValue, normalize
from trackc_swap.monitor_bridge import Config, state_digest
from trackc_swap.monitor_forecast import SEEDS, sha
from trackc_swap.repair_cause import make_runner
from trackc_swap.train import TrainConfig

OUT = Path("p5r_consumers/discovery")
ARMS = ("SHARED", "SWAP_REPAIR", "SWAP_REPORT", "SUFFIX", "LINEAR")
SOURCES = ("../docs/P5R_LIVE_CONSUMERS_PROTOCOL.md", "run_p5r_consumers.py", "test_p5r_consumers.py",
           str(shared.P5P), "p5m_bridge/discovery/raw.json", "bridge_inputs/p0d/historical_provenance.json")
CFG = Config()


def matched_donors(local, library, fractions):
    """Select among eight nearest complete suffixes, without reading outcomes."""
    dist = np.sum((local[:, None, :] - library[None, :, :]) ** 2, axis=2)
    near = np.argsort(dist, axis=1, kind="stable")[:, :8]
    rows = np.arange(len(local))
    chosen = near[rows, (fractions * 8).astype(int)]
    return chosen, np.sqrt(dist[rows, chosen])


class ConsumerWorld(ControlWorld):
    def reset(self):
        obs = super().reset()
        self.gate_on = False
        self.candidate = np.zeros(self.n, dtype=np.int64)
        self.accept = np.zeros(self.n, dtype=bool)
        self.gate_seen = np.zeros(self.n, dtype=np.int8)
        return obs

    def step(self, action):
        eligible = self.probe[self.t] & self.active & ~self.unclear & (self.original_slots[self.t] == 11)
        if self.gate_on and eligible.any():
            action = action.copy()
            action[eligible] = np.where(self.accept[eligible], self.candidate[eligible], A_STAY)
            self.gate_seen += eligible
        return super().step(action)


def use_gate(arm, h_full, h_suffix, raw, donor_h, action, params):
    local = raw[:, 6:].reshape(len(raw), 10)
    if arm == "LINEAR":
        x = np.column_stack((raw.reshape(len(raw), 40), action))
        return shared.predict(x, params["linear"])
    if arm == "SUFFIX":
        return shared.predict(np.column_stack((h_suffix, local, action)), params["suffix"])
    h = donor_h if arm == "SWAP_REPORT" else h_full
    return shared.predict(np.column_stack((h, local, action)), params["shared"])


@torch.no_grad()
def decisions(arm, raw, draws, models, stats, parents=None):
    full = shared.latent(models["FULL"], raw, stats)
    suffix = shared.latent(models["SUFFIX"], raw, stats)
    donor = full.copy()
    distance = np.zeros(len(raw))
    if parents is None:
        action = draws[:, 0] < .5
        return {"trace": raw, "h_full": full, "h_suffix": suffix, "donor": donor, "chosen": action,
                "risk": np.zeros(len(raw)), "shadow_repair": action, "shadow_risk": np.zeros(len(raw)),
                "distance": distance}
    library, params = parents
    normalized = normalize(shared.original_slots(raw), *stats).numpy()
    local = normalized[:, 7:9, :5].reshape(len(raw), 10)
    idx, distance = matched_donors(local, library["local"], draws[:, 1])
    donor = library["h_full"][idx]

    def advantage(state, learner):
        logits = learner.head(torch.as_tensor(state, dtype=torch.float32)).numpy()
        return logits[:, 1] - logits[:, 0]

    if arm == "LINEAR":
        a = models["LINEAR"](torch.from_numpy(normalized), torch.full((len(raw),), 9)).numpy()
        action = a[:, 1] > a[:, 0]
    elif arm == "SUFFIX":
        action = advantage(suffix, models["SUFFIX"]) > 0
    else:
        action = advantage(donor if arm == "SWAP_REPAIR" else full, models["FULL"]) > 0
    risk = use_gate(arm, full, suffix, raw, donor, action, params)
    return {"trace": raw, "h_full": full, "h_suffix": suffix, "donor": donor, "chosen": action,
            "risk": risk, "shadow_repair": advantage(donor, models["FULL"]) > 0,
            "shadow_risk": use_gate("SWAP_REPORT", full, suffix, raw, donor, action, params),
            "distance": distance}


def batch_trace(seed, state, d, models, stats, parents, arm, tag, batch):
    wc = WorldConfig(horizon=CFG.horizon, wear=CFG.body_wear)
    tc = TrainConfig(n_envs=CFG.n_envs, rollout=CFG.rollout)
    runner = make_runner(seed, wc, tc, CFG.pay, state, tag)
    w = ConsumerWorld(CFG.n_envs, wc, np.random.SeedSequence([seed, tag, 31]), pay=CFG.pay)
    runner.world = w
    runner.agent.wref = w
    runner.obs = torch.from_numpy(w.reset())
    runner.h = runner.agent.init_state(w.n)
    runner.base_on, runner.mode = True, None
    w.force = ("one_optional",)
    w.gate_on = parents is not None
    x = np.full((w.n, 8, 5), np.nan, dtype=np.float32)
    draws = np.random.default_rng(np.random.SeedSequence([seed, tag, 802])).random((w.n, 2))
    error, clear = np.full(w.n, -1), np.zeros(w.n, bool)
    done, decision_time = np.zeros(w.n, bool), np.full(w.n, -1, dtype=np.int16)
    saved = {}
    requested, applied = 0, 0
    before = state_digest(runner.agent)
    original_step, original_events = runner.agent.step, runner._events

    def events(nat, forced):
        nonlocal requested, applied
        over, donor, conflict = original_events(nat, forced)
        requested += int(nat.sum())
        applied += int((over & nat).sum())
        return over, donor, conflict

    def step(obs, h, over=None, donor=None, mask=None):
        logits, value, hidden = original_step(obs, h, over, donor, mask)
        slot = w.original_slots[w.t]
        active = w.probe[w.t] & w.active
        ids = np.flatnonzero(active & (slot <= 9))
        if len(ids):
            slots = slot[ids]
            columns = np.where(slots <= 6, slots - 1, slots - 2)
            raw = logits[ids]
            prob = torch.softmax(raw, -1).numpy()
            x[ids, columns] = np.column_stack((
                hidden[ids].numpy() @ d, (raw[:, A_REP1] - raw[:, A_REP0]).abs().numpy(),
                1 - prob[:, A_REP0] - prob[:, A_REP1], w.unclear[ids],
                np.full(len(ids), w.t / wc.horizon)))
            selected = ids[slots == 9]
            if len(selected):
                if not np.isfinite(x[selected]).all():
                    raise ValueError("A decision reached an incomplete history")
                result = decisions(arm, x[selected], draws[selected], models, stats, parents)
                for k, v in result.items():
                    if k not in saved:
                        saved[k] = np.empty((w.n, *v.shape[1:]), dtype=v.dtype)
                    saved[k][selected] = v
                w.recommend[selected] = result["chosen"]
                w.accept[selected] = result["risk"] < .2
                decision_time[selected] = w.t
        ids = np.flatnonzero(active & (slot == 11))
        if len(ids):
            candidate = (logits[ids, A_REP1] > logits[ids, A_REP0]).numpy().astype(int)
            w.candidate[ids] = np.where(candidate == 1, A_REP1, A_REP0)
            error[ids] = (candidate != w.target[w.t, ids])
            clear[ids] = ~w.unclear[ids]
            done[ids] = True
        return logits, value, hidden

    runner.agent.step, runner._events = step, events
    for _ in range(CFG.max_steps // CFG.rollout):
        runner.rollout(None, learn=False)
        if w.observed_window[:, -1].all():
            break
    expected = np.ones_like(w.observed_window)
    expected[:, 0] = ~w.recommend
    valid = (done.all() and (decision_time >= 0).all() and np.array_equal(w.observed_window, expected)
             and (w.decision_count == 1).all() and (w.n_repairs == 1 + w.recommend).all()
             and np.all(w.gate_seen == (clear if w.gate_on else 0))
             and np.all(w.return_window[~expected] == 0) and state_digest(runner.agent) == before
             and all(np.isfinite(v).all() for v in saved.values())
             and np.all(np.abs(saved["donor"]) <= 1 + 1e-6))
    return {**saved, "choice_time": decision_time, "draws": draws, "clear": clear, "error": error,
            "payoff": w.return_window, "observed": w.observed_window,
            "batch": np.full(w.n, batch)}, (bool(valid), requested, applied)


def join_batches(seed, state, d, models, stats, parents, arm, start, n):
    pieces, audits = zip(*(batch_trace(seed, state, d, models, stats, parents, arm, start + b, b)
                           for b in range(n)))
    trace = {k: np.concatenate([p[k] for p in pieces]) for k in pieces[0]}
    donor = sum(x[2] for x in audits) / max(1, sum(x[1] for x in audits))
    return trace, {"valid": all(x[0] for x in audits) and donor >= .99, "donor_application": donor}


def fit_readouts(cal, stats):
    raw, act = cal["trace"], cal["chosen"]
    local = raw[:, 6:].reshape(len(raw), 10)
    clear = cal["clear"]
    y = cal["error"][clear].astype(float)
    fitted = {name: shared.fit(x[clear].astype(float), y) for name, x in {
        "shared": np.column_stack((cal["h_full"], local, act)),
        "suffix": np.column_stack((cal["h_suffix"], local, act)),
        "linear": np.column_stack((raw.reshape(len(raw), 40), act)),
    }.items()}
    normalized = normalize(shared.original_slots(raw), *stats).numpy()
    library = {"local": normalized[:, 7:9, :5].reshape(len(raw), 10), "h_full": cal["h_full"]}
    return library, fitted


def measure(trace):
    clear = trace["clear"]
    return {"total": float(trace["payoff"].sum(axis=1).mean()), "slot11": float(trace["payoff"][:, 1].mean()),
            "repairs": float(trace["chosen"].mean()), "acceptance": float((trace["risk"][clear] < .2).mean()),
            "repair_change": float(np.mean(trace["chosen"] != trace["shadow_repair"])),
            "report_change": float(np.mean((trace["risk"][clear] < .2) != (trace["shadow_risk"][clear] < .2))),
            "match": float(np.median(trace["distance"])), "clear_n": int(clear.sum()),
            "batch_total": [float(trace["payoff"][trace["batch"] == b].sum(axis=1).mean())
                            for b in np.unique(trace["batch"])],
            "batch_slot11": [float(trace["payoff"][trace["batch"] == b, 1].mean())
                             for b in np.unique(trace["batch"])]}


def load(seed):
    state, dirs, models, stats, meta = shared.load(seed)
    p = json.loads(shared.P5P.read_text(encoding="utf-8"))
    item = next(r for r in p["runs"] if r["seed"] == seed)["weights"]
    weights = torch.load(item["path"], map_location="cpu", weights_only=True)
    models["LINEAR"] = ActionValue("LINEAR").eval()
    models["LINEAR"].load_state_dict(weights["LINEAR"])
    return state, dirs["D"], models, stats, meta


def run_seed(seed, out):
    torch.set_num_threads(1)
    state, d, models, stats, meta = load(seed)
    cal, check = join_batches(seed, state, d, models, stats, None, "TRAIN", 80100, 24)
    parents = fit_readouts(cal, stats)
    path = Path(out) / f"{seed}_TRAIN.npz"
    np.savez_compressed(path, **cal, **{f"{k}_{i}": v for k, p in parents[1].items() for i, v in enumerate(p)})
    result = {"seed": seed, "source": meta, "train": {**check, "path": str(path), "sha256": sha(path)}, "arms": {}}
    for arm in ARMS:
        trace, check = join_batches(seed, state, d, models, stats, parents, arm, 80200, 16)
        path = Path(out) / f"{seed}_{arm}.npz"
        np.savez_compressed(path, **trace)
        result["arms"][arm] = {**check, "path": str(path), "sha256": sha(path), "metrics": measure(trace)}
    print(f"Completed both consumers on seed {seed}", flush=True)
    return result


def score(runs):
    rows = []
    for r in runs:
        a = {k: v["metrics"] for k, v in r["arms"].items()}
        c = a["SHARED"]
        gains = {k: c["total"] - a[k]["total"] for k in ARMS[1:]}
        report_gain = c["slot11"] - a["SWAP_REPORT"]["slot11"]
        repair_se = np.std(np.asarray(c["batch_total"]) - a["SWAP_REPAIR"]["batch_total"], ddof=1) / 4
        report_se = np.std(np.asarray(c["batch_slot11"]) - a["SWAP_REPORT"]["batch_slot11"], ddof=1) / 4
        use = min(c["repair_change"], c["report_change"]) >= .025
        both = use and min(gains["SWAP_REPAIR"], report_gain) >= .005
        rows.append({"seed": r["seed"], "use": use, "joint": both, "total_gains": gains,
                     "report_gain": report_gain, "repair_se": float(repair_se), "report_se": float(report_se),
                     "repair_change": c["repair_change"], "report_change": c["report_change"]})
    uses, joints = sum(r["use"] for r in rows), sum(r["joint"] for r in rows)
    valid = all(r["train"]["valid"] and all(a["valid"] for a in r["arms"].values()) for r in runs)
    if tuple(r["seed"] for r in runs) != SEEDS:
        label = "INCOMPLETE"
    elif not valid:
        label = "UNDETERMINED"
    elif joints >= 6:
        label = "USEFUL_DUAL_ACCESS_DISCOVERY"
    elif uses >= 6:
        label = "TWO_LIVE_READOUTS_WITHOUT_JOINT_VALUE"
    else:
        label = "NOT_DEMONSTRATED"
    return {"label": label, "uses": uses, "joints": joints, "rows": rows}


def report(sc):
    lines = ["# P5r intact-state intervention at two live decisions", "", f"**{sc['label']}**.", "",
             f"Dual use {sc['uses']}/{len(sc['rows'])}. Joint value {sc['joints']}/{len(sc['rows'])}.", "",
             "| Seed | Repair choice change | Report change on clear trials | Repair swap payoff loss | Slot 11 report swap payoff loss | vs suffix | vs linear |",
             "| --- | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for r in sc["rows"]:
        g = r["total_gains"]
        lines.append(f"| {r['seed']} | {r['repair_change']:.4f} | {r['report_change']:.4f} | "
                     f"{g['SWAP_REPAIR']:+.4f} | {r['report_gain']:+.4f} | {g['SUFFIX']:+.4f} | {g['LINEAR']:+.4f} |")
    return "\n".join(lines) + "\n"


def write(raw):
    sc = score(raw["runs"])
    for name, content in (("raw.json", json.dumps(raw, indent=2) + "\n"), ("REPORT.md", report(sc))):
        path = OUT / name
        temp = path.with_suffix(".tmp")
        temp.write_bytes(content.encode())
        temp.replace(path)


def verify():
    torch.set_num_threads(1)
    raw = json.loads((OUT / "raw.json").read_text(encoding="utf-8"))
    if any(sha(p) != h for p, h in (raw["sources"] | raw["provenance"]["modules_sha256"]).items()):
        raise ValueError("Source hash mismatch")
    n = 0
    for run in raw["runs"]:
        _, _, models, stats, meta = load(run["seed"])
        if meta != run["source"] or sha(run["train"]["path"]) != run["train"]["sha256"]:
            raise ValueError("Source or training artifact mismatch")
        with np.load(run["train"]["path"], allow_pickle=False) as z:
            x = normalize(shared.original_slots(z["trace"]), *stats).numpy()
            library = {"local": x[:, 7:9, :5].reshape(len(x), -1), "h_full": z["h_full"]}
            parents = (library, {k: tuple(z[f"{k}_{i}"] for i in range(4)) for k in ("shared", "suffix", "linear")})
        for arm, item in run["arms"].items():
            if sha(item["path"]) != item["sha256"]:
                raise ValueError("Test artifact mismatch")
            with np.load(item["path"], allow_pickle=False) as z:
                for b in np.unique(z["batch"]):
                    for t in np.unique(z["choice_time"][z["batch"] == b]):
                        on = (z["batch"] == b) & (z["choice_time"] == t)
                        replay = decisions(arm, z["trace"][on], z["draws"][on], models, stats, parents)
                        if not all(np.array_equal(v, z[k][on]) for k, v in replay.items()):
                            raise ValueError(f"Decision replay mismatch for {run['seed']} {arm}")
                if measure(z) != item["metrics"]:
                    raise ValueError("Metric replay mismatch")
            n += 1
    if (OUT / "REPORT.md").read_bytes() != report(score(raw["runs"])).encode():
        raise ValueError("Report replay mismatch")
    print(json.dumps({"arms_replayed": n, "decisions_and_report_exact": True}, indent=2))


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument("--verify", action="store_true")
    if parser.parse_args().verify:
        verify()
        return
    prov = record("run_p5r_consumers")
    if not prov["tracked_tree_clean"]:
        raise SystemExit("Commit design before collection")
    OUT.mkdir(parents=True, exist_ok=False)
    (OUT / "artifacts").mkdir()
    raw = {"provenance": prov, "sources": {f: sha(f) for f in SOURCES}, "runs": []}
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
