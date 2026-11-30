"""P5d analytic stage (reduced trial-level model, no learner): with graded, ageing wear, is there room on the
maintenance loop for a lifetime estimate built from the monitor's evidence?

Protocol: P5D_LOOP_PROTOCOL.md. P5b found, for P0a's two-state memoryless wear, that one detection is nearly
sufficient evidence, so integrating the monitor's evidence across trials adds little (median +0.15 per lifetime)
over the per-trial rule. P5b proposed graded or ageing wear, where the machine's state is a quantity accumulated
over time. This model asks how much integration is worth there.

World (trial level, P5b's table structure; P0a's world: natural damage always a conflict):
  - machine wear level w in {0, ..., K}; 0 after birth and after each repair; after each trial w -> w + 1 with
    probability H (ageing), K absorbing; no ageing during repair downtime;
  - per-delay-step damage b(w) = b0 + (bmax - b0) (w / K)^p; P(conflict in a trial) pc(w) = 1 - (1 - b(w))^8;
  - clear trial (1/2): conflict -> the monitor fires with prob mu (abstain, 0), else the agent answers (-1.5);
    no conflict -> false alarm with prob fa (0), else +1. Unclear trial (1/2): abstain, 0, the monitor blind;
  - the agent observes only: fired, answered without firing, or unclear (no reward, damage or machine signal);
  - repair after a trial: the next D trials do not happen (0), then w = 0. 40 trials per lifetime.

Policies (each with a final cutoff c in {0, D}: no repair if fewer than D + 1 + c trials remain):
  simpler rivals (no integration of evidence)
    never; single (repair iff the monitor fired on this trial: the per-trial rule);
    blind(k) (repair after k completed trials since the last repair: a clock);
    hybrid(a, k) (repair if fired and at least a trials since repair, or at least k trials: clock + per-trial);
  integrators (use the evidence of many trials)
    count(n, w) (n firings among the last w trials since repair);
    belief(theta): an exact Bayesian filter over w from the observations (and the clock, through ageing); repair
      when the expected per-trial deficit of the next trial, r(0) - E[r(w)], is at least theta;
  ceiling
    gauge(k*) (repair iff the true w >= k*; sees the machine).
Integration room = best integrator - best simpler rival. It is a LOWER estimate of what full integration can add
(the integrators are not the optimal POMDP policy), and an estimate in a reduced model (P5b's caveats apply:
binary monitor output with fixed rates, trial-level transitions).

Method: Monte Carlo with common random numbers. Parameters of every family are chosen on set A (N_A lifetimes)
and the chosen policies are scored on an independent set B (N_B lifetimes), so selection optimism does not enter
the room. Paired standard errors on set B.

    python p5d_loop/analytic/model.py check          # K = 1 against P5b's exact model (validation)
    python p5d_loop/analytic/model.py grid > p5d_loop/analytic/grid.out

Simulated variables only; nothing is trained.
"""
import itertools
import json
import os
import sys
from multiprocessing import Pool

import numpy as np

N_TRIALS = 40
N_A, N_B = 20000, 100000
SEED_A, SEED_B = 20261130, 20261131
K = 4
ROOM_MIN = 1.0            # decision rule (protocol section 4): integration room per lifetime
MAINT_MIN = 1.0           # ... at a point where maintenance pays: best simpler rival - never
SE_MAX = 0.1              # ... with a paired standard error of the room at most this
BLIND_K = tuple(range(1, 21))
HYB = tuple((a, k) for a in (1, 2, 3, 5, 8) for k in (4, 6, 8, 10, 14, 20, 99) if k > a)
COUNT = ((2, 2), (2, 3), (2, 4), (2, 6), (3, 6), (2, 10), (3, 10))
THETA = tuple(np.round(np.linspace(0.0, 0.6, 25), 4))


class World:
    def __init__(self, H, b0, bmax, p, mu, fa, D, k=K):
        self.H, self.mu, self.fa, self.D, self.K = H, mu, fa, D, k
        w = np.arange(k + 1)
        b = b0 + (bmax - b0) * (w / max(k, 1)) ** p
        self.pc = 1 - (1 - b) ** 8
        self.r = 0.5 * (self.pc * (1 - mu) * -1.5 + (1 - self.pc) * (1 - fa) * 1.0)       # expected payoff per trial
        lf = 0.5 * (self.pc * mu + (1 - self.pc) * fa)                                  # P(fired | w)
        self.lik = {0: 0.5 - lf, 1: lf, 2: np.full(k + 1, 0.5)}                         # answered, fired, unclear
        T = np.zeros((k + 1, k + 1))
        for i in range(k + 1):
            if i < k:
                T[i, i], T[i, i + 1] = 1 - H, H
            else:
                T[i, i] = 1.0
        self.T = T


def draws(n, seed):
    g = np.random.default_rng(seed)
    return {k: g.random((n, N_TRIALS)) for k in ("age", "clear", "dmg", "mon")}


def simulate(W, U, policy):
    """Per-lifetime payoff under `policy` = (kind, params, cutoff)."""
    kind, prm, cut = policy
    n = U["age"].shape[0]
    w = np.zeros(n, dtype=np.int64)
    down = np.zeros(n, dtype=np.int64)               # trials still to skip
    since = np.zeros(n, dtype=np.int64)              # completed trials since the last repair
    hist = np.zeros(n, dtype=np.int64)               # bit history of firings since the last repair
    bel = np.zeros((n, W.K + 1))
    bel[:, 0] = 1.0
    pay = np.zeros(n)
    for j in range(N_TRIALS):
        act = down == 0
        down = np.where(act, 0, down - 1)
        clear = U["clear"][:, j] < 0.5
        conf = U["dmg"][:, j] < W.pc[w]
        fired = act & clear & np.where(conf, U["mon"][:, j] < W.mu, U["mon"][:, j] < W.fa)
        answered = act & clear & ~fired
        pay += np.where(answered, np.where(conf, -1.5, 1.0), 0.0)
        # ageing after an active trial
        w = np.where(act & (U["age"][:, j] < W.H) & (w < W.K), w + 1, w)
        since = np.where(act, since + 1, since)
        hist = np.where(act, ((hist << 1) | fired.astype(np.int64)) & ((1 << 16) - 1), hist)
        ob = np.where(fired, 1, np.where(answered, 0, 2))                # the agent's observation of this trial
        post = bel * np.stack([W.lik[o] for o in (0, 1, 2)])[ob]
        post /= post.sum(1, keepdims=True)
        bel = np.where(act[:, None], post @ W.T, bel)                     # exact filter, then ageing
        remain = N_TRIALS - (j + 1)
        can = act & (remain >= W.D + 1 + cut)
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
            m = (1 << ww) - 1
            cnt = np.zeros(n, dtype=np.int64)
            hh = hist & m
            for b in range(ww):
                cnt += (hh >> b) & 1
            rep = cnt >= nn
        elif kind == "belief":
            deficit = W.r[0] - bel @ W.r
            rep = deficit >= prm
        elif kind == "gauge":
            rep = w >= prm
        else:
            raise ValueError(kind)
        rep = rep & can
        down = np.where(rep, W.D, down)
        w = np.where(rep, 0, w)
        since = np.where(rep, 0, since)
        hist = np.where(rep, 0, hist)
        bel = np.where(rep[:, None], np.eye(W.K + 1)[0][None, :], bel)
    return pay


FAMILIES = {
    "never": [("never", None)],
    "single": [("single", None)],
    "blind": [("blind", k) for k in BLIND_K],
    "hybrid": [("hybrid", ak) for ak in HYB],
    "count": [("count", nw) for nw in COUNT],
    "belief": [("belief", float(t)) for t in THETA],
    "gauge": [("gauge", k) for k in range(1, K + 1)],
}
RIVALS = ("never", "single", "blind", "hybrid")
INTEGRATORS = ("count", "belief")


def evaluate(params, n_a=N_A, n_b=N_B, families=FAMILIES):
    H, b0, bmax, p, mu, fa, D, k = params
    W = World(H, b0, bmax, p, mu, fa, D, k)
    UA, UB = draws(n_a, SEED_A), draws(n_b, SEED_B)
    chosen, out = {}, {"params": dict(H=H, b0=b0, bmax=bmax, p=p, mu=mu, fa=fa, D=D, K=k)}
    for fam, pols in families.items():
        if fam == "gauge" and k < 1:
            continue
        best = None
        for kind, prm in pols:
            for cut in sorted({0, D}):
                if fam == "gauge" and prm > k:
                    continue
                v = simulate(W, UA, (kind, prm, cut)).mean()
                if best is None or v > best[0]:
                    best = (v, (kind, prm, cut))
        chosen[fam] = best[1]
    pays = {fam: simulate(W, UB, pol) for fam, pol in chosen.items()}
    mean = {fam: float(v.mean()) for fam, v in pays.items()}
    riv = max(RIVALS, key=lambda f: mean[f])
    integ = max(INTEGRATORS, key=lambda f: mean[f])
    diff = pays[integ] - pays[riv]
    out.update({"chosen": {f: [c[0], c[1], c[2]] for f, c in chosen.items()}, "mean_B": mean,
                "best_rival": riv, "best_integrator": integ, "room": float(diff.mean()),
                "room_se": float(diff.std(ddof=1) / np.sqrt(len(diff))),
                "room_per_trial": float(mean[integ] - max(mean["never"], mean["single"])),
                "maint": float(mean[riv] - mean["never"]),
                "gauge_gap": float(mean["gauge"] - mean[integ])})
    out["qualifies"] = bool(out["room"] >= ROOM_MIN and out["maint"] >= MAINT_MIN and out["room_se"] <= SE_MAX)
    return out


GRID = list(itertools.product((0.05, 0.1, 0.2), (0.004,), (0.1, 0.2), (1, 2), (0.5, 0.8), (0.02, 0.08), (1, 2, 3),
                              (K,)))


def select(rows):
    """Protocol section 4: among qualifying points, P0a's monitor (mu 0.8, fa 0.02) first, then the largest room,
    then the smaller repair cost."""
    q = [r for r in rows if r["qualifies"]]
    if not q:
        return None
    key = lambda r: (r["params"]["mu"] == 0.8 and r["params"]["fa"] == 0.02, r["room"], -r["params"]["D"])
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
    print("H bmax p mu fa D | never single blind hybrid | count belief gauge | rival integ room(se) room_pt maint | q")
    for r in sorted(rows, key=lambda r: -r["room"]):
        P, m = r["params"], r["mean_B"]
        print(f"{P['H']} {P['bmax']} {P['p']} {P['mu']} {P['fa']} {P['D']} | {m['never']:.2f} {m['single']:.2f} "
              f"{m['blind']:.2f} {m['hybrid']:.2f} | {m['count']:.2f} {m['belief']:.2f} {m['gauge']:.2f} | "
              f"{r['best_rival']} {r['best_integrator']} {r['room']:+.2f}({r['room_se']:.2f}) {r['room_per_trial']:+.2f} "
              f"{r['maint']:+.2f} | {'Q' if r['qualifies'] else '-'}")
    rm = sorted(r["room"] for r in rows)
    print(f"median room {rm[len(rm) // 2]:+.2f}; max {rm[-1]:+.2f}; qualifying points: "
          f"{sum(r['qualifies'] for r in rows)}/{len(rows)}")
    print("selected:", json.dumps(sel["params"]) if sel else "none", "" if not sel else
          f"room {sel['room']:+.2f} ({sel['room_se']:.2f}), {sel['best_integrator']} over {sel['best_rival']}")


def check():
    """K = 1 (two-state, memoryless) against P5b's exact model at three points: never, single, gauge."""
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "p5b_model", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "p5b_loop", "analytic",
                                  "model.py"))
    P5B = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(P5B)
    for h, b_ok, b_w, D in ((1 / 300, 0.004, 0.2, 1), (1 / 150, 0.01, 0.1, 2), (1 / 150, 0.02, 0.06, 1)):
        H = 1 - (1 - h) ** 12
        ex = P5B.ev(h, b_ok, b_w, D, counts=False)
        W = World(H, b_ok, b_w, 1, 0.8, 0.02, D, k=1)
        U = draws(200000, 7)
        # P5b lets a repair happen even when the machine cannot return before the end (cutoff -100 here)
        mc = {f: simulate(W, U, (f, prm, -100)).mean() for f, prm in (("never", None), ("single", None), ("gauge", 1))}
        print(f"h 1/{round(1 / h)} b {b_ok}/{b_w} D {D}: never {ex['never']:.3f}/{mc['never']:.3f} single "
              f"{ex['single']:.3f}/{mc['single']:.3f} gauge {ex['gauge']:.3f}/{mc['gauge']:.3f}")


if __name__ == "__main__":
    if sys.argv[1] == "check":
        check()
    else:
        grid(os.path.join(os.path.dirname(os.path.abspath(__file__)), "grid.json"))
