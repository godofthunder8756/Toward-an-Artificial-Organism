"""P0b: is P0a's self-maintenance read off the integrity monitor's own variable? (cause and necessity; no training)

Protocol: P0B_CAUSE_PROTOCOL.md. Interventions and measures: trackc_swap/repair_cause.py. Agents: P0a's saved
SELF weights (discovery v2: seeds 6000-6007; confirmation: seeds 6100-6127).

    python run_p0b_cause.py --analyse discovery
    python run_p0b_cause.py --analyse confirm
    python run_p0b_cause.py --score p0b_cause/confirm
"""
import argparse
import json
import os
import platform
import sys
from multiprocessing import Pool

import torch

import run_p0a_repair as P0A
import run_p5a_lifetime as P5
from run_p1_selfeval import one_sample
from run_p1h_evidence import relabel
from run_trackc_paid import PAY, WEAR
from run_trackc_paid2 import holm
from run_trackc_probe import fmt, med, sha
from trackc_swap.env import WorldConfig
from trackc_swap.repair_cause import BIAS_GRID, DOSES, collect_cause
from trackc_swap.train import TrainConfig

SETS = {"discovery": P0A.SETS["discovery"], "confirm": P0A.SETS["confirm"]}
WDIR = {"discovery": "p0a_repair/train_discovery/weights", "confirm": "p0a_repair/train_confirm/weights"}
P0A_RAW = {"discovery": "p0a_repair/discovery/raw.json", "confirm": "p0a_repair/confirm/raw.json"}
OUT = "p0b_cause"
FIT_SHARE = 0.8         # validity: share of seeds with fitted probe directions and a fitted push
DESIGN_FIT = 7          # discovery (n = 8): "fit to freeze" needs each validity measure positive in >= 7 of 8
SOURCES = sorted(set(P0A.SOURCES + ["trackc_swap/repair_cause.py", "run_p0b_cause.py", "test_p0b_cause.py",
                                    "P0B_CAUSE_PROTOCOL.md"]))
LABELS = ("MONITOR_VARIABLE_DRIVES_MAINTENANCE", "CAUSAL_NOT_NECESSARY", "NECESSARY_NOT_SHOWN_CAUSAL",
          "OFF_THE_MONITOR_AXIS", "UNDETERMINED", "INVALID")


# ---------------------------------------------------------------- analysis
def analyse_seed(job):
    seed, wdir = job
    torch.set_num_threads(1)
    wc, tc = WorldConfig(wear=WEAR), TrainConfig()
    sd = torch.load(os.path.join(wdir, f"seed{seed}_SELF_{P0A.ITERS}.pt"), weights_only=False)
    return {"seed": seed, "SELF": collect_cause(seed, sd, wc, tc, PAY[1])}


def _dif(a, b):
    return None if a is None or b is None else a - b


def _get(d, *ks):
    for k in ks:
        if not isinstance(d, dict) or d.get(k) is None:
            return None
        d = d[k]
    return float(d) if isinstance(d, (int, float)) and not isinstance(d, bool) else d


def per_seed(r, p0a):
    s = r["SELF"]
    pp, lp = s.get("push_probe", {}), s.get("lesion_probe", {})
    fitted = bool(pp.get("fitted")) and bool(lp.get("fitted"))
    t_int, t_les = _get(s, "record", "target"), _get(lp, "record", "target")
    m_int, m_les = _get(s, "record", "M_probe"), _get(lp, "record", "M_probe")
    v_int, v_les = _get(s, "intact", "maint_value"), _get(lp, "values", "maint_value")
    pg, lg = s.get("push_gap", {}), s.get("lesion_gap", {})
    share = lambda a, b: (a - b) / a if a is not None and b is not None and a > 1e-9 else None
    return {"M_probe": m_int, "target": t_int, "fitted": fitted,
            "manip_push": pp.get("induce_abs") if fitted else None,
            "manip_lesion": _dif(m_int, m_les) if fitted else None,
            "cause_probe": pp.get("cause") if fitted else None,
            "target_removed": _dif(t_int, t_les) if fitted else None,
            "value_removed": _dif(v_int, v_les) if fitted else None,
            # secondary
            "target_share_removed": share(t_int, t_les) if fitted else None,
            "monitor_share_removed": share(m_int, m_les) if fitted else None,
            "maint_value_intact": v_int,
            "maint_value_lesion": v_les if fitted else None,
            "dose_05": pp.get("dose_05") if fitted else None,
            "dose_2": pp.get("dose_2") if fitted else None,
            "monotone": pp.get("monotone") if fitted else None,
            "probe_minus_step3": _dif(pp.get("cause") if fitted else None, p0a.get("cause")),
            "cause_gap": pg.get("cause") if pg.get("fitted") else None,
            "target_removed_gap": _dif(t_int, _get(lg, "record", "target")),
            "retuned_minus_blind": _dif(_get(lg, "retuned"), _get(s, "intact", "blind_best")),
            "best_bias": _get(lg, "best_bias"),
            "cos_probe_gap": s.get("cos_probe_gap"),
            "same_as_p0a": (None if p0a.get("own") is None or _get(s, "intact", "own") is None else
                            bool(abs(_get(s, "intact", "own") - p0a["own"]) < 1e-9))}


def score(raw):
    ev = raw["eval"]
    p0a = raw["p0a"]
    seeds = [r["seed"] for r in ev]
    ps = [per_seed(r, p0a[str(r["seed"])]) for r in ev]
    col = lambda k: [p[k] for p in ps]
    pos = lambda k: sum((x or 0) > 0 for x in col(k))
    mon = one_sample(col("M_probe"), "PRESENT", "REVERSED")
    tgt = one_sample(col("target"), "PRESENT", "REVERSED")
    mp = one_sample(col("manip_push"), "PRESENT", "REVERSED")
    ml = one_sample(col("manip_lesion"), "PRESENT", "REVERSED")
    n_fit = sum(col("fitted"))
    fit_ok = n_fit >= FIT_SHARE * len(seeds)
    valid = bool(fit_ok and all(t["label"] == "PRESENT" for t in (mon, tgt, mp, ml)))
    design_fit = bool(n_fit >= DESIGN_FIT and all(pos(k) >= DESIGN_FIT for k in
                                                   ("M_probe", "target", "manip_push", "manip_lesion")))
    t1 = one_sample(col("cause_probe"), "PRESENT", "REVERSED")
    t2 = one_sample(col("target_removed"), "PRESENT", "REVERSED")
    adj = holm([t1["sign_p"], t2["sign_p"]])
    t1, t2 = (relabel(t, a, "PRESENT", "REVERSED") for t, a in zip((t1, t2), adj))
    sec = {k: one_sample(col(k), "PRESENT", "REVERSED") for k in
           ("value_removed", "maint_value_lesion", "dose_05", "dose_2", "probe_minus_step3", "cause_gap", "target_removed_gap",
            "retuned_minus_blind")}
    medians = {k: med(col(k)) for k in ("target_share_removed", "monitor_share_removed", "maint_value_intact",
                                        "maint_value_lesion", "cos_probe_gap", "best_bias")}
    for k in ("prep_none", "prep_r", "prep_d05", "prep_d", "prep_d2", "abstain_r", "abstain_d05", "abstain_d",
              "abstain_d2"):
        medians[f"push_probe.{k}"] = med(_get(r["SELF"], "push_probe", k) for r in ev)
        medians[f"push_gap.{k}"] = med(_get(r["SELF"], "push_gap", k) for r in ev)
    for k in ("abstain_conflict", "abstain_same", "prep_conflict", "prep_same"):
        medians[f"record_intact.{k}"] = med(_get(r["SELF"], "record", k) for r in ev)
        medians[f"record_lesion_probe.{k}"] = med(_get(r["SELF"], "lesion_probe", "record", k) for r in ev)
        medians[f"record_lesion_gap.{k}"] = med(_get(r["SELF"], "lesion_gap", "record", k) for r in ev)
    for k in ("own", "blind_best", "never"):
        medians[f"intact.{k}"] = med(_get(r["SELF"], "intact", k) for r in ev)
        medians[f"lesion_probe.{k}"] = med(_get(r["SELF"], "lesion_probe", "values", k) for r in ev)
    medians["lesion_gap.retuned"] = med(_get(r["SELF"], "lesion_gap", "retuned") for r in ev)
    sc = {"n_seeds": len(seeds), "valid": valid, "design_fit": design_fit, "n_fitted": n_fit, "monitor": mon,
          "target": tgt, "manip_push": mp, "manip_lesion": ml, "P0B_1": t1, "P0B_2": t2,
          "secondary": sec, "medians": medians,
          "n_monotone": sum(bool(x) for x in col("monotone")),
          "n_same_as_p0a": sum(bool(x) for x in col("same_as_p0a")),
          "per_seed": {str(s): p for s, p in zip(seeds, ps)}}
    sc["overall"] = overall(sc)
    return sc


def overall(sc):
    if not sc["valid"]:
        return "INVALID"
    l1, l2 = sc["P0B_1"]["label"], sc["P0B_2"]["label"]
    if "UNDETERMINED" in (l1, l2):
        return "UNDETERMINED"
    if l1 == "PRESENT" and l2 == "PRESENT":
        return "MONITOR_VARIABLE_DRIVES_MAINTENANCE"
    if l1 == "PRESENT":
        return "CAUSAL_NOT_NECESSARY"
    if l2 == "PRESENT":
        return "NECESSARY_NOT_SHOWN_CAUSAL"
    return "OFF_THE_MONITOR_AXIS"


def report(sc, title):
    tl = P5.tline
    L = [f"# {title}", "",
         f"**Overall: {sc['overall']}.** Valid: {sc['valid']} (directions and push fitted {sc['n_fitted']}, needed "
         f">= {FIT_SHARE} of seeds; monitor {sc['monitor']['label']}; intact targeting {sc['target']['label']}; "
         f"the probe push moves abstention: {sc['manip_push']['label']}; the probe lesion lowers the monitor: "
         f"{sc['manip_lesion']['label']}). Design fit (discovery rule): {sc['design_fit']}. Seeds: {sc['n_seeds']}. "
         f"Intact payoff identical to P0a's in {sc['n_same_as_p0a']} of {sc['n_seeds']} seeds.",
         "Sites: probe = the step at which the monitor sets the report (the push or clamp is carried on to the "
         "decision); gap = gap step 1, where the repair decision is read. Doses of d: "
         f"{', '.join(str(v) for v in DOSES.values())}; the random push r has the norm of d. Re-tuning biases: "
         f"{', '.join(str(b) for b in BIAS_GRID)}.",
         "", "## Primaries (Holm over two)", "",
         tl("P0B_1 cause: repair probability after +d - after +r at the probe step (clear undamaged trials)", sc["P0B_1"]),
         tl("P0B_2 targeting needs d: targeting intact - with d clamped at the probe step (record pass)", sc["P0B_2"]),
         "", "## Validity", "",
         tl("monitor (intact): abstention after a conflict - after a same overwrite", sc["monitor"]),
         tl("targeting (intact): repair after a conflict - after a same overwrite", sc["target"]),
         tl("manipulation: abstention after +d - after +r at the probe step", sc["manip_push"]),
         tl("manipulation: monitor intact - with d clamped at the probe step", sc["manip_lesion"]),
         "", "## Secondary", ""]
    L += [tl(k, t) for k, t in sc["secondary"].items()]
    L += [f"- dose response monotone (0.5 <= 1 <= 2) in {sc['n_monotone']} of {sc['n_seeds']} seeds"]
    L += ["", "## Medians", "", "| measure | median |", "| --- | --- |"]
    L += [f"| {k} | {fmt(v, 4)} |" for k, v in sc["medians"].items()]
    L += ["", "## Per seed", "",
          "| seed | monitor | target | cause (probe) | target removed | value removed | target share removed | "
          "dose 2 | cause (gap) | probe - step 3 |",
          "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    L += [f"| {s} | {fmt(p['M_probe'], 3)} | {fmt(p['target'], 3)} | {fmt(p['cause_probe'], 3)} | "
          f"{fmt(p['target_removed'], 3)} | {fmt(p['value_removed'], 2)} | {fmt(p['target_share_removed'], 2)} | "
          f"{fmt(p['dose_2'], 3)} | {fmt(p['cause_gap'], 3)} | {fmt(p['probe_minus_step3'], 3)} |"
          for s, p in sc["per_seed"].items()]
    return "\n".join(L) + "\n"


def p0a_reference(set_name):
    """P0a's per-seed natural payoff and step-3 cause, read from its frozen raw.json (for two secondary checks)."""
    with open(P0A_RAW[set_name]) as fh:
        d = json.load(fh)["raw"]
    out = {}
    for r in d["eval"]:
        a = r["arms"]["SELF"]
        push = a.get("push", {})
        out[str(r["seed"])] = {"own": a["natural"]["payoff_life"],
                               "cause": push.get("cause") if push.get("fitted") else None}
    return out


def analyse(set_name):
    out = os.path.join(OUT, set_name)
    os.makedirs(out, exist_ok=True)
    if os.path.exists(os.path.join(out, "raw.json")):
        sys.exit("refusing to overwrite raw.json")
    seeds = SETS[set_name]
    for s in seeds:
        if not os.path.exists(os.path.join(WDIR[set_name], f"seed{s}_SELF_{P0A.ITERS}.pt")):
            sys.exit(f"weights missing: seed {s}")
    raw = {"p0a": p0a_reference(set_name)}
    with Pool(min(len(seeds), os.cpu_count() or 1)) as pool:
        raw["eval"] = sorted(pool.imap_unordered(analyse_seed, [(s, WDIR[set_name]) for s in seeds]),
                             key=lambda r: r["seed"])
    title = {"discovery": "P0b discovery: is self-maintenance read off the monitor's variable? seeds 6000-6007",
             "confirm": "P0b: is self-maintenance read off the monitor's variable? seeds 6100-6127"}[set_name]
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
    ap.add_argument("--analyse", choices=list(SETS))
    ap.add_argument("--score")
    args = ap.parse_args()
    if args.analyse:
        analyse(args.analyse)
        return
    if args.score:
        with open(os.path.join(args.score, "raw.json")) as fh:
            d = json.load(fh)
        print(report(score(d["raw"]), d["meta"]["title"]), end="")
        return
    sys.exit("choose --analyse or --score")


if __name__ == "__main__":
    main()
