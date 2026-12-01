"""Exact P5k room certificate; run only after committing its design.

python run_p5k_room.py          # exhaustive rational certificate, no training
python run_p5k_room.py --score  # deterministic replay of scores and report
"""
import argparse
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import time

from tools.provenance import record as provenance
from trackc_swap.rate_room import certificate, verdict, ROOM_MIN

OUT = Path("p5k_room/exact")
SOURCES = ("trackc_swap/rate_room.py", "run_p5k_room.py", "test_p5k_room.py",
           "../docs/P5K_ROOM_PROTOCOL.md", "p5d_loop/analytic/model.py")


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def score(raw):
    alt, null = raw["alternative"], raw["null"]
    return {"status": verdict(alt, null), "room_interval": alt["intervals"]["room"],
            "brier_intervals": alt["intervals"], "practical_threshold": str(ROOM_MIN),
            "strictly_positive": alt["strictly_positive_exact"],
            "null_exact_zero": (Fraction(null["intervals"]["room"]["lower"]) == 0
                                and Fraction(null["intervals"]["room"]["upper"]) == 0),
            "alternative_checks": alt["checks"], "null_checks": null["checks"],
            "strongest_pair": alt["strongest_pair"]}


def report(scores):
    pair = scores["strongest_pair"]
    return "\n".join([
        "# P5k exact history room certificate", "", f"Status: **{scores['status']}**", "",
        "Reduced supplied machine; no learner, unique rate estimate, selfhood or consciousness claim.", "",
        "Schedule: six active observations, repair, one downtime, two active observations; then predict next conflict.",
        "Rival: optimal predictor conditional on the complete two-observation post-repair suffix and shared clocks.", "",
        f"Rigorous Brier advantage interval: [{scores['room_interval']['lower']}, {scores['room_interval']['upper']}]",
        f"Interval width: {scores['room_interval']['width']}",
        f"Midpoint (readable float): {scores['room_interval']['midpoint_float']:.12g}",
        f"Full-history Brier interval: {scores['brier_intervals']['full_brier']}",
        f"Suffix-only Brier interval: {scores['brier_intervals']['suffix_brier']}",
        f"Practical threshold: {scores['practical_threshold']}",
        f"Strict positivity: {scores['strictly_positive']}; equal-rate null exactly zero: {scores['null_exact_zero']}",
        f"Alternative checks: {scores['alternative_checks']}",
        f"Null checks: {scores['null_checks']}", "",
        "Observation codes: 0 answered; 1 fired; 2 unclear.",
        f"Matched suffix: {pair['suffix']}",
        f"Low-risk prefix: {pair['prefix_low']}; q={pair['q_low']}",
        f"High-risk prefix: {pair['prefix_high']}; q={pair['q_high']}",
        f"Exact prediction gap: {pair['gap']}", "",
        "Ordinary joint sufficient statistics explain any room; this is an existence certificate only.", ""])


def write_scores(raw):
    scores = score(raw)
    (OUT / "scores.json").write_text(json.dumps(scores, indent=2) + "\n", encoding="utf-8")
    (OUT / "REPORT.md").write_text(report(scores), encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument("--score", action="store_true")
    args = parser.parse_args()
    if args.score:
        write_scores(json.loads((OUT / "raw.json").read_text(encoding="utf-8")))
        return
    if (OUT / "raw.json").exists():
        raise SystemExit("Existing certificate: use --score; do not overwrite")
    sources = {p: sha(p) for p in SOURCES}
    prov = provenance("run_p5k_room")
    if not prov["tracked_tree_clean"]:
        raise SystemExit("Commit protocol, implementation and tests before certificate")
    started = time.perf_counter()
    print("Enumerating exact alternative (all 6,561 histories)", flush=True)
    alternative = certificate()
    print("Enumerating exact equal-rate null (all 6,561 histories)", flush=True)
    null = certificate(rates=(Fraction(1, 50), Fraction(1, 50)))
    raw = {"kind": "exact_analytic", "source_sha256": sources, "provenance": prov,
           "alternative": alternative, "null": null}
    raw["wall_seconds"] = time.perf_counter() - started
    if {p: sha(p) for p in SOURCES} != sources:
        raise RuntimeError("Sources changed during certificate")
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "raw.json").write_text(json.dumps(raw, indent=2) + "\n", encoding="utf-8")
    write_scores(raw)
    print(report(score(raw)), end="")


if __name__ == "__main__":
    main()
