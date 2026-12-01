"""P0c: does self-maintenance need a self-learned evaluator? A separately trained supplied-analyzer rival.

Protocol: P0C_SUPPLIED_PROTOCOL.md. Arm, world and measures: trackc_swap/repair_supplied.py. SELF: P0a's saved
agents and frozen measures (p0a_repair/{discovery,confirm}/raw.json; P0b's for the integrity direction).

    python run_p0c_supplied.py --train discovery --max-new 4   # seeds 6000-6007
    python run_p0c_supplied.py --train confirm --max-new 4     # seeds 6100-6127 (after the freeze)
    python run_p0c_supplied.py --analyse discovery
    python run_p0c_supplied.py --analyse confirm
    python run_p0c_supplied.py --score p0c_supplied/confirm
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

import run_p0a_repair as P0A
import run_p0b_cause as P0B
import run_p5a_lifetime as P5
from run_p1_selfeval import one_sample
from run_p1h_evidence import relabel
from run_trackc_paid import PAY, WEAR
from run_trackc_paid2 import holm
from run_trackc_probe import fmt, med, sha
from trackc_swap.env import WorldConfig
from trackc_swap.factorial import state_from_bytes
from trackc_swap.repair_supplied import ARMS_S, collect_supplied, run_seed_supplied
from trackc_swap.selfcomp import REG_ITERS_C, WARM_ITERS_C, WARM_WRONG_C
from trackc_swap.train import TrainConfig

SETS = {"discovery": P0A.SETS["discovery"], "confirm": P0A.SETS["confirm"]}
OUT = "p0c_supplied"
ITERS = P0A.ITERS        # P0a's training length (7200 open updates after 1800 closed)
MEM_MIN, ROOM_MIN = P0A.MEM_MIN, P0A.ROOM_MIN
DESIGN_FIT = 7
SOURCES = sorted(set(P0B.SOURCES + ["trackc_swap/repair_supplied.py", "run_p0c_supplied.py", "test_p0c_supplied.py",
                                    "P0C_SUPPLIED_PROTOCOL.md"]))
LABELS = ("SUPPLY_DISPLACES_SELF_MAINTENANCE", "SUPPLY_DISPLACES_TARGETING", "SELF_MAINTENANCE_SURVIVES_SUPPLY",
          "UNDETERMINED", "INVALID")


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
            for k, r in enumerate(pool.imap_unordered(run_seed_supplied, [_job(s) for s in todo]), 1):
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
    sd = torch.load(os.path.join(wdir, f"seed{seed}_SUPPLIED_{ITERS}.pt"), weights_only=False)
    return {"seed": seed, "SUPPLIED": collect_supplied(seed, sd, wc, tc, PAY[1])}


def _dif(a, b):
    return None if a is None or b is None else a - b


def _get(d, *ks):
    for k in ks:
        if not isinstance(d, dict) or d.get(k) is None:
            return None
        d = d[k]
    return d


def self_reference(set_name):
    """SELF's frozen P0a measures (and P0b's probe-direction norm) per seed."""
    with open(os.path.join(P0A.OUT, set_name, "raw.json")) as fh:
        a = json.load(fh)["raw"]
    with open(os.path.join(P0B.OUT, set_name, "raw.json")) as fh:
        b = json.load(fh)["raw"]
    nd = {str(r["seed"]): _get(r, "SELF", "dirs", "probe", "norm_d") for r in b["eval"]}
    out = {}
    for r in a["eval"]:
        s = r["arms"]["SELF"]
        out[str(r["seed"])] = {"pay": s["natural"]["payoff_life"], "target": s["record"]["target"],
                               "M_probe": s["record"]["M_probe"], "blind": s["policies"]["blind_best"],
                               "oracle": s["policies"]["oracle"], "never": s["policies"]["never"],
                               "norm_d": nd.get(str(r["seed"]))}
    mem = {str(r["seed"]): r["phase1"]["clear_correct"] for r in a["train"]}
    return {"self": out, "memory": mem}


def per_seed(r, ref):
    on, sil = r["SUPPLIED"]["on"], r["SUPPLIED"]["silent"]
    pay = lambda o: _get(o, "natural", "payoff_life")
    tgt = lambda o: _get(o, "record", "target")
    mon = lambda o: _get(o, "record", "M_probe")
    blind = lambda o: _get(o, "policies", "blind_best")
    nd_s = _get(sil, "dirs", "probe", "norm_d")
    return {"room": _dif(ref["oracle"], ref["blind"]),
            "target_on": tgt(on),
            "gain": _dif(pay(on), ref["pay"]),
            "brittle": _dif(ref["pay"], pay(sil)),
            "displaced": _dif(ref["target"], tgt(sil)),
            # secondary
            "monitor_displaced": _dif(ref["M_probe"], mon(sil)),
            "maint_on": _dif(pay(on), blind(on)),
            "maint_silent": _dif(pay(sil), blind(sil)),
            "maint_self": _dif(ref["pay"], ref["blind"]),
            "silent_vs_never_self": _dif(pay(sil), ref["never"]),
            "on_vs_oracle": _dif(pay(on), ref["oracle"]),
            "norm_d_ratio": (nd_s / ref["norm_d"]) if nd_s is not None and ref.get("norm_d") else None,
            "pay_self": ref["pay"], "pay_on": pay(on), "pay_silent": pay(sil),
            "target_self": ref["target"], "target_silent": tgt(sil),
            "M_self": ref["M_probe"], "M_on": mon(on), "M_silent": mon(sil),
            "repairs_on": _get(on, "natural", "repairs_life"), "repairs_silent": _get(sil, "natural", "repairs_life")}


def score(raw):
    ev, ref = raw["eval"], raw["ref"]
    seeds = [r["seed"] for r in ev]
    ps = [per_seed(r, ref["self"][str(r["seed"])]) for r in ev]
    col = lambda k: [p[k] for p in ps]
    pos = lambda k: sum((x or 0) > 0 for x in col(k))
    mem = [ref["memory"][str(s)] for s in seeds if ref["memory"].get(str(s)) is not None]
    valid_memory = bool(mem) and med(mem) >= MEM_MIN
    room = one_sample(col("room"), "PRESENT", "REVERSED")
    t_on = one_sample(col("target_on"), "PRESENT", "REVERSED")
    room_ok = room["label"] == "PRESENT" and room["median"] is not None and room["median"] >= ROOM_MIN
    valid = bool(valid_memory and room_ok and t_on["label"] == "PRESENT")
    design_fit = bool(valid_memory and pos("room") >= DESIGN_FIT and room["median"] is not None
                      and room["median"] >= ROOM_MIN and pos("target_on") >= DESIGN_FIT)
    t1 = one_sample(col("gain"), "PRESENT", "REVERSED")
    t2 = one_sample(col("brittle"), "PRESENT", "REVERSED")
    t3 = one_sample(col("displaced"), "PRESENT", "REVERSED")
    adj = holm([t1["sign_p"], t2["sign_p"], t3["sign_p"]])
    t1, t2, t3 = (relabel(t, a, "PRESENT", "REVERSED") for t, a in zip((t1, t2, t3), adj))
    sec = {k: one_sample(col(k), "PRESENT", "REVERSED") for k in
           ("monitor_displaced", "maint_on", "maint_silent", "silent_vs_never_self", "on_vs_oracle")}
    medians = {k: med(col(k)) for k in ("norm_d_ratio", "pay_self", "pay_on", "pay_silent", "target_self",
                                        "target_on", "target_silent", "M_self", "M_on", "M_silent", "maint_self",
                                        "maint_on", "maint_silent", "repairs_on", "repairs_silent")}
    sc = {"n_seeds": len(seeds), "valid": valid, "design_fit": design_fit, "valid_memory": valid_memory,
          "memory_median": med(mem), "room": room, "room_ok": room_ok, "target_on": t_on,
          "P0C_1": t1, "P0C_2": t2, "P0C_3": t3, "secondary": sec, "medians": medians,
          "n_learn_on": pos("target_on"), "per_seed": {str(s): p for s, p in zip(seeds, ps)}}
    sc["overall"] = overall(sc)
    return sc


def overall(sc):
    if not sc["valid"]:
        return "INVALID"
    l1, l2, l3 = sc["P0C_1"]["label"], sc["P0C_2"]["label"], sc["P0C_3"]["label"]
    if "UNDETERMINED" in (l1, l2, l3):
        return "UNDETERMINED"
    if l3 != "PRESENT":
        return "SELF_MAINTENANCE_SURVIVES_SUPPLY"
    return "SUPPLY_DISPLACES_SELF_MAINTENANCE" if l2 == "PRESENT" else "SUPPLY_DISPLACES_TARGETING"


def report(sc, title):
    tl = P5.tline
    L = [f"# {title}", "",
         f"**Overall: {sc['overall']}.** Valid: {sc['valid']} (phase-1 memory median {fmt(sc['memory_median'], 3)}, "
         f"needed >= {MEM_MIN}; room {sc['room']['label']}, median {fmt(sc['room']['median'], 3)}, needed >= "
         f"{ROOM_MIN}; SUPPLIED learns targeted repair with its analyzer: {sc['target_on']['label']}). Design fit "
         f"(discovery rule): {sc['design_fit']}. Seeds: {sc['n_seeds']}.",
         "SELF = P0a's agent (frozen measures); SUPPLIED = the same network and training with an exact damage "
         "analyzer as input, evaluated with it working (on) and silent. Payoffs per lifetime on P0a's lifetimes.",
         "", "## Primaries (Holm over three)", "",
         tl("P0C_1 gain: payoff SUPPLIED (on) - SELF", sc["P0C_1"]),
         tl("P0C_2 brittleness: payoff SELF - SUPPLIED (silent)", sc["P0C_2"]),
         tl("P0C_3 displacement: targeting SELF - SUPPLIED (silent) (record pass)", sc["P0C_3"]),
         "", "## Validity", "",
         tl("room (P0a): gauge - best blind schedule", sc["room"]),
         tl("SUPPLIED (on) targeting: repair after a conflict - after a same overwrite", sc["target_on"]),
         "", "## Secondary", ""]
    L += [tl(k, t) for k, t in sc["secondary"].items()]
    L += ["", "## Medians", "", "| measure | median |", "| --- | --- |"]
    L += [f"| {k} | {fmt(v, 4)} |" for k, v in sc["medians"].items()]
    L += ["", "## Per seed", "",
          "| seed | pay SELF | pay on | pay silent | target SELF | target on | target silent | monitor SELF | "
          "monitor silent | d norm ratio |",
          "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    L += [f"| {s} | {fmt(p['pay_self'], 2)} | {fmt(p['pay_on'], 2)} | {fmt(p['pay_silent'], 2)} | "
          f"{fmt(p['target_self'], 3)} | {fmt(p['target_on'], 3)} | {fmt(p['target_silent'], 3)} | "
          f"{fmt(p['M_self'], 3)} | {fmt(p['M_silent'], 3)} | {fmt(p['norm_d_ratio'], 2)} |"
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
    raw = {"train": load_train(set_name), "ref": self_reference(set_name)}
    wdir = os.path.join(OUT, f"train_{set_name}", "weights")
    seeds = SETS[set_name]
    with Pool(min(len(seeds), os.cpu_count() or 1)) as pool:
        raw["eval"] = sorted(pool.imap_unordered(analyse_seed, [(s, wdir) for s in seeds]), key=lambda r: r["seed"])
    title = {"discovery": "P0c discovery: does self-maintenance need a self-learned evaluator? seeds 6000-6007",
             "confirm": "P0c: does self-maintenance need a self-learned evaluator? seeds 6100-6127"}[set_name]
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
