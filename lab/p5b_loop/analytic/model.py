"""P5b analytic stage (reduced trial-level model, no learner): on P0a's maintenance loop, is there room for a
lifetime estimate?

Layer 5 built on the credited Layer 0 <-> Layer 4 loop would integrate the monitor's evidence across trials (a
belief about the hidden machine state) instead of repairing on the current trial's detection. This model asks
how much that integration can be worth, before any learner is built.

P0a's trial-level model (p0a_repair/analytic/model.py, imported; its run_markov and pomdp are used unchanged)
with natural damage always a conflict (as in P0a's world; P0a's model took half). Policies:
  never; best blind every-k; single (repair iff the monitor fired on this trial: the per-trial rule, what an
  agent without memory across trials can do); count rules (repair on n firings among the last w trials);
  POMDP (the optimal policy on the model's binary monitor observations over the whole history, on a 2001-point
  belief grid: the reduced model's best integration, not a bound on every learner in the step-level world); gauge.
Room for Layer 5 = POMDP - max(single, blind, never).

    python p5b_loop/analytic/model.py grid1 > p5b_loop/analytic/grid1.out   # P0a's neighbourhood
    python p5b_loop/analytic/model.py grid2 > p5b_loop/analytic/grid2.out   # a wide search (noisier monitor,
                                                                            # costlier repair, more OK damage)
"""
import itertools
import os
import sys

import importlib.util  # noqa: E402

# P0a's model, loaded under its own name (both files are called model.py; a plain "import model" resolved to this
# file when it was itself imported as a module: fixed 2026-11-29, audit response; outputs unchanged)
_spec = importlib.util.spec_from_file_location(
    "p0a_analytic_model",
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "p0a_repair", "analytic", "model.py"))
M = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(M)


def tables(b_ok, b_w, mu, fa):
    out = {}
    for s, b in (("OK", b_ok), ("W", b_w)):
        pc = 1 - (1 - b) ** 8
        out[s] = [(0.5 * pc * mu, 0.0, 1, 1), (0.5 * pc * (1 - mu), -1.5, 0, 0), (0.5 * (1 - pc) * fa, 0.0, 1, 1),
                  (0.5 * (1 - pc) * (1 - fa), 1.0, 0, 0), (0.5, 0.0, 0, 1)]      # unclear: abstain, monitor blind
    return out


def count_rule(n, w):
    def dec(f, a, s, m):
        hist = ((m if m else ()) + (f,))[-w:]
        if sum(hist) >= n:
            return True, ()
        return False, hist[-(w - 1):] if w > 1 else ()
    return dec


def ev(h, b_ok, b_w, D, mu=0.8, fa=0.02, counts=True):
    tab, H = tables(b_ok, b_w, mu, fa), 1 - (1 - h) ** 12
    r = {"never": M.run_markov(tab, H, D, lambda f, a, s, m: (False, 0))}
    r["blind"], r["k"] = max((M.run_markov(tab, H, D, lambda f, a, s, m, k=k: ((m + 1) >= k, 0 if (m + 1) >= k
                                                                                 else m + 1)), k) for k in range(1, 25))
    r["single"] = M.run_markov(tab, H, D, lambda f, a, s, m: (bool(f), 0))
    if counts:
        r["count"], r["nw"] = max((M.run_markov(tab, H, D, count_rule(n, w)), (n, w))
                                  for n, w in ((2, 2), (2, 3), (2, 4), (2, 6), (3, 6), (2, 10), (3, 10)))
    r["pomdp"] = M.pomdp(tab, H, D)
    r["gauge"] = M.run_markov(tab, H, D, lambda f, a, s, m: (s == "W", 0))
    r["room"] = r["pomdp"] - max(r["single"], r["blind"], r["never"])
    return r


def grid1():
    print("h b_ok b_w D | never blind(k) single count(n,w) pomdp gauge | room single-blind")
    for h, b_ok, b_w, D in itertools.product((1 / 300, 1 / 150), (0.004, 0.01, 0.02), (0.04, 0.06, 0.1), (1, 2)):
        r = ev(h, b_ok, b_w, D)
        print(f"1/{round(1 / h)} {b_ok} {b_w} {D} | {r['never']:.2f} {r['blind']:.2f}({r['k']}) {r['single']:.2f} "
              f"{r['count']:.2f}{r['nw']} {r['pomdp']:.2f} {r['gauge']:.2f} | {r['room']:+.2f} "
              f"{r['single'] - r['blind']:+.2f}")


def grid2():
    rows = []
    for h, b_ok, b_w, D, mu, fa in itertools.product((1 / 300, 1 / 150), (0.01, 0.02, 0.03), (0.06, 0.1, 0.2), (2, 3),
                                                     (0.5, 0.8), (0.02, 0.08)):
        r = ev(h, b_ok, b_w, D, mu, fa, counts=False)
        rows.append((r["room"], h, b_ok, b_w, D, mu, fa, r))
    rows.sort(key=lambda x: -x[0])
    print(f"{len(rows)} points; room = pomdp - max(single, blind, never)")
    print("room h b_ok b_w D mu fa | never blind single pomdp gauge")
    for room, h, b_ok, b_w, D, mu, fa, r in rows[:15]:
        print(f"{room:+.2f} 1/{round(1 / h)} {b_ok} {b_w} {D} {mu} {fa} | {r['never']:.2f} {r['blind']:.2f} "
              f"{r['single']:.2f} {r['pomdp']:.2f} {r['gauge']:.2f}")
    rm = sorted(x[0] for x in rows)
    print(f"median room {rm[len(rm) // 2]:+.2f}; share of points with room >= 1.0: {sum(x >= 1.0 for x in rm)}/{len(rm)}")


if __name__ == "__main__":
    {"grid1": grid1, "grid2": grid2}[sys.argv[1]]()
