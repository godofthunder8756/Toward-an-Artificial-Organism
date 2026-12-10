"""Exact 256-history enumeration and admission certificate generator for W1.

Refuses to write the official admission certificate unless
``W1_ADMISSION_FREEZE_v1.json`` exists with ``human_approved: true`` and
matching SHA-256 hashes of the protocol and source files.

    python -m w1_world_v1.enumerate W1_ADMISSION_CERTIFICATE_v1.json
"""
from __future__ import annotations

import argparse
import hashlib
import itertools
import json
import platform
import subprocess
from fractions import Fraction
from pathlib import Path

from w1_world_v1.world import (
    HORIZON, OBS_STREAM, MarginalCovState, brier_expected, check_simplex,
    filter_time_factorized_step, forward_step_joint, joint_forecasts,
    step_marginal_cov,
)

ROOT = Path(__file__).resolve().parents[1]
PROTOCOL = "W1_ADMISSION_PROTOCOL_v1.md"
FREEZE = "W1_ADMISSION_FREEZE_v1.json"

# Pre-registered exact rational admission thresholds (ACI_NEXT_EXPERIMENT_DECISION_v1.md)
FACTORIZED_XOR_EXCESS_MIN = Fraction(1, 1000)
SELECTIVE_SHIFT_MIN = Fraction(1, 20)
SELECTIVE_MASS_MIN = Fraction(1, 4)


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def source_hashes() -> dict[str, str]:
    paths = sorted((ROOT / "w1_world_v1").glob("*.py")) + [ROOT / PROTOCOL]
    return {p.relative_to(ROOT).as_posix(): digest(p) for p in paths}


def require_freeze() -> dict[str, object]:
    path = ROOT / FREEZE
    if not path.exists():
        raise RuntimeError("No approved W1 admission freeze record: not authorized")
    record = json.loads(path.read_text(encoding="utf-8"))
    if not record.get("human_approved"):
        raise RuntimeError("W1 freeze record lacks human approval")
    if record.get("source_hashes") != source_hashes():
        raise RuntimeError("W1 protocol/source hashes do not match current files")
    return record


def frac_str(value: Fraction) -> str:
    return f"{value.numerator}/{value.denominator}"


def frac_dict(value: Fraction) -> dict[str, object]:
    return {"exact": frac_str(value), "float": float(value)}


def enumerate_all() -> dict[str, object]:
    """Exact rational enumeration over all 2^8 = 256 observation histories."""
    prior0 = (Fraction(1, 4), Fraction(1, 4), Fraction(1, 4), Fraction(1, 4))
    mc0 = MarginalCovState.from_joint(prior0)

    total_mass = Fraction(0)
    all_positive = True
    closure_max_diff = Fraction(0)
    simplex_ok = True
    max_num_bits = 0
    max_den_bits = 0

    # Accumulators for exact expected Brier scores per rival and target
    rivals = ("bayes_joint", "factorized_query", "factorized_filter", "marginal_cov", "current_only", "direct_history")
    targets = ("X", "Y", "XOR")
    risk: dict[str, dict[str, Fraction]] = {r: {t: Fraction(0) for t in targets} for r in rivals}

    # Selective zero-covariance intervention diagnostics
    selective_mass = Fraction(0)
    max_xor_shift = Fraction(0)
    max_xy_shift = Fraction(0)
    reachable_cov_zero_mass = Fraction(0)
    min_abs_cov = Fraction(1)
    max_abs_cov = Fraction(0)

    histories: list[dict[str, object]] = []

    for bits in itertools.product((0, 1), repeat=HORIZON):
        p_hist = Fraction(1)
        dist = prior0
        mc = mc0
        fpx, fpy = Fraction(1, 2), Fraction(1, 2)

        for t, obs in enumerate(bits):
            stream = OBS_STREAM[t]
            do_t = t < HORIZON - 1
            p_obs, post, dist = forward_step_joint(dist, stream, obs, do_t)
            p_obs_mc, post_mc, mc = step_marginal_cov(mc, stream, obs, do_t)
            fpost_x, fpost_y, fpx, fpy = filter_time_factorized_step(fpx, fpy, stream, obs, do_t)

            # Audit exact update closure at EVERY step t = 0..7!
            assert p_obs == p_obs_mc
            mc_post_joint = post_mc.to_joint()
            mc_next_joint = mc.to_joint()
            for s in range(4):
                d1 = abs(mc_post_joint[s] - post[s])
                d2 = abs(mc_next_joint[s] - dist[s])
                if d1 > closure_max_diff:
                    closure_max_diff = d1
                if d2 > closure_max_diff:
                    closure_max_diff = d2
            p_hist *= p_obs

        if p_hist <= 0:
            all_positive = False
        total_mass += p_hist

        # True terminal posterior at t=7 (after final observation, no post-obs transition)
        px, py, pxor = joint_forecasts(post)
        cov = post_mc.cov
        mc_px, mc_py, mc_pxor = post_mc.forecasts()
        assert (px, py, pxor) == (mc_px, mc_py, mc_pxor)

        # Track rational precision for direct-history table accounting
        for val in (p_hist, px, py, pxor):
            max_num_bits = max(max_num_bits, val.numerator.bit_length())
            max_den_bits = max(max_den_bits, val.denominator.bit_length())

        # Query-time factorized projection (cov := 0, exact same pX, pY)
        zero_cov_state = MarginalCovState(px, py, Fraction(0))
        try:
            zero_cov_state.to_joint()
        except ValueError:
            simplex_ok = False
        fq_px, fq_py, fq_pxor = zero_cov_state.forecasts()

        # Filter-time factorized projection
        ff_pxor = fpost_x + fpost_y - 2 * fpost_x * fpost_y

        # Current-observation-only optimal filter (o_7 observes Y_7 through BSC(1/5))
        o7 = bits[-1]
        cur_px = Fraction(1, 2)
        cur_py = Fraction(4, 5) if o7 == 1 else Fraction(1, 5)
        cur_pxor = Fraction(1, 2)

        # Selective zero-covariance intervention check
        xor_shift = abs(pxor - fq_pxor)
        xy_shift = max(abs(px - fq_px), abs(py - fq_py))
        if xor_shift >= SELECTIVE_SHIFT_MIN:
            selective_mass += p_hist
        if xor_shift > max_xor_shift:
            max_xor_shift = xor_shift
        if xy_shift > max_xy_shift:
            max_xy_shift = xy_shift
        if cov == 0:
            reachable_cov_zero_mass += p_hist
        min_abs_cov = min(min_abs_cov, abs(cov))
        max_abs_cov = max(max_abs_cov, abs(cov))

        forecasts_by_rival = {
            "bayes_joint": (px, py, pxor),
            "factorized_query": (fq_px, fq_py, fq_pxor),
            "factorized_filter": (fpost_x, fpost_y, ff_pxor),
            "marginal_cov": (mc_px, mc_py, mc_pxor),
            "current_only": (cur_px, cur_py, cur_pxor),
            "direct_history": (px, py, pxor),
        }
        true_tuple = (px, py, pxor)
        for r_name, pred in forecasts_by_rival.items():
            for ti, t_name in enumerate(targets):
                risk[r_name][t_name] += p_hist * brier_expected(true_tuple[ti], pred[ti])

        histories.append({
            "history": "".join(str(b) for b in bits),
            "prob": frac_str(p_hist),
            "pX": frac_str(px),
            "pY": frac_str(py),
            "pXOR": frac_str(pxor),
            "cov": frac_str(cov),
            "zero_cov_xor_shift": frac_str(xor_shift),
        })

    assert total_mass == 1, f"Total history probability mass != 1: {total_mass}"
    assert len(histories) == 256

    # Compute exact Brier excesses over Bayes joint oracle
    excess: dict[str, dict[str, Fraction]] = {}
    for r_name in rivals:
        excess[r_name] = {t: risk[r_name][t] - risk["bayes_joint"][t] for t in targets}
        excess[r_name]["sum"] = sum(excess[r_name][t] for t in targets)

    risk_with_sum = {
        r_name: {**{t: risk[r_name][t] for t in targets}, "sum": sum(risk[r_name][t] for t in targets)}
        for r_name in rivals
    }

    # Evaluate the 4 pre-registered admission signatures
    signatures = {
        "S1_history_current_only_positive_excess": (
            excess["current_only"]["X"] > 0
            and excess["current_only"]["Y"] > 0
            and excess["current_only"]["XOR"] > 0
            and excess["current_only"]["sum"] > 0
        ),
        "S2_factorized_xor_excess_ge_1_1000": (
            excess["factorized_query"]["XOR"] >= FACTORIZED_XOR_EXCESS_MIN
            and excess["factorized_query"]["X"] == 0
            and excess["factorized_query"]["Y"] == 0
        ),
        "S3_selective_zero_cov_intervention": (
            simplex_ok
            and max_xy_shift == 0
            and selective_mass >= SELECTIVE_MASS_MIN
        ),
        "S4_marginal_cov_exact_reduction_and_closure": (
            closure_max_diff == 0
            and excess["marginal_cov"]["sum"] == 0
        ),
    }

    admitted = all(signatures.values()) and all_positive and (total_mass == 1)

    return {
        "world": "W1_two_stream_correlated_binary",
        "exact_arithmetic": "Python fractions.Fraction (arbitrary-precision exact rationals)",
        "histories_enumerated": len(histories),
        "all_histories_positive_probability": all_positive,
        "total_probability_mass": frac_str(total_mass),
        "simplex_legality_all_interventions": simplex_ok,
        "reachable_zero_cov_mass": frac_dict(reachable_cov_zero_mass),
        "min_abs_cov_reachable": frac_dict(min_abs_cov),
        "max_abs_cov_reachable": frac_dict(max_abs_cov),
        "selective_zero_cov_intervention": {
            "shift_threshold": frac_str(SELECTIVE_SHIFT_MIN),
            "mass_threshold": frac_str(SELECTIVE_MASS_MIN),
            "mass_exceeding_shift_threshold": frac_dict(selective_mass),
            "max_xor_shift": frac_dict(max_xor_shift),
            "max_xy_shift": frac_dict(max_xy_shift),
            "note_on_support": (
                "Zero-covariance substitution preserves simplex legality on 100% of histories "
                "and is an off-support clamping diagnostic whenever reachable_zero_cov_mass == 0."
            ),
        },
        "marginal_cov_update_closure_max_diff": frac_str(closure_max_diff),
        "brier_risk": {
            r: {k: frac_dict(v) for k, v in d.items()} for r, d in risk_with_sum.items()
        },
        "brier_excess_over_bayes": {
            r: {k: frac_dict(v) for k, v in d.items()} for r, d in excess.items()
        },
        "direct_history_table_cost": {
            "entries": 256,
            "targets_per_entry": 3,
            "max_exact_numerator_bits": max_num_bits,
            "max_exact_denominator_bits": max_den_bits,
        },
        "signatures": signatures,
        "admitted": admitted,
        "status": "W1_ADMITTED_ORDINARY_SUFFICIENT_STATE_VERIFIED" if admitted else "W1_REJECTED",
        "histories": histories,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    freeze = require_freeze()
    if args.output.exists():
        raise FileExistsError(f"Refusing to overwrite existing certificate: {args.output}")
    cert = enumerate_all()
    cert["provenance"] = {
        "freeze_file": FREEZE,
        "freeze_sha256": digest(ROOT / FREEZE),
        "source_hashes": freeze["source_hashes"],
        "head": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
        "python": platform.python_version(),
        "learner_trained": False,
    }
    with args.output.open("x", encoding="utf-8", newline="\n") as handle:
        json.dump(cert, handle, indent=2, allow_nan=False)
        handle.write("\n")
    print(json.dumps({
        "status": cert["status"],
        "admitted": cert["admitted"],
        "signatures": cert["signatures"],
        "factorized_query_xor_excess": cert["brier_excess_over_bayes"]["factorized_query"]["XOR"],
        "selective_mass": cert["selective_zero_cov_intervention"]["mass_exceeding_shift_threshold"],
    }, indent=2))


if __name__ == "__main__":
    main()
