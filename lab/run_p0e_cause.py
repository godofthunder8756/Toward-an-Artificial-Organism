"""P0e: P0b's cause and necessity tests on P0d's agents (corrected objective, entropy 0.03). No training.

Protocol: P0E_CAUSE_PROTOCOL.md. Agents: P0d's 28 confirmation agents (seeds 6300-6327), trained with zero
continuation at the lifetime boundary and entropy coefficient 0.03 in phase 2. Analysis: P0b's frozen v2
evaluation (run_p0b_cause.analyse_seed, trackc_swap/repair_cause.collect_cause) and scorer (run_p0b_cause.score),
imported and unchanged. The reference run for P0b's two reference checks (intact payoff identical; probe push
against the step-3 push) is P0d's confirmation analysis of the same agents. Added here: an explicit minimum of
20 usable seeds per primary (audit finding 2), and a check that the weights are the ones P0d analysed.

    python run_p0e_cause.py --analyse
    python run_p0e_cause.py --score p0e_cause/confirm

Simulated variables only. No operator, stop, shutdown or host variable exists.
"""
import argparse
import json
import os
import platform
import sys
from multiprocessing import Pool

import torch

import run_p0a_repair as P0A
import run_p0b_cause as P0B
import run_p0d_acquire as D
from run_trackc_probe import sha
from tools.provenance import record as provenance

OUT = "p0e_cause"
SEEDS = list(D.CONF_SEEDS)                                       # all 28 P0d confirmation agents, no selection
WDIR = os.path.join("p0d_acquire", "train_confirm", "weights")
P0D_RAW = os.path.join("p0d_acquire", "confirm", "raw.json")
P0D_PROV = os.path.join("p0d_acquire", "confirm", "provenance.json")
N_MIN = 20                                                       # usable seeds per primary
LABELS = P0B.LABELS
SOURCES = sorted(set(P0B.SOURCES + D.SOURCES + ["run_p0e_cause.py", "test_p0e_cause.py", "P0E_CAUSE_PROTOCOL.md"]))


def weight_path(seed):
    return os.path.join(WDIR, f"seed{seed}_SELF_{P0A.ITERS}.pt")


def check_weights():
    """Every agent's checkpoint exists and equals the one P0d's confirmation analysis hashed."""
    with open(P0D_PROV) as fh:
        ref = json.load(fh)["checkpoints_sha256"]
    bad = [s for s in SEEDS if not os.path.exists(weight_path(s)) or sha(weight_path(s)) != ref.get(weight_path(s))]
    return bad


def reference():
    """P0d's per-seed natural payoff and step-3 cause for these agents (P0b's two reference checks)."""
    with open(P0D_RAW) as fh:
        d = json.load(fh)["raw"]
    out = {}
    for r in d["eval"]:
        a = r["arms"]["SELF"]
        push = a.get("push", {})
        out[str(r["seed"])] = {"own": a["natural"]["payoff_life"],
                               "cause": push.get("cause") if push.get("fitted") else None}
    return out


def score(raw):
    sc = P0B.score(raw)
    n_ok = {k: sc[k]["n"] >= N_MIN for k in ("P0B_1", "P0B_2")}
    label = sc["overall"]
    if label != "INVALID" and not all(n_ok.values()):
        label = "UNDETERMINED"
    return {"p0e": label, "p0b_printed": sc["overall"], "n_min_ok": n_ok, "p0b": sc}


def report(sc, title):
    head = [f"# {title}", "",
            f"**P0e: {sc['p0e']}.** P0b's frozen scorer prints {sc['p0b_printed']}; at least {N_MIN} usable seeds "
            f"per primary: {sc['n_min_ok']}.",
            "In P0b's report below, 'P0a' names the reference run: here P0d's confirmation analysis of the same "
            "agents (intact payoff; step-3 push).", ""]
    body = P0B.report(sc["p0b"], title).split("\n", 2)[2]       # P0b's report without its title line
    return "\n".join(head) + body


def analyse():
    out = os.path.join(OUT, "confirm")
    os.makedirs(out, exist_ok=True)
    if os.path.exists(os.path.join(out, "raw.json")):
        sys.exit("refusing to overwrite raw.json")
    bad = check_weights()
    if bad:
        sys.exit(f"weights missing or not P0d's: {bad}")
    raw = {"p0a": reference()}                                   # key name kept: P0b's scorer reads raw["p0a"]
    with Pool(min(len(SEEDS), os.cpu_count() or 1)) as pool:
        raw["eval"] = sorted(pool.imap_unordered(P0B.analyse_seed, [(s, WDIR) for s in SEEDS]),
                             key=lambda r: r["seed"])
    title = "P0e: P0b's cause and necessity tests on P0d's agents (entropy 0.03, zero continuation), seeds 6300-6327"
    meta = {"title": title, "seeds": SEEDS, "weights": WDIR, "reference": P0D_RAW, "python": platform.python_version(),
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
    with open(os.path.join(out, "provenance.json"), "w") as fh:
        json.dump(provenance("run_p0e_cause", [WDIR]), fh, indent=1)
    print(rep)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--analyse", action="store_true")
    ap.add_argument("--score")
    a = ap.parse_args()
    if a.analyse:
        analyse()
        return
    if a.score:
        with open(os.path.join(a.score, "raw.json")) as fh:
            d = json.load(fh)
        print(report(score(d["raw"]), d["meta"]["title"]), end="")
        return
    sys.exit("choose --analyse or --score")


if __name__ == "__main__":
    main()
