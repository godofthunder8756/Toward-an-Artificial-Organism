"""A single optional repair after the frozen history forecast."""

import json
from pathlib import Path

import numpy as np
import torch

from .env import A_REP0, A_REP1, WorldConfig
from .monitor_bridge import BridgeWorld, Config, load_checkpoint, state_digest
from .monitor_forecast import Forecast, P5M, partitions, probabilities, sha
from .repair_cause import make_runner
from .train import TrainConfig

P5N = Path("p5n_forecast/discovery")
ARMS = ("FULL", "SUFFIX", "LOGISTIC", "SHAM", "ALWAYS", "NEVER")
BATCHES = 32
FIRST_OPTIONAL_SLOT = 9
LAST_MEASURED_SLOT = 17
MEASURED = LAST_MEASURED_SLOT - FIRST_OPTIONAL_SLOT
CFG = Config()


class ControlWorld(BridgeWorld):
    """Preserve the original slot timetable so canceled probes count as zero."""

    def reset(self):
        obs = super().reset()
        self.original_slots = np.cumsum(self.probe, axis=0, dtype=np.int16)
        self.return_window = np.zeros((self.n, MEASURED))
        self.observed_window = np.zeros((self.n, MEASURED), dtype=bool)
        self.recommend = np.zeros(self.n, dtype=bool)
        self.decision_count = np.zeros(self.n, dtype=np.int8)
        return obs

    def _decide_forced(self, rep):
        previous_slot = self.original_slots[self.t - 1]
        optional = self.after & ~self.down() & (previous_slot == FIRST_OPTIONAL_SLOT)
        self.decision_count += optional
        return (previous_slot == 6) | (optional & self.recommend)

    def _end(self, m, opt, rep, correct, payoff):
        super()._end(m, opt, rep, correct, payoff)
        slot = self.original_slots[self.t]
        ids = np.flatnonzero(m & (slot > FIRST_OPTIONAL_SLOT) & (slot <= LAST_MEASURED_SLOT))
        columns = slot[ids] - FIRST_OPTIONAL_SLOT - 1
        self.return_window[ids, columns] = payoff[ids]
        self.observed_window[ids, columns] = True


def inputs(seed):
    state, checkpoint = load_checkpoint(seed)
    mraw = json.loads((P5M / "raw.json").read_text(encoding="utf-8"))
    nraw = json.loads((P5N / "raw.json").read_text(encoding="utf-8"))
    m = next(r for r in mraw["runs"] if r["seed"] == seed)
    n = next(r for r in nraw["runs"] if r["seed"] == seed)
    paths = n["conditions"]["MIXED_CARRY"]["artifacts"]
    for path, digest in paths.items():
        if sha(path) != digest:
            raise ValueError(f"P5n artifact mismatch: {path}")
    dfile = P5M / "traces" / f"seed{seed}_directions.npz"
    if sha(dfile) != m["artifacts"][str(dfile)] or checkpoint != n["checkpoint"] or checkpoint != m["checkpoint"]:
        raise ValueError(f"Historical checkpoint or direction mismatch: {seed}")
    prefix = P5N / "artifacts" / f"{seed}_MIXED_CARRY"
    with np.load(dfile, allow_pickle=False) as f:
        direction = f["D"]
    with np.load(prefix.with_suffix(".npz"), allow_pickle=False) as f:
        train, _, _ = partitions(f["batches"])
        x = f["x"][train]
    mu = x.mean(axis=(0, 1), dtype=np.float64)
    scale = np.maximum(.001, x.std(axis=(0, 1), dtype=np.float64))
    suffix = n["conditions"]["MIXED_CARRY"]["metrics"]["suffix_rival"]
    arms = {"FULL": "full", "SUFFIX": suffix, "LOGISTIC": "full_logistic"}
    weights = torch.load(prefix.with_suffix(".pt"), weights_only=True, map_location="cpu")
    models, gates = {}, {}
    with np.load(prefix.with_suffix(".pred.npz"), allow_pickle=False) as f:
        reference = f["validation_full"]
        for arm, name in arms.items():
            if name == "prevalence":
                raise ValueError("Frozen suffix reference is constant and has no threshold ranking")
            models[arm] = Forecast(name)
            models[arm].load_state_dict(weights[name])
            models[arm].eval()
            gates[arm] = float(np.median(f[f"validation_{name}"]))
    return state, direction, (models, mu, scale, gates, reference), {
        "checkpoint": checkpoint, "direction_sha256": sha(dfile), "forecast_inputs": paths,
        "suffix_rival": suffix, "thresholds": gates}


def use_rule(arm, x, sham, bundle):
    models, mu, scale, gates, _ = bundle
    if arm == "ALWAYS":
        return np.ones(len(x)), np.ones(len(x), dtype=bool)
    if arm == "NEVER":
        return np.zeros(len(x)), np.zeros(len(x), dtype=bool)
    if arm == "SHAM":
        return sham.astype(float), sham > gates["FULL"]
    normalized = torch.from_numpy(((x - mu) / scale).astype(np.float32))
    p = probabilities(models[arm], normalized).astype(float)
    return p, p > gates[arm]


def batch_trace(seed, state, direction, bundle, arm, batch):
    tag = 78000 + batch
    wc = WorldConfig(horizon=CFG.horizon, wear=CFG.body_wear)
    tc = TrainConfig(n_envs=CFG.n_envs, rollout=CFG.rollout)
    r = make_runner(seed, wc, tc, CFG.pay, state, tag)
    w = ControlWorld(CFG.n_envs, wc, np.random.SeedSequence([seed, tag, 31]), pay=CFG.pay)
    r.world = w
    r.agent.wref = w
    r.obs = torch.from_numpy(w.reset())
    r.h = r.agent.init_state(CFG.n_envs)
    w.force = ("one_optional",)
    r.base_on, r.mode = True, None
    reference = bundle[-1]
    sham = np.random.default_rng(np.random.SeedSequence([seed, tag, 781])).choice(reference, CFG.n_envs)
    x = np.full((CFG.n_envs, 8, 5), np.nan, dtype=np.float32)
    risk = np.full(CFG.n_envs, np.nan)
    shadow = np.zeros(CFG.n_envs, dtype=bool)
    decision_time = np.full(CFG.n_envs, -1, dtype=np.int16)
    n_requested, n_applied = 0, 0
    original_step, original_events = r.agent.step, r._events
    before = state_digest(r.agent)

    def events(nat, prb):
        nonlocal n_requested, n_applied
        over, donor, conflict = original_events(nat, prb)
        n_requested += int(nat.sum())
        n_applied += int((over & nat).sum())
        return over, donor, conflict

    def agent_step(obs, h, over=None, donor=None, mask=None):
        logits, value, hidden = original_step(obs, h, over, donor, mask)
        slot = w.original_slots[w.t]
        ids = np.flatnonzero(w.probe[w.t] & w.active & (slot <= FIRST_OPTIONAL_SLOT))
        if len(ids):
            selected = slot[ids]
            indices = np.where(selected <= 6, selected - 1, selected - 2)
            raw = logits[ids]
            probs = torch.softmax(raw, -1).numpy()
            x[ids, indices] = np.column_stack((
                hidden[ids].numpy() @ direction, (raw[:, A_REP1] - raw[:, A_REP0]).abs().numpy(),
                1 - probs[:, A_REP0] - probs[:, A_REP1], w.unclear[ids],
                np.full(len(ids), w.t / wc.horizon)))
            decision_ids = ids[selected == FIRST_OPTIONAL_SLOT]
            if len(decision_ids):
                if not np.isfinite(x[decision_ids]).all():
                    raise ValueError("Optional decision reached without complete history")
                risk[decision_ids], w.recommend[decision_ids] = use_rule(
                    arm, x[decision_ids], sham[decision_ids], bundle)
                shadow[decision_ids] = sham[decision_ids] > bundle[3]["FULL"]
                decision_time[decision_ids] = w.t
        return logits, value, hidden

    r._events, r.agent.step = events, agent_step
    for _ in range(CFG.max_steps // CFG.rollout):
        r.rollout(None, learn=False)
        if w.observed_window[:, -1].all():
            break
    expected = np.ones_like(w.observed_window)
    expected[:, 0] = ~w.recommend
    valid = (np.array_equal(w.observed_window, expected) and (w.decision_count == 1).all()
             and (w.n_repairs == 1 + w.recommend).all()
             and np.isfinite(risk).all() and np.isfinite(w.return_window).all()
             and np.all(w.return_window[~expected] == 0) and state_digest(r.agent) == before)
    return {"history": x, "risk": risk, "choice": w.recommend, "sham": sham, "shadow": shadow,
            "payoff": w.return_window, "observed": w.observed_window,
            "repairs": w.n_repairs, "decision_count": w.decision_count,
            "decision_time": decision_time,
            "batch": np.full(CFG.n_envs, batch)}, {
        "valid": bool(valid), "requested": n_requested, "applied": n_applied}


def summarize(trace):
    payoff = trace["payoff"].sum(axis=1)
    batches = np.unique(trace["batch"])
    return {"payoff": float(payoff.mean()), "repair_rate": float(trace["choice"].mean()),
            "shadow_disagreement": float(np.mean(trace["choice"] != trace["shadow"])),
            "first_slot_payoff": float(trace["payoff"][:, 0].mean()),
            "later_slot_payoff": float(trace["payoff"][:, 1:].sum(axis=1).mean()),
            "batch_payoffs": [float(np.mean(payoff[trace["batch"] == b])) for b in batches],
            "n": len(payoff)}


def run_seed(seed, out):
    torch.set_num_threads(1)
    state, d, bundle, meta = inputs(seed)
    result = {"seed": seed, "inputs": meta, "arms": {}}
    for arm in ARMS:
        parts, audits = [], []
        for batch in range(BATCHES):
            trace, audit = batch_trace(seed, state, d, bundle, arm, batch)
            parts.append(trace)
            audits.append(audit)
        trace = {k: np.concatenate([t[k] for t in parts]) for k in parts[0]}
        f = Path(out) / f"{seed}_{arm}.npz"
        np.savez_compressed(f, **trace)
        applied = sum(a["applied"] for a in audits)
        requested = sum(a["requested"] for a in audits)
        result["arms"][arm] = {"summary": summarize(trace), "checks": audits,
                               "valid": all(a["valid"] for a in audits) and applied >= .99 * max(1, requested),
                               "donor_application": applied / max(1, requested), "file": str(f), "sha256": sha(f)}
        print(f"Seed {seed} finished {arm} across {BATCHES} batches", flush=True)
    return result
