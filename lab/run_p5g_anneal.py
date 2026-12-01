"""P5g: P5a under the corrected objective, with the lifetime arm trained under an annealed state reset (Layer 5).

Protocol: P5G_ANNEAL_PROTOCOL.md. World, arms, evaluation and scorer: P5a's v7, unchanged (run_p5a_lifetime);
P5c's per-seed measures and label rule (run_p5c_lifetime.score), unchanged. Stage A: S1's p5a_zg run (stored for
the discovery seeds, checked against S1's recorded hashes; trained with life_acquire for the confirmation seeds).
Stage B: P5f's (trackc_swap/life_warm.continue_arm) for RESET and SUPPLIED; trackc_swap/life_anneal.continue_anneal
for LIFE, from RESET's stage-A weights, with the reset probability lowered from 1 to 0.

Discovery (seeds 5000-5007) reuses P5f's stage-B RESET, SUPPLIED and LIFE_long runs (the rivals and the control),
checked against the hashes recorded with this design:

    python run_p5g_anneal.py --stageB discovery --max-new 8      # LIFE_anneal per seed
    python run_p5g_anneal.py --analyse anneal
    python run_p5g_anneal.py --select                            # the discovery rule (protocol section 5)
    python run_p5g_anneal.py --stageB discovery_v2 --max-new 8   # v2 only, if anneal does not qualify
    python run_p5g_anneal.py --analyse anneal_slow

Confirmation (after the freeze; seeds 5100-5127, never trained):

    python run_p5g_anneal.py --stageA --max-new 4
    python run_p5g_anneal.py --stageB confirm --max-new 8
    python run_p5g_anneal.py --analyse confirm
"""
import argparse
import dataclasses
import hashlib
import json
import os
import platform
import shutil
import sys
import time
from dataclasses import asdict
from multiprocessing import Pool

import torch

import run_p5a_lifetime as P5
import run_p5c_lifetime as P5C
import run_p5f_warm as F
from run_trackc_paid import PAY, WEAR
from run_trackc_probe import fmt, sha
from tools.provenance import record as provenance
from trackc_swap.env import WorldConfig
from trackc_swap.factorial import state_from_bytes
from trackc_swap.life_acquire import run_seed_life_acq
from trackc_swap.life_anneal import continue_anneal
from trackc_swap.life_warm import continue_arm
from trackc_swap.lifetime import ARMS_L
from trackc_swap.selfcomp import REG_ITERS_C, WARM_ITERS_C, WARM_WRONG_C
from trackc_swap.train import TrainConfig

OUT = "p5g_anneal"
DISC_SEEDS = F.DISC_SEEDS
CONF_SEEDS = F.CONF_SEEDS                 # never trained in any study
GAMMA, ENT = F.GAMMA, F.ENT               # 0.998, 0.01
# lever -> (stage-B LIFE run, updates over which p falls from 1 to 0; p = 0 for the rest of the 3600)
LEVERS = {"anneal": ("LIFE_anneal", 2400), "anneal_slow": ("LIFE_anneal_slow", 3300)}
V1_LEVERS = ("anneal",)
V2_LEVER = "anneal_slow"
CONTROL = "long"                          # P5f's LIFE_long (LIFE continued from its own stage-A start)
SELECTED = None                           # set at the freeze; None until then
P5F_B = "p5f_warm/stageB_discovery"       # P5f's stage-B runs: the discovery rivals and control
P5F_CONTROL = "p5f_warm/discovery_long"   # P5f's analysis of the control
RIVALS_SHA = os.path.join(OUT, "p5f_inputs_sha256.json")
RIVAL_RUNS = ("RESET", "SUPPLIED", "LIFE_long")
STAGE_B = {"discovery": "anneal", "discovery_v2": "anneal_slow"}
SOURCES = sorted(set(F.SOURCES + ["trackc_swap/life_anneal.py", "run_p5g_anneal.py", "test_p5g_anneal.py",
                                  "P5G_ANNEAL_PROTOCOL.md"]))


def _sha_file(p):
    with open(p, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def p5f_inputs():
    """P5f's files P5g's discovery reads: stage-B weights and records of the rivals and control, and the control's
    analysis."""
    ps = [os.path.join(P5F_B, d, f"seed{s}_{r}.{e}") for s in DISC_SEEDS for r in RIVAL_RUNS
          for d, e in (("weights", "pt"), ("partial", "json"))]
    return ps + [os.path.join(P5F_CONTROL, f) for f in ("raw.json", "scores.json")]


def check_inputs():
    """S1's stage A and P5f's stage-B files must equal the hashes recorded with this design."""
    n = F.check_s1()
    with open(RIVALS_SHA) as fh:
        rec = json.load(fh)
    bad = [p for p in p5f_inputs() if _sha_file(p) != rec.get(p)]
    if bad or len(rec) != len(p5f_inputs()):
        sys.exit(f"P5f inputs differ from the recorded hashes: {bad}")
    return n, len(rec)


def tc2():
    return dataclasses.replace(TrainConfig(), gamma=GAMMA, ent_coef=ENT)


def stage_a_dir(which):
    return F.S1_WDIR if which != "confirm" else os.path.join(OUT, "stageA_confirm", "weights")


def stage_a_partial(which):
    return F.S1_PARTIAL if which != "confirm" else os.path.join(OUT, "stageA_confirm", "partial")


def seeds_of(which):
    return CONF_SEEDS if which == "confirm" else DISC_SEEDS


def stage_b_runs(which):
    if which == "confirm":
        if SELECTED is None:
            sys.exit("not frozen: no confirmation")
        return ("RESET", "SUPPLIED", LEVERS[SELECTED][0])
    return (LEVERS[STAGE_B[which]][0],)


def _start(which, seed, arm):
    with open(os.path.join(stage_a_dir(which), f"seed{seed}_{arm}_{P5.ITERS}.pt"), "rb") as fh:
        return fh.read()


def job_b(which, seed, run):
    base = (seed, run, asdict(WorldConfig(wear=WEAR)), asdict(tc2()), P5.ITERS, PAY[1], True)
    if run in ("RESET", "SUPPLIED"):
        return ("arm", base + (_start(which, seed, run),))
    anneal = {v[0]: v[1] for v in LEVERS.values()}[run]
    return ("anneal", base + (_start(which, seed, "RESET"), anneal))      # LIFE starts from RESET's stage A


def run_job(job):
    kind, j = job
    return continue_arm(j) if kind == "arm" else continue_anneal(j)


def train_b(which, max_new):
    if which != "confirm":
        n, m = check_inputs()
        print(f"stage A: {n} S1 checkpoints equal S1's recorded hashes; {m} P5f files equal the recorded hashes",
              flush=True)
    out = os.path.join(OUT, f"stageB_{'confirm' if which == 'confirm' else 'discovery'}")
    wdir, pdir = os.path.join(out, "weights"), os.path.join(out, "partial")
    os.makedirs(wdir, exist_ok=True)
    os.makedirs(pdir, exist_ok=True)
    todo = [(s, r) for s in seeds_of(which) for r in stage_b_runs(which)
            if not os.path.exists(os.path.join(pdir, f"seed{s}_{r}.json"))]
    if max_new:
        todo = todo[:max_new]
    prov = provenance("run_p5g_anneal")
    prov.pop("checkpoints_sha256")
    t0 = time.time()
    if todo:
        with Pool(min(len(todo), os.cpu_count() or 1)) as pool:
            for k, r in enumerate(pool.imap_unordered(run_job, [job_b(which, s, run) for s, run in todo]), 1):
                torch.save(state_from_bytes(r.pop("weights")), os.path.join(wdir, f"seed{r['seed']}_{r['run']}.pt"))
                r["provenance_at_start"] = prov
                F._save_partial(pdir, f"seed{r['seed']}_{r['run']}", r)
                print(f"[job {k}/{len(todo)}] seed {r['seed']} {r['run']} ({r['seconds']} s, elapsed "
                      f"{time.time() - t0:.0f} s)", flush=True)
    n = sum(os.path.exists(os.path.join(pdir, f"seed{s}_{r}.json")) for s in seeds_of(which)
            for r in stage_b_runs(which))
    print(f"{n} of {len(seeds_of(which)) * len(stage_b_runs(which))} stage-B runs trained", flush=True)


def train_a(max_new):
    """Stage A for the confirmation seeds: S1's p5a_zg procedure (life_acquire, tag offset 0), as P5f's."""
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
    jobs = [(s, asdict(wc), asdict(tc), asdict(tc2()), P5.ITERS, PAY[1], WARM_ITERS_C, WARM_WRONG_C, REG_ITERS_C,
             True, 0) for s in todo]
    prov = provenance("run_p5g_anneal")
    prov.pop("checkpoints_sha256")
    t0 = time.time()
    if jobs:
        with Pool(min(len(jobs), os.cpu_count() or 1)) as pool:
            for k, r in enumerate(pool.imap_unordered(run_seed_life_acq, jobs), 1):
                for name, b in r.pop("weights").items():
                    arm, p = name.split("@")
                    torch.save(state_from_bytes(b), os.path.join(wdir, f"seed{r['seed']}_{arm}_{p}.pt"))
                r["provenance_at_start"] = prov
                F._save_partial(pdir, f"seed{r['seed']}", r)
                print(f"[job {k}/{len(jobs)}] seed {r['seed']} ({r['seconds']} s, elapsed {time.time() - t0:.0f} s)",
                      flush=True)
    n = sum(os.path.exists(os.path.join(pdir, f"seed{s}.json")) for s in CONF_SEEDS)
    print(f"{n} of {len(CONF_SEEDS)} stage-A seeds trained", flush=True)


# ---------------------------------------------------------------- analysis
def dirs_of(name):
    """(seeds, LIFE run, directory of the LIFE run, directory of RESET and SUPPLIED)."""
    if name == "confirm":
        if SELECTED is None:
            sys.exit("not frozen: no confirmation")
        b = os.path.join(OUT, "stageB_confirm")
        return CONF_SEEDS, LEVERS[SELECTED][0], b, b
    return DISC_SEEDS, LEVERS[name][0], os.path.join(OUT, "stageB_discovery"), P5F_B


def assemble(name):
    """The scorer's weight layout: seed{s}_{ARM}_{ITERS}.pt (P5a's file names; the files hold stage-B weights)."""
    seeds, life_run, ldir, rdir = dirs_of(name)
    wdir = os.path.join(OUT, f"weights_{name}")
    os.makedirs(wdir, exist_ok=True)
    src = {"LIFE": (ldir, life_run), "RESET": (rdir, "RESET"), "SUPPLIED": (rdir, "SUPPLIED")}
    for s in seeds:
        for a in ARMS_L:
            d, run = src[a]
            if not os.path.exists(os.path.join(d, "partial", f"seed{s}_{run}.json")):
                sys.exit(f"stage B not finished: seed {s} {run}")
            shutil.copyfile(os.path.join(d, "weights", f"seed{s}_{run}.pt"),
                            os.path.join(wdir, f"seed{s}_{a}_{P5.ITERS}.pt"))
    return wdir


def load_train(name):
    """One record per seed, as P5a's scorer reads it: the seed's stage-A record, with its three stage-B records
    under "stageB" (P5f's fixed layout, erratum E1)."""
    seeds, life_run, ldir, rdir = dirs_of(name)
    recs = []
    for s in seeds:
        with open(os.path.join(stage_a_partial(name), f"seed{s}.json")) as fh:
            rec = json.load(fh)
        rec.pop("provenance_at_start", None)
        rec["stageB"] = {}
        for d, run in ((rdir, "RESET"), (rdir, "SUPPLIED"), (ldir, life_run)):
            with open(os.path.join(d, "partial", f"seed{s}_{run}.json")) as fh:
                b = json.load(fh)
            b.pop("provenance_at_start", None)
            rec["stageB"][run] = b
        recs.append(rec)
    return recs


def analyse(name):
    if name != "confirm":
        check_inputs()
    seeds, life_run, _, _ = dirs_of(name)
    out = os.path.join(OUT, "confirm" if name == "confirm" else f"discovery_{name}")
    os.makedirs(out, exist_ok=True)
    if os.path.exists(os.path.join(out, "raw.json")):
        sys.exit("refusing to overwrite raw.json")
    wdir = assemble(name)
    raw = {"train": load_train(name)}
    with Pool(min(len(seeds), os.cpu_count() or 1)) as pool:
        raw["eval"] = sorted(pool.imap_unordered(P5.analyse_seed, [(s, wdir) for s in seeds]), key=lambda r: r["seed"])
    lever = SELECTED if name == "confirm" else name
    title = (f"P5g {os.path.basename(out)}: LIFE = {life_run} (stage B: reset probability 1 -> 0 over "
             f"{LEVERS[lever][1]} of {P5.ITERS} open updates, gamma {GAMMA}, zero continuation), "
             f"seeds {seeds[0]}-{seeds[-1]}")
    meta = {"cond": "confirm" if name == "confirm" else f"disc_{name}", "variant": lever, "title": title,
            "seeds": seeds, "life_run": life_run, "python": platform.python_version(), "torch": torch.__version__,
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
        json.dump(provenance("run_p5g_anneal", [wdir]), fh, indent=1)
    print(rep)


def score(raw, cond_meta):
    """P5c's score, unchanged."""
    return P5C.score(raw, cond_meta)


def report(sc, title):
    """P5c's report, with P5g's name on the confirmation label line."""
    return P5C.report(sc, title).replace("**P5c: ", "**P5g: ", 1)


# ---------------------------------------------------------------- discovery rule
def _res(path):
    with open(path) as fh:
        s = json.load(fh)["scores"]
    return {"life_ok": s["life_ok"], "room": (s["room_seeds"]["median"], s["room_seeds"]["positive"]),
            "life_minus_reset": s["life_minus_reset_median"]}


def run_select():
    check_inputs()
    res = {CONTROL: _res(os.path.join(P5F_CONTROL, "scores.json"))}
    for v in LEVERS:
        path = os.path.join(OUT, f"discovery_{v}", "scores.json")
        if os.path.exists(path):
            res[v] = _res(path)
    for v in V1_LEVERS:
        if v not in res:
            sys.exit(f"discovery not analysed: {v}")
    levers = V1_LEVERS + ((V2_LEVER,) if V2_LEVER in res else ())
    counts = {v: r["life_ok"] for v, r in res.items()}
    counts["ctrl"] = counts[CONTROL]                       # P5c's select() reads the control as "ctrl"
    sel, ok = P5C.select(counts, {v: r["room"] for v, r in res.items()}, levers)
    need = max(F.QUALIFY_MIN, res[CONTROL]["life_ok"] + F.QUALIFY_OVER_CTRL)
    L = ["# P5g discovery: selection (protocol section 5)", "",
         f"Rule: a lever qualifies if LIFE trains (LIFE - RESET >= -{P5C.LIFE_MARGIN}) in >= max({F.QUALIFY_MIN}, "
         f"control + {F.QUALIFY_OVER_CTRL}) = {need} of 8 seeds (control: P5f's {CONTROL}) and the room "
         f"(SUPPLIED - RESET) has median >= {F.ROOM_MIN} and is positive in >= {F.ROOM_K} of 8. Levers considered: "
         f"{', '.join(levers)}.", "",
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


def record_inputs():
    """Design step (run once, before any P5g training): record the hashes of P5f's files P5g reads."""
    if os.path.exists(RIVALS_SHA):
        sys.exit("refusing to overwrite the recorded hashes")
    os.makedirs(OUT, exist_ok=True)
    with open(RIVALS_SHA, "w") as fh:
        json.dump({p: _sha_file(p) for p in p5f_inputs()}, fh, indent=1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--record-inputs", action="store_true")
    ap.add_argument("--stageA", action="store_true")
    ap.add_argument("--stageB", choices=list(STAGE_B) + ["confirm"])
    ap.add_argument("--max-new", type=int, default=0)
    ap.add_argument("--analyse", choices=list(LEVERS) + ["confirm"])
    ap.add_argument("--select", action="store_true")
    ap.add_argument("--score")
    a = ap.parse_args()
    if a.record_inputs:
        record_inputs()
    elif a.stageA:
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
        sys.exit("choose --record-inputs, --stageA, --stageB, --analyse, --select or --score")


if __name__ == "__main__":
    main()
