"""P5g: the lifetime arm trained with an annealed state reset.

Additive module; every earlier module is imported, never modified. Protocol: P5G_ANNEAL_PROTOCOL.md.

P5f found that RESET's trained weights, run with their recurrent state carried across trials (P5a's LIFE), do not do
the task: the carried state is outside what the network was trained on. P5g trains LIFE from RESET's stage-A weights
with its state reset at each cue with probability p, lowered from 1 (RESET exactly) to 0 (LIFE exactly) over stage B,
then held at 0. The network meets its carried state gradually, starting from a policy that works.

AnnealAgent is the runner's LifeAgent with one change: before each step, each environment at a cue has its state
set to zero with probability p (one draw per environment and cue, from a generator of its own, cached so that the
rollout's bootstrap call and the next rollout's first step at the same cue use the same draw). At p = 0 no draw is
made and the step is LifeAgent's; at p = 1 every cue resets without a draw, as RESET's runner does. The world, its
streams and every other generator are the LIFE runner's (stage-B tag offset, as P5f's LIFE_warm).

Evaluation is P5a's, unchanged: the final weights are evaluated as LIFE (no reset).

Simulated variables only. No operator, stop, shutdown or host variable exists. A lifetime is a fixed-horizon
episode of the simulated world; a state reset zeroes a simulated network's recurrent state at a trial's cue.
"""
from __future__ import annotations

import io
import time
from typing import Dict

import numpy as np
import torch

from . import lifetime as L
from .boundary import ZLifeRunner
from .env import WorldConfig
from .factorial import state_to_bytes
from .life_warm import CONT_OFFSET
from .train import TrainConfig

RESET_GEN_OFFSET = 424243        # the reset draws' generator: seed * 7919 + tag + this


class AnnealAgent(L.LifeAgent):
    """LifeAgent with a probabilistic state reset at each cue (runner attribute `p_reset`)."""

    def step(self, obs, h, over=None, donor=None, mask=None):
        run = self._anneal_runner
        w = run.world
        t = min(w.t, run.wc.horizon)
        cue = w.cue_on[t]
        if run.p_reset > 0 and cue.any():
            key = (w.n_reset, t)
            if run._reset_key != key:
                if run.p_reset >= 1:
                    m = cue.copy()
                else:
                    u = torch.rand(len(cue), generator=run.gen_reset, dtype=torch.float64).numpy()
                    m = cue & (u < run.p_reset)
                run._reset_key, run._reset_mask = key, m
                run.n_cues += int(cue.sum())
                run.n_resets += int(m.sum())
            h = torch.where(torch.from_numpy(run._reset_mask)[:, None], torch.zeros_like(h), h)
        return super().step(obs, h, over, donor, mask)


def make_runner(seed: int, wc: WorldConfig, tc: TrainConfig, pay: float, tag_offset: int = CONT_OFFSET,
                world_tag=None) -> ZLifeRunner:
    """A LIFE runner (zero continuation) whose agent resets its state at a cue with probability p_reset."""
    r = ZLifeRunner("LIFE", seed, wc, tc, pay=pay, tag_offset=tag_offset, world_tag=world_tag)
    r.agent.__class__ = AnnealAgent
    r.agent._anneal_runner = r
    tag = L.TAGS_L["LIFE"] + tag_offset if world_tag is None else world_tag
    r.gen_reset = torch.Generator().manual_seed(seed * 7919 + tag + RESET_GEN_OFFSET)
    r.p_reset = 0.0
    r._reset_key, r._reset_mask = None, None
    r.n_cues = r.n_resets = 0
    return r


def schedule(i: int, anneal: int) -> float:
    """p at update i: linear from 1 at update 0 to 0 at update `anneal`, then 0."""
    return max(0.0, 1.0 - i / anneal) if anneal > 0 else 0.0


def anneal_curve(r, iters: int, anneal: int):
    """P5a's training loop (boundary._curve) with p set before each update; each lifetime's point also records the
    mean p over its updates."""
    curve, ps = [], []
    for i in range(iters):
        r.p_reset = schedule(i, anneal)
        ps.append(r.p_reset)
        r.rollout(None, learn=True)
        st = r.end_episode_if_due()
        if st is not None:
            st = dict(st)
            st["p_reset"] = float(np.mean(ps))
            ps = []
            curve.append({k: round(v, 4) for k, v in st.items()})
    r.p_reset = 0.0
    return curve


def continue_anneal(job) -> Dict[str, object]:
    """job = (seed, run, wcd, tcd2, iters, pay, zero, start_bytes, anneal): one stage-B LIFE run with an annealed
    reset (P5f's continue_arm for the LIFE arm, with the reset schedule)."""
    seed, run, wcd, tcd2, iters, pay, zero, start, anneal = job
    torch.set_num_threads(1)
    wc, tc2 = WorldConfig(**wcd), TrainConfig(**tcd2)
    t0 = time.time()
    r = make_runner(seed, wc, tc2, pay)
    r.zero_boundary = zero
    r.agent.load_state_dict(torch.load(io.BytesIO(start), weights_only=False))
    r.world.early_on = True
    curve = anneal_curve(r, iters, anneal)
    return {"seed": seed, "run": run, "arm": "LIFE", "iters": iters, "anneal": anneal, "gamma": tc2.gamma,
            "ent_coef": tc2.ent_coef, "zero_boundary": zero, "tag_offset": CONT_OFFSET, "curve": curve,
            "n_zeroed": getattr(r, "n_zeroed", 0), "n_cues": r.n_cues, "n_resets": r.n_resets,
            "seconds": round(time.time() - t0, 1), "weights": state_to_bytes(r.agent.state_dict())}
