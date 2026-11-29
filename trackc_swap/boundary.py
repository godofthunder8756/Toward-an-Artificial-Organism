"""S1: lifetime-boundary and discount sensitivity of P0a and P5a (audit response, 2026-11-29, finding 1).

Additive module; every earlier module is imported, never modified. Protocol: S1_BOUNDARY_PROTOCOL.md.

The audit found that P5a's LifeRunner.rollout and P0a's RepairRunner.rollout (a copy) bootstrap the last TD
residual of every rollout with gamma * V(outgoing observation, state). A lifetime is exactly 10 rollouts of 50
steps, so the last rollout of every lifetime bootstraps from the state at step 500, which end_episode_if_due then
discards (and the reset redraws the hidden fragility / machine state). The studies' objective is payoff per
lifetime, which needs zero continuation at the boundary.

ZeroBoundary is a mixin that changes exactly that: in a learning rollout that ends a lifetime, the bootstrap value
V(outgoing) is replaced by 0. Nothing else is touched: the parent's rollout runs unchanged, and the mixin only
intercepts the single bootstrap call to agent.step (the call after the rollout's `rollout` loop steps, made with
no damage arguments). Every other rollout (mid-lifetime, or evaluation) is the parent's, bit for bit.

The discount variant (protocol section 2) changes TrainConfig.gamma for phase 2 only; it needs no code here.

Training functions run_seed_life_z and run_seed_repair_z follow run_seed_life and run_seed_repair line for line,
with the Z runners in place of the originals and a separate phase-2 TrainConfig. Phase 1 is the original
run_phase1_life (unchanged), so the phase-1 networks are the stored ones (checked against the stored phase-1
evaluation).

Simulated variables only. No operator, stop, shutdown or host variable exists. A lifetime is a fixed-horizon
episode of the simulated world; "zero continuation" is a property of the learning target, not of any process.
"""
from __future__ import annotations

import copy
import time
from typing import Dict

import torch

from . import lifetime as L
from . import repair as R
from .env import WorldConfig
from .factorial import state_to_bytes
from .selfeval import n_params
from .supplied import pad_state
from .train import TrainConfig


class ZeroBoundary:
    """Mixin: zero continuation value at the lifetime boundary of a learning rollout."""

    zero_boundary = True

    def _ends_life(self) -> bool:
        return self.world.t + self.tc.rollout >= self.wc.horizon

    def rollout(self, gains, learn: bool):
        if not (learn and self.zero_boundary and self._ends_life()):
            return super().rollout(gains, learn)
        agent, n_loop = self.agent, self.tc.rollout
        orig = agent.step
        calls = {"n": 0}

        def step(obs, h, over=None, donor=None, mask=None):
            calls["n"] += 1
            logits, v, hn = orig(obs, h, over, donor, mask)
            if calls["n"] == n_loop + 1:
                if over is not None or torch.is_grad_enabled():
                    raise RuntimeError("ZeroBoundary: the bootstrap call is not where expected")
                v = torch.zeros_like(v)
                self.n_zeroed = getattr(self, "n_zeroed", 0) + 1
            return logits, v, hn

        agent.step = step
        try:
            out = super().rollout(gains, learn)
        finally:
            del agent.step
        if calls["n"] != n_loop + 1 or self.world.t < self.wc.horizon:
            raise RuntimeError(f"ZeroBoundary: {calls['n']} agent calls, world t {self.world.t}")
        return out


class ZLifeRunner(ZeroBoundary, L.LifeRunner):
    pass


class ZRepairRunner(ZeroBoundary, R.RepairRunner):
    pass


def _curve(r, n_it):
    curve = []
    for _ in range(n_it):
        r.rollout(None, learn=True)
        st = r.end_episode_if_due()
        if st is not None:
            curve.append({k: round(v, 4) for k, v in st.items()})
    return curve


def run_seed_life_z(job) -> Dict[str, object]:
    """run_seed_life with ZLifeRunner. job = (seed, wcd, tcd, tcd2, iters, pay, warm_iters, warm_wrong, reg_iters,
    zero): tcd is phase 1's TrainConfig, tcd2 phase 2's (the discount variant differs only in gamma); zero False
    gives the original target (used by the tests)."""
    seed, wcd, tcd, tcd2, iters, pay, warm_iters, warm_wrong, reg_iters, zero = job
    torch.set_num_threads(1)
    wc, tc, tc2 = WorldConfig(**wcd), TrainConfig(**tcd), TrainConfig(**tcd2)
    t0 = time.time()
    p1 = L.run_phase1_life(seed, wc, tc, warm_iters, warm_wrong, pay, reg_iters)
    out: Dict[str, object] = {"seed": seed, "pay": pay, "iters": iters, "phase1": p1["eval"], "curves": {},
                              "params": None, "zero_boundary": zero, "gamma": tc2.gamma, "n_zeroed": {}}
    weights = {}
    for arm in L.ARMS_L:
        r = ZLifeRunner(arm, seed, wc, tc2, pay=pay)
        r.zero_boundary = zero
        r.load_state(p1["state"])
        out["params"] = n_params(r.agent)
        r.world.early_on = False
        out.setdefault("curves_closed", {})[arm] = _curve(r, L.CLOSED_L)
        r.world.early_on = True
        out["curves"][arm] = _curve(r, iters)
        out["n_zeroed"][arm] = getattr(r, "n_zeroed", 0)
        weights[arm] = copy.deepcopy(r.agent.state_dict())
    out["seconds"] = round(time.time() - t0, 1)
    out["weights"] = {f"{a}@{iters}": state_to_bytes(sd) for a, sd in weights.items()}
    return out


def run_seed_repair_z(job) -> Dict[str, object]:
    """run_seed_repair with ZRepairRunner; job as run_seed_life_z's."""
    seed, wcd, tcd, tcd2, iters, pay, warm_iters, warm_wrong, reg_iters, zero = job
    torch.set_num_threads(1)
    wc, tc, tc2 = WorldConfig(**wcd), TrainConfig(**tcd), TrainConfig(**tcd2)
    t0 = time.time()
    p1 = L.run_phase1_life(seed, wc, tc, warm_iters, warm_wrong, pay, reg_iters)
    out: Dict[str, object] = {"seed": seed, "pay": pay, "iters": iters, "phase1": p1["eval"], "curves": {},
                              "curves_closed": {}, "params": None, "zero_boundary": zero, "gamma": tc2.gamma,
                              "n_zeroed": {}}
    weights = {}
    for arm in R.ARMS_R:
        r = ZRepairRunner(arm, seed, wc, tc2, pay=pay)
        r.zero_boundary = zero
        r.load_state(pad_state(p1["state"], R.N_MAINT))
        out["params"] = n_params(r.agent)
        for phase, on, n_it in (("curves_closed", False, R.CLOSED_R), ("curves", True, iters)):
            r.world.repair_on = on
            out[phase][arm] = _curve(r, n_it)
        out["n_zeroed"][arm] = getattr(r, "n_zeroed", 0)
        weights[arm] = copy.deepcopy(r.agent.state_dict())
    out["seconds"] = round(time.time() - t0, 1)
    out["weights"] = {f"{a}@{iters}": state_to_bytes(sd) for a, sd in weights.items()}
    return out
