"""P5l: learn prediction across an imposed repair from binary outcomes.

Same PlainAgent architecture, a new direct Brier learning rule (not A2C).
Latent state is used by the sampler only; the predictor sees monitor events,
repair and clocks. Exact Bayes values are evaluation-only references.
"""
from dataclasses import asdict, dataclass
import copy

import numpy as np
import torch

from .env import A_REP0, A_REP1
from .selfeval import OBS_P1, PlainAgent
from .rate_room import RATES, conflict, initial, mass, nodes_after, repair, target_numerator


@dataclass(frozen=True)
class Config:
    iters: int = 2000
    batch: int = 128
    lr: float = .001
    grad_clip: float = .5
    eval_batch: int = 256


PC = np.array([float(conflict(w)) for w in range(5)])


def sample_batch(rng, n, trace=False):
    """Six active events, reset wear, two active events, next conflict target."""
    cls = rng.integers(0, 2, n)
    rates = np.array([.02, .3])[cls]
    wear = np.zeros(n, dtype=np.int64)
    history = np.empty((n, 8), dtype=np.int64)
    wear_before = []
    for t in range(8):
        if t == 6:
            wear[:] = 0  # one downtime token; no aging or emission in downtime
        wear_before.append(wear.copy())
        clear = rng.random(n) < .5
        damaged = rng.random(n) < PC[wear]
        fired = rng.random(n) < np.where(damaged, .8, .02)
        history[:, t] = np.where(clear, fired.astype(np.int64), 2)
        wear = np.minimum(4, wear + (rng.random(n) < rates))
    target = (rng.random(n) < PC[wear]).astype(np.float32)
    if trace:
        return history, target, {"class": cls, "wear_before": np.array(wear_before),
                                 "target_wear": wear.copy()}
    return history, target


def observations(histories, pre=6):
    """[tokens,batch,OBS_P1]. Clocks include the current token/event."""
    histories = np.asarray(histories)
    n, active = histories.shape
    if not 0 <= pre <= active or np.any((histories < 0) | (histories > 2)):
        raise ValueError("Invalid observed history")
    tokens = active + 1
    out = torch.zeros(tokens, n, OBS_P1)
    rows = torch.arange(n)
    for t in range(tokens):
        out[t, :, 4] = (t + 1) / tokens
        if t == pre:
            out[t, :, 3] = 1.
        else:
            idx = t if t < pre else t - 1
            out[t, rows, torch.from_numpy(histories[:, idx].astype(np.int64))] = 1.
            count = t + 1 if t < pre else t - pre
            out[t, :, 5] = count / max(pre, 1)
    return out


def predict(agent, obs, reset=False, repair_index=6):
    h = agent.init_state(obs.shape[1])
    for t, row in enumerate(obs):
        if reset and t == repair_index:
            h = torch.zeros_like(h)
        logits, _, h = agent.step(row, h)
    return torch.sigmoid(logits[:, A_REP1] - logits[:, A_REP0])


def train(seed, reset, cfg):
    torch.manual_seed(seed)
    agent = PlainAgent()
    opt = torch.optim.Adam(agent.parameters(), lr=cfg.lr)
    rng = np.random.default_rng(np.random.SeedSequence([seed, 712, 0]))
    curve, block_loss = [], 0.
    for it in range(cfg.iters):
        histories, targets = sample_batch(rng, cfg.batch)
        p = predict(agent, observations(histories), reset)
        loss = ((p - torch.from_numpy(targets)) ** 2).mean()
        opt.zero_grad(); loss.backward()
        torch.nn.utils.clip_grad_norm_(agent.parameters(), cfg.grad_clip)
        opt.step()
        block_loss += float(loss.detach())
        if (it + 1) % 50 == 0 or it + 1 == cfg.iters:
            count = 50 if (it + 1) % 50 == 0 else (it + 1) % 50
            curve.append({"update": it + 1, "mean_training_brier": block_loss / count})
            block_loss = 0.
        if (it + 1) % 500 == 0:
            arm = "RESET_REPAIR" if reset else "CARRY"
            print(f"Progress seed {seed} {arm} update {it + 1}/{cfg.iters}: "
                  f"rolling_training_brier={curve[-1]['mean_training_brier']:.9f}", flush=True)
    return agent, curve


def evaluation_table(pre=6, post=2):
    """Exhaustive evaluation only. Exact weights/posteriors converted to float64."""
    histories, weights, qfull, suffixes = [], [], [], []
    groups = {}
    for prefix, joint in nodes_after(pre, initial(), RATES):
        for suffix, state in nodes_after(post, repair(joint), RATES):
            prob, numerator = mass(state), target_numerator(state)
            histories.append(prefix + suffix)
            weights.append(float(prob)); qfull.append(float(numerator / prob)); suffixes.append(suffix)
            if suffix not in groups:
                groups[suffix] = [prob, numerator]
            else:
                groups[suffix][0] += prob; groups[suffix][1] += numerator
    qsuffix = [float(groups[s][1] / groups[s][0]) for s in suffixes]
    return {"histories": np.asarray(histories, dtype=np.int8),
            "mass": np.asarray(weights, dtype=np.float64),
            "q_full": np.asarray(qfull, dtype=np.float64),
            "q_suffix": np.asarray(qsuffix, dtype=np.float64),
            "pre": np.asarray(pre), "post": np.asarray(post)}


def expected_brier(predictions, table):
    p = np.asarray(predictions, dtype=np.float64)
    q = table["q_full"]
    return float(np.dot(table["mass"], p * p - 2 * p * q + q))


def permuted_prefix_brier(predictions, table):
    """Resample the predicted prefix conditional on suffix, independently of Y.

    This integrates all in-support prefix pairings analytically; no RNG or
    new predictions are needed. The target history keeps its original law.
    """
    p = np.asarray(predictions, dtype=np.float64)
    pre, post = int(table["pre"]), int(table["post"])
    codes = table["histories"][:, pre:] @ (3 ** np.arange(post, dtype=np.int64))
    total = 0.
    for code in np.unique(codes):
        on = codes == code
        weights, values = table["mass"][on], p[on]
        group_mass = weights.sum()
        q = float(np.dot(weights, table["q_full"][on]) / group_mass)
        total += float(np.dot(weights, values * values) - 2 * np.dot(weights, values) * q + group_mass * q)
    return total


def baselines(table):
    full = expected_brier(table["q_full"], table)
    suffix = expected_brier(table["q_suffix"], table)
    n, pre, post = len(table["mass"]), int(table["pre"]), int(table["post"])
    histories, weights = table["histories"], table["mass"]
    codes = histories[:, pre:] @ (3 ** np.arange(post, dtype=np.int64))
    calibrated = True
    for code in np.unique(codes):
        on = codes == code
        calibrated = calibrated and bool(np.max(table["q_suffix"][on]) == np.min(table["q_suffix"][on]))
        calibrated = calibrated and abs(float(np.dot(weights[on], table["q_full"][on] - table["q_suffix"][on]))) <= 1e-12
    room_from_squared = float(np.dot(weights, (table["q_full"] - table["q_suffix"]) ** 2))
    checks = {"coverage": histories.shape == (3 ** (pre + post), pre + post)
                   and n == 3 ** (pre + post) and len(np.unique(histories, axis=0)) == n,
              "legal_events": bool(np.all((histories >= 0) & (histories <= 2))),
              "finite_arrays": all(bool(np.isfinite(table[k]).all()) for k in ("mass", "q_full", "q_suffix")),
              "positive_weights": bool(np.all(weights > 0)),
              "mass_one": abs(float(weights.sum()) - 1) <= 1e-12,
              "probability_bounds": all(bool(np.all((table[k] >= 0) & (table[k] <= 1)))
                                        for k in ("q_full", "q_suffix")),
              "suffix_calibration": calibrated,
              "risk_decomposition": abs(suffix - full - room_from_squared) <= 1e-12}
    return {"full": full, "suffix": suffix, "room": suffix - full,
            "histories": n, "total_mass": float(weights.sum()), "table_checks": checks}


def evaluate(agent, table, reset=False, batch=256):
    predictions = []
    pre = int(table["pre"])
    with torch.no_grad():
        for start in range(0, len(table["mass"]), batch):
            histories = table["histories"][start:start + batch]
            predictions.append(predict(agent, observations(histories, pre), reset, pre).numpy())
    p = np.concatenate(predictions)
    brier = expected_brier(p, table)
    full_bayes = expected_brier(table["q_full"], table)
    squared_regret = float(np.dot(table["mass"], (p.astype(np.float64) - table["q_full"]) ** 2))
    return {"brier": brier, "permuted_prefix_brier": permuted_prefix_brier(p, table),
            "squared_bayes_regret": squared_regret,
            "risk_decomposition_residual": brier - full_bayes - squared_regret,
            "prediction_min": float(p.min()),
            "prediction_max": float(p.max()), "weighted_mean_prediction": float(np.dot(table["mass"], p))}


def run_seed(seed, cfg, table_path):
    torch.set_num_threads(1)
    with np.load(table_path) as loaded:
        table = {k: loaded[k] for k in loaded.files}
    agents, curves = {}, {}
    for arm in ("CARRY", "RESET_REPAIR"):
        agents[arm], curves[arm] = train(seed, arm == "RESET_REPAIR", cfg)
    metrics = {arm: evaluate(agent, table, arm == "RESET_REPAIR", cfg.eval_batch)
               for arm, agent in agents.items()}
    metrics["CARRY_ERASED"] = evaluate(agents["CARRY"], table, True, cfg.eval_batch)
    return {"seed": seed, "config": asdict(cfg), "metrics": metrics, "curves": curves}, {
        arm: copy.deepcopy(agent.state_dict()) for arm, agent in agents.items()}
