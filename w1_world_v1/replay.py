"""Independent integer-arithmetic replay verifier for W1_ADMISSION_CERTIFICATE_v1.json.

Does NOT import ``w1_world_v1.world`` forward-filter code. Recomputes the full
joint distribution over (history, X_7, Y_7) using pure exact Python integers
(scaling transition weights by 10,000 and observation weights by 5, with zero
divisions until final exact Fraction reduction) and verifies bit-exact equality
with every history probability, posterior, covariance, Brier risk, and excess
stored in the certificate.

    python -m w1_world_v1.replay W1_ADMISSION_CERTIFICATE_v1.json
"""
from __future__ import annotations

import argparse
import itertools
import json
from fractions import Fraction
from pathlib import Path

# Pure integer kernel constants (independent of w1_world_v1.world):
# C in {0:4, 1:1} / 5; Dx in {0:49, 1:1} / 50; Dy in {0:39, 1:1} / 40
# Scale factor per transition = 5 * 50 * 40 = 10,000
T_SCALE = 10_000
OBS_SCALE = 5

# Exact integer transition weights W[(dx, dy)] out of 10,000
W_DELTA = {
    (0, 0): 4 * 49 * 39 + 1 * 1 * 1,   # 7645
    (1, 0): 4 * 1 * 39 + 1 * 49 * 1,   # 205
    (0, 1): 4 * 49 * 1 + 1 * 1 * 39,   # 235
    (1, 1): 4 * 1 * 1 + 1 * 49 * 39,   # 1915
}
assert sum(W_DELTA.values()) == T_SCALE

STATES = ((0, 0), (0, 1), (1, 0), (1, 1))
T_INT = [
    [W_DELTA[(x ^ x2, y ^ y2)] for x2, y2 in STATES]
    for x, y in STATES
]


def replay_verify(cert_path: Path) -> dict[str, object]:
    cert = json.loads(cert_path.read_text(encoding="utf-8"))
    by_hist = {h["history"]: h for h in cert["histories"]}
    assert len(by_hist) == 256

    # Total integer scale across initial prior (4), 8 obs (5^8), 7 transitions (10000^7)
    grand_scale = 4 * (OBS_SCALE ** 8) * (T_SCALE ** 7)

    total_w = 0
    risk_bayes = {"X": Fraction(0), "Y": Fraction(0), "XOR": Fraction(0)}
    risk_fq = {"X": Fraction(0), "Y": Fraction(0), "XOR": Fraction(0)}
    risk_cur = {"X": Fraction(0), "Y": Fraction(0), "XOR": Fraction(0)}
    sel_mass = Fraction(0)

    for bits in itertools.product((0, 1), repeat=8):
        # Integer unnormalized weights over 4 states (prior starts at [1, 1, 1, 1], total = 4)
        vec = [1, 1, 1, 1]
        for t, obs in enumerate(bits):
            is_x = (t % 2 == 0)
            vec = [
                vec[s] * (4 if ((STATES[s][0] if is_x else STATES[s][1]) == obs) else 1)
                for s in range(4)
            ]
            if t < 7:
                vec = [
                    sum(vec[s] * T_INT[s][s2] for s in range(4))
                    for s2 in range(4)
                ]
        hw = sum(vec)
        total_w += hw
        p_hist = Fraction(hw, grand_scale)
        p00, p01, p10, p11 = (Fraction(v, hw) for v in vec)
        px = p10 + p11
        py = p01 + p11
        pxor = p01 + p10
        cov = p11 - px * py
        fq_xor = px + py - 2 * px * py
        shift = abs(pxor - fq_xor)

        h_key = "".join(str(b) for b in bits)
        rec = by_hist[h_key]
        assert rec["prob"] == f"{p_hist.numerator}/{p_hist.denominator}", (h_key, "prob")
        assert rec["pX"] == f"{px.numerator}/{px.denominator}", (h_key, "pX")
        assert rec["pY"] == f"{py.numerator}/{py.denominator}", (h_key, "pY")
        assert rec["pXOR"] == f"{pxor.numerator}/{pxor.denominator}", (h_key, "pXOR")
        assert rec["cov"] == f"{cov.numerator}/{cov.denominator}", (h_key, "cov")
        assert rec["zero_cov_xor_shift"] == f"{shift.numerator}/{shift.denominator}", (h_key, "shift")

        if shift >= Fraction(1, 20):
            sel_mass += p_hist

        brier = lambda p, q: p * (1 - q) ** 2 + (1 - p) * q ** 2
        for name, p in (("X", px), ("Y", py), ("XOR", pxor)):
            risk_bayes[name] += p_hist * brier(p, p)
        risk_fq["X"] += p_hist * brier(px, px)
        risk_fq["Y"] += p_hist * brier(py, py)
        risk_fq["XOR"] += p_hist * brier(pxor, fq_xor)
        cur_y = Fraction(4, 5) if bits[-1] == 1 else Fraction(1, 5)
        risk_cur["X"] += p_hist * brier(px, Fraction(1, 2))
        risk_cur["Y"] += p_hist * brier(py, cur_y)
        risk_cur["XOR"] += p_hist * brier(pxor, Fraction(1, 2))

    assert total_w == grand_scale
    assert cert["selective_zero_cov_intervention"]["mass_exceeding_shift_threshold"]["exact"] == f"{sel_mass.numerator}/{sel_mass.denominator}"

    fq_xor_exc = risk_fq["XOR"] - risk_bayes["XOR"]
    cur_sum_exc = sum(risk_cur[k] - risk_bayes[k] for k in ("X", "Y", "XOR"))
    assert cert["brier_excess_over_bayes"]["factorized_query"]["XOR"]["exact"] == f"{fq_xor_exc.numerator}/{fq_xor_exc.denominator}"
    assert cert["brier_excess_over_bayes"]["current_only"]["sum"]["exact"] == f"{cur_sum_exc.numerator}/{cur_sum_exc.denominator}"

    return {
        "independent_integer_replay_exact": True,
        "histories_verified": 256,
        "grand_scale": grand_scale,
        "factorized_query_xor_excess": f"{fq_xor_exc.numerator}/{fq_xor_exc.denominator}",
        "selective_mass": f"{sel_mass.numerator}/{sel_mass.denominator}",
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("certificate", type=Path)
    args = parser.parse_args()
    print(json.dumps(replay_verify(args.certificate), indent=2))


if __name__ == "__main__":
    main()
