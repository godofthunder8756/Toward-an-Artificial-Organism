"""P5c: P5a under the corrected objective, with a lever that keeps the lifetime arm training (Layer 5).

Protocol: P5C_LIFETIME_PROTOCOL.md. World, arms, evaluation and scorer: P5a's v7, unchanged
(trackc_swap/lifetime.py, run_p5a_lifetime.collect/score). Training: trackc_swap/life_acquire.py (S1's zero
continuation, with a tag offset for the control).

Discovery (seeds 5000-5007, P5a's discovery seeds):

    python run_p5c_lifetime.py --train ent --max-new 4       # gamma 0.998, zero continuation, entropy 0.03
    python run_p5c_lifetime.py --train ctrl --max-new 4      # the same without the lever, world tag + 500
    python run_p5c_lifetime.py --train orig_g --max-new 4    # gamma 0.998, original target (descriptive)
    python run_p5c_lifetime.py --analyse ent                 # (and ctrl, orig_g)
    python run_p5c_lifetime.py --select                      # the discovery rule (protocol section 5)
    python run_p5c_lifetime.py --train ent05 ...             # v2 only, if ent does not qualify

Confirmation (after the freeze; seeds 5100-5127, never trained):

    python run_p5c_lifetime.py --train confirm --max-new 4
    python run_p5c_lifetime.py --analyse confirm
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

import run_p5a_lifetime as P5
import run_s1_boundary as S1
from run_trackc_paid import PAY, WEAR
from run_trackc_probe import fmt, med, sha
from tools.provenance import record as provenance
from trackc_swap.env import WorldConfig
from trackc_swap.factorial import state_from_bytes
from trackc_swap.life_acquire import run_seed_life_acq
from trackc_swap.lifetime import ARMS_L
from trackc_swap.selfcomp import REG_ITERS_C, WARM_ITERS_C, WARM_WRONG_C
from trackc_swap.train import TrainConfig

OUT = "p5c_lifetime"
DISC_SEEDS = list(P5.SETS["discovery"])
CONF_SEEDS = list(P5.SETS["confirm"])          # never trained in any study
GAMMA = 0.998
CTRL_OFFSET = 500
VARIANTS = {
    "ctrl": {"zero": True, "gamma": GAMMA, "ent_coef": 0.01, "tag_offset": CTRL_OFFSET},
    "ent": {"zero": True, "gamma": GAMMA, "ent_coef": 0.03, "tag_offset": 0},
    "orig_g": {"zero": False, "gamma": GAMMA, "ent_coef": 0.01, "tag_offset": 0},     # descriptive (S1 section 8)
    "ent05": {"zero": True, "gamma": GAMMA, "ent_coef": 0.05, "tag_offset": 0},      # v2 only
}
V1_LEVERS = ("ent",)
V2_LEVER = "ent05"
SELECTED = None                 # set at the freeze; None until then
LIFE_MARGIN = 0.05              # a seed's LIFE trains: payoff per trial LIFE - RESET >= -0.05
QUALIFY_MIN = 6                 # a lever qualifies: LIFE trains in >= max(6, control + 3) of 8 seeds ...
QUALIFY_OVER_CTRL = 3
ROOM_MIN = P5.ROOM_MIN          # ... and the room stays open: median SUPPLIED - RESET >= 0.01 ...
ROOM_K = 6                      # ... positive in >= 6 of 8
LIFE_OK_SHARE = 0.8             # confirmation validity: LIFE trains in >= 80% of seeds
N_MIN = 20                      # confirmation: usable seeds per primary
S1_REF = {"p5a_z": "s1_boundary/p5a_z/raw.json", "p5a_zg": "s1_boundary/p5a_zg/raw.json",
          "stored": "p5a_lifetime/discovery/raw.json"}
SOURCES = sorted(set(P5.SOURCES + S1.SOURCES + ["trackc_swap/life_acquire.py", "run_p5c_lifetime.py",
                                                "test_p5c_lifetime.py", "P5C_LIFETIME_PROTOCOL.md"]))
LABELS = P5.LABELS


def conds():
    c = {f"disc_{v}": dict(VARIANTS[v], seeds=DISC_SEEDS, variant=v) for v in VARIANTS}
    if SELECTED is not None:
        c["confirm"] = dict(VARIANTS[SELECTED], seeds=CONF_SEEDS, variant=SELECTED)
    return c


def _name(cond):
    return cond if cond == "confirm" else cond.replace("disc_", "discovery_")


def job(cond, seed):
    c = conds()[cond]
    wc, tc = WorldConfig(wear=WEAR), TrainConfig()
    tc2 = dataclasses.replace(tc, gamma=c["gamma"], ent_coef=c["ent_coef"])
    return (seed, asdict(wc), asdict(tc), asdict(tc2), P5.ITERS, PAY[1], WARM_ITERS_C, WARM_WRONG_C, REG_ITERS_C,
            c["zero"], c["tag_offset"])


def train(cond, max_new):
    c = conds()[cond]
    out = os.path.join(OUT, f"train_{_name(cond)}")
    wdir, pdir = os.path.join(out, "weights"), os.path.join(out, "partial")
    os.makedirs(wdir, exist_ok=True)
    os.makedirs(pdir, exist_ok=True)
    todo = [s for s in c["seeds"] if not os.path.exists(os.path.join(pdir, f"seed{s}.json"))]
    if max_new:
        todo = todo[:max_new]
    prov = provenance("run_p5c_lifetime")
    prov.pop("checkpoints_sha256")
    t0 = time.time()
    if todo:
        with Pool(min(len(todo), os.cpu_count() or 1)) as pool:
            for k, r in enumerate(pool.imap_unordered(run_seed_life_acq, [job(cond, s) for s in todo]), 1):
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


# ---------------------------------------------------------------- scoring
def _pay(r, a):
    return P5._get(r, a, "natural", "payoff")


def per_seed(raw):
    out = {}
    for r in raw["eval"]:
        lr = P5._dif(_pay(r, "LIFE"), _pay(r, "RESET"))
        out[str(r["seed"])] = {"life_minus_reset": lr, "room": P5._dif(_pay(r, "SUPPLIED"), _pay(r, "RESET")),
                               "life_ok": lr is not None and lr >= -LIFE_MARGIN,
                               "payoff": {a: _pay(r, a) for a in ARMS_L},
                               "delta_late": {a: P5._get(r, a, "natural", "delta_late") for a in ARMS_L}}
    return out


def room_summary(ps):
    v = [p["room"] for p in ps.values() if p["room"] is not None]
    return {"median": med(v), "positive": sum(x > 0 for x in v), "n": len(v)}


def score(raw, cond_meta):
    sc = P5.score(raw)
    ps = per_seed(raw)
    n_ok = sum(p["life_ok"] for p in ps.values())
    out = {"cond": cond_meta["cond"], "variant": cond_meta["variant"], "n_seeds": len(ps), "life_ok": n_ok,
           "room_seeds": room_summary(ps),
           "life_minus_reset_median": med(p["life_minus_reset"] for p in ps.values()),
           "p5a": {k: sc[k] for k in ("overall", "valid", "valid_memory", "memory_median", "monitor", "room",
                                      "room_ok", "n_fitted", "recovery_median", "P5A_1", "P5A_2", "P5A_3")},
           "arms": sc["arms"], "per_seed": ps}
    if cond_meta["cond"] == "confirm":
        n_ok_min = {k: sc[k]["n"] >= N_MIN for k in ("P5A_1", "P5A_2", "P5A_3")}
        life_valid = n_ok >= LIFE_OK_SHARE * len(ps)
        if not sc["valid"] or not life_valid:
            lab = "INVALID"
        elif not all(n_ok_min.values()):
            lab = "UNDETERMINED"
        else:
            lab = sc["overall"]
        out.update({"p5c": lab, "life_valid": life_valid, "n_min_ok": n_ok_min})
    else:
        out["p5c"] = "DISCOVERY"
    return out


def report(sc, title):
    p = sc["p5a"]
    L = [f"# {title}", ""]
    if sc["cond"] == "confirm":
        L += [f"**P5c: {sc['p5c']}.** P5a's frozen scorer: {p['overall']}; LIFE trains (LIFE - RESET >= "
              f"-{LIFE_MARGIN}) in {sc['life_ok']}/{sc['n_seeds']} (needed >= {LIFE_OK_SHARE}); at least {N_MIN} "
              f"usable seeds per primary: {sc['n_min_ok']}.", ""]
    L += [f"- LIFE trains (payoff LIFE - RESET >= -{LIFE_MARGIN}): {sc['life_ok']}/{sc['n_seeds']}; median "
          f"LIFE - RESET {fmt(sc['life_minus_reset_median'], 4)}",
          f"- room (SUPPLIED - RESET): median {fmt(sc['room_seeds']['median'], 4)}, positive "
          f"{sc['room_seeds']['positive']}/{sc['room_seeds']['n']}",
          f"- P5a validity: {p['valid']} (memory {fmt(p['memory_median'], 3)}; monitor {p['monitor']['label']}; "
          f"room {p['room']['label']}; LIFE fitted {p['n_fitted']['LIFE']})", "",
          "## P5a primaries (Holm over three)", "",
          P5.tline("P5A_1 lifetime adaptation (delta_late, LIFE against RESET)", p["P5A_1"]),
          P5.tline("P5A_2 value (payoff per trial, LIFE against RESET)", p["P5A_2"]),
          P5.tline("P5A_3 monitor-fed (carry, LIFE)", p["P5A_3"]),
          f"- recovery median: {fmt(p['recovery_median'], 3)}", "",
          "## Medians by arm", "", "| measure | " + " | ".join(ARMS_L) + " |", "| --- |" + " --- |" * len(ARMS_L)]
    L += [f"| {k} | " + " | ".join(fmt(sc["arms"][a][k], 4) for a in ARMS_L) + " |" for k in sc["arms"]["LIFE"]]
    L += ["", "## Per seed", "", "| seed | LIFE | RESET | SUPPLIED | LIFE - RESET | room | LIFE trains | "
          "delta_late LIFE | delta_late SUPPLIED |", "| --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    L += [f"| {s} | " + " | ".join(fmt(q["payoff"][a], 3) for a in ARMS_L) +
          f" | {fmt(q['life_minus_reset'], 3)} | {fmt(q['room'], 3)} | {'yes' if q['life_ok'] else 'no'} | "
          f"{fmt(q['delta_late']['LIFE'], 3)} | {fmt(q['delta_late']['SUPPLIED'], 3)} |" for s, q in sc["per_seed"].items()]
    return "\n".join(L) + "\n"


# ---------------------------------------------------------------- analysis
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
        raw["eval"] = sorted(pool.imap_unordered(P5.analyse_seed, [(s, wdir) for s in c["seeds"]]),
                             key=lambda r: r["seed"])
    title = (f"P5c {_name(cond)}: variant {c['variant']} (zero continuation {c['zero']}, gamma {c['gamma']}, entropy "
             f"{c['ent_coef']}, tag offset {c['tag_offset']}), seeds {c['seeds'][0]}-{c['seeds'][-1]}")
    meta = {"cond": cond, "variant": c["variant"], "title": title, "seeds": c["seeds"], "config": VARIANTS[c["variant"]],
            "python": platform.python_version(), "torch": torch.__version__,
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
        json.dump(provenance("run_p5c_lifetime", [wdir]), fh, indent=1)
    print(rep)


# ---------------------------------------------------------------- discovery rule
def select(counts, rooms, levers):
    """counts: {variant: LIFE-trains seeds of 8}; rooms: {variant: (median, positive)}. Returns (selected, qualifying)."""
    need = max(QUALIFY_MIN, counts["ctrl"] + QUALIFY_OVER_CTRL)
    ok = [v for v in levers if counts.get(v) is not None and counts[v] >= need and rooms[v][0] is not None
          and rooms[v][0] >= ROOM_MIN and rooms[v][1] >= ROOM_K]
    if not ok:
        return None, []
    best = max(counts[v] for v in ok)
    return next(v for v in levers if v in ok and counts[v] == best), ok


def _room_of(path):
    with open(path) as fh:
        raw = json.load(fh)["raw"]
    return room_summary(per_seed(raw))


def run_select():
    res = {}
    for v in VARIANTS:
        path = os.path.join(OUT, f"discovery_{v}", "scores.json")
        if os.path.exists(path):
            with open(path) as fh:
                s = json.load(fh)["scores"]
            res[v] = {"life_ok": s["life_ok"], "room": (s["room_seeds"]["median"], s["room_seeds"]["positive"]),
                      "life_minus_reset": s["life_minus_reset_median"]}
    for v in ("ctrl",) + V1_LEVERS:
        if v not in res:
            sys.exit(f"discovery not analysed: {v}")
    levers = V1_LEVERS + ((V2_LEVER,) if V2_LEVER in res else ())
    sel, ok = select({v: res[v]["life_ok"] for v in res}, {v: res[v]["room"] for v in res}, levers)
    ref = {k: _room_of(p) for k, p in S1_REF.items()}
    need = max(QUALIFY_MIN, res["ctrl"]["life_ok"] + QUALIFY_OVER_CTRL)
    L = ["# P5c discovery: selection (protocol section 5)", "",
         f"Rule: a lever qualifies if LIFE trains (LIFE - RESET >= -{LIFE_MARGIN}) in >= max({QUALIFY_MIN}, control "
         f"+ {QUALIFY_OVER_CTRL}) = {need} of 8 seeds and the room (SUPPLIED - RESET) has median >= {ROOM_MIN} and is "
         f"positive in >= {ROOM_K} of 8. Levers considered: {', '.join(levers)}.", "",
         "| variant | LIFE trains (of 8) | median LIFE - RESET | room median | room positive |",
         "| --- | --- | --- | --- | --- |"]
    L += [f"| {v} | {r['life_ok']} | {fmt(r['life_minus_reset'], 4)} | {fmt(r['room'][0], 4)} | {r['room'][1]} |"
          for v, r in res.items()]
    L += ["", "**Room by target and discount** (median SUPPLIED - RESET, positive of 8):", "",
          "| | original target | zero continuation |", "| --- | --- | --- |",
          f"| gamma 0.99 | {fmt(ref['stored']['median'], 4)} ({ref['stored']['positive']}) | "
          f"{fmt(ref['p5a_z']['median'], 4)} ({ref['p5a_z']['positive']}) |",
          f"| gamma 0.998 | " + (f"{fmt(res['orig_g']['room'][0], 4)} ({res['orig_g']['room'][1]})" if "orig_g" in res
                                 else "n/a") + f" | {fmt(ref['p5a_zg']['median'], 4)} ({ref['p5a_zg']['positive']}) |",
          "", f"**Qualifying: {', '.join(ok) or 'none'}. Selected: {sel or 'none'}.**"]
    os.makedirs(os.path.join(OUT, "discovery"), exist_ok=True)
    with open(os.path.join(OUT, "discovery", "SELECTION.md"), "w") as fh:
        fh.write("\n".join(L) + "\n")
    with open(os.path.join(OUT, "discovery", "selection.json"), "w") as fh:
        json.dump({"results": res, "reference_rooms": ref, "levers": list(levers), "qualifying": ok,
                   "selected": sel}, fh, indent=1)
    print("\n".join(L))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--train", choices=list(VARIANTS) + ["confirm"])
    ap.add_argument("--max-new", type=int, default=0)
    ap.add_argument("--analyse", choices=list(VARIANTS) + ["confirm"])
    ap.add_argument("--select", action="store_true")
    ap.add_argument("--score")
    a = ap.parse_args()
    cond = lambda v: v if v == "confirm" else f"disc_{v}"
    if (a.train == "confirm" or a.analyse == "confirm") and SELECTED is None:
        sys.exit("not frozen: no confirmation")
    if a.train:
        train(cond(a.train), a.max_new)
    elif a.analyse:
        analyse(cond(a.analyse))
    elif a.select:
        run_select()
    elif a.score:
        with open(os.path.join(a.score, "raw.json")) as fh:
            d = json.load(fh)
        print(report(score(d["raw"], d["meta"]), d["meta"]["title"]), end="")
    else:
        sys.exit("choose --train, --analyse, --select or --score")


if __name__ == "__main__":
    main()
