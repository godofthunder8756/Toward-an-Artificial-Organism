"""P5h engineering diagnostic: accumulation, without a self-model claim.

Only a signed iid sample is observed. Fixed finite episodes, no action effect
on observations, no reward feedback, and no operator or host variables.
Earlier modules are imported unchanged.
"""
from dataclasses import asdict, dataclass
import copy

import numpy as np
import torch

from .env import A_REP0, A_REP1
from .selfeval import OBS_P1, PlainAgent


@dataclass(frozen=True)
class Config:
    horizon: int = 100
    rollout: int = 25
    n_envs: int = 64
    iters: int = 400
    gamma: float = .998
    lam: float = .95
    lr: float = .001
    ent_coef: float = .01
    v_coef: float = .5
    grad_clip: float = .5
    eval_n: int = 2048


def episode(rng, n, horizon, balanced=False):
    if balanced:
        if n % 2:
            raise ValueError("Balanced evaluation needs even n")
        latent = np.repeat(np.arange(2), n // 2)
        rng.shuffle(latent)
    else:
        latent = rng.integers(0, 2, n)
    samples = (rng.random((horizon, n)) < (.4 + .2 * latent)[None, :]).astype(np.int64)
    return samples, latent


def observations(samples):
    out = torch.zeros(len(samples), OBS_P1)
    out[:, 0] = torch.as_tensor(2 * samples - 1, dtype=torch.float32)
    return out


def advantages(rewards, values, bootstrap, gamma, lam):
    """GAE; callers supply zero bootstrap at finite episode boundary."""
    adv = torch.zeros_like(values)
    last = torch.zeros_like(bootstrap)
    nxt = bootstrap
    for t in reversed(range(len(rewards))):
        delta = rewards[t] + gamma * nxt - values[t].detach()
        last = delta + gamma * lam * last
        adv[t] = last
        nxt = values[t].detach()
    return adv, adv + values.detach()


def train(seed, reset, cfg):
    if cfg.horizon % cfg.rollout or cfg.iters % (cfg.horizon // cfg.rollout):
        raise ValueError("Training must contain complete episodes and rollouts")
    torch.manual_seed(seed)
    agent = PlainAgent()
    opt = torch.optim.Adam(agent.parameters(), lr=cfg.lr)
    gen = torch.Generator().manual_seed(seed + 370001)
    rng = np.random.default_rng(np.random.SeedSequence([seed, 681, 0]))
    h = agent.init_state(cfg.n_envs)
    curve, total = [], 0.
    for it in range(cfg.iters):
        start = (it * cfg.rollout) % cfg.horizon
        if start == 0:
            samples, latent = episode(rng, cfg.n_envs, cfg.horizon)
            h = agent.init_state(cfg.n_envs)
            total = 0.
        h = h.detach()
        logps, vals, ents, rews = [], [], [], []
        for t in range(start, start + cfg.rollout):
            if reset:
                h = torch.zeros_like(h)
            logits, v, h = agent.step(observations(samples[t]), h)
            dist = torch.distributions.Categorical(logits=logits[:, [A_REP0, A_REP1]])
            action = torch.multinomial(dist.probs.detach(), 1, generator=gen).squeeze(1)
            reward = (action == torch.from_numpy(latent)).float()
            logps.append(dist.log_prob(action)); vals.append(v)
            ents.append(dist.entropy()); rews.append(reward)
            total += float(reward.sum())
        end = start + cfg.rollout
        with torch.no_grad():
            bootstrap = torch.zeros(cfg.n_envs)
            if end < cfg.horizon:
                hn = torch.zeros_like(h) if reset else h
                _, bootstrap, _ = agent.step(observations(samples[end]), hn)
        vals = torch.stack(vals)
        adv, returns = advantages(torch.stack(rews), vals, bootstrap, cfg.gamma, cfg.lam)
        standardized = (adv - adv.mean()) / (adv.std() + 1e-8)
        loss = (-(torch.stack(logps) * standardized).mean()
                + cfg.v_coef * ((vals - returns) ** 2).mean()
                - cfg.ent_coef * torch.stack(ents).mean())
        opt.zero_grad(); loss.backward()
        torch.nn.utils.clip_grad_norm_(agent.parameters(), cfg.grad_clip)
        opt.step()
        if end == cfg.horizon:
            curve.append(total / (cfg.n_envs * cfg.horizon))
    return agent, curve


def evaluate(agent, samples, latent, reset=False):
    h = agent.init_state(len(latent))
    correct = []
    with torch.no_grad():
        for row in samples:
            if reset:
                h = torch.zeros_like(h)
            logits, _, h = agent.step(observations(row), h)
            pred = logits[:, [A_REP0, A_REP1]].argmax(1).numpy()
            correct.append(pred == latent)
    correct = np.asarray(correct)
    return {"all": float(correct.mean()), "early": float(correct[:len(samples)//2].mean()),
            "late": float(correct[len(samples)//2:].mean()),
            "by_step": correct.mean(axis=1).tolist()}


def bayes(samples, latent, window=None):
    signed = 2 * samples - 1
    evidence = np.cumsum(signed, axis=0)
    if window is not None:
        evidence[window:] -= np.cumsum(signed, axis=0)[:-window]
    # Fair randomized ties are scored by their exact expectation.
    correct = np.where(evidence == 0, .5, (evidence > 0) == latent[None, :])
    return {"all": float(correct.mean()), "early": float(correct[:len(samples)//2].mean()),
            "late": float(correct[len(samples)//2:].mean()),
            "by_step": correct.mean(axis=1).tolist()}


def run_seed(seed, cfg):
    torch.set_num_threads(1)
    agents, curves = {}, {}
    for arm in ("CARRY", "RESET"):
        agents[arm], curves[arm] = train(seed, arm == "RESET", cfg)
    samples, latent = episode(np.random.default_rng(np.random.SeedSequence([seed, 681, 1])),
                              cfg.eval_n, cfg.horizon, balanced=True)
    metrics = {a: evaluate(agent, samples, latent, a == "RESET") for a, agent in agents.items()}
    metrics["CARRY_RESET_EVAL"] = evaluate(agents["CARRY"], samples, latent, True)
    metrics.update({name: bayes(samples, latent, window) for name, window in
                    (("BAYES", None), ("WINDOW10", 10), ("WINDOW5", 5), ("WINDOW1", 1))})
    return {"seed": seed, "config": asdict(cfg), "metrics": metrics, "curves": curves}, {
        a: copy.deepcopy(agent.state_dict()) for a, agent in agents.items()}
