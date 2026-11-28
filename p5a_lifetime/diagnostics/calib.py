"""P5a calibration diagnostic (after discovery v2, before the freeze; non-study seeds 5900-5903).

Discovery v2: with the early report closed in phase 1, every arm (SUPPLIED included) still reports early on
~99% of clear trials after phase 2. Likely cause: with gamma = 0.99 the probe payoff comes 8 steps after delay
step 1, so the lifetime-averaged discounted value of waiting is below EARLY_R = 0.8 and early reporting is the
per-trial optimum for an agent that does not know its fragility.

This script measures the waiting payoff of trained waiting agents (phase 1, then 3,600 RESET updates in the
fragile world with the early report closed) at several per-step damage rates b, early report closed.

Rule, fixed before the run (W(b) = median over seeds of the payoff per clear trial when waiting;
g8 = gamma ** 8; V(b) = g8 * W(b); robust b_R = 0.004 unchanged):
  for each candidate fragile b_F in (0.09, 0.15, 0.2, 0.3):
     EARLY_R(b_F) = (V(b_F) + (V(b_R) + V(b_F)) / 2) / 2   # midway between the fragile value and the
                                                          # lifetime-averaged value an unknowing agent sees
     room(b_F) = 0.25 * (EARLY_R(b_F) - W(b_F))           # undiscounted gain per trial from reporting early
                                                          # on clear fragile trials (clear 1/2, fragile 1/2)
  choose the smallest b_F with room(b_F) >= 0.02; EARLY_R rounded to 0.01.
"""
import json
import sys
from dataclasses import asdict
from multiprocessing import Pool

import numpy as np
import torch

sys.path.insert(0, ".")
from run_trackc_paid import PAY, WEAR                      # noqa: E402
from trackc_swap import lifetime as L                      # noqa: E402
from trackc_swap.env import WorldConfig                    # noqa: E402
from trackc_swap.selfcomp import REG_ITERS_C, WARM_ITERS_C, WARM_WRONG_C   # noqa: E402
from trackc_swap.train import TrainConfig                  # noqa: E402

SEEDS = (5900, 5901, 5902, 5903)
BS = (0.004, 0.09, 0.15, 0.2, 0.3)
ITERS = 3600


def one(seed):
    torch.set_num_threads(1)
    wc, tc = WorldConfig(wear=WEAR), TrainConfig()
    p1 = L.run_phase1_life(seed, wc, tc, WARM_ITERS_C, WARM_WRONG_C, PAY[1], REG_ITERS_C)
    r = L.LifeRunner("RESET", seed, wc, tc, pay=PAY[1])
    r.load_state(p1["state"])
    r.world.early_on = False
    for _ in range(ITERS):
        r.rollout(None, learn=True)
        r.end_episode_if_due()
    out = {"seed": seed, "phase1": p1["eval"], "b": {}}
    for k, b in enumerate(BS):
        L.B_FRAG = (b, b)
        ev = L._eval_runner("RESET", seed, wc, tc, PAY[1], r.agent.state_dict(), 5 + k)
        ev.world.early_on = False
        lg = ev.run_pass(3, base_on=True)
        c = lg[lg[:, L.T_UNCLEAR] == 0]
        out["b"][str(b)] = {"wait_pay": float(c[:, L.T_PAY].mean()), "damaged": float(c[:, L.T_DAMAGED].mean()),
                            "report": float(c[:, L.T_REP].mean()), "correct": float(c[:, L.T_CORRECT].mean()),
                            "wrong": float((c[:, L.T_PAY] < 0).mean()), "n": int(len(c))}
    print(json.dumps(out), flush=True)
    return out


if __name__ == "__main__":
    with Pool(4) as p:
        res = p.map(one, SEEDS)
    g8 = TrainConfig().gamma ** 8
    W = {b: float(np.median([x["b"][str(b)]["wait_pay"] for x in res])) for b in BS}
    print("W", W)
    V = {b: g8 * w for b, w in W.items()}
    choice = None
    for bf in BS[1:]:
        er = (V[bf] + (V[0.004] + V[bf]) / 2) / 2
        room = 0.25 * (er - W[bf])
        print(f"b_F {bf}: EARLY_R {er:.3f} room {room:.4f}")
        if choice is None and room >= 0.02:
            choice = (bf, round(er, 2))
    print("CHOICE", choice)
