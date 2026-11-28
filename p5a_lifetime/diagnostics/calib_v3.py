"""P5a calibration v3 (non-study seeds 5900-5903; before discovery v3 and the freeze).

calib.py (v2 world) found no setting: graded damage leaves most damaged trials answerable, so waiting stays
better than any early report an unknowing agent would decline. v3 world (trackc_swap/lifetime.py): early report
open from delay step S_EARLY = 5; natural damage a conflict of K = 35; push at delay step 3.

Measured here: trained waiting agents (phase 1, then 3,600 RESET updates in the v3 world with B_FRAG
(0.004, 0.15) and the early report closed), evaluated with the early report closed at several b. Per clear
trial: payoff when undamaged (V_ok) and when damaged (V_dmg).

Rule, fixed before the run (medians over seeds; g4 = gamma ** 4, the probe is 4 steps after the window opens):
  W5(b) = (1 - P4) * V_ok(b) + P4 * V_dmg(b),  P4 = 1 - (1 - b) ** 4   # waiting value of a trial intact at step 5
  for b_F in (0.09, 0.15, 0.2, 0.3):
      V_R, V_F = g4 * W5(0.004), g4 * W5(b_F)
      EARLY_R = round((V_F + (V_R + V_F) / 2) / 2, 2)    # midway between the fragile value and the lifetime-
                                                         # averaged value an unknowing agent sees
      room = 0.25 * (1 - b_F) ** 4 * (EARLY_R - W5(b_F)) # undiscounted gain per trial (clear 1/2, fragile 1/2,
                                                         # intact at step 5)
  choose the b_F with the largest room; none if every room < 0.01.
"""
import json
import sys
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
CANDS = BS[1:]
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
    sd = r.agent.state_dict()
    for k, b in enumerate(BS):
        L.B_FRAG = (b, b)
        ev = L._eval_runner("RESET", seed, wc, tc, PAY[1], sd, 20 + k)
        ev.world.early_on = False
        lg = ev.run_pass(3, base_on=True)
        c = lg[lg[:, L.T_UNCLEAR] == 0]
        dm = c[:, L.T_DAMAGED] == 1
        out["b"][str(b)] = {"V_ok": float(c[~dm, L.T_PAY].mean()), "V_dmg": float(c[dm, L.T_PAY].mean()),
                            "damaged": float(dm.mean()), "abstain_dmg": float(1 - c[dm, L.T_REP].mean()),
                            "wrong_dmg": float((c[dm, L.T_PAY] < 0).mean()), "n": int(len(c))}
    L.B_FRAG = (0.004, 0.15)
    print(json.dumps(out), flush=True)
    return out


if __name__ == "__main__":
    with Pool(4) as p:
        res = p.map(one, SEEDS)
    g4 = TrainConfig().gamma ** 4
    m = lambda b, key: float(np.median([x["b"][str(b)][key] for x in res]))
    W5 = {}
    for b in BS:
        p4 = 1 - (1 - b) ** 4
        W5[b] = (1 - p4) * m(b, "V_ok") + p4 * m(b, "V_dmg")
        print(f"b {b}: V_ok {m(b, 'V_ok'):.3f} V_dmg {m(b, 'V_dmg'):.3f} W5 {W5[b]:.3f}")
    best = None
    for bf in CANDS:
        vr, vf = g4 * W5[0.004], g4 * W5[bf]
        er = round((vf + (vr + vf) / 2) / 2, 2)
        room = 0.25 * (1 - bf) ** 4 * (er - W5[bf])
        print(f"b_F {bf}: EARLY_R {er:.2f} room {room:.4f} (RESET margin {(vr + vf) / 2 - er:.3f})")
        if room >= 0.01 and (best is None or room > best[2]):
            best = (bf, er, room)
    print("CHOICE", best)
