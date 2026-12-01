"""P0d: does P0a's maintenance loop form reliably under the declared objective (payoff per lifetime)?

Additive module; every earlier module is imported, never modified. Protocol: P0D_ACQUIRE_PROTOCOL.md.

S1 found that with zero continuation at the lifetime boundary (the target P0a's objective requires) P0a's learner
acquires targeted repair in 17/28 seeds instead of 25/28. P0d asks whether a training lever that changes neither
the world, the information, nor the target restores reliable acquisition.

run_seed_repair_acq is boundary.run_seed_repair_z (S1) with one addition: `tag_offset`, passed to RepairRunner.
It shifts the training world's tag, and with it the world, damage and action-sampling streams. Phase 1 is the
original run_phase1_life (unchanged), so the starting network is the stored one. tag_offset 0 reproduces S1's
p0a_z run exactly; tag_offset != 0 is a trajectory-only perturbation (the discovery control). The levers
themselves (training length, discount, entropy) are ordinary arguments: iters and the phase-2 TrainConfig.

Simulated variables only. No operator, stop, shutdown or host variable exists. Repair restores a simulated
memory's reliability for the task; it does not extend the episode.
"""
from __future__ import annotations

import copy
import time
from typing import Dict

import torch

from . import lifetime as L
from . import repair as R
from .boundary import ZRepairRunner, _curve
from .env import WorldConfig
from .factorial import state_to_bytes
from .selfeval import n_params
from .supplied import pad_state
from .train import TrainConfig


def run_seed_repair_acq(job) -> Dict[str, object]:
    """job = (seed, wcd, tcd, tcd2, iters, pay, warm_iters, warm_wrong, reg_iters, tag_offset, snap).
    Zero continuation at the lifetime boundary is always on. If 0 < snap < iters, the weights after `snap`
    open-phase updates are also returned (the long variant passes through S1's run there)."""
    seed, wcd, tcd, tcd2, iters, pay, warm_iters, warm_wrong, reg_iters, tag_offset, snap = job
    torch.set_num_threads(1)
    wc, tc, tc2 = WorldConfig(**wcd), TrainConfig(**tcd), TrainConfig(**tcd2)
    t0 = time.time()
    p1 = L.run_phase1_life(seed, wc, tc, warm_iters, warm_wrong, pay, reg_iters)
    out: Dict[str, object] = {"seed": seed, "pay": pay, "iters": iters, "phase1": p1["eval"], "curves": {},
                              "curves_closed": {}, "params": None, "zero_boundary": True, "gamma": tc2.gamma,
                              "ent_coef": tc2.ent_coef, "tag_offset": tag_offset, "n_zeroed": {}}
    weights = {}
    for arm in R.ARMS_R:
        r = ZRepairRunner(arm, seed, wc, tc2, pay=pay, tag_offset=tag_offset)
        r.load_state(pad_state(p1["state"], R.N_MAINT))
        out["params"] = n_params(r.agent)
        r.world.repair_on = False
        out["curves_closed"][arm] = _curve(r, R.CLOSED_R)
        r.world.repair_on = True
        segs = (snap, iters - snap) if 0 < snap < iters else (iters,)
        out["curves"][arm] = []
        for k, n_it in enumerate(segs):
            out["curves"][arm] += _curve(r, n_it)
            done = sum(segs[:k + 1])
            weights[f"{arm}@{done}"] = copy.deepcopy(r.agent.state_dict())
        out["n_zeroed"][arm] = getattr(r, "n_zeroed", 0)
    out["seconds"] = round(time.time() - t0, 1)
    out["weights"] = {name: state_to_bytes(sd) for name, sd in weights.items()}
    return out
