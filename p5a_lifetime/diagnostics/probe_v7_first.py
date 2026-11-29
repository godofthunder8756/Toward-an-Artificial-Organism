"""P5a v7 diagnostic: clear-trial opt-out by trial index j and fragility (a leak check: j = 0 must not separate)."""
import sys, torch, numpy as np
sys.path.insert(0, '.')
from run_trackc_paid import PAY, WEAR
from trackc_swap import lifetime as L
from trackc_swap.env import WorldConfig
from trackc_swap.train import TrainConfig
torch.set_num_threads(2)
wc, tc = WorldConfig(wear=WEAR), TrainConfig()
for spec in sys.argv[1:]:
    seed, arm = spec.split(':')
    sd = torch.load(f'p5a_lifetime/train_discovery/weights/seed{seed}_{arm}_3600.pt', weights_only=False)
    lg = L._eval_runner(arm, int(seed), wc, tc, PAY[1], sd, 0).run_pass(1, base_on=True)
    clear = lg[:, L.T_UNCLEAR] == 0
    print('==', seed, arm, flush=True)
    for j in range(5):
        r = [lg[clear & (lg[:, L.T_J] == j) & (lg[:, L.T_PHI] == p), L.T_EARLY].mean() for p in (0, 1)]
        d = lg[(lg[:, L.T_J] == j) & (lg[:, L.T_PHI] == 1) & (lg[:, L.T_EARLY] == 0), L.T_DAMAGED].mean()
        print(f"j {j}: opt-out ROBUST {r[0]:.3f} FRAGILE {r[1]:.3f} | attempted FRAGILE damaged {d:.3f}", flush=True)
