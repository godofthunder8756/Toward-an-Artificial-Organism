"""P0a: self-maintenance of the computational substrate, guided by the integrity monitor? (Layer 0 <-> Layer 4)

Protocol: P0A_REPAIR_PROTOCOL.md. World, runner and measures: trackc_swap/repair.py. Analytic stage:
p0a_repair/analytic/.

    python run_p0a_repair.py --train discovery --max-new 4   # seeds 6000-6007
    python run_p0a_repair.py --train confirm --max-new 4     # seeds 6100-6127 (after the freeze)
    python run_p0a_repair.py --analyse discovery
    python run_p0a_repair.py --analyse confirm
    python run_p0a_repair.py --score p0a_repair/confirm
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

import run_p5a_lifetime as P5
from run_p1_selfeval import one_sample
from run_p1h_evidence import relabel
from run_trackc_paid import PAY, WEAR
from run_trackc_paid2 import holm
from run_trackc_probe import fmt, med, sha
from trackc_swap.env import WorldConfig
from trackc_swap.factorial import state_from_bytes
from trackc_swap.repair import ARMS_R, B_REP, CLOSED_R, HAZARD, collect_repair, run_seed_repair
from trackc_swap.selfcomp import REG_ITERS_C, WARM_ITERS_C, WARM_WRONG_C
from trackc_swap.train import TrainConfig

SETS = {"discovery": list(range(6000, 6008)), "confirm": list(range(6100, 6128))}
OUT = "p0a_repair"
ITERS = 7200          # v2 (protocol section 6): v1 had 3600; three of four non-learning v1 seeds took off when continued
MEM_MIN = 0.80          # phase 1: clear trials answered correctly at the probe (P1g's memory threshold)
ROOM_MIN = 0.5          # validity: the gauge (oracle) schedule beats the best blind schedule by at least this
                        # payoff per lifetime (median; analytic stage: 3.3 at the design point)
FIT_SHARE = 0.8         # validity: share of seeds with a fitted push measure
DESIGN_FIT = 7          # discovery (n = 8): "fit to freeze" needs each validity measure positive in >= 7 of 8
SOURCES = sorted(set(P5.SOURCES + ["trackc_swap/repair.py", "run_p0a_repair.py", "test_p0a_repair.py",
                                   "P0A_REPAIR_PROTOCOL.md", "p0a_repair/analytic/model.py"]))
LABELS = ("MONITOR_DRIVEN_SELF_MAINTENANCE", "TARGETED_REPAIR_WITHOUT_VALUE", "REPAIR_VALUE_OTHER_ROUTE",
          "NO_TARGETED_REPAIR", "UNDETERMINED", "INVALID")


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
            for k, r in enumerate(pool.imap_unordered(run_seed_repair, [_job(s) for s in todo]), 1):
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
    weights = {a: torch.load(os.path.join(wdir, f"seed{seed}_{a}_{ITERS}.pt"), weights_only=False) for a in ARMS_R}
    return {"seed": seed, "arms": collect_repair(seed, weights, wc, tc, PAY[1])}


def _g(rec, sec, key):
    v = rec["arms"]["SELF"][sec].get(key)
    return None if v is None else float(v)


def _dif(a, b):
    return None if a is None or b is None else a - b


def per_seed(r):
    pol, nat = r["arms"]["SELF"]["policies"], r["arms"]["SELF"]["natural"]
    self_v, blind, orc = nat["payoff_life"], pol["blind_best"], pol["oracle"]
    push = r["arms"]["SELF"]["push"]
    return {"M_probe": _g(r, "record", "M_probe"),
            "room": _dif(orc, blind),
            "target": _g(r, "record", "target"),
            "cause": push.get("cause") if push.get("fitted") else None,
            "value": _dif(self_v, blind),
            "value_vs_never": _dif(self_v, pol["never"]),
            "value_vs_abstain_rule": _dif(self_v, pol["abstain"]),
            "self_vs_oracle": _dif(self_v, orc),
            "recovery": (_dif(self_v, blind) / _dif(orc, blind)) if None not in (self_v, blind, orc)
                        and _dif(orc, blind) > 1e-9 else None,
            "dissoc": _g(r, "record", "dissoc"),
            "prep_worn_minus_ok": _g(r, "natural", "prep_worn_minus_ok"),
            "damage_cost": _dif(_g(r, "natural", "pay_trial_ok"), _g(r, "natural", "pay_trial_worn")),
            "induce_abs": push.get("induce_abs") if push.get("fitted") else None,
            "fitted": bool(push.get("fitted"))}


def score(raw):
    train, ev = {r["seed"]: r for r in raw["train"]}, raw["eval"]
    seeds = [r["seed"] for r in ev]
    ps = [per_seed(r) for r in ev]
    col = lambda k: [p[k] for p in ps]
    mem = [train[s]["phase1"]["clear_correct"] for s in seeds if train[s]["phase1"]["clear_correct"] is not None]
    mon = one_sample(col("M_probe"), "PRESENT", "REVERSED")
    room = one_sample(col("room"), "PRESENT", "REVERSED")
    n_fit = sum(col("fitted"))
    valid_memory = bool(mem) and med(mem) >= MEM_MIN
    room_ok = room["label"] == "PRESENT" and room["median"] is not None and room["median"] >= ROOM_MIN
    fit_ok = n_fit >= FIT_SHARE * len(seeds)
    valid = bool(valid_memory and mon["label"] == "PRESENT" and room_ok and fit_ok)
    pos = lambda k: sum((x or 0) > 0 for x in col(k))
    design_fit = bool(valid_memory and pos("M_probe") >= DESIGN_FIT and pos("room") >= DESIGN_FIT
                      and room["median"] is not None and room["median"] >= ROOM_MIN and n_fit >= DESIGN_FIT)
    t1 = one_sample(col("target"), "PRESENT", "REVERSED")
    t2 = one_sample(col("cause"), "PRESENT", "REVERSED")
    t3 = one_sample(col("value"), "PRESENT", "REVERSED")
    adj = holm([t1["sign_p"], t2["sign_p"], t3["sign_p"]])
    t1, t2, t3 = (relabel(t, a, "PRESENT", "REVERSED") for t, a in zip((t1, t2, t3), adj))
    sec = {k: one_sample(col(k), "PRESENT", "REVERSED") for k in
           ("value_vs_never", "value_vs_abstain_rule", "self_vs_oracle", "dissoc", "prep_worn_minus_ok",
            "damage_cost", "induce_abs")}
    keys_nat = ("payoff_life", "trials_life", "repairs_life", "share_worn", "pay_trial_ok", "pay_trial_worn",
                "prep_ok", "prep_worn", "repair_ok", "repair_worn", "prep_clear_conflict", "prep_clear_none",
                "prep_unclear_none", "abstain_clear")
    keys_rec = ("abstain_conflict", "abstain_same", "prep_conflict", "prep_same", "prep_clear_none",
                "prep_unclear_none")
    medians = {f"natural.{k}": med(_g(r, "natural", k) for r in ev) for k in keys_nat}
    medians.update({f"record.{k}": med(_g(r, "record", k) for r in ev) for k in keys_rec})
    pols = list(ev[0]["arms"]["SELF"]["policies"].keys()) if ev else []
    medians.update({f"policy.{k}": med(r["arms"]["SELF"]["policies"][k] for r in ev) for k in pols
                    if k != "blind_best_name"})
    medians.update({f"push.{k}": med(r["arms"]["SELF"]["push"].get(k) for r in ev if r["arms"]["SELF"]["push"].get("fitted"))
                    for k in ("prep_d", "prep_r", "prep_none", "abstain_d", "abstain_r")})
    medians["recovery"] = med(col("recovery"))
    sc = {"n_seeds": len(seeds), "valid": valid, "design_fit": design_fit, "valid_memory": valid_memory,
          "memory_median": med(mem), "monitor": mon, "room": room, "room_ok": room_ok, "n_fitted": n_fit,
          "P0A_1": t1, "P0A_2": t2, "P0A_3": t3, "secondary": sec, "medians": medians,
          "blind_best_names": [r["arms"]["SELF"]["policies"]["blind_best_name"] for r in ev],
          "per_seed": {str(s): p for s, p in zip(seeds, ps)}}
    sc["overall"] = overall(sc)
    return sc


def overall(sc):
    if not sc["valid"]:
        return "INVALID"
    l1, l2, l3 = sc["P0A_1"]["label"], sc["P0A_2"]["label"], sc["P0A_3"]["label"]
    if "UNDETERMINED" in (l1, l2, l3):
        return "UNDETERMINED"
    if l1 != "PRESENT":
        return "NO_TARGETED_REPAIR"
    if l3 != "PRESENT":
        return "TARGETED_REPAIR_WITHOUT_VALUE"
    return "MONITOR_DRIVEN_SELF_MAINTENANCE" if l2 == "PRESENT" else "REPAIR_VALUE_OTHER_ROUTE"


def report(sc, title):
    tl = P5.tline
    L = [f"# {title}", "",
         f"**Overall: {sc['overall']}.** Valid: {sc['valid']} (phase-1 memory median {fmt(sc['memory_median'], 3)}, "
         f"needed >= {MEM_MIN}; monitor {sc['monitor']['label']}; room {sc['room']['label']}, median "
         f"{fmt(sc['room']['median'], 3)}, needed >= {ROOM_MIN}; push fitted {sc['n_fitted']}, needed >= "
         f"{FIT_SHARE} of seeds). Design fit (discovery rule): {sc['design_fit']}. Seeds: {sc['n_seeds']}. "
         f"Wear {HAZARD:.5f} per step; damage per delay step {B_REP[0]} (OK) / {B_REP[1]} (WORN); "
         f"closed phase {CLOSED_R} updates, then {ITERS} with repair open.",
         "Measure names: prep = the policy's repair probability at gap step 1, read on the trial just ended; "
         "payoff = probe payoff per lifetime (cancelled trials pay 0); blind = the best of never and every-k.",
         "", "## Primaries (Holm over three)", "",
         tl("P0A_1 targeting: repair probability after a conflict - after a same overwrite (record pass)", sc["P0A_1"]),
         tl("P0A_2 cause: repair probability after +d - after +r (push pass)", sc["P0A_2"]),
         tl("P0A_3 value: payoff per lifetime, own repair - best blind schedule", sc["P0A_3"]),
         "", "## Validity", "",
         tl("monitor: abstention after a conflict - after a same overwrite", sc["monitor"]),
         tl("room: payoff per lifetime, gauge (oracle) schedule - best blind schedule", sc["room"]),
         f"- best blind schedule per seed: {', '.join(sc['blind_best_names'])}",
         "", "## Secondary", ""]
    L += [tl(k, t) for k, t in sc["secondary"].items()]
    L += ["", "## Medians", "", "| measure | median |", "| --- | --- |"]
    L += [f"| {k} | {fmt(v, 4)} |" for k, v in sc["medians"].items()]
    L += ["", "## Per seed", "", "| seed | M_probe | room | target | cause | value | value vs never | recovery |",
          "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    L += [f"| {s} | {fmt(p['M_probe'], 3)} | {fmt(p['room'], 2)} | {fmt(p['target'], 3)} | {fmt(p['cause'], 3)} | "
          f"{fmt(p['value'], 2)} | {fmt(p['value_vs_never'], 2)} | {fmt(p['recovery'], 2)} |"
          for s, p in sc["per_seed"].items()]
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
    title = {"discovery": "P0a discovery: self-maintenance guided by the integrity monitor? seeds 6000-6007",
             "confirm": "P0a: self-maintenance guided by the integrity monitor? seeds 6100-6127"}[set_name]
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
