"""P0f: why does a unit push of d reproduce so little of the natural repair? (spread of d, or state beyond d)

Protocol: P0F_SUFFICIENCY_PROTOCOL.md. Transplants: trackc_swap/repair_suff.py. No training.

    python run_p0f_suff.py --analyse discovery     # P0d's discovery agents, variant ent (6104-6123)
    python run_p0f_suff.py --analyse confirm       # after the freeze: P0d's confirmation agents (6300-6327), primary
    python run_p0f_suff.py --analyse p0a           # after the freeze: P0a's confirmation agents (6100-6127), secondary
    python run_p0f_suff.py --score p0f_suff/confirm
"""
import argparse
import json
import os
import platform
import sys
from multiprocessing import Pool

import torch

import run_p0a_repair as P0A
import run_p0d_acquire as D
import run_p5a_lifetime as P5
from run_p1_selfeval import one_sample
from run_p1h_evidence import relabel
from run_trackc_paid import PAY, WEAR
from run_trackc_paid2 import holm
from run_trackc_probe import fmt, med, sha
from tools.provenance import record as provenance
from trackc_swap.env import WorldConfig
from trackc_swap.repair_suff import collect_suff
from trackc_swap.train import TrainConfig

OUT = "p0f_suff"
SETS = {"discovery": list(D.DISC_SEEDS), "confirm": list(D.CONF_SEEDS), "p0a": list(P0A.SETS["confirm"])}
WDIR = {"discovery": "p0d_acquire/train_discovery_ent/weights", "confirm": "p0d_acquire/train_confirm/weights",
        "p0a": "p0a_repair/train_confirm/weights"}
PROV = {"discovery": "p0d_acquire/discovery_ent/provenance.json", "confirm": "p0d_acquire/confirm/provenance.json",
        "p0a": None}
FROZEN = True              # set at the freeze (2026-11-30, discovery v1 fit); see the protocol, section 5a
FIT_SHARE = 0.8            # validity: share of seeds with a fitted transplant pass
DESIGN_FIT = 6             # discovery (n = 8): fitted in >= 7 and the full transplant raises repair in >= 6
N_MIN = 20                 # usable seeds per primary (confirmation)
LABELS = ("D_SUFFICIENT_AT_ITS_NATURAL_SPREAD", "STATE_BEYOND_D_CONTRIBUTES", "SPREAD_AND_STATE_BEYOND_D",
          "NOT_EXPLAINED_AT_THE_PROBE", "UNDETERMINED", "INVALID")
SOURCES = sorted(set(P0A.SOURCES + ["trackc_swap/repair_cause.py", "trackc_swap/repair_suff.py", "run_p0f_suff.py",
                                    "test_p0f_suff.py", "P0F_SUFFICIENCY_PROTOCOL.md"]))
KEYS = ("target", "eff_d1", "eff_pmean", "eff_proj", "eff_full", "eff_resid", "spread", "beyond",
        "share_d1", "share_pmean", "share_proj", "share_full", "share_resid")


def weight_path(set_name, seed):
    return os.path.join(WDIR[set_name], f"seed{seed}_SELF_{P0A.ITERS}.pt")


def check_weights(set_name):
    if PROV[set_name] is None:
        return [s for s in SETS[set_name] if not os.path.exists(weight_path(set_name, s))]
    with open(PROV[set_name]) as fh:
        ref = json.load(fh)["checkpoints_sha256"]
    return [s for s in SETS[set_name] if not os.path.exists(weight_path(set_name, s))
            or sha(weight_path(set_name, s)) != ref.get(weight_path(set_name, s))]


def analyse_seed(job):
    seed, path = job
    torch.set_num_threads(1)
    wc, tc = WorldConfig(wear=WEAR), TrainConfig()
    sd = torch.load(path, weights_only=False)
    return {"seed": seed, "SELF": collect_suff(seed, sd, wc, tc, PAY[1])}


def per_seed(r):
    s = r["SELF"]
    p = s.get("push", {})
    fit = bool(p.get("fitted"))
    out = {"fitted": fit, "target": (s.get("record") or {}).get("target"),
           "M_probe": (s.get("record") or {}).get("M_probe")}
    for k in KEYS[1:]:
        out[k] = p.get(k) if fit else None
    return out


def score(raw, stage):
    ev = raw["eval"]
    seeds = [r["seed"] for r in ev]
    ps = [per_seed(r) for r in ev]
    col = lambda k: [p[k] for p in ps]
    pos = lambda k: sum((x or 0) > 0 for x in col(k))
    n_fit = sum(col("fitted"))
    tgt = one_sample(col("target"), "PRESENT", "REVERSED")
    manip = one_sample(col("eff_full"), "PRESENT", "REVERSED")
    valid = bool(n_fit >= FIT_SHARE * len(seeds) and tgt["label"] == "PRESENT" and manip["label"] == "PRESENT")
    design_fit = bool(n_fit >= 7 and pos("eff_full") >= DESIGN_FIT) if stage == "discovery" else None
    t1 = one_sample(col("spread"), "PRESENT", "REVERSED")
    t2 = one_sample(col("beyond"), "PRESENT", "REVERSED")
    adj = holm([t1["sign_p"], t2["sign_p"]])
    t1, t2 = (relabel(t, a, "PRESENT", "REVERSED") for t, a in zip((t1, t2), adj))
    sec = {k: one_sample(col(k), "PRESENT", "REVERSED") for k in ("eff_d1", "eff_pmean", "eff_proj", "eff_resid")}
    medians = {k: med(col(k)) for k in KEYS + ("M_probe",)}
    for k in ("n", "spread_sd", "coord_mean"):
        for v in ("0", "1"):
            medians[f"donors.{k}.{v}"] = med(((r["SELF"].get("donors") or {}).get(k) or {}).get(v) for r in ev)
    medians["d_norm"] = med(r["SELF"].get("d_norm") for r in ev)
    for nm in ("none", "r", "d1", "pmean", "proj", "full", "resid"):
        medians[f"prep_{nm}"] = med((r["SELF"].get("push") or {}).get(f"prep_{nm}") for r in ev)
    medians["record.prep_conflict"] = med((r["SELF"].get("record") or {}).get("prep_conflict") for r in ev)
    sc = {"stage": stage, "n_seeds": len(seeds), "n_fitted": n_fit, "valid": valid, "design_fit": design_fit,
          "target": tgt, "manip_full": manip, "P0F_1": t1, "P0F_2": t2, "secondary": sec, "medians": medians,
          "n_min_ok": {k: t["n"] >= N_MIN for k, t in (("P0F_1", t1), ("P0F_2", t2))},
          "per_seed": {str(s): p for s, p in zip(seeds, ps)}}
    sc["overall"] = overall(sc)
    return sc


def overall(sc):
    if not sc["valid"]:
        return "INVALID"
    if sc["stage"] != "discovery" and not all(sc["n_min_ok"].values()):
        return "UNDETERMINED"
    l1, l2 = sc["P0F_1"]["label"], sc["P0F_2"]["label"]
    if "UNDETERMINED" in (l1, l2):
        return "UNDETERMINED"
    if l1 == "PRESENT" and l2 == "PRESENT":
        return "SPREAD_AND_STATE_BEYOND_D"
    if l1 == "PRESENT":
        return "D_SUFFICIENT_AT_ITS_NATURAL_SPREAD"
    if l2 == "PRESENT":
        return "STATE_BEYOND_D_CONTRIBUTES"
    return "NOT_EXPLAINED_AT_THE_PROBE"


def report(sc, title):
    tl = P5.tline
    L = [f"# {title}", "",
         f"**Overall: {sc['overall']}.** Valid: {sc['valid']} (transplant fitted {sc['n_fitted']}/{sc['n_seeds']}, "
         f"needed >= {FIT_SHARE}; intact targeting {sc['target']['label']}; the full transplant raises repair "
         f"{sc['manip_full']['label']}). Design fit (discovery rule): {sc['design_fit']}. "
         f"At least {N_MIN} usable seeds per primary: {sc['n_min_ok']}.",
         "", "## Primaries (Holm over two)", "",
         tl("P0F_1 spread: repair after one donor's change along d - after the donors' mean change along d", sc["P0F_1"]),
         tl("P0F_2 beyond d: repair after one donor's whole change - after its change along d", sc["P0F_2"]),
         "", "## Validity", "",
         tl("intact targeting (record pass)", sc["target"]),
         tl("manipulation: repair after the full transplant - after +r", sc["manip_full"]),
         "", "## Secondary (each against +r)", ""]
    L += [tl(k, t) for k, t in sc["secondary"].items()]
    L += ["", "## Medians", "", "| measure | median |", "| --- | --- |"]
    L += [f"| {k} | {fmt(v, 4)} |" for k, v in sc["medians"].items()]
    L += ["", "## Per seed", "",
          "| seed | target | d1 | pmean | proj | full | resid | spread | beyond | share full | share proj |",
          "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    L += [f"| {s} | " + " | ".join(fmt(p[k], 3) for k in ("target", "eff_d1", "eff_pmean", "eff_proj", "eff_full",
                                                         "eff_resid", "spread", "beyond", "share_full", "share_proj"))
          + " |" for s, p in sc["per_seed"].items()]
    return "\n".join(L) + "\n"


TITLES = {"discovery": "P0f discovery: spread of d or state beyond d? P0d's ent discovery agents, seeds 6104-6123",
          "confirm": "P0f: spread of d or state beyond d? P0d's confirmation agents, seeds 6300-6327",
          "p0a": "P0f (secondary): spread of d or state beyond d? P0a's confirmation agents, seeds 6100-6127"}


def analyse(set_name):
    if set_name != "discovery" and not FROZEN:
        sys.exit("not frozen: only discovery may be analysed")
    out = os.path.join(OUT, set_name)
    os.makedirs(out, exist_ok=True)
    if os.path.exists(os.path.join(out, "raw.json")):
        sys.exit("refusing to overwrite raw.json")
    bad = check_weights(set_name)
    if bad:
        sys.exit(f"weights missing or not the analysed ones: {bad}")
    seeds = SETS[set_name]
    with Pool(min(len(seeds), os.cpu_count() or 1)) as pool:
        ev = sorted(pool.imap_unordered(analyse_seed, [(s, weight_path(set_name, s)) for s in seeds]),
                    key=lambda r: r["seed"])
    raw = json.loads(json.dumps({"eval": ev}, default=float))
    meta = {"stage": set_name, "title": TITLES[set_name], "seeds": seeds, "weights": WDIR[set_name],
            "python": platform.python_version(), "torch": torch.__version__,
            "source_sha256": {p: sha(p) for p in SOURCES if os.path.exists(p)}}
    with open(os.path.join(out, "raw.json"), "w") as fh:
        json.dump({"meta": meta, "raw": raw}, fh)
    sc = score(raw, set_name)
    with open(os.path.join(out, "scores.json"), "w") as fh:
        json.dump({"meta": meta, "scores": sc}, fh, indent=1, default=str)
    rep = report(sc, TITLES[set_name])
    with open(os.path.join(out, "REPORT.md"), "w") as fh:
        fh.write(rep)
    with open(os.path.join(out, "provenance.json"), "w") as fh:
        json.dump(provenance("run_p0f_suff", [WDIR[set_name]]), fh, indent=1)
    print(rep)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--analyse", choices=list(SETS))
    ap.add_argument("--score")
    a = ap.parse_args()
    if a.analyse:
        analyse(a.analyse)
        return
    if a.score:
        with open(os.path.join(a.score, "raw.json")) as fh:
            d = json.load(fh)
        print(report(score(d["raw"], d["meta"]["stage"]), d["meta"]["title"]), end="")
        return
    sys.exit("choose --analyse or --score")


if __name__ == "__main__":
    main()
