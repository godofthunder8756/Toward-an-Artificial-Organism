"""Learn local action value in the acquired memory-repair system."""

import json
from pathlib import Path

import numpy as np
import torch
from torch import nn

from .env import A_REP0, A_REP1, WorldConfig
from .monitor_bridge import BridgeWorld, Config, load_checkpoint, state_digest
from .monitor_forecast import P5M, sha
from .repair_cause import make_runner
from .train import TrainConfig

SLOTS = (9, 15, 21)
STAGES = len(SLOTS)
WINDOW = 6
LAST = SLOTS[-1] + WINDOW
MODELS = ("FULL", "SUFFIX", "LINEAR")
ARMS = (*MODELS, "SHAM", "ALWAYS", "NEVER")
TRAIN_BATCHES, RATE_BATCHES, TEST_BATCHES = 48, 8, 24
CFG = Config()


class RepeatedWorld(BridgeWorld):
    """Keep original scheduled opportunities, including canceled slots."""

    def reset(self):
        obs = super().reset()
        self.slots = np.cumsum(self.probe, axis=0, dtype=np.int16)
        self.evidence = np.zeros((self.n, SLOTS[-1], 7), dtype=np.float32)
        self.chosen = np.zeros((self.n, STAGES), dtype=bool)
        self.decided = np.zeros((self.n, STAGES), dtype=np.int8)
        self.payoffs = np.zeros((self.n, STAGES * WINDOW))
        self.observed = np.zeros_like(self.payoffs, dtype=bool)
        return obs

    def _decide_forced(self, rep):
        slot = self.slots[self.t - 1]
        actual = self.after & ~self.down()
        repair = actual & (slot == 6)
        for k, occurrence in enumerate(SLOTS):
            optional = actual & (slot == occurrence)
            self.decided[:, k] += optional
            repair |= optional & self.chosen[:, k]
        ids = np.flatnonzero(repair & (slot < SLOTS[-1]))
        # The next slot, indexed by the current one-based slot number, is canceled.
        self.evidence[ids, slot[ids], 6] = 1.
        return repair

    def _end(self, m, opt, rep, correct, payoff):
        super()._end(m, opt, rep, correct, payoff)
        slot = self.slots[self.t]
        ids = np.flatnonzero(m & (slot > SLOTS[0]) & (slot <= LAST))
        columns = slot[ids] - SLOTS[0] - 1
        self.payoffs[ids, columns] = payoff[ids]
        self.observed[ids, columns] = True


def source(seed):
    state, checkpoint = load_checkpoint(seed)
    raw = json.loads((P5M / "raw.json").read_text(encoding="utf-8"))
    old = next(r for r in raw["runs"] if r["seed"] == seed)
    file = P5M / "traces" / f"seed{seed}_directions.npz"
    digest = sha(file)
    if old["checkpoint"] != checkpoint or old["artifacts"][str(file)] != digest:
        raise ValueError(f"P5m input differs for seed {seed}")
    with np.load(file, allow_pickle=False) as f:
        d = f["D"]
    return state, d, {"checkpoint": checkpoint, "direction_hash": digest}


class ActionValue(nn.Module):
    """Two values, one for each action. Gather only the requested prefix."""

    def __init__(self, arm):
        super().__init__()
        self.arm = arm
        if arm == "LINEAR":
            self.head = nn.Linear(7 * SLOTS[-1], 2)
        else:
            self.cell = nn.GRUCell(7, 24)
            self.head = nn.Linear(24, 2)

    def forward(self, x, end):
        if self.arm == "LINEAR":
            available = torch.arange(x.shape[1])[None, :] < end[:, None]
            return self.head((x * available[:, :, None]).flatten(1))
        h = x.new_zeros((len(x), 24))
        final = torch.zeros_like(h)
        for t in range(x.shape[1]):
            if self.arm == "SUFFIX":
                h = h * (1 - x[:, t, 6:7])
            h = self.cell(x[:, t], h)
            final = torch.where((end == t + 1)[:, None], h, final)
        return self.head(final)


def norm_stats(evidence):
    active = evidence[:, :, 5] == 1
    x = evidence[active, :5]
    return x.mean(0, dtype=np.float64), np.maximum(.001, x.std(0, dtype=np.float64))


def normalize(evidence, mu, scale):
    x = evidence.copy()
    active = evidence[:, :, 5] == 1
    x[active, :5] = (x[active, :5] - mu) / scale
    return torch.from_numpy(x)


def targets(trace):
    return trace["payoffs"].reshape(-1, STAGES, WINDOW).sum(axis=2)


def fit(arm, seed, trace, stats):
    torch.manual_seed(seed + 79300)
    model = ActionValue(arm)
    opt = torch.optim.AdamW(model.parameters(), lr=.003, weight_decay=.01)
    rng = torch.Generator().manual_seed(seed + 79400)
    x = normalize(trace["evidence"], *stats)
    y = torch.as_tensor(targets(trace).astype(np.float32)).flatten()
    action = torch.from_numpy(trace["chosen"].astype(np.int64)).flatten()
    end = torch.tensor(SLOTS).repeat(len(x))
    for _ in range(24):
        for selected in torch.randperm(len(y), generator=rng).split(256):
            pred = model(x[selected // STAGES], end[selected])
            selected_value = pred.gather(1, action[selected, None]).squeeze(1)
            loss = nn.functional.mse_loss(selected_value, y[selected])
            opt.zero_grad()
            loss.backward()
            opt.step()
    return model.eval()


@torch.no_grad()
def preference(model, evidence, k, stats):
    values = model(normalize(evidence, *stats), torch.full((len(evidence),), SLOTS[k]))
    return (values[:, 1] - values[:, 0]).numpy()


def choose(arm, evidence, stage, draws, models, stats, rates):
    if arm in MODELS:
        advantage = preference(models[arm], evidence, stage, stats)
    elif arm in ("RANDOM", "SHAM"):
        advantage = (rates[stage] - draws).astype(np.float32)
    else:
        advantage = np.full(len(evidence), 1. if arm == "ALWAYS" else -1., dtype=np.float32)
    return advantage, advantage > 0


def collect_batch(seed, state, direction, tag, arm, models, stats, rates, batch):
    wc = WorldConfig(horizon=CFG.horizon, wear=CFG.body_wear)
    tc = TrainConfig(n_envs=CFG.n_envs, rollout=CFG.rollout)
    runner = make_runner(seed, wc, tc, CFG.pay, state, tag)
    w = RepeatedWorld(CFG.n_envs, wc, np.random.SeedSequence([seed, tag, 31]), pay=CFG.pay)
    runner.world = w
    runner.agent.wref = w
    runner.obs = torch.from_numpy(w.reset())
    runner.h = runner.agent.init_state(CFG.n_envs)
    runner.base_on, runner.mode = True, None
    w.force = ("repeat",)
    draws = np.random.default_rng(np.random.SeedSequence([seed, tag, 790])).random((w.n, STAGES))
    advantages = np.full((w.n, STAGES), np.nan, dtype=np.float32)
    when = np.full((w.n, STAGES), -1, dtype=np.int16)
    requested, applied = 0, 0
    frozen = state_digest(runner.agent)
    original_step, original_events = runner.agent.step, runner._events

    def events(nat, forced):
        nonlocal requested, applied
        over, donor, conflict = original_events(nat, forced)
        requested += int(nat.sum())
        applied += int((over & nat).sum())
        return over, donor, conflict

    def step(obs, h, over=None, donor=None, mask=None):
        logits, value, hidden = original_step(obs, h, over, donor, mask)
        slot = w.slots[w.t]
        ids = np.flatnonzero(w.probe[w.t] & w.active & (slot <= SLOTS[-1]))
        if len(ids):
            raw = logits[ids]
            prob = torch.softmax(raw, -1).numpy()
            w.evidence[ids, slot[ids] - 1, :6] = np.column_stack((
                hidden[ids].numpy() @ direction, (raw[:, A_REP1] - raw[:, A_REP0]).abs().numpy(),
                1 - prob[:, A_REP0] - prob[:, A_REP1], w.unclear[ids],
                np.full(len(ids), w.t / wc.horizon), np.ones(len(ids))))
            for k, opportunity in enumerate(SLOTS):
                selected = ids[slot[ids] == opportunity]
                if len(selected):
                    qq, action = choose(arm, w.evidence[selected], k, draws[selected, k], models, stats, rates)
                    advantages[selected, k], w.chosen[selected, k] = qq, action
                    when[selected, k] = w.t
        return logits, value, hidden

    runner._events, runner.agent.step = events, step
    for _ in range(400 // CFG.rollout):
        runner.rollout(None, learn=False)
        if w.observed[:, -1].all():
            break
    expected = np.ones_like(w.observed)
    expected[:, ::WINDOW] = ~w.chosen
    valid = (np.array_equal(w.observed, expected) and (w.decided == 1).all()
             and (w.n_repairs == 1 + w.chosen.sum(1)).all() and np.isfinite(advantages).all()
             and np.isfinite(w.payoffs).all() and (w.payoffs[~expected] == 0).all()
             and state_digest(runner.agent) == frozen)
    return {"evidence": w.evidence, "chosen": w.chosen, "payoffs": w.payoffs,
            "observed": w.observed, "advantage": advantages, "when": when,
            "draws": draws, "batch": np.full(w.n, batch)}, (bool(valid), requested, applied)


def collect(seed, state, d, arm, start, n, models=None, stats=None, rates=(.5, .5, .5)):
    rows, audits = zip(*(collect_batch(seed, state, d, start + b, arm, models, stats, rates, b)
                         for b in range(n)))
    trace = {key: np.concatenate([row[key] for row in rows]) for key in rows[0]}
    required = sum(x[1] for x in audits)
    donor = sum(x[2] for x in audits) / max(1, required)
    return trace, {"valid": all(x[0] for x in audits) and donor >= .99, "donor_application": donor}


def summarize(trace, rates):
    payoff = targets(trace).sum(axis=1)
    batches = trace["batch"]
    return {"payoff": float(payoff.mean()), "rates": trace["chosen"].mean(0).tolist(),
            "by_stage_payoff": targets(trace).mean(0).tolist(),
            "disagreement": float(np.mean(trace["chosen"] != (trace["draws"] < np.asarray(rates)))),
            "batch_payoffs": [float(payoff[batches == b].mean()) for b in np.unique(batches)],
            "n": len(payoff)}


def save_trace(out, seed, arm, trace, check, rates):
    path = Path(out) / f"{seed}_{arm}.npz"
    np.savez_compressed(path, **trace)
    return {**check, "summary": summarize(trace, rates), "path": str(path), "sha256": sha(path)}


def run_seed(seed, out):
    torch.set_num_threads(1)
    state, d, meta = source(seed)
    train, check = collect(seed, state, d, "RANDOM", 79000, TRAIN_BATCHES)
    record = {"seed": seed, "source": meta, "train": save_trace(out, seed, "TRAIN", train, check, (.5,) * 3)}
    stats = norm_stats(train["evidence"])
    models = {arm: fit(arm, seed, train, stats) for arm in MODELS}
    weights = Path(out) / f"{seed}_weights.pt"
    torch.save({k: m.state_dict() for k, m in models.items()}, weights)
    record["weights"] = {"path": str(weights), "sha256": sha(weights)}
    calib, check = collect(seed, state, d, "FULL", 79100, RATE_BATCHES, models, stats)
    rates = calib["chosen"].mean(0)
    record["calibration"] = save_trace(out, seed, "CALIBRATION", calib, check, rates)
    record["arms"] = {}
    for arm in ARMS:
        trace, check = collect(seed, state, d, arm, 79200, TEST_BATCHES, models, stats, rates)
        record["arms"][arm] = save_trace(out, seed, arm, trace, check, rates)
        print(f"Seed {seed} finished {arm}; repair rates {trace['chosen'].mean(0).round(3)}", flush=True)
    return record
