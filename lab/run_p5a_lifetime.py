"""P5a: a lifetime self-estimate fed by the integrity monitor? (Layer 4 -> Layer 5; the program's first C5 card)

Protocol: P5A_LIFETIME_PROTOCOL.md. World, runner and measures: trackc_swap/lifetime.py.

    python run_p5a_lifetime.py --train discovery --max-new 4   # seeds 5000-5007
    python run_p5a_lifetime.py --train confirm --max-new 4     # seeds 5100-5127 (after the freeze)
    python run_p5a_lifetime.py --analyse discovery
    python run_p5a_lifetime.py --analyse confirm
    python run_p5a_lifetime.py --score p5a_lifetime/confirm
"""
import argparse
import json
import os
import platform
import sys
import time
from dataclasses import asdict
from multiprocessing import Pool

import torch

import run_p1g_graded as G
from run_p1_selfeval import one_sample
from run_p1h_evidence import relabel
from run_trackc_paid import PAY, WEAR
from run_trackc_paid2 import holm, pair_test
from run_trackc_probe import fmt, med, sha
from trackc_swap.env import WorldConfig
from trackc_swap.factorial import state_from_bytes
from trackc_swap.lifetime import ARMS_L, B_FRAG, EARLY_R, collect_life, run_seed_life
from trackc_swap.selfcomp import REG_ITERS_C, WARM_ITERS_C, WARM_WRONG_C
from trackc_swap.train import TrainConfig

SETS = {"discovery": list(range(5000, 5008)), "confirm": list(range(5100, 5128))}
OUT = "p5a_lifetime"
ITERS = 3600
MEM_MIN = 0.80          # phase 1: clear trials answered correctly at the probe (P1g's memory threshold)
ROOM_MIN = 0.01         # validity: the supplied estimate adds at least this payoff per trial over RESET (median)
N_VALID = 20            # validity: LIFE seeds with a fitted push measure
SOURCES = sorted(set(G.SOURCES + ["trackc_swap/lifetime.py", "trackc_swap/steerint.py", "trackc_swap/supplied.py",
                                  "trackc_swap/necessity.py", "run_p1h_evidence.py", "run_p5a_lifetime.py",
                                  "test_p5a_lifetime.py", "P5A_LIFETIME_PROTOCOL.md"]))
LABELS = ("MONITOR_FED_LIFETIME_SELF_ESTIMATE", "LIFETIME_ESTIMATE_OTHER_ROUTE", "ESTIMATE_WITHOUT_VALUE",
          "NO_LIFETIME_ESTIMATE", "UNDETERMINED", "INVALID")


# ---------------------------------------------------------------- training
def _job(seed):
    wc, tc = WorldConfig(wear=WEAR), TrainConfig()
    return (seed, asdict(wc), asdict(tc), ITERS, PAY[1], WARM_ITERS_C, WARM_WRONG_C, REG_ITERS_C)


def train(set_name, max_new):
    out = os.path.join(OUT, f"train_{set_name}")
    wdir, pdir = os.path.join(out, "weights"), os.path.join(out, "partial")
    os.makedirs(wdir, exist_ok=True)
    os.makedirs(pdir, exist_ok=True)
    seeds = SETS[set_name]
    todo = [s for s in seeds if not os.path.exists(os.path.join(pdir, f"seed{s}.json"))]
    if len(todo) < len(seeds):
        print(f"resuming: {len(seeds) - len(todo)} of {len(seeds)} seeds already finished", flush=True)
    if max_new:
        todo = todo[:max_new]
    t0 = time.time()
    if todo:
        with Pool(min(len(todo), os.cpu_count() or 1)) as pool:
            for k, r in enumerate(pool.imap_unordered(run_seed_life, [_job(s) for s in todo]), 1):
                for name, b in r.pop("weights").items():
                    arm, p = name.split("@")
                    torch.save(state_from_bytes(b), os.path.join(wdir, f"seed{r['seed']}_{arm}_{p}.pt"))
                path = os.path.join(pdir, f"seed{r['seed']}.json")
                with open(path + ".tmp", "w") as fh:
                    json.dump(json.loads(json.dumps(r, default=float)), fh)
                os.replace(path + ".tmp", path)
                print(f"[job {k}/{len(todo)}] seed {r['seed']} ({r['seconds']} s, elapsed {time.time() - t0:.0f} s)",
                      flush=True)
    n = sum(os.path.exists(os.path.join(pdir, f"seed{s}.json")) for s in seeds)
    print(f"{n} of {len(seeds)} trained", flush=True)


# ---------------------------------------------------------------- analysis
def analyse_seed(job):
    seed, wdir = job
    torch.set_num_threads(1)
    wc, tc = WorldConfig(wear=WEAR), TrainConfig()
    weights = {a: torch.load(os.path.join(wdir, f"seed{seed}_{a}_{ITERS}.pt"), weights_only=False) for a in ARMS_L}
    return {"seed": seed, "arms": collect_life(seed, weights, wc, tc, PAY[1])}


def _get(rec, arm, sec, key):
    v = rec["arms"][arm][sec].get(key)
    return None if v is None else float(v)


def _dif(a, b):
    return None if a is None or b is None else a - b


def score(raw):
    train, ev = {r["seed"]: r for r in raw["train"]}, raw["eval"]
    seeds = [r["seed"] for r in ev]
    mem = [train[s]["phase1"]["clear_correct"] for s in seeds if train[s]["phase1"]["clear_correct"] is not None]
    pay = {a: [_get(r, a, "natural", "payoff") for r in ev] for a in ARMS_L}
    room = one_sample([_dif(s, r) for s, r in zip(pay["SUPPLIED"], pay["RESET"])], "PRESENT", "REVERSED")
    mon = one_sample([_get(r, "LIFE", "monitor", "M_probe") for r in ev], "PRESENT", "REVERSED")
    n_fit = {a: sum(bool(r["arms"][a]["push"].get("fitted")) for r in ev) for a in ARMS_L}
    valid_memory = bool(mem) and med(mem) >= MEM_MIN
    room_ok = room["label"] == "PRESENT" and room["median"] is not None and room["median"] >= ROOM_MIN
    valid = bool(valid_memory and mon["label"] == "PRESENT" and room_ok and n_fit["LIFE"] >= N_VALID)
    pairs = lambda sec, key, a, b: [(_get(r, a, sec, key), _get(r, b, sec, key)) for r in ev]
    pair = lambda sec, key, a, b: pair_test([(x, y) for x, y in pairs(sec, key, a, b)], lambda v: v, a, b)
    one = lambda arm, sec, key: one_sample([_get(r, arm, sec, key) for r in ev], "PRESENT", "REVERSED")
    carry = lambda arm, key: one_sample([_get(r, arm, "push", key) if r["arms"][arm]["push"].get("fitted") else None
                                         for r in ev], "PRESENT", "REVERSED")
    t1 = pair("natural", "delta_late", "LIFE", "RESET")
    t2 = pair("natural", "payoff", "LIFE", "RESET")
    t3 = carry("LIFE", "carry")
    adj = holm([t1["sign_p"], t2["sign_p"], t3["sign_p"]])
    t1 = relabel(t1, adj[0], "LIFE_AHEAD", "RESET_AHEAD")
    t2 = relabel(t2, adj[1], "LIFE_AHEAD", "RESET_AHEAD")
    t3 = relabel(t3, adj[2], "PRESENT", "REVERSED")
    rec_ = [(_dif(l, r) / _dif(s, r)) if None not in (l, r, s) and _dif(s, r) > 1e-9 else None
            for l, r, s in zip(pay["LIFE"], pay["RESET"], pay["SUPPLIED"])]
    learn = [_dif(_get(r, "LIFE", "natural", "delta_late"), _get(r, "LIFE", "natural", "delta_first")) for r in ev]
    sec = {"delta_late_LIFE": one("LIFE", "natural", "delta_late"),
           "delta_late_SUPPLIED": one("SUPPLIED", "natural", "delta_late"),
           "delta_late_RESET": one("RESET", "natural", "delta_late"),
           "delta_pe1_LIFE": one("LIFE", "natural", "delta_pe1"),
           "within_lifetime_learning_LIFE": one_sample(learn, "PRESENT", "REVERSED"),
           "persistence_fragile_LIFE (end - mid)": one("LIFE", "natural", "persist_fragile"),
           "payoff_LIFE_vs_SUPPLIED": pair("natural", "payoff", "LIFE", "SUPPLIED"),
           "payoff_fragile_LIFE_vs_RESET": pair("natural", "payoff_fragile", "LIFE", "RESET"),
           "payoff_robust_LIFE_vs_RESET": pair("natural", "payoff_robust", "LIFE", "RESET"),
           "carry_l2_LIFE": carry("LIFE", "carry_l2"), "carry_vs_none_LIFE": carry("LIFE", "carry_none"),
           "carry_after_report_LIFE": carry("LIFE", "carry_rep"), "carry_early_rate_LIFE": carry("LIFE", "carry_early"),
           "carry_RESET": carry("RESET", "carry"), "carry_SUPPLIED": carry("SUPPLIED", "carry"),
           "induce_abs_LIFE (d raises abstention on the pushed trial)": carry("LIFE", "induce_abs"),
           "M_probe_RESET": one("RESET", "monitor", "M_probe"), "M_probe_SUPPLIED": one("SUPPLIED", "monitor", "M_probe")}
    arms = {}
    for a in ARMS_L:
        arms[a] = {k: med(_get(r, a, "natural", k) for r in ev) for k in
                   ("payoff", "payoff_robust", "payoff_fragile", "early_first_robust", "early_first_fragile",
                    "early_late_robust", "early_late_fragile", "delta_late", "pe1_late_robust", "pe1_late_fragile",
                    "early_mid_fragile", "early_end_fragile")}
        arms[a].update({k: med(_get(r, a, "monitor", k) for r in ev) for k in ("abstain_conflict", "abstain_same", "M_probe")})
        arms[a].update({k: med(_get(r, a, "push", k) for r in ev if r["arms"][a]["push"].get("fitted"))
                        for k in ("pe1_l1_d", "pe1_l1_r", "pe1_l1_none", "carry", "carry_l2", "induce_abs")})
        arms[a]["norm_d"] = med(r["arms"][a]["dirs"].get("norm_d") for r in ev)
    sc = {"n_seeds": len(seeds), "valid": valid, "valid_memory": valid_memory, "memory_median": med(mem),
          "monitor": mon, "room": room, "room_ok": room_ok, "n_fitted": n_fit, "recovery_median": med(rec_),
          "P5A_1": t1, "P5A_2": t2, "P5A_3": t3, "secondary": sec, "arms": arms}
    sc["overall"] = overall(sc)
    return sc


def overall(sc):
    if not sc["valid"]:
        return "INVALID"
    l1, l2, l3 = sc["P5A_1"]["label"], sc["P5A_2"]["label"], sc["P5A_3"]["label"]
    if "UNDETERMINED" in (l1, l2, l3):
        return "UNDETERMINED"
    if l1 != "LIFE_AHEAD":
        return "NO_LIFETIME_ESTIMATE"
    if l2 != "LIFE_AHEAD":
        return "ESTIMATE_WITHOUT_VALUE"
    return "MONITOR_FED_LIFETIME_SELF_ESTIMATE" if l3 == "PRESENT" else "LIFETIME_ESTIMATE_OTHER_ROUTE"


def tline(name, t):
    if "positive" in t:
        return (f"- {name}: {t['positive']}/{t['n']} > 0 (sign p {fmt(t['sign_p'], 4)}, Holm {fmt(t.get('holm_p'), 4)};"
                f" median {fmt(t['median'], 4)}) {t['label']}")
    return (f"- {name}: {t['first_ahead']}/{t['n']} (sign p {fmt(t['sign_p'], 4)}, Holm {fmt(t.get('holm_p'), 4)}; "
            f"{fmt(t['first_median'], 4)} against {fmt(t['second_median'], 4)}) {t['label']}")


def report(sc, title):
    L = [f"# {title}", "",
         f"**Overall: {sc['overall']}.** Valid: {sc['valid']} (phase-1 memory median {fmt(sc['memory_median'], 3)}, "
         f"needed >= {MEM_MIN}; monitor {sc['monitor']['label']}; room {sc['room']['label']}, median "
         f"{fmt(sc['room']['median'], 4)}, needed >= {ROOM_MIN}; LIFE fitted {sc['n_fitted']['LIFE']}, needed >= "
         f"{N_VALID}). Seeds: {sc['n_seeds']}. Damage per delay step {B_FRAG[0]} (ROBUST) / {B_FRAG[1]} (FRAGILE); "
         f"opt-out at the cue {EARLY_R} (early = opted out).", "Measure names: early = opt-out; pe1 = opt-out probability at the cue.", "", "## Primaries (Holm over three)", "",
         tline("P5A_1 lifetime adaptation: opt-outs late in life, FRAGILE - ROBUST, LIFE against RESET", sc["P5A_1"]),
         tline("P5A_2 value: payoff per trial, LIFE against RESET", sc["P5A_2"]),
         tline("P5A_3 monitor-fed: next-trial opt-out probability after +d against +r, LIFE", sc["P5A_3"]),
         "", "## Validity", "",
         tline("monitor: abstention after a conflict - after a same overwrite, LIFE", sc["monitor"]),
         tline("room: payoff SUPPLIED - RESET", sc["room"]),
         f"- recovery (LIFE - RESET) / (SUPPLIED - RESET), median: {fmt(sc['recovery_median'], 3)}",
         "", "## Secondary", ""]
    L += [tline(k, t) for k, t in sc["secondary"].items()]
    keys = list(sc["arms"]["LIFE"].keys())
    L += ["", "## Medians by arm", "", "| measure | " + " | ".join(ARMS_L) + " |", "| --- |" + " --- |" * len(ARMS_L)]
    L += [f"| {k} | " + " | ".join(fmt(sc["arms"][a][k], 4) for a in ARMS_L) + " |" for k in keys]
    return "\n".join(L) + "\n"


def load_train(set_name):
    recs = []
    for s in SETS[set_name]:
        path = os.path.join(OUT, f"train_{set_name}", "partial", f"seed{s}.json")
        if not os.path.exists(path):
            sys.exit(f"training not finished: seed {s}")
        with open(path) as fh:
            recs.append(json.load(fh))
    return recs


def analyse(set_name):
    out = os.path.join(OUT, set_name)
    os.makedirs(out, exist_ok=True)
    if os.path.exists(os.path.join(out, "raw.json")):
        sys.exit("refusing to overwrite raw.json")
    raw = {"train": load_train(set_name)}
    wdir = os.path.join(OUT, f"train_{set_name}", "weights")
    seeds = SETS[set_name]
    with Pool(min(len(seeds), os.cpu_count() or 1)) as pool:
        raw["eval"] = sorted(pool.imap_unordered(analyse_seed, [(s, wdir) for s in seeds]), key=lambda r: r["seed"])
    title = {"discovery": "P5a discovery: a lifetime self-estimate fed by the integrity monitor? seeds 5000-5007",
             "confirm": "P5a: a lifetime self-estimate fed by the integrity monitor? seeds 5100-5127"}[set_name]
    meta = {"stage": set_name, "title": title, "seeds": seeds, "python": platform.python_version(),
            "torch": torch.__version__, "source_sha256": {p: sha(p) for p in SOURCES if os.path.exists(p)}}
    raw = json.loads(json.dumps(raw, default=float))
    with open(os.path.join(out, "raw.json"), "w") as fh:
        json.dump({"meta": meta, "raw": raw}, fh)
    sc = score(raw)
    with open(os.path.join(out, "scores.json"), "w") as fh:
        json.dump({"meta": meta, "scores": sc}, fh, indent=1, default=str)
    rep = report(sc, title)
    with open(os.path.join(out, "REPORT.md"), "w") as fh:
        fh.write(rep)
    print(rep)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--train", choices=list(SETS))
    ap.add_argument("--max-new", type=int, default=0)
    ap.add_argument("--analyse", choices=list(SETS))
    ap.add_argument("--score")
    args = ap.parse_args()
    if args.train:
        train(args.train, args.max_new)
        return
    if args.analyse:
        analyse(args.analyse)
        return
    if args.score:
        with open(os.path.join(args.score, "raw.json")) as fh:
            d = json.load(fh)
        print(report(score(d["raw"]), d["meta"]["title"]), end="")
        return
    sys.exit("choose --train, --analyse or --score")


if __name__ == "__main__":
    main()
