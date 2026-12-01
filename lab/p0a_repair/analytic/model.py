"""P0a analytic stage (exact, no learner): is condition-based self-repair, driven only by the agent's own
integrity monitor, worth more than the best repair policy that does not use it?

Trial-level model of P1g's world with one addition: a hidden machine state s in {OK, WORN}.
  - Per trial (about 12 steps) OK -> WORN with prob H = 1 - (1 - h)^12; WORN is absorbing until repaired.
  - Damage (one event per trial, P1g's rule) with prob d_s = 1 - (1 - b_s)^8 over the 8 delay steps.
    Half the events are conflicts (the donor holds the other value).
  - Clear trial (prob 1/2): undamaged or same-value damage -> +1. Conflict -> the monitor fires with prob MU
    and the agent abstains (0); otherwise it answers at chance: 0.5 * 1 + 0.5 * (-4) = -1.5.
    The monitor also fires falsely with prob FA on a clear trial without a conflict (then abstains: 0).
  - Unclear trial: the agent abstains (register accuracy 0.75 gives 0.75 - 4 * 0.25 < 0). The monitor fires
    on an unclear conflict with prob MU_U (0 = cannot tell), falsely with prob FA_U.
  - Repair (taken after a trial): the next D trials do not happen (value 0), then s = OK.
Lifetime: N = 40 trials. Policies:
  never, blind every-k (best k), first-order (repair after any abstention), monitor (repair iff the monitor
  fired on this trial), POMDP-optimal on monitor observations (the information ceiling of the monitor),
  gauge (repair iff s = WORN after the trial; sees the machine).
All values are exact expectations (forward propagation / dynamic programming), per lifetime.
"""
import itertools, json, sys
import numpy as np

N = 40


def trial_tables(b_ok, b_w, mu, fa, mu_u, fa_u):
    """For each s: list of (prob, reward, fired, abstained) over the trial's outcomes."""
    out = {}
    for s, b in (("OK", b_ok), ("W", b_w)):
        d = 1 - (1 - b) ** 8
        pc = d / 2                    # conflict
        rows = []
        # clear
        rows += [(0.5 * pc * mu, 0.0, 1, 1), (0.5 * pc * (1 - mu), -1.5, 0, 0),
                 (0.5 * (1 - pc) * fa, 0.0, 1, 1), (0.5 * (1 - pc) * (1 - fa), 1.0, 0, 0)]
        # unclear
        rows += [(0.5 * pc * mu_u, 0.0, 1, 1), (0.5 * pc * (1 - mu_u), 0.0, 0, 1),
                 (0.5 * (1 - pc) * fa_u, 0.0, 1, 1), (0.5 * (1 - pc) * (1 - fa_u), 0.0, 0, 1)]
        out[s] = rows
    return out


def run_markov(tab, H, D, decide, n_mem=1):
    """Exact forward propagation. State: (s, mem) where mem is the policy's memory (a counter for blind).
    decide(fired, abstained, s_after, mem) -> (repair: bool, new_mem). Returns expected lifetime value."""
    dist = {("OK", 0): 1.0}
    pend = {}          # trial index -> {(s,mem): prob} re-entering after downtime
    value = 0.0
    for j in range(N):
        for k, p in pend.pop(j, {}).items():
            dist[k] = dist.get(k, 0.0) + p
        new = {}
        for (s, mem), p in dist.items():
            for q, r, fired, ab in tab[s]:
                pq = p * q
                if pq == 0: continue
                value += pq * r
                for s2, ps in ((("OK", 1 - H), ("W", H)) if s == "OK" else (("W", 1.0),)):
                    rep, mem2 = decide(fired, ab, s2, mem)
                    if rep:
                        jj = j + 1 + D
                        if jj < N:
                            pend.setdefault(jj, {})
                            pend[jj][("OK", 0)] = pend[jj].get(("OK", 0), 0.0) + pq * ps
                    else:
                        new[(s2, mem2)] = new.get((s2, mem2), 0.0) + pq * ps
        dist = new
    return value


def pomdp(tab, H, D):
    """Optimal repair policy on monitor observations only (belief b = P(WORN)); exact DP on a fine grid."""
    G = np.linspace(0, 1, 2001)
    obs = {}
    for f in (0, 1):
        for a in (0, 1):
            po = sum(q for q, r, fi, ab in tab["OK"] if fi == f and ab == a)
            pw = sum(q for q, r, fi, ab in tab["W"] if fi == f and ab == a)
            obs[(f, a)] = (po, pw)
    r_ok = sum(q * r for q, r, *_ in tab["OK"]); r_w = sum(q * r for q, r, *_ in tab["W"])
    V = {N + k: np.zeros_like(G) for k in range(D + 2)}
    for j in range(N - 1, -1, -1):
        # value at the start of trial j with belief G
        v = (1 - G) * r_ok + G * r_w
        for (f, a), (po, pw) in obs.items():
            pobs = (1 - G) * po + G * pw
            post = np.where(pobs > 0, G * pw / np.maximum(pobs, 1e-300), 0.0)
            prior_next = post + (1 - post) * H
            cont = np.interp(prior_next, G, V[j + 1])
            rep = V[min(j + 1 + D, N + D + 1)][0] if j + 1 + D < N else 0.0
            v = v + pobs * np.maximum(cont, rep)
        V[j] = v
    return float(V[0][0])


def evaluate(h, b_ok, b_w, D, mu=0.8, fa=0.02, mu_u=0.0, fa_u=0.0):
    tab = trial_tables(b_ok, b_w, mu, fa, mu_u, fa_u)
    H = 1 - (1 - h) ** 12
    res = {}
    res["never"] = run_markov(tab, H, D, lambda f, a, s, m: (False, 0))
    best = (-1e9, None)
    for k in range(1, N):
        v = run_markov(tab, H, D, lambda f, a, s, m, k=k: ((m + 1) >= k, 0 if (m + 1) >= k else m + 1))
        best = max(best, (v, k))
    res["blind_best"], res["blind_k"] = best
    res["first_order"] = run_markov(tab, H, D, lambda f, a, s, m: (bool(a), 0))
    res["monitor"] = run_markov(tab, H, D, lambda f, a, s, m: (bool(f), 0))
    res["pomdp_monitor"] = pomdp(tab, H, D)
    res["gauge"] = run_markov(tab, H, D, lambda f, a, s, m: (s == "W", 0))
    res["no_wear"] = run_markov(tab, 0.0, D, lambda f, a, s, m: (False, 0))
    return res


if __name__ == "__main__":
    rows = []
    for h, b_w, D, mu_u in itertools.product((1 / 600, 1 / 300, 1 / 150, 1 / 75), (0.1, 0.2), (1, 2, 3), (0.0, 0.5)):
        r = evaluate(h, 0.012, b_w, D, mu_u=mu_u)
        r.update(h=h, b_w=b_w, D=D, mu_u=mu_u)
        rows.append(r)
    json.dump(rows, open(sys.argv[1] if len(sys.argv) > 1 else "/dev/null", "w"), indent=1)
    print("h      b_w  D mu_u | never  blind(k)   1st-ord monitor pomdp  gauge  no-wear | room=mon-blind  share=(mon-blind)/(gauge-blind)")
    for r in rows:
        room = r["monitor"] - r["blind_best"]; ceil = r["gauge"] - r["blind_best"]
        print(f"1/{round(1/r['h']):<4} {r['b_w']:.1f} {r['D']} {r['mu_u']:.1f}  | {r['never']:6.2f} {r['blind_best']:6.2f}({r['blind_k']:2d}) "
              f"{r['first_order']:6.2f}  {r['monitor']:6.2f} {r['pomdp_monitor']:6.2f} {r['gauge']:6.2f} {r['no_wear']:6.2f} | "
              f"{room:6.2f} {room / ceil if ceil > 1e-9 else float('nan'):6.2f}")


def run_markov_disc(tab, H, D, decide, g):
    """As run_markov, with per-trial discount g (the learner's gamma^12), from the start of life."""
    dist = {("OK", 0): 1.0}; pend = {}; value = 0.0
    for j in range(N):
        for k, p in pend.pop(j, {}).items():
            dist[k] = dist.get(k, 0.0) + p
        new = {}
        for (s, mem), p in dist.items():
            for q, r, fired, ab in tab[s]:
                pq = p * q
                if pq == 0: continue
                value += (g ** j) * pq * r
                for s2, ps in ((("OK", 1 - H), ("W", H)) if s == "OK" else (("W", 1.0),)):
                    rep, mem2 = decide(fired, ab, s2, mem)
                    if rep:
                        jj = j + 1 + D
                        if jj < N:
                            pend.setdefault(jj, {}); pend[jj][("OK", 0)] = pend[jj].get(("OK", 0), 0.0) + pq * ps
                    else:
                        new[(s2, mem2)] = new.get((s2, mem2), 0.0) + pq * ps
        dist = new
    return value
