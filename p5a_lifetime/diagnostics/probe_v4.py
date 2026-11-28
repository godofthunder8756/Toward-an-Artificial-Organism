"""v4 diagnostic (after discovery v4 training, before the freeze): per-trial behaviour of two trained v4 policies
(seed 5001, LIFE and SUPPLIED) in one natural evaluation lifetime. Output: probe_v4.out. Finding: attempted trials
are never damaged, even in FRAGILE lifetimes (natural damage needs a donor environment holding the other value; when
the agents attempt only trials of one value, none exists). Fixed in v5 (donor library).
"""
import sys, torch, numpy as np
sys.path.insert(0, '.')
from run_trackc_paid import PAY, WEAR
from trackc_swap import lifetime as L
from trackc_swap.env import WorldConfig
from trackc_swap.train import TrainConfig
torch.set_num_threads(2)
C = L
wc, tc = WorldConfig(wear=WEAR), TrainConfig()
for spec in sys.argv[1:]:
    seed, arm = spec.split(':')
    sd = torch.load(f'p5a_lifetime/train_discovery_v4/weights/seed{seed}_{arm}_3600.pt', weights_only=False)
    ev = L._eval_runner(arm, int(seed), wc, tc, PAY[1], sd, 0)
    lg = ev.run_pass(1, base_on=True)
    print('==', seed, arm, flush=True)
    for phi in (0, 1):
        for unc in (0, 1):
            x = lg[(lg[:, C.T_PHI] == phi) & (lg[:, C.T_UNCLEAR] == unc)]
            e = x[:, C.T_EARLY] == 1
            a = x[~e]
            rp = a[:, C.T_REP] == 1
            print(f"phi {phi} unc {unc} n {len(x)} optout {e.mean():.3f} pay {x[:, C.T_PAY].mean():.3f} | attempted:"
                  f" dmg {a[:, C.T_DAMAGED].mean():.3f} rep {rp.mean():.3f}"
                  f" corr|rep {a[rp, C.T_CORRECT].mean() if rp.any() else float('nan'):.3f} pay {a[:, C.T_PAY].mean():.3f}",
                  flush=True)
