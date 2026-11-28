"""v4 diagnostic: opt-out rate on clear trials by cue value, and the number of natural damage events that found no
donor (seed 5001 LIFE, one natural evaluation lifetime). Output: probe_v4_cue.out."""
import sys

import numpy as np
import torch

sys.path.insert(0, ".")
from run_trackc_paid import PAY, WEAR                      # noqa: E402
from trackc_swap import lifetime as L                      # noqa: E402
from trackc_swap.env import A_REP0, A_REP1, WorldConfig    # noqa: E402
from trackc_swap.train import TrainConfig                  # noqa: E402

torch.set_num_threads(2)
wc, tc = WorldConfig(wear=WEAR), TrainConfig()
sd = torch.load("p5a_lifetime/train_discovery_v4/weights/seed5001_LIFE_3600.pt", weights_only=False)
ev = L._eval_runner("LIFE", 5001, wc, tc, PAY[1], sd, 0)
w = ev.world
cnt = {"opt": np.zeros(2), "n": np.zeros(2), "nat_due": 0, "nat_done": 0}
orig_step, orig_ev = w.step, ev._events


def step(action):
    t = min(w.t, wc.horizon)
    m = w.cue_on[t] & ~w.unclear_next if hasattr(w, "unclear_next") else w.cue_on[t]
    rep = (action == A_REP0) | (action == A_REP1)
    out = orig_step(action)
    cl = m & ~w.unclear          # the unclear flag of the new trial is set at the cue
    for v in (0, 1):
        s = cl & (w.cue_val[t] == v)
        cnt["n"][v] += s.sum()
        cnt["opt"][v] += (s & rep).sum()
    return out


def events(nat, prb):
    over, donor, conflict = orig_ev(nat, prb)
    cnt["nat_due"] += int((nat & ~prb).sum())
    cnt["nat_done"] += int((over & nat & ~prb).sum())
    return over, donor, conflict


w.step, ev._events = step, events
ev.run_pass(1, base_on=True)
print("clear trials by cue value: n", cnt["n"].tolist(), "opt-out rate", (cnt["opt"] / cnt["n"]).round(3).tolist())
print("natural damage events due", cnt["nat_due"], "happened", cnt["nat_done"])
