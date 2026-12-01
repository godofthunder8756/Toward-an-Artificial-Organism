"""P5c: P5a under the corrected objective (zero continuation at the lifetime boundary, gamma 0.998), with a
training lever that keeps the lifetime arm from collapsing.

Additive module; every earlier module is imported, never modified. Protocol: P5C_LIFETIME_PROTOCOL.md.

run_seed_life_acq is boundary.run_seed_life_z (S1) with one addition: `tag_offset`, passed to the LifeRunner. It
shifts each arm's training world tag, and with it the world, damage and action-sampling streams (the discovery
control: a trajectory-only change). tag_offset 0 with zero continuation, gamma 0.998 and entropy 0.01 reproduces
S1's p5a_zg run. The lever (entropy coefficient) and the discount are ordinary arguments: the phase-2 TrainConfig.
Phase 1 is the original run_phase1_life (unchanged), so the starting networks are P5a's stored ones.

Simulated variables only. No operator, stop, shutdown or host variable exists. A lifetime is a fixed-horizon
episode of the simulated world; the opt-out declines one simulated trial and changes nothing else.
"""
from __future__ import annotations

import copy
import time
from typing import Dict

import torch

from . import lifetime as L
from .boundary import ZLifeRunner, _curve
from .env import WorldConfig
from .factorial import state_to_bytes
from .selfeval import n_params
from .train import TrainConfig


def run_seed_life_acq(job) -> Dict[str, object]:
    """job = (seed, wcd, tcd, tcd2, iters, pay, warm_iters, warm_wrong, reg_iters, zero, tag_offset)."""
    seed, wcd, tcd, tcd2, iters, pay, warm_iters, warm_wrong, reg_iters, zero, tag_offset = job
    torch.set_num_threads(1)
    wc, tc, tc2 = WorldConfig(**wcd), TrainConfig(**tcd), TrainConfig(**tcd2)
    t0 = time.time()
    p1 = L.run_phase1_life(seed, wc, tc, warm_iters, warm_wrong, pay, reg_iters)
    out: Dict[str, object] = {"seed": seed, "pay": pay, "iters": iters, "phase1": p1["eval"], "curves": {},
                              "params": None, "zero_boundary": zero, "gamma": tc2.gamma, "ent_coef": tc2.ent_coef,
                              "tag_offset": tag_offset, "n_zeroed": {}}
    weights = {}
    for arm in L.ARMS_L:
        r = ZLifeRunner(arm, seed, wc, tc2, pay=pay, tag_offset=tag_offset)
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
