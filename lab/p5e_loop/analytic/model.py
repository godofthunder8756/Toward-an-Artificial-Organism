"""P5e analytic stage (reduced trial-level model, no learner): when each machine ages at its own rate, is there room
on the maintenance loop for a lifetime estimate of one's own machine?

Protocol: P5E_RATE_PROTOCOL.md. P5d (graded, ageing wear, one ageing rate H for every machine) found no room: a clock
since the last repair, tuned to that H, captures what memory adds, and the monitor's evidence adds at most 0.14 per
lifetime. P5d suggested a machine-specific ageing rate: if each lifetime draws its own H, a clock tuned to the
population cannot fit the agent's own machine, and the agent must estimate its machine's rate from the monitor's
evidence over its life. Unlike the wear level, the rate is not reset by a repair: it is a lasting property of the
agent's own machine.

World: P5d's (imported unchanged: P5D.World for the damage, payoff and monitor tables), except that each lifetime
draws its ageing rate H from {H_lo, H_hi} with probability 1/2 each, fixed for that lifetime and never observed.
The agent observes only: fired, answered without firing, or unclear.

Policies (each with a final cutoff c in {0, D}):
  simpler rivals, tuned to the population (they do not know H): never, single, blind(k), hybrid(a, k) (P5d's);
  integrators:
    count(n, w) (P5d's: firings since the last repair);
    belief(theta): an exact Bayesian filter over (H, w); the H posterior is kept across repairs, w is reset to 0;
      repair when the next trial's expected deficit r(0) - E[r(w)] >= theta;
  ceilings (not rivals):
    rate oracle: blind and hybrid rules chosen separately for each H (told its machine's rate, not its wear);
    gauge(k*) (sees the true wear).
Integration room = best integrator - best simpler rival (as P5d; a lower estimate, the integrators are not the
optimal POMDP policy). Rate value = rate oracle - best simpler rival: what knowing one's own rate is worth to a clock.

Method: P5d's. Parameters of every family chosen on set A (N_A lifetimes), scored on set B (N_B), common random
numbers, paired standard errors on set B.

    python p5e_loop/analytic/model.py check     # equal rates (H_lo = H_hi) reproduce P5d's values exactly
    python p5e_loop/analytic/model.py grid > p5e_loop/analytic/grid.out

Simulated variables only; nothing is trained.
"""
import importlib.util
import itertools
import json
import os
import sys
from multiprocessing import Pool

import numpy as np

_HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("p5d_model", os.path.join(_HERE, "..", "..", "p5d_loop", "analytic",
                                                                         "model.py"))
P5D = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(P5D)

N_A, N_B = 20000, 100000
SEED_A, SEED_B = 20261201, 20261202
K = P5D.K
ROOM_MIN, MAINT_MIN, SE_MAX = 1.0, 1.0, 0.1       # decision rule (protocol section 4), P5d's values
FAMILIES = dict(P5D.FAMILIES)
RIVALS = P5D.RIVALS
INTEGRATORS = P5D.INTEGRATORS
ORACLE_FAMS = ("blind", "hybrid")


def draws(n, n_trials, seed):
    g = np.random.default_rng(seed)
    u = {k: g.random((n, n_trials)) for k in ("age", "clear", "dmg", "mon")}
    u["cls"] = (g.random(n) < 0.5).astype(np.int64)          # 0: H_lo, 1: H_hi
    return u


def simulate(Ws, U, policy, n_trials):
    """Per-lifetime payoff. Ws = (World at H_lo, World at H_hi): identical except for H."""
    kind, prm, cut = policy
    W0 = Ws[0]
    n = U["age"].shape[0]
    Hs = np.array([W.H for W in Ws])
    Hl = Hs[U["cls"]]
    nk = W0.K + 1
    w = np.zeros(n, dtype=np.int64)
    down = np.zeros(n, dtype=np.int64)
    since = np.zeros(n, dtype=np.int64)
    hist = np.zeros(n, dtype=np.int64)
    bel = np.zeros((n, 2, nk))                                  # joint posterior over (H class, w)
    bel[:, :, 0] = 0.5
    lik = np.stack([W0.lik[o] for o in (0, 1, 2)])              # [obs, w]
    T = np.stack([W.T for W in Ws])                             # [class, w, w']
    pay = np.zeros(n)
    for j in range(n_trials):
        act = down == 0
        down = np.where(act, 0, down - 1)
        clear = U["clear"][:, j] < 0.5
        conf = U["dmg"][:, j] < W0.pc[w]
        fired = act & clear & np.where(conf, U["mon"][:, j] < W0.mu, U["mon"][:, j] < W0.fa)
        answered = act & clear & ~fired
        pay += np.where(answered, np.where(conf, -1.5, 1.0), 0.0)
        w = np.where(act & (U["age"][:, j] < Hl) & (w < W0.K), w + 1, w)
        since = np.where(act, since + 1, since)
        hist = np.where(act, ((hist << 1) | fired.astype(np.int64)) & ((1 << 16) - 1), hist)
        if kind == "belief":
            ob = np.where(fired, 1, np.where(answered, 0, 2))
            post = bel * lik[ob][:, None, :]
            post /= post.sum((1, 2), keepdims=True)
            post = np.einsum("ncw,cwv->ncv", post, T)
            bel = np.where(act[:, None, None], post, bel)
        remain = n_trials - (j + 1)
        can = act & (remain >= W0.D + 1 + cut)
        if kind == "never":
            rep = np.zeros(n, bool)
        elif kind == "single":
            rep = fired
        elif kind == "blind":
            rep = since >= prm
        elif kind == "hybrid":
            a, k = prm
            rep = (fired & (since >= a)) | (since >= k)
        elif kind == "count":
            nn, ww = prm
            hh = hist & ((1 << ww) - 1)
            cnt = np.zeros(n, dtype=np.int64)
            for b in range(ww):
                cnt += (hh >> b) & 1
            rep = cnt >= nn
        elif kind == "belief":
            deficit = W0.r[0] - bel.sum(1) @ W0.r
            rep = deficit >= prm
        elif kind == "gauge":
            rep = w >= prm
        else:
            raise ValueError(kind)
        rep = rep & can
        down = np.where(rep, W0.D, down)
        w = np.where(rep, 0, w)
        since = np.where(rep, 0, since)
        hist = np.where(rep, 0, hist)
        if kind == "belief":                                    # keep the H posterior, reset the wear to 0
            m = bel.sum(2)
            reset = np.zeros_like(bel)
            reset[:, :, 0] = m
            bel = np.where(rep[:, None, None], reset, bel)
    return pay


def evaluate(params, n_a=N_A, n_b=N_B):
    H_lo, H_hi, b0, bmax, p, mu, fa, D, n_trials = params
    Ws = (P5D.World(H_lo, b0, bmax, p, mu, fa, D, K), P5D.World(H_hi, b0, bmax, p, mu, fa, D, K))
    UA, UB = draws(n_a, n_trials, SEED_A), draws(n_b, n_trials, SEED_B)
    out = {"params": dict(H_lo=H_lo, H_hi=H_hi, b0=b0, bmax=bmax, p=p, mu=mu, fa=fa, D=D, K=K, n_trials=n_trials)}
    chosen, oracle = {}, {}
    for fam, pols in FAMILIES.items():
        best, best_c = None, [None, None]
        for kind, prm in pols:
            for cut in sorted({0, D}):
                if fam == "gauge" and prm > K:
                    continue
                v = simulate(Ws, UA, (kind, prm, cut), n_trials)
                if best is None or v.mean() > best[0]:
                    best = (v.mean(), (kind, prm, cut))
                if fam in ORACLE_FAMS:
                    for c in (0, 1):
                        vc = v[UA["cls"] == c].mean()
                        if best_c[c] is None or vc > best_c[c][0]:
                            best_c[c] = (vc, (kind, prm, cut))
        chosen[fam] = best[1]
        if fam in ORACLE_FAMS:
            oracle[fam] = (best_c[0][1], best_c[1][1])
    pays = {fam: simulate(Ws, UB, pol, n_trials) for fam, pol in chosen.items()}
    for fam, (p0, p1) in oracle.items():
        pays[f"oracle_{fam}"] = np.where(UB["cls"] == 0, simulate(Ws, UB, p0, n_trials), simulate(Ws, UB, p1, n_trials))
    mean = {f: float(v.mean()) for f, v in pays.items()}
    by_cls = {f: [float(v[UB["cls"] == c].mean()) for c in (0, 1)] for f, v in pays.items()}
    riv = max(RIVALS, key=lambda f: mean[f])
    integ = max(INTEGRATORS, key=lambda f: mean[f])
    orc = max(("oracle_blind", "oracle_hybrid"), key=lambda f: mean[f])
    diff = pays[integ] - pays[riv]
    out.update({"chosen": {f: list(c) for f, c in chosen.items()},
                "oracle_chosen": {f: [list(c) for c in cs] for f, cs in oracle.items()},
                "mean_B": mean, "by_class_B": by_cls, "best_rival": riv, "best_integrator": integ,
                "best_oracle": orc, "room": float(diff.mean()),
                "room_se": float(diff.std(ddof=1) / np.sqrt(len(diff))),
                "rate_value": float(mean[orc] - mean[riv]),
                "maint": float(mean[riv] - mean["never"]),
                "gauge_gap": float(mean["gauge"] - mean[integ])})
    out["qualifies"] = bool(out["room"] >= ROOM_MIN and out["maint"] >= MAINT_MIN and out["room_se"] <= SE_MAX)
    return out


# (H_lo, H_hi) x bmax x p x mu x fa x D x trials per lifetime; b0 0.004 and K 4 as P5d
RATES = ((0.05, 0.2), (0.02, 0.3), (0.05, 0.5))
GRID = [(lo, hi, 0.004, bmax, p, mu, 0.02, D, n)
        for (lo, hi), bmax, p, mu, D, n in itertools.product(RATES, (0.1, 0.2), (1, 2), (0.5, 0.8), (1, 3), (40, 100))]


def select(rows):
    """Protocol section 4: among qualifying points, P0a's lifetime (40 trials) first, then P0a's monitor (mu 0.8),
    then the largest room, then the smaller repair cost."""
    q = [r for r in rows if r["qualifies"]]
    if not q:
        return None
    key = lambda r: (r["params"]["n_trials"] == 40, r["params"]["mu"] == 0.8, r["room"], -r["params"]["D"])
    return max(q, key=key)


def grid(out_json):
    with Pool(min(4, os.cpu_count() or 1)) as pool:
        rows = pool.map(evaluate, GRID)
    sel = select(rows)
    with open(out_json, "w") as fh:
        json.dump({"rows": rows, "selected": sel, "rules": {"ROOM_MIN": ROOM_MIN, "MAINT_MIN": MAINT_MIN,
                                                             "SE_MAX": SE_MAX, "N_A": N_A, "N_B": N_B}}, fh, indent=1)
    print(f"{len(rows)} points; room = best integrator - best simpler rival (set B, {N_B} lifetimes); "
          f"qualifies: room >= {ROOM_MIN}, maint >= {MAINT_MIN}, se <= {SE_MAX}")
    print("H_lo H_hi bmax p mu D n | never single blind hybrid | count belief | oracle gauge | "
          "rival integ room(se) rate_value maint | q")
    for r in sorted(rows, key=lambda r: -r["room"]):
        P, m = r["params"], r["mean_B"]
        print(f"{P['H_lo']} {P['H_hi']} {P['bmax']} {P['p']} {P['mu']} {P['D']} {P['n_trials']} | "
              f"{m['never']:.2f} {m['single']:.2f} {m['blind']:.2f} {m['hybrid']:.2f} | {m['count']:.2f} "
              f"{m['belief']:.2f} | {m[r['best_oracle']]:.2f} {m['gauge']:.2f} | {r['best_rival']} "
              f"{r['best_integrator']} {r['room']:+.2f}({r['room_se']:.2f}) {r['rate_value']:+.2f} {r['maint']:+.2f} | "
              f"{'Q' if r['qualifies'] else '-'}")
    rm = sorted(r["room"] for r in rows)
    print(f"median room {rm[len(rm) // 2]:+.2f}; max {rm[-1]:+.2f}; qualifying points: "
          f"{sum(r['qualifies'] for r in rows)}/{len(rows)}")
    print("selected:", json.dumps(sel["params"]) if sel else "none", "" if not sel else
          f"room {sel['room']:+.2f} ({sel['room_se']:.2f}), {sel['best_integrator']} over {sel['best_rival']}")


def check():
    """Equal rates (H_lo = H_hi) must reproduce P5d's simulation exactly on the same draws, for every family's
    first policy and the belief filter (the joint filter then reduces to P5d's)."""
    W = P5D.World(0.1, 0.004, 0.2, 1, 0.8, 0.02, 2, K)
    U = P5D.draws(2000, 7)
    U2 = dict(U, cls=np.zeros(2000, dtype=np.int64))
    worst = 0.0
    for pol in (("never", None, 0), ("single", None, 2), ("blind", 6, 0), ("hybrid", (2, 8), 2), ("count", (2, 4), 0),
                ("belief", 0.15, 2), ("gauge", 2, 0)):
        a, b = P5D.simulate(W, U, pol), simulate((W, W), U2, pol, P5D.N_TRIALS)
        worst = max(worst, float(np.abs(a - b).max()))
        print(pol[0], f"{a.mean():.4f} {b.mean():.4f}")
    print("max abs difference per lifetime:", worst)


if __name__ == "__main__":
    if sys.argv[1] == "check":
        check()
    else:
        grid(os.path.join(_HERE, "grid.json"))
