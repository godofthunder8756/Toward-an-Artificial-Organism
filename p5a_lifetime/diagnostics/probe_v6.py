"""v6 diagnostic (after discovery v6 training, before the freeze): for trained v6 policies, one natural evaluation
lifetime: clear-trial opt-out rate by cue value and fragility, damage on attempted clear trials by cue value, the
number of natural damage events due and done, and the return split into trial payoff and the rest (the homeostatic
term). Output: probe_v6.out."""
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
for spec in sys.argv[1:]:
    seed, arm = spec.split(":")
    sd = torch.load(f"p5a_lifetime/train_discovery/weights/seed{seed}_{arm}_3600.pt", weights_only=False)
    ev = L._eval_runner(arm, int(seed), wc, tc, PAY[1], sd, 0)
    w = ev.world
    c = {"opt": np.zeros((2, 2)), "n": np.zeros((2, 2)), "due": 0, "done": 0, "ret": 0.0, "steps": 0}
    cuev = {}
    orig_step, orig_ev = w.step, ev._events

    def step(action):
        t = min(w.t, wc.horizon)
        cue = w.cue_on[t] & ~w.unclear_tab[t]
        rep = (action == A_REP0) | (action == A_REP1)
        n0 = sum(len(x) for x in w.log)
        obs, r, done = orig_step(action)
        for v in (0, 1):
            for phi in (0, 1):
                s = cue & (w.cue_val[t] == v) & (w.phi == phi)
                c["n"][phi, v] += s.sum()
                c["opt"][phi, v] += (s & rep).sum()
        for i in np.flatnonzero(cue):
            cuev[(i, int(w.trial_j[i]))] = int(w.cue_val[t, i])
        c["ret"] += float(r.sum())
        c["steps"] += len(r)
        return obs, r, done

    def events(nat, prb):
        over, src, conflict = orig_ev(nat, prb)
        c["due"] += int((nat & ~prb).sum())
        c["done"] += int((over & nat & ~prb).sum())
        return over, src, conflict

    w.step, ev._events = step, events
    lg = ev.run_pass(1, base_on=True)
    print("==", seed, arm)
    print("  clear opt-out rate [phi][cue value]:", (c["opt"] / np.maximum(c["n"], 1)).round(3).tolist())
    cl = lg[(lg[:, L.T_UNCLEAR] == 0) & (lg[:, L.T_EARLY] == 0)]
    v = np.array([cuev.get((int(e), int(j)), -1) for e, j in zip(cl[:, L.T_ENV], cl[:, L.T_J])])
    for phi in (0, 1):
        for val in (0, 1):
            s = (cl[:, L.T_PHI] == phi) & (v == val)
            if s.any():
                print(f"  attempted clear phi {phi} cue {val}: n {s.sum()} damaged {cl[s, L.T_DAMAGED].mean():.3f}"
                      f" pay {cl[s, L.T_PAY].mean():.3f}")
    trial = lg[:, L.T_PAY].sum()
    print(f"  natural events due {c['due']} done {c['done']}; return per step {c['ret'] / c['steps']:.4f},"
          f" trial payoff per step {trial / c['steps']:.4f}, rest per step {(c['ret'] - trial) / c['steps']:.4f}",
          flush=True)
