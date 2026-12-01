"""S1: lifetime-boundary and discount sensitivity of P0a and P5a (audit response, finding 1).

Protocol: S1_BOUNDARY_PROTOCOL.md. Code: trackc_swap/boundary.py. Evaluation is the original studies' (unchanged).

    python run_s1_boundary.py --train p5a_z --max-new 4     # P5a v7 arms, zero continuation, gamma 0.99
    python run_s1_boundary.py --train p5a_zg --max-new 4    # the same, gamma 0.998 in phase 2
    python run_s1_boundary.py --train p0a_z --max-new 4     # P0a SELF, zero continuation, gamma 0.99
    python run_s1_boundary.py --analyse p5a_z               # (and p5a_zg, p0a_z)
    python run_s1_boundary.py --score s1_boundary/p0a_z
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
from run_trackc_paid2 import holm, two_sided_sign
from run_trackc_probe import fmt, med, sha
from tools.provenance import record as provenance
from trackc_swap.boundary import run_seed_life_z, run_seed_repair_z
from trackc_swap.env import WorldConfig
from trackc_swap.factorial import state_from_bytes
from trackc_swap.selfcomp import REG_ITERS_C, WARM_ITERS_C, WARM_WRONG_C
from trackc_swap.train import TrainConfig

OUT = "s1_boundary"
GAMMA_ALT = 0.998
CONDS = {
    "p5a_z": {"study": "p5a", "seeds": P5.SETS["discovery"], "gamma": 0.99,
              "stored": os.path.join(P5.OUT, "discovery", "raw.json")},
    "p5a_zg": {"study": "p5a", "seeds": P5.SETS["discovery"], "gamma": GAMMA_ALT,
               "stored": os.path.join(P5.OUT, "discovery", "raw.json")},
    "p0a_z": {"study": "p0a", "seeds": P0A.SETS["confirm"], "gamma": 0.99,
              "stored": os.path.join(P0A.OUT, "confirm", "raw.json")},
}
N_MIN_A = 20            # explicit minimum of usable seeds for the P0a tests (protocol section 4; not MIN_PAIRS)
ROOM_MIN = P5.ROOM_MIN  # 0.01 per trial: P5a's own room threshold
ROOM_K = 7              # P5a: the room "opens" if median >= ROOM_MIN and positive in >= 7 of 8 seeds
P0A_KEYS = ("target", "cause", "value")
SOURCES = sorted(set(P0A.SOURCES + ["trackc_swap/boundary.py", "run_s1_boundary.py", "test_s1_boundary.py",
                                    "tools/provenance.py", "S1_BOUNDARY_PROTOCOL.md"]))


# ---------------------------------------------------------------- training
def _job(cond, seed):
    c = CONDS[cond]
    wc, tc = WorldConfig(wear=WEAR), TrainConfig()
    tc2 = dataclasses.replace(tc, gamma=c["gamma"])
    iters = P5.ITERS if c["study"] == "p5a" else P0A.ITERS
    return (seed, asdict(wc), asdict(tc), asdict(tc2), iters, PAY[1], WARM_ITERS_C, WARM_WRONG_C, REG_ITERS_C, True)


def _run(job_and_study):
    job, study = job_and_study
    return (run_seed_life_z if study == "p5a" else run_seed_repair_z)(job)


def train(cond, max_new):
    c = CONDS[cond]
    out = os.path.join(OUT, f"train_{cond}")
    wdir, pdir = os.path.join(out, "weights"), os.path.join(out, "partial")
    os.makedirs(wdir, exist_ok=True)
    os.makedirs(pdir, exist_ok=True)
    seeds = c["seeds"]
    todo = [s for s in seeds if not os.path.exists(os.path.join(pdir, f"seed{s}.json"))]
    if len(todo) < len(seeds):
        print(f"resuming: {len(seeds) - len(todo)} of {len(seeds)} seeds already finished", flush=True)
    if max_new:
        todo = todo[:max_new]
    prov = provenance("run_s1_boundary")          # code state at the start of this batch (audit finding 3)
    prov.pop("checkpoints_sha256")
    t0 = time.time()
    if todo:
        with Pool(min(len(todo), os.cpu_count() or 1)) as pool:
            jobs = [(_job(cond, s), c["study"]) for s in todo]
            for k, r in enumerate(pool.imap_unordered(_run, jobs), 1):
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
    n = sum(os.path.exists(os.path.join(pdir, f"seed{s}.json")) for s in seeds)
    print(f"{n} of {len(seeds)} trained", flush=True)


# ---------------------------------------------------------------- scoring
def sign_test(vals, n_min, hi, lo):
    """Two-sided sign test with an explicit minimum of usable (non-zero) values."""
    v = [x for x in vals if x is not None and x != 0]
    n, k = len(v), sum(x > 0 for x in v)
    p = two_sided_sign(k, n)
    label = "UNDETERMINED" if n < n_min else (hi if k > n - k else lo) if p <= 0.05 else "NO_CHANGE_DETECTED"
    return {"n": n, "positive": k, "sign_p": p, "median": med(v), "label": label}


def _dif(a, b):
    return None if a is None or b is None else a - b


def _phase1_same(new, old):
    o = {r["seed"]: r["phase1"] for r in old}
    return {str(r["seed"]): r["phase1"] == o.get(r["seed"]) for r in new}


def score_p0a(raw, stored):
    new_sc, old_sc = P0A.score(raw), P0A.score(stored)
    same = _phase1_same(raw["train"], stored["train"])
    seeds = [str(s) for s in sorted(int(k) for k in new_sc["per_seed"])]
    nmin_ok = {k: new_sc[f"P0A_{i}"]["n"] >= N_MIN_A for i, k in enumerate(P0A_KEYS, 1)}
    ch = {k: sign_test([_dif(new_sc["per_seed"][s][k], old_sc["per_seed"][s][k]) for s in seeds],
                       N_MIN_A, "Z_HIGHER", "Z_LOWER") for k in P0A_KEYS}
    adj = holm([ch[k]["sign_p"] for k in P0A_KEYS])
    for k, a in zip(P0A_KEYS, adj):
        ch[k]["holm_p"] = a
        if ch[k]["label"] not in ("UNDETERMINED",):
            ch[k]["label"] = ("Z_HIGHER" if ch[k]["positive"] > ch[k]["n"] - ch[k]["positive"] else "Z_LOWER") \
                if a <= 0.05 else "NO_CHANGE_DETECTED"
    label = new_sc["overall"]
    if not all(nmin_ok.values()) and label not in ("INVALID",):
        label = "UNDETERMINED"
    valid = all(same.values()) and len(same) == len(seeds)
    s1 = ("INVALID_COMPARISON" if not valid else
          "P0A_RESULT_HOLDS" if label == "MONITOR_DRIVEN_SELF_MAINTENANCE" else "P0A_RESULT_DEPENDS_ON_BOUNDARY")
    return {"study": "p0a", "valid_comparison": valid, "phase1_identical": sum(same.values()), "n_seeds": len(seeds),
            "label_new": label, "label_new_printed": new_sc["overall"], "label_stored": old_sc["overall"],
            "n_min_ok": nmin_ok, "change": ch, "s1": s1,
            "new": {k: new_sc[k] for k in ("valid", "monitor", "room", "P0A_1", "P0A_2", "P0A_3", "medians")},
            "stored": {k: old_sc[k] for k in ("P0A_1", "P0A_2", "P0A_3", "medians")},
            "per_seed": {s: {k: (new_sc["per_seed"][s][k], old_sc["per_seed"][s][k]) for k in P0A_KEYS + ("M_probe",)}
                         for s in seeds}}


def _room(raw):
    pay = lambda r, a: P5._get(r, a, "natural", "payoff")
    return {str(r["seed"]): _dif(pay(r, "SUPPLIED"), pay(r, "RESET")) for r in raw["eval"]}


def _life_gain(raw):
    pay = lambda r, a: P5._get(r, a, "natural", "payoff")
    return {str(r["seed"]): _dif(pay(r, "LIFE"), pay(r, "RESET")) for r in raw["eval"]}


def room_label(vals):
    v = [x for x in vals if x is not None]
    m, k = med(v), sum(x > 0 for x in v)
    if m is None:
        return "UNDETERMINED"
    if m < ROOM_MIN:
        return "ROOM_STILL_ABSENT"
    return "ROOM_OPENS" if k >= ROOM_K else "ROOM_UNCLEAR"


def score_p5a(raw, stored):
    new_sc = P5.score(raw)
    same = _phase1_same(raw["train"], stored["train"])
    rn, ro = _room(raw), _room(stored)
    gn, go = _life_gain(raw), _life_gain(stored)
    seeds = sorted(rn, key=int)
    room_vals = [rn[s] for s in seeds]
    chg = [_dif(rn[s], ro[s]) for s in seeds]
    valid = all(same.values()) and len(same) == len(seeds)
    lab = room_label(room_vals)
    return {"study": "p5a", "valid_comparison": valid, "phase1_identical": sum(same.values()), "n_seeds": len(seeds),
            "room_label": lab, "s1": "INVALID_COMPARISON" if not valid else lab,
            "room": {"median": med(room_vals), "positive": sum((x or 0) > 0 for x in room_vals), "n": len(seeds)},
            "room_stored": {"median": med(ro[s] for s in seeds), "positive": sum((ro[s] or 0) > 0 for s in seeds)},
            "room_change": {"median": med(chg), "positive": sum((x or 0) > 0 for x in chg),
                            "sign_p": two_sided_sign(sum(x > 0 for x in chg if x), sum(1 for x in chg if x))},
            "life_minus_reset": {"median": med(gn[s] for s in seeds), "positive": sum((gn[s] or 0) > 0 for s in seeds),
                                 "stored_median": med(go[s] for s in seeds)},
            "p5a_scorer": {k: new_sc[k] for k in ("overall", "valid", "monitor", "room", "P5A_1", "P5A_2", "P5A_3",
                                                  "recovery_median")},
            "arms": new_sc["arms"],
            "per_seed": {s: {"room": (rn[s], ro[s]), "life_minus_reset": (gn[s], go[s])} for s in seeds}}


def score(raw, stored, study):
    return score_p0a(raw, stored) if study == "p0a" else score_p5a(raw, stored)


# ---------------------------------------------------------------- report
def _t(name, t):
    return (f"- {name}: {t['positive']}/{t['n']} > 0 (sign p {fmt(t['sign_p'], 4)}, Holm {fmt(t.get('holm_p'), 4)}; "
            f"median {fmt(t['median'], 4)}) {t['label']}")


def report(sc, title):
    L = [f"# {title}", "", f"**S1 reading: {sc['s1']}.** Phase 1 identical to the stored run in "
         f"{sc['phase1_identical']}/{sc['n_seeds']} seeds (valid comparison: {sc['valid_comparison']}).", ""]
    if sc["study"] == "p0a":
        L += [f"- P0a's frozen scorer on the zero-continuation agents: **{sc['label_new']}** (printed "
              f"{sc['label_new_printed']}; at least {N_MIN_A} usable seeds per primary: {sc['n_min_ok']}). "
              f"Stored: {sc['label_stored']}.", "", "## P0a primaries, new agents (Holm over three)", ""]
        L += [P5.tline(f"P0A_{i} {k}", sc["new"][f"P0A_{i}"]) for i, k in enumerate(P0A_KEYS, 1)]
        L += [P5.tline("monitor", sc["new"]["monitor"]), P5.tline("room (gauge - best blind)", sc["new"]["room"]),
              "", "## Paired change, new - stored (Holm over three)", ""]
        L += [_t(k, sc["change"][k]) for k in P0A_KEYS]
        L += ["", "## Medians, new against stored", "", "| measure | new | stored |", "| --- | --- | --- |"]
        L += [f"| {k} | {fmt(v, 4)} | {fmt(sc['stored']['medians'].get(k), 4)} |" for k, v in sc["new"]["medians"].items()]
        L += ["", "## Per seed (new / stored)", "", "| seed | target | cause | value | M_probe |",
              "| --- | --- | --- | --- | --- |"]
        L += [f"| {s} | " + " | ".join(f"{fmt(p[k][0], 3)} / {fmt(p[k][1], 3)}" for k in P0A_KEYS + ("M_probe",)) + " |"
              for s, p in sc["per_seed"].items()]
    else:
        r, ro, rc, lg = sc["room"], sc["room_stored"], sc["room_change"], sc["life_minus_reset"]
        L += [f"- room (payoff per trial, SUPPLIED - RESET): median {fmt(r['median'], 4)}, {r['positive']}/{r['n']} > 0 "
              f"(stored: {fmt(ro['median'], 4)}, {ro['positive']}/{r['n']}). Rule: ROOM_OPENS if median >= {ROOM_MIN} "
              f"and >= {ROOM_K}/8 > 0; ROOM_STILL_ABSENT if median < {ROOM_MIN}.",
              f"- room change, new - stored: median {fmt(rc['median'], 4)}, {rc['positive']}/{r['n']} > 0 "
              f"(sign p {fmt(rc['sign_p'], 4)}).",
              f"- LIFE - RESET payoff per trial: median {fmt(lg['median'], 4)}, {lg['positive']}/{r['n']} > 0 "
              f"(stored median {fmt(lg['stored_median'], 4)}).",
              f"- P5a's scorer (descriptive at n = 8): {sc['p5a_scorer']['overall']}.", "",
              "## P5a's scorer on the new agents", ""]
        ps = sc["p5a_scorer"]
        L += [P5.tline(k, ps[k]) for k in ("P5A_1", "P5A_2", "P5A_3", "monitor", "room")]
        L += [f"- recovery median: {fmt(ps['recovery_median'], 3)}", "", "## Medians by arm", "",
              "| measure | " + " | ".join(P5.ARMS_L) + " |", "| --- |" + " --- |" * len(P5.ARMS_L)]
        L += [f"| {k} | " + " | ".join(fmt(sc["arms"][a][k], 4) for a in P5.ARMS_L) + " |" for k in sc["arms"]["LIFE"]]
        L += ["", "## Per seed (new / stored)", "", "| seed | room | LIFE - RESET |", "| --- | --- | --- |"]
        L += [f"| {s} | {fmt(p['room'][0], 4)} / {fmt(p['room'][1], 4)} | {fmt(p['life_minus_reset'][0], 4)} / "
              f"{fmt(p['life_minus_reset'][1], 4)} |" for s, p in sc["per_seed"].items()]
    return "\n".join(L) + "\n"


# ---------------------------------------------------------------- analysis
def load_train(cond):
    recs = []
    for s in CONDS[cond]["seeds"]:
        path = os.path.join(OUT, f"train_{cond}", "partial", f"seed{s}.json")
        if not os.path.exists(path):
            sys.exit(f"training not finished: seed {s}")
        with open(path) as fh:
            recs.append(json.load(fh))
    return recs


def _stored(cond):
    with open(CONDS[cond]["stored"]) as fh:
        return json.load(fh)["raw"]


def analyse(cond):
    c = CONDS[cond]
    out = os.path.join(OUT, cond)
    os.makedirs(out, exist_ok=True)
    if os.path.exists(os.path.join(out, "raw.json")):
        sys.exit("refusing to overwrite raw.json")
    raw = {"train": load_train(cond)}
    wdir = os.path.join(OUT, f"train_{cond}", "weights")
    fn = P5.analyse_seed if c["study"] == "p5a" else P0A.analyse_seed
    with Pool(min(len(c["seeds"]), os.cpu_count() or 1)) as pool:
        raw["eval"] = sorted(pool.imap_unordered(fn, [(s, wdir) for s in c["seeds"]]), key=lambda r: r["seed"])
    title = (f"S1 {cond}: {c['study'].upper()} retrained with zero continuation at the lifetime boundary, "
             f"gamma {c['gamma']} (seeds {c['seeds'][0]}-{c['seeds'][-1]})")
    meta = {"cond": cond, "title": title, "seeds": c["seeds"], "gamma": c["gamma"], "stored": c["stored"],
            "stored_sha256": sha(c["stored"]), "python": platform.python_version(), "torch": torch.__version__,
            "source_sha256": {p: sha(p) for p in SOURCES if os.path.exists(p)}}
    raw = json.loads(json.dumps(raw, default=float))
    with open(os.path.join(out, "raw.json"), "w") as fh:
        json.dump({"meta": meta, "raw": raw}, fh)
    sc = score(raw, _stored(cond), c["study"])
    with open(os.path.join(out, "scores.json"), "w") as fh:
        json.dump({"meta": meta, "scores": sc}, fh, indent=1, default=str)
    rep = report(sc, title)
    with open(os.path.join(out, "REPORT.md"), "w") as fh:
        fh.write(rep)
    with open(os.path.join(out, "provenance.json"), "w") as fh:
        json.dump(provenance("run_s1_boundary", [wdir]), fh, indent=1)
    print(rep)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--train", choices=list(CONDS))
    ap.add_argument("--max-new", type=int, default=0)
    ap.add_argument("--analyse", choices=list(CONDS))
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
        cond = d["meta"]["cond"]
        print(report(score(d["raw"], _stored(cond), CONDS[cond]["study"]), d["meta"]["title"]), end="")
        return
    sys.exit("choose --train, --analyse or --score")


if __name__ == "__main__":
    main()
