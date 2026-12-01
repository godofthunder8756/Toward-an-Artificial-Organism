"""P5f: P5a under the corrected objective, with LIFE warm-started from a trained RESET agent (Layer 5).

Protocol: P5F_WARM_PROTOCOL.md. World, arms, evaluation and scorer: P5a's v7, unchanged (run_p5a_lifetime);
P5c's per-seed measures and label rule (run_p5c_lifetime.score), unchanged. Training: stage A is S1's p5a_zg run
(stored for the discovery seeds, checked against S1's recorded hashes; trained with life_acquire for the
confirmation seeds); stage B is trackc_swap/life_warm.continue_arm.

Discovery (seeds 5000-5007):

    python run_p5f_warm.py --stageB discovery --max-new 8   # RESET, SUPPLIED, LIFE_warm, LIFE_long per seed
    python run_p5f_warm.py --analyse warm                   # (and long)
    python run_p5f_warm.py --select                         # the discovery rule (protocol section 5)
    python run_p5f_warm.py --stageB discovery_v2 ...        # v2 only, if warm does not qualify: LIFE_warm_ent
    python run_p5f_warm.py --analyse warm_ent

Confirmation (after the freeze; seeds 5100-5127, never trained):

    python run_p5f_warm.py --stageA --max-new 4
    python run_p5f_warm.py --stageB confirm --max-new 8
    python run_p5f_warm.py --analyse confirm
"""
import argparse
import dataclasses
import hashlib
import json
import os
import shutil
import sys
import time
import platform
from dataclasses import asdict
from multiprocessing import Pool

import torch

import run_p5a_lifetime as P5
import run_p5c_lifetime as P5C
from run_trackc_paid import PAY, WEAR
from run_trackc_probe import fmt, sha
from tools.provenance import record as provenance
from trackc_swap.env import WorldConfig
from trackc_swap.factorial import state_from_bytes
from trackc_swap.life_acquire import run_seed_life_acq
from trackc_swap.life_warm import CONT_OFFSET, RUNS, continue_arm
from trackc_swap.lifetime import ARMS_L
from trackc_swap.selfcomp import REG_ITERS_C, WARM_ITERS_C, WARM_WRONG_C
from trackc_swap.train import TrainConfig

OUT = "p5f_warm"
DISC_SEEDS = list(P5.SETS["discovery"])
CONF_SEEDS = list(P5.SETS["confirm"])          # never trained in any study
GAMMA = 0.998
ENT = 0.01
ENT_V2 = 0.03
S1_WDIR = "s1_boundary/train_p5a_zg/weights"     # stage A for the discovery seeds (S1's p5a_zg, stored)
S1_PROV = "s1_boundary/p5a_zg/provenance.json"
S1_PARTIAL = "s1_boundary/train_p5a_zg/partial"  # S1's stage-A training records (phase 1's memory check)
# analysis variant -> stage-B run used as LIFE (RESET and SUPPLIED are always the stage-B RESET and SUPPLIED runs)
VARIANTS = {"warm": "LIFE_warm", "long": "LIFE_long", "warm_ent": "LIFE_warm_ent"}
V1_LEVERS = ("warm",)
V2_LEVER = "warm_ent"
CONTROL = "long"
SELECTED = None                 # set at the freeze; None until then
QUALIFY_MIN, QUALIFY_OVER_CTRL = P5C.QUALIFY_MIN, P5C.QUALIFY_OVER_CTRL     # P5c's rule: >= max(6, control + 3)
ROOM_MIN, ROOM_K = P5C.ROOM_MIN, P5C.ROOM_K
STAGE_B = {"discovery": ("RESET", "SUPPLIED", "LIFE_warm", "LIFE_long"), "discovery_v2": ("LIFE_warm_ent",)}
SOURCES = sorted(set(P5C.SOURCES + ["trackc_swap/life_warm.py", "run_p5f_warm.py", "test_p5f_warm.py",
                                   "P5F_WARM_PROTOCOL.md"]))


def stage_b_runs(which):
    if which == "confirm":
        if SELECTED is None:
            sys.exit("not frozen: no confirmation")
        return ("RESET", "SUPPLIED", VARIANTS[SELECTED])
    return STAGE_B[which]


def stage_a_dir(which):
    return S1_WDIR if which.startswith("discovery") else os.path.join(OUT, "stageA_confirm", "weights")


def seeds_of(which):
    return CONF_SEEDS if which == "confirm" else DISC_SEEDS


def tc2_of(run):
    return dataclasses.replace(TrainConfig(), gamma=GAMMA, ent_coef=ENT_V2 if run == "LIFE_warm_ent" else ENT)


def check_s1():
    """The stored stage-A weights must equal those S1's analysis recorded."""
    with open(S1_PROV) as fh:
        rec = json.load(fh)["checkpoints_sha256"]
    bad = []
    for s in DISC_SEEDS:
        for a in ARMS_L:
            p = os.path.join(S1_WDIR, f"seed{s}_{a}_{P5.ITERS}.pt")
            with open(p, "rb") as fh:
                if hashlib.sha256(fh.read()).hexdigest() != rec.get(p):
                    bad.append(p)
    if bad:
        sys.exit(f"stage-A weights differ from S1's record: {bad}")
    return len(DISC_SEEDS) * len(ARMS_L)


def job_b(which, seed, run):
    with open(os.path.join(stage_a_dir(which), f"seed{seed}_{RUNS[run][1]}_{P5.ITERS}.pt"), "rb") as fh:
        start = fh.read()
    return (seed, run, asdict(WorldConfig(wear=WEAR)), asdict(tc2_of(run)), P5.ITERS, PAY[1], True, start)


def _save_partial(pdir, name, r):
    path = os.path.join(pdir, f"{name}.json")
    with open(path + ".tmp", "w") as fh:
        json.dump(json.loads(json.dumps(r, default=float)), fh)
    os.replace(path + ".tmp", path)


def train_b(which, max_new):
    if which.startswith("discovery"):
        print(f"stage A: {check_s1()} S1 checkpoints equal S1's recorded hashes", flush=True)
    out = os.path.join(OUT, f"stageB_{'confirm' if which == 'confirm' else 'discovery'}")
    wdir, pdir = os.path.join(out, "weights"), os.path.join(out, "partial")
    os.makedirs(wdir, exist_ok=True)
    os.makedirs(pdir, exist_ok=True)
    todo = [(s, r) for s in seeds_of(which) for r in stage_b_runs(which)
            if not os.path.exists(os.path.join(pdir, f"seed{s}_{r}.json"))]
    if max_new:
        todo = todo[:max_new]
    prov = provenance("run_p5f_warm")
    prov.pop("checkpoints_sha256")
    t0 = time.time()
    if todo:
        with Pool(min(len(todo), os.cpu_count() or 1)) as pool:
            for k, r in enumerate(pool.imap_unordered(continue_arm, [job_b(which, s, run) for s, run in todo]), 1):
                torch.save(state_from_bytes(r.pop("weights")), os.path.join(wdir, f"seed{r['seed']}_{r['run']}.pt"))
                r["provenance_at_start"] = prov
                _save_partial(pdir, f"seed{r['seed']}_{r['run']}", r)
                print(f"[job {k}/{len(todo)}] seed {r['seed']} {r['run']} ({r['seconds']} s, elapsed "
                      f"{time.time() - t0:.0f} s)", flush=True)
    n = sum(os.path.exists(os.path.join(pdir, f"seed{s}_{r}.json")) for s in seeds_of(which)
            for r in stage_b_runs(which))
    print(f"{n} of {len(seeds_of(which)) * len(stage_b_runs(which))} stage-B runs trained", flush=True)


def train_a(max_new):
    """Stage A for the confirmation seeds: S1's p5a_zg procedure (life_acquire, tag offset 0)."""
    if SELECTED is None:
        sys.exit("not frozen: no confirmation")
    out = os.path.join(OUT, "stageA_confirm")
    wdir, pdir = os.path.join(out, "weights"), os.path.join(out, "partial")
    os.makedirs(wdir, exist_ok=True)
    os.makedirs(pdir, exist_ok=True)
    todo = [s for s in CONF_SEEDS if not os.path.exists(os.path.join(pdir, f"seed{s}.json"))]
    if max_new:
        todo = todo[:max_new]
    wc, tc = WorldConfig(wear=WEAR), TrainConfig()
    tc2 = dataclasses.replace(tc, gamma=GAMMA, ent_coef=ENT)
    jobs = [(s, asdict(wc), asdict(tc), asdict(tc2), P5.ITERS, PAY[1], WARM_ITERS_C, WARM_WRONG_C, REG_ITERS_C, True,
             0) for s in todo]
    prov = provenance("run_p5f_warm")
    prov.pop("checkpoints_sha256")
    t0 = time.time()
    if jobs:
        with Pool(min(len(jobs), os.cpu_count() or 1)) as pool:
            for k, r in enumerate(pool.imap_unordered(run_seed_life_acq, jobs), 1):
                for name, b in r.pop("weights").items():
                    arm, p = name.split("@")
                    torch.save(state_from_bytes(b), os.path.join(wdir, f"seed{r['seed']}_{arm}_{p}.pt"))
                r["provenance_at_start"] = prov
                _save_partial(pdir, f"seed{r['seed']}", r)
                print(f"[job {k}/{len(jobs)}] seed {r['seed']} ({r['seconds']} s, elapsed {time.time() - t0:.0f} s)",
                      flush=True)
    n = sum(os.path.exists(os.path.join(pdir, f"seed{s}.json")) for s in CONF_SEEDS)
    print(f"{n} of {len(CONF_SEEDS)} stage-A seeds trained", flush=True)


# ---------------------------------------------------------------- analysis
def assemble(name, life_run, seeds, bdir):
    """The scorer's weight layout: seed{s}_{ARM}_{ITERS}.pt (P5a's file names; the files hold stage-B weights)."""
    wdir = os.path.join(OUT, f"weights_{name}")
    os.makedirs(wdir, exist_ok=True)
    src = {"LIFE": life_run, "RESET": "RESET", "SUPPLIED": "SUPPLIED"}
    for s in seeds:
        for a in ARMS_L:
            p = os.path.join(bdir, "weights", f"seed{s}_{src[a]}.pt")
            if not os.path.exists(os.path.join(bdir, "partial", f"seed{s}_{src[a]}.json")):
                sys.exit(f"stage B not finished: seed {s} {src[a]}")
            shutil.copyfile(p, os.path.join(wdir, f"seed{s}_{a}_{P5.ITERS}.pt"))
    return wdir


def stage_a_partial(name):
    return S1_PARTIAL if name != "confirm" else os.path.join(OUT, "stageA_confirm", "partial")


def load_train(name, variant, seeds, bdir):
    """One record per seed, as P5a's scorer reads it (phase 1's memory check): the seed's stage-A record, with its
    three stage-B records under "stageB". (Fix after the design commit: the first version passed the stage-B records
    alone, which have no phase 1; the analysis stopped in the scorer before any score was computed.)"""
    recs = []
    for s in seeds:
        with open(os.path.join(stage_a_partial(name), f"seed{s}.json")) as fh:
            rec = json.load(fh)
        rec.pop("provenance_at_start", None)
        rec["stageB"] = {}
        for run in ("RESET", "SUPPLIED", VARIANTS[variant]):
            with open(os.path.join(bdir, "partial", f"seed{s}_{run}.json")) as fh:
                b = json.load(fh)
            b.pop("provenance_at_start", None)
            rec["stageB"][run] = b
        recs.append(rec)
    return recs


def analyse(name):
    if name == "confirm":
        if SELECTED is None:
            sys.exit("not frozen: no confirmation")
        variant, seeds, bdir = SELECTED, CONF_SEEDS, os.path.join(OUT, "stageB_confirm")
        cond = "confirm"
    else:
        variant, seeds, bdir = name, DISC_SEEDS, os.path.join(OUT, "stageB_discovery")
        cond = f"disc_{name}"
    out = os.path.join(OUT, "confirm" if name == "confirm" else f"discovery_{name}")
    os.makedirs(out, exist_ok=True)
    if os.path.exists(os.path.join(out, "raw.json")):
        sys.exit("refusing to overwrite raw.json")
    wdir = assemble(name, VARIANTS[variant], seeds, bdir)
    raw = {"train": load_train(name, variant, seeds, bdir)}
    with Pool(min(len(seeds), os.cpu_count() or 1)) as pool:
        raw["eval"] = sorted(pool.imap_unordered(P5.analyse_seed, [(s, wdir) for s in seeds]), key=lambda r: r["seed"])
    title = (f"P5f {os.path.basename(out)}: LIFE = {VARIANTS[variant]} (stage B: gamma {GAMMA}, zero continuation, "
             f"{P5.ITERS} open updates, tag offset {CONT_OFFSET}), seeds {seeds[0]}-{seeds[-1]}")
    meta = {"cond": cond, "variant": variant, "title": title, "seeds": seeds, "life_run": VARIANTS[variant],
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
        json.dump(provenance("run_p5f_warm", [wdir]), fh, indent=1)
    print(rep)


def score(raw, cond_meta):
    """P5c's score, unchanged (P5a's frozen scorer, LIFE trains per seed, room, and at confirmation P5c's label
    rule: INVALID unless P5a's validity holds and LIFE trains in >= 80% of seeds; UNDETERMINED below 20 usable
    seeds per primary)."""
    return P5C.score(raw, cond_meta)


def report(sc, title):
    """P5c's report, with P5f's name on the confirmation label line."""
    return P5C.report(sc, title).replace("**P5c: ", "**P5f: ", 1)


# ---------------------------------------------------------------- discovery rule
def run_select():
    res = {}
    for v in VARIANTS:
        path = os.path.join(OUT, f"discovery_{v}", "scores.json")
        if os.path.exists(path):
            with open(path) as fh:
                s = json.load(fh)["scores"]
            res[v] = {"life_ok": s["life_ok"], "room": (s["room_seeds"]["median"], s["room_seeds"]["positive"]),
                      "life_minus_reset": s["life_minus_reset_median"]}
    for v in (CONTROL,) + V1_LEVERS:
        if v not in res:
            sys.exit(f"discovery not analysed: {v}")
    levers = V1_LEVERS + ((V2_LEVER,) if V2_LEVER in res else ())
    counts = {v: r["life_ok"] for v, r in res.items()}
    counts["ctrl"] = counts[CONTROL]                       # P5c's select() reads the control as "ctrl"
    sel, ok = P5C.select(counts, {v: r["room"] for v, r in res.items()}, levers)
    need = max(QUALIFY_MIN, res[CONTROL]["life_ok"] + QUALIFY_OVER_CTRL)
    L = ["# P5f discovery: selection (protocol section 5)", "",
         f"Rule: a lever qualifies if LIFE trains (LIFE - RESET >= -{P5C.LIFE_MARGIN}) in >= max({QUALIFY_MIN}, "
         f"control + {QUALIFY_OVER_CTRL}) = {need} of 8 seeds (control: {CONTROL}) and the room (SUPPLIED - RESET) "
         f"has median >= {ROOM_MIN} and is positive in >= {ROOM_K} of 8. Levers considered: {', '.join(levers)}.", "",
         "| variant | LIFE trains (of 8) | median LIFE - RESET | room median | room positive |",
         "| --- | --- | --- | --- | --- |"]
    L += [f"| {v} | {r['life_ok']} | {fmt(r['life_minus_reset'], 4)} | {fmt(r['room'][0], 4)} | {r['room'][1]} |"
          for v, r in res.items()]
    L += ["", f"**Qualifying: {', '.join(ok) or 'none'}. Selected: {sel or 'none'}.**"]
    os.makedirs(os.path.join(OUT, "discovery"), exist_ok=True)
    with open(os.path.join(OUT, "discovery", "SELECTION.md"), "w") as fh:
        fh.write("\n".join(L) + "\n")
    with open(os.path.join(OUT, "discovery", "selection.json"), "w") as fh:
        json.dump({"results": res, "levers": levers, "need": need, "qualifying": ok, "selected": sel}, fh, indent=1)
    print("\n".join(L))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stageA", action="store_true")
    ap.add_argument("--stageB", choices=list(STAGE_B) + ["confirm"])
    ap.add_argument("--max-new", type=int, default=0)
    ap.add_argument("--analyse", choices=list(VARIANTS) + ["confirm"])
    ap.add_argument("--select", action="store_true")
    ap.add_argument("--score")
    a = ap.parse_args()
    if a.stageA:
        train_a(a.max_new)
    elif a.stageB:
        train_b(a.stageB, a.max_new)
    elif a.analyse:
        analyse(a.analyse)
    elif a.select:
        run_select()
    elif a.score:
        with open(os.path.join(a.score, "raw.json")) as fh:
            d = json.load(fh)
        print(report(score(d["raw"], d["meta"]), d["meta"]["title"]), end="")
    else:
        sys.exit("choose --stageA, --stageB, --analyse, --select or --score")


if __name__ == "__main__":
    main()
