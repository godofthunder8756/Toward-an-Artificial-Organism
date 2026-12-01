"""P5f: P5a under the corrected objective, with LIFE warm-started from a trained RESET agent.

Additive module; every earlier module is imported, never modified. Protocol: P5F_WARM_PROTOCOL.md.

P5c found that at gamma 0.998 with zero continuation the lifetime arm LIFE settles on a fixed non-task policy
(abstain at every probe, or opt out of every clear trial) in most seeds, while RESET (state reset at every cue)
learns the task. P5f starts LIFE from RESET's trained weights, so it starts from the task and has only to learn to
use the state it carries across trials.

Training has two stages. Stage A is S1's p5a_zg run (phase 1, then each arm 1800 closed + 3600 open updates at
gamma 0.998, zero continuation, entropy 0.01): stored for the discovery seeds, trained by
life_acquire.run_seed_life_acq (tag offset 0, which reproduces S1) for the confirmation seeds. Stage B (this module)
continues one arm for `iters` open updates from given starting weights, with a fresh optimizer and its own world
streams (tag offset CONT_OFFSET):
  RESET from RESET_A; SUPPLIED from SUPPLIED_A (both arms get the same extra training as LIFE);
  LIFE_warm from RESET_A (the lever); LIFE_long from LIFE_A (the control: the same extra training from LIFE's own
  start). LIFE_warm and LIFE_long use the same runner arm, tag and streams: they differ only in their start.

Simulated variables only. No operator, stop, shutdown or host variable exists. A lifetime is a fixed-horizon
episode of the simulated world; the opt-out declines one simulated trial and changes nothing else.
"""
from __future__ import annotations

import io
import time
from typing import Dict

import torch

from .boundary import ZLifeRunner, _curve
from .env import WorldConfig
from .factorial import state_to_bytes
from .train import TrainConfig

CONT_OFFSET = 1000
# stage-B run -> (runner arm, stage-A arm whose weights start it)
RUNS = {"RESET": ("RESET", "RESET"), "SUPPLIED": ("SUPPLIED", "SUPPLIED"),
        "LIFE_warm": ("LIFE", "RESET"), "LIFE_long": ("LIFE", "LIFE"),
        "LIFE_warm_ent": ("LIFE", "RESET")}            # v2 only: the warm start with entropy 0.03 for LIFE


def continue_arm(job) -> Dict[str, object]:
    """job = (seed, run, wcd, tcd2, iters, pay, zero, start_bytes): one stage-B run."""
    seed, run, wcd, tcd2, iters, pay, zero, start = job
    torch.set_num_threads(1)
    arm = RUNS[run][0]
    wc, tc2 = WorldConfig(**wcd), TrainConfig(**tcd2)
    t0 = time.time()
    r = ZLifeRunner(arm, seed, wc, tc2, pay=pay, tag_offset=CONT_OFFSET)
    r.zero_boundary = zero
    r.agent.load_state_dict(torch.load(io.BytesIO(start), weights_only=False))
    r.world.early_on = True
    curve = _curve(r, iters)
    return {"seed": seed, "run": run, "arm": arm, "iters": iters, "gamma": tc2.gamma, "ent_coef": tc2.ent_coef,
            "zero_boundary": zero, "tag_offset": CONT_OFFSET, "curve": curve, "n_zeroed": getattr(r, "n_zeroed", 0),
            "seconds": round(time.time() - t0, 1), "weights": state_to_bytes(r.agent.state_dict())}
