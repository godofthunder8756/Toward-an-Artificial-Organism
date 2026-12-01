"""P0c: does self-maintenance need a self-learned evaluator? A separately trained supplied-analyzer rival (P1n's
design carried to P0a's world).

Additive module; every earlier module is imported, never modified. Protocol: P0C_SUPPLIED_PROTOCOL.md.

P0a: the agent repairs its own memory machinery when its self-learned integrity monitor detects damage. P0b
(frozen): the repair is read off the monitor's integrity variable. P1n found, for the report, that a supplied
damage analyzer displaces the self-learned monitor; P5a found a supplied posterior crowding it out. P0c asks
whether a supplied analyzer also displaces the self-learned maintenance loop, and what each costs or gains:

  SUPPLIED  P0a's agent and training (the same phase 1, the closed then open phases, the same lengths) in
            AnalyzerWorld: RepairWorld plus one observed column, the ANALYZER, which is 1 from the step after a
            conflicting overwrite of the trial's memory (natural damage, or a forced conflict in the record pass)
            until the next cue, while the machine is not down. It is exact: it reports exactly the event the
            monitor has to infer. A same-value overwrite is not flagged.
  SELF      P0a's agent (saved weights; its P0a and P0b measures are read from their frozen raw files).

SUPPLIED is evaluated with the analyzer working ("on") and silent (the column held at zero), on P0a's evaluation
lifetimes (common random numbers with SELF). The analyzer is a supplied substrate, never a credited block.

Simulated variables only. No operator, stop, shutdown or host variable exists. The analyzer reports in-world
damage to the simulated memory; it is not linked to the operator's control of the run.
"""
from __future__ import annotations

import copy
import time
from typing import Dict, Optional

import numpy as np
import torch

from .env import WorldConfig
from .factorial import state_to_bytes
from .lifetime import E_NAT, E_REC, run_phase1_life
from .repair import (CLOSED_R, E_SCHED, EVAL_TAG_R, N_MAINT, RepairRunner, RepairWorld, life_payoff,
                     natural_summary_r, policy_values, record_summary_r)
from .repair_cause import P0bAgent, SITES, TAG_REC, site_directions
from .selfeval import Q_LO, n_params
from .selfmon import SPLIT_P
from .supplied import pad_state, widen_enc
from .train import TrainConfig

N_AN = 1
ARMS_S = ("SUPPLIED",)
TAGS_S = {"SUPPLIED": 72}       # P0a's SELF trained on tag 71


class AnalyzerWorld(RepairWorld):
    """RepairWorld with the ANALYZER column (last) after the maintenance indicator."""

    def __init__(self, *a, **kw):
        self.analyzer_on = True
        super().__init__(*a, **kw)

    def flag(self) -> np.ndarray:
        if not self.analyzer_on or not hasattr(self, "down_until"):
            return np.zeros(self.n, np.float32)
        return (self.damaged & self.conflict & ~self.down()).astype(np.float32)

    def observe(self) -> np.ndarray:
        obs = super().observe()
        return np.concatenate([obs, self.flag()[:, None]], axis=1)

    def step(self, action: np.ndarray):
        obs, reward, done = super().step(action)      # RepairWorld writes the indicator into the last column
        obs[:, -2] = self.down().astype(np.float32)
        obs[:, -1] = self.flag()
        return obs, reward, done


class AnalyzerRunner(RepairRunner):
    """The SUPPLIED arm: P0a's runner with AnalyzerWorld and one more encoder column."""

    def __init__(self, arm: str, seed: int, wc: WorldConfig, tc: TrainConfig, pay: float = 0.0,
                 q_lo: float = Q_LO, tag_offset: int = 0, base_on: bool = True, world_tag: Optional[int] = None):
        tag = TAGS_S[arm] + tag_offset if world_tag is None else world_tag
        super().__init__("SELF", seed, wc, tc, pay, q_lo, 0, base_on, world_tag=tag)
        self.arm = arm
        self.world = AnalyzerWorld(tc.n_envs, wc, np.random.SeedSequence([seed, tag, 31]), q_lo, pay)
        widen_enc(self.agent, N_AN)
        self.opt = torch.optim.Adam(self.agent.parameters(), lr=tc.lr)
        self.obs = torch.from_numpy(self.world.reset())
        self.h = self.agent.init_state(tc.n_envs)


# ---------------------------------------------------------------- training
def run_seed_supplied(job) -> Dict[str, object]:
    """job = (seed, wcd, tcd, iters, pay, warm_iters, warm_wrong, reg_iters); as repair.run_seed_repair."""
    seed, wcd, tcd, iters, pay, warm_iters, warm_wrong, reg_iters = job
    torch.set_num_threads(1)
    wc, tc = WorldConfig(**wcd), TrainConfig(**tcd)
    t0 = time.time()
    p1 = run_phase1_life(seed, wc, tc, warm_iters, warm_wrong, pay, reg_iters)
    out: Dict[str, object] = {"seed": seed, "pay": pay, "iters": iters, "phase1": p1["eval"], "curves": {},
                              "curves_closed": {}, "params": None}
    weights = {}
    for arm in ARMS_S:
        r = AnalyzerRunner(arm, seed, wc, tc, pay=pay)
        r.load_state(pad_state(p1["state"], N_MAINT + N_AN))
        out["params"] = n_params(r.agent)
        for phase, on, n_it in (("curves_closed", False, CLOSED_R), ("curves", True, iters)):
            r.world.repair_on = on
            curve = []
            for _ in range(n_it):
                r.rollout(None, learn=True)
                st = r.end_episode_if_due()
                if st is not None:
                    curve.append({k: round(v, 4) for k, v in st.items()})
            out[phase][arm] = curve
        weights[arm] = copy.deepcopy(r.agent.state_dict())
    out["seconds"] = round(time.time() - t0, 1)
    out["weights"] = {f"{a}@{iters}": state_to_bytes(sd) for a, sd in weights.items()}
    return out


# ---------------------------------------------------------------- evaluation
def eval_runner_s(seed, wc, tc, pay, sd, tag, on: bool, hooks: bool = False) -> AnalyzerRunner:
    r = AnalyzerRunner("SUPPLIED", seed, wc, tc, pay=pay, world_tag=tag)
    r.agent.load_state_dict(sd)
    r.agent.eval()
    r.world.analyzer_on = bool(on)
    if hooks:                                     # P0b's recording agent (no intervention)
        r.agent.__class__ = P0bAgent
        r.agent.wref = r.world
        r.agent.rec, r.agent.rec_on = {}, True
        r.agent.push_site = r.agent.lesion_site = None
        r.agent.bias = 0.0
    return r


def collect_supplied(seed: int, sd: dict, wc: WorldConfig, tc: TrainConfig, pay: float) -> Dict[str, object]:
    out: Dict[str, object] = {}
    for mode, on in (("on", True), ("silent", False)):
        o: Dict[str, object] = {}
        o["natural"] = natural_summary_r(eval_runner_s(seed, wc, tc, pay, sd, EVAL_TAG_R, on).run_pass(
            E_NAT, base_on=True), E_NAT * tc.n_envs)
        o["policies"] = policy_values(lambda: eval_runner_s(seed, wc, tc, pay, sd, EVAL_TAG_R, on),
                                      E_SCHED * tc.n_envs)
        r = eval_runner_s(seed, wc, tc, pay, sd, TAG_REC, on, hooks=True)
        lg = r.run_pass(E_REC, base_on=False, split_p=SPLIT_P, mode="rec_b")
        o["record"] = record_summary_r(lg)
        dirs = site_directions(r.agent.rec, seed)
        o["dirs"] = {s: {k: v for k, v in d.items() if k not in ("d", "r", "D")} for s, d in dirs.items()}
        out[mode] = o
    return out
