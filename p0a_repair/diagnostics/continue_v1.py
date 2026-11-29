"""P0a discovery diagnostic (disclosed, protocol section 6): continue the open phase of v1 seeds from their saved
weights (Adam restarted, new world streams: tag offset 500) for N more updates; does repair take off later?"""
import sys, json, torch
from multiprocessing import Pool
sys.path.insert(0, '.')
from run_trackc_paid import PAY, WEAR
from trackc_swap import repair as R
from trackc_swap.env import WorldConfig
from trackc_swap.train import TrainConfig


def go(seed, n=3600):
    torch.set_num_threads(1)
    wc, tc = WorldConfig(wear=WEAR), TrainConfig()
    r = R.RepairRunner("SELF", seed, wc, tc, pay=PAY[1], tag_offset=500)
    r.agent.load_state_dict(torch.load(f'p0a_repair/train_discovery_v1/weights/seed{seed}_SELF_3600.pt', weights_only=False))
    r.opt = torch.optim.Adam(r.agent.parameters(), lr=tc.lr)
    curve = []
    for _ in range(n):
        r.rollout(None, learn=True)
        st = r.end_episode_if_due()
        if st is not None:
            curve.append(st)
    return seed, curve


if __name__ == '__main__':
    seeds = [int(s) for s in sys.argv[1:]]
    with Pool(len(seeds)) as p:
        for seed, c in p.imap_unordered(go, seeds):
            rp = [x['repairs'] for x in c]; py = [x['pay_life'] for x in c]
            blk = lambda v: ' '.join(f'{sum(v[i:i+36]) / len(v[i:i+36]):.2f}' for i in range(0, len(v), 36))
            print(seed, 'repairs:', blk(rp), flush=True)
            print(seed, 'pay:    ', blk(py), flush=True)
