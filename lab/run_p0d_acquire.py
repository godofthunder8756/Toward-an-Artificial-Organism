"""P0d: does P0a's maintenance loop form reliably under the declared objective? Protocol: P0D_ACQUIRE_PROTOCOL.md.

Discovery (seeds: eight of S1's nine flipped seeds, which learned the loop with P0a's original target and not with
zero continuation): four variants, all with zero continuation at the lifetime boundary.

    python run_p0d_acquire.py --train ctrl --max-new 4     # trajectory-only control (other world / sampling streams)
    python run_p0d_acquire.py --train long --max-new 4     # 14,400 open-phase updates (passes through S1 at 7,200)
    python run_p0d_acquire.py --train gamma --max-new 4    # gamma 0.998 in phase 2
    python run_p0d_acquire.py --train ent --max-new 4      # entropy coefficient 0.03 in phase 2
    python run_p0d_acquire.py --analyse ctrl               # (and long, gamma, ent)
    python run_p0d_acquire.py --select                     # the discovery rule (protocol section 5)
    python run_p0d_acquire.py --score p0d_acquire/discovery_ctrl

Confirmation (after the freeze; fresh seeds 6300-6327, the selected variant):

    python run_p0d_acquire.py --train confirm --max-new 4
    python run_p0d_acquire.py --analyse confirm
"""
import argparse
import dataclasses
import json
import os
import platform
import sys
import time
from dataclasses import asdict
from multiprocessing import Pool

import torch

import run_p0a_repair as P0A
import run_p5a_lifetime as P5
from run_trackc_paid import PAY, WEAR
from run_trackc_probe import fmt, med, sha
from tools.provenance import record as provenance
from trackc_swap.acquire import run_seed_repair_acq
from trackc_swap.env import WorldConfig
from trackc_swap.factorial import state_from_bytes
from trackc_swap.repair import collect_repair
from trackc_swap.selfcomp import REG_ITERS_C, WARM_ITERS_C, WARM_WRONG_C
from trackc_swap.train import TrainConfig

OUT = "p0d_acquire"
DISC_SEEDS = [6104, 6106, 6109, 6110, 6114, 6116, 6120, 6123]   # S1's flipped seeds, the first eight by number
CONF_SEEDS = list(range(6300, 6328))                            # never used in RepairWorld or LifeWorld
CTRL_OFFSET = 500                                               # world tag 71 -> 571 (no other study uses it)
VARIANTS = {
    "ctrl": {"iters": P0A.ITERS, "gamma": 0.99, "ent_coef": 0.01, "tag_offset": CTRL_OFFSET},
    "long": {"iters": 2 * P0A.ITERS, "gamma": 0.99, "ent_coef": 0.01, "tag_offset": 0},
    "gamma": {"iters": P0A.ITERS, "gamma": 0.998, "ent_coef": 0.01, "tag_offset": 0},
    "ent": {"iters": P0A.ITERS, "gamma": 0.99, "ent_coef": 0.03, "tag_offset": 0},
}
TIE_ORDER = ("long", "gamma", "ent")     # protocol section 5: least change to the learner and objective first
LEVERS = TIE_ORDER
SELECTED = "ent"                         # set at the freeze (2026-11-30) from --select; see SELECTION.md
LEARN_TARGET = 0.10                      # a seed has learned the loop: targeting >= 0.10 and value > 0
QUALIFY_MIN = 6                          # a lever qualifies: learners >= max(6, control + 3) of 8 ...
QUALIFY_OVER_CTRL = 3
MONITOR_MIN = 0.5                        # ... and median M_probe >= 0.5 (the loop's monitor intact)
N_MIN_A = 20                             # confirmation: at least 20 usable seeds per primary
S1_WEIGHTS = os.path.join("s1_boundary", "train_p0a_z", "weights")
SOURCES = sorted(set(P0A.SOURCES + ["trackc_swap/boundary.py", "trackc_swap/acquire.py", "run_p0d_acquire.py",
                                    "test_p0d_acquire.py", "tools/provenance.py", "P0D_ACQUIRE_PROTOCOL.md"]))


def conds():
    c = {f"disc_{v}": dict(VARIANTS[v], seeds=DISC_SEEDS, variant=v) for v in VARIANTS}
    if SELECTED is not None:
        c["confirm"] = dict(VARIANTS[SELECTED], seeds=CONF_SEEDS, variant=SELECTED)
    return c


def _name(cond):
    return cond if cond == "confirm" else cond.replace("disc_", "discovery_")


# ---------------------------------------------------------------- training
def job(cond, seed):
    c = conds()[cond]
    wc, tc = WorldConfig(wear=WEAR), TrainConfig()
    tc2 = dataclasses.replace(tc, gamma=c["gamma"], ent_coef=c["ent_coef"])
    snap = P0A.ITERS if c["iters"] > P0A.ITERS else 0
    return (seed, asdict(wc), asdict(tc), asdict(tc2), c["iters"], PAY[1], WARM_ITERS_C, WARM_WRONG_C, REG_ITERS_C,
            c["tag_offset"], snap)


def train(cond, max_new):
    c = conds()[cond]
    out = os.path.join(OUT, f"train_{_name(cond)}")
    wdir, pdir = os.path.join(out, "weights"), os.path.join(out, "partial")
    os.makedirs(wdir, exist_ok=True)
    os.makedirs(pdir, exist_ok=True)
    todo = [s for s in c["seeds"] if not os.path.exists(os.path.join(pdir, f"seed{s}.json"))]
    if max_new:
        todo = todo[:max_new]
    prov = provenance("run_p0d_acquire")
    prov.pop("checkpoints_sha256")
    t0 = time.time()
    if todo:
        with Pool(min(len(todo), os.cpu_count() or 1)) as pool:
            for k, r in enumerate(pool.imap_unordered(run_seed_repair_acq, [job(cond, s) for s in todo]), 1):
                for name, b in r.pop("weights").items():
                    arm, p = name.split("@")
                    torch.save(state_from_bytes(b), os.path.join(wdir, f"seed{r['seed']}_{arm}_{p}.pt"))
                r["provenance_at_start"] = prov
                path = os.path.join(pdir, f"seed{r['seed']}.json")
                with open(path + ".tmp", "w") as fh:
                    json.dump(json.loads(json.dumps(r, default=float)), fh)
                os.replace(path + ".tmp", path)
                print(f"[job {k}/{len(todo)}] seed {r['seed']} ({r['seconds']} s, elapsed {time.time() - t0:.0f} s)",
                      flush=True)
    n = sum(os.path.exists(os.path.join(pdir, f"seed{s}.json")) for s in c["seeds"])
    print(f"{n} of {len(c['seeds'])} trained", flush=True)


# ---------------------------------------------------------------- analysis
def analyse_seed(j):
    seed, wdir, iters = j
    torch.set_num_threads(1)
    wc, tc = WorldConfig(wear=WEAR), TrainConfig()
    weights = {a: torch.load(os.path.join(wdir, f"seed{seed}_{a}_{iters}.pt"), weights_only=False)
               for a in P0A.ARMS_R}
    return {"seed": seed, "arms": collect_repair(seed, weights, wc, tc, PAY[1])}


def learned(p):
    return p["target"] is not None and p["value"] is not None and p["target"] >= LEARN_TARGET and p["value"] > 0


def same_as_s1(seed, wdir):
    """The long variant's weights at 7,200 open-phase updates against S1's p0a_z weights (same streams)."""
    a = os.path.join(wdir, f"seed{seed}_SELF_{P0A.ITERS}.pt")
    b = os.path.join(S1_WEIGHTS, f"seed{seed}_SELF_{P0A.ITERS}.pt")
    if not (os.path.exists(a) and os.path.exists(b)):
        return None
    x, y = torch.load(a, weights_only=False), torch.load(b, weights_only=False)
    return x.keys() == y.keys() and all(torch.equal(x[k], y[k]) for k in x)


def score(raw, cond_meta):
    sc = P0A.score(raw)
    ps = sc["per_seed"]
    seeds = sorted(ps, key=int)
    n_ok = {k: sc[f"P0A_{i}"]["n"] >= N_MIN_A for i, k in enumerate(("target", "cause", "value"), 1)}
    label = sc["overall"]
    if cond_meta["cond"] == "confirm":
        if not all(n_ok.values()) and label != "INVALID":
            label = "UNDETERMINED"
        p0d = ("INVALID" if label == "INVALID" else
               "LOOP_ACQUIRED_UNDER_DECLARED_OBJECTIVE" if label == "MONITOR_DRIVEN_SELF_MAINTENANCE" else
               "LOOP_NOT_RELIABLY_ACQUIRED")
    else:
        p0d = "DISCOVERY"
    return {"cond": cond_meta["cond"], "variant": cond_meta["variant"], "p0d": p0d, "label": label,
            "label_printed": sc["overall"], "n_min_ok": n_ok, "n_seeds": len(seeds),
            "learners": sum(learned(ps[s]) for s in seeds), "learner_seeds": [int(s) for s in seeds if learned(ps[s])],
            "same_as_s1_at_7200": cond_meta.get("same_as_s1"),
            "primaries": {k: sc[k] for k in ("valid", "monitor", "room", "P0A_1", "P0A_2", "P0A_3")},
            "medians": sc["medians"],
            "per_seed": {s: {k: ps[s][k] for k in ("target", "cause", "value", "M_probe")} for s in seeds}}


def report(sc, title):
    L = [f"# {title}", ""]
    if sc["cond"] == "confirm":
        L += [f"**P0d: {sc['p0d']}.** P0a's frozen scorer: {sc['label']} (printed {sc['label_printed']}; at least "
              f"{N_MIN_A} usable seeds per primary: {sc['n_min_ok']}).", ""]
    L += [f"- learners (targeting >= {LEARN_TARGET} and value > 0): {sc['learners']}/{sc['n_seeds']} "
          f"({', '.join(map(str, sc['learner_seeds'])) or 'none'})",
          f"- weights at {P0A.ITERS} equal S1's p0a_z weights (long variant only): {sc['same_as_s1_at_7200']}",
          f"- P0a validity: {sc['primaries']['valid']}", "", "## P0a primaries (Holm over three)", ""]
    pr = sc["primaries"]
    L += [P5.tline(f"P0A_{i} {k}", pr[f"P0A_{i}"]) for i, k in enumerate(("target", "cause", "value"), 1)]
    L += [P5.tline("monitor", pr["monitor"]), P5.tline("room (gauge - best blind)", pr["room"]), "",
          "## Medians", "", "| measure | value |", "| --- | --- |"]
    L += [f"| {k} | {fmt(v, 4)} |" for k, v in sc["medians"].items()]
    L += ["", "## Per seed", "", "| seed | target | cause | value | M_probe | learned |", "| --- | --- | --- | --- | --- | --- |"]
    L += [f"| {s} | " + " | ".join(fmt(p[k], 3) for k in ("target", "cause", "value", "M_probe")) +
          f" | {'yes' if learned(p) else 'no'} |" for s, p in sc["per_seed"].items()]
    return "\n".join(L) + "\n"


def load_train(cond):
    c = conds()[cond]
    pdir = os.path.join(OUT, f"train_{_name(cond)}", "partial")
    recs = []
    for s in c["seeds"]:
        path = os.path.join(pdir, f"seed{s}.json")
        if not os.path.exists(path):
            sys.exit(f"training not finished: seed {s}")
        with open(path) as fh:
            recs.append(json.load(fh))
    return recs


def analyse(cond):
    c = conds()[cond]
    out = os.path.join(OUT, _name(cond))
    os.makedirs(out, exist_ok=True)
    if os.path.exists(os.path.join(out, "raw.json")):
        sys.exit("refusing to overwrite raw.json")
    wdir = os.path.join(OUT, f"train_{_name(cond)}", "weights")
    raw = {"train": load_train(cond)}
    with Pool(min(len(c["seeds"]), os.cpu_count() or 1)) as pool:
        raw["eval"] = sorted(pool.imap_unordered(analyse_seed, [(s, wdir, c["iters"]) for s in c["seeds"]]),
                             key=lambda r: r["seed"])
    same = None
    if c["iters"] > P0A.ITERS and c["tag_offset"] == 0 and c["seeds"] == DISC_SEEDS:
        same = {str(s): same_as_s1(s, wdir) for s in c["seeds"]}
    title = (f"P0d {_name(cond)}: variant {c['variant']} (iters {c['iters']}, gamma {c['gamma']}, entropy "
             f"{c['ent_coef']}, tag offset {c['tag_offset']}), zero continuation (seeds {c['seeds'][0]}-{c['seeds'][-1]})")
    meta = {"cond": cond, "variant": c["variant"], "title": title, "seeds": c["seeds"], "config": VARIANTS[c["variant"]],
            "same_as_s1": same, "python": platform.python_version(), "torch": torch.__version__,
            "source_sha256": {p: sha(p) for p in SOURCES if os.path.exists(p)}}
    raw = json.loads(json.dumps(raw, default=float))
    with open(os.path.join(out, "raw.json"), "w") as fh:
        json.dump({"meta": meta, "raw": raw}, fh)
    sc = score(raw, meta)
    with open(os.path.join(out, "scores.json"), "w") as fh:
        json.dump({"meta": meta, "scores": sc}, fh, indent=1, default=str)
    rep = report(sc, title)
    with open(os.path.join(out, "REPORT.md"), "w") as fh:
        fh.write(rep)
    with open(os.path.join(out, "provenance.json"), "w") as fh:
        json.dump(provenance("run_p0d_acquire", [wdir]), fh, indent=1)
    print(rep)


# ---------------------------------------------------------------- discovery rule
def select(counts, monitors):
    """counts / monitors: {variant: learners of 8 / median M_probe}. Returns (selected or None, qualifying)."""
    c = counts["ctrl"]
    need = max(QUALIFY_MIN, c + QUALIFY_OVER_CTRL)
    ok = [v for v in LEVERS if counts[v] >= need and monitors[v] is not None and monitors[v] >= MONITOR_MIN]
    if not ok:
        return None, ok
    best = max(counts[v] for v in ok)
    return next(v for v in TIE_ORDER if v in ok and counts[v] == best), ok


def run_select():
    counts, monitors, rows = {}, {}, []
    for v in VARIANTS:
        path = os.path.join(OUT, f"discovery_{v}", "scores.json")
        if not os.path.exists(path):
            sys.exit(f"discovery variant {v} not analysed")
        with open(path) as fh:
            sc = json.load(fh)["scores"]
        counts[v], monitors[v] = sc["learners"], med(p["M_probe"] for p in sc["per_seed"].values())
        rows.append((v, sc["learners"], monitors[v], sc["same_as_s1_at_7200"]))
    sel, ok = select(counts, monitors)
    need = max(QUALIFY_MIN, counts["ctrl"] + QUALIFY_OVER_CTRL)
    L = ["# P0d discovery: selection (protocol section 5)", "",
         f"Rule: a lever qualifies if learners >= max({QUALIFY_MIN}, control + {QUALIFY_OVER_CTRL}) = {need} of 8 and "
         f"median M_probe >= {MONITOR_MIN}; the most learners wins; ties in the order {', '.join(TIE_ORDER)}.", "",
         "| variant | learners of 8 | median M_probe | weights at 7,200 = S1 |", "| --- | --- | --- | --- |"]
    L += [f"| {v} | {n} | {fmt(m, 3)} | {s} |" for v, n, m, s in rows]
    L += ["", f"**Qualifying: {', '.join(ok) or 'none'}. Selected: {sel or 'NONE (no freeze; reported to the PI)'}.**"]
    os.makedirs(os.path.join(OUT, "discovery"), exist_ok=True)
    with open(os.path.join(OUT, "discovery", "SELECTION.md"), "w") as fh:
        fh.write("\n".join(L) + "\n")
    with open(os.path.join(OUT, "discovery", "selection.json"), "w") as fh:
        json.dump({"counts": counts, "monitors": monitors, "qualifying": ok, "selected": sel, "need": need}, fh, indent=1)
    print("\n".join(L))


def main():
    ap = argparse.ArgumentParser()
    names = list(VARIANTS) + ["confirm"]
    ap.add_argument("--train", choices=names)
    ap.add_argument("--max-new", type=int, default=0)
    ap.add_argument("--analyse", choices=names)
    ap.add_argument("--select", action="store_true")
    ap.add_argument("--score")
    a = ap.parse_args()
    cond = lambda v: v if v == "confirm" else f"disc_{v}"
    if (a.train or a.analyse) == "confirm" and SELECTED is None:
        sys.exit("confirmation needs the freeze (SELECTED is None)")
    if a.train:
        return train(cond(a.train), a.max_new)
    if a.analyse:
        return analyse(cond(a.analyse))
    if a.select:
        return run_select()
    if a.score:
        with open(os.path.join(a.score, "raw.json")) as fh:
            d = json.load(fh)
        print(report(score(d["raw"], d["meta"]), d["meta"]["title"]), end="")
        return
    sys.exit("choose --train, --analyse, --select or --score")


if __name__ == "__main__":
    main()
