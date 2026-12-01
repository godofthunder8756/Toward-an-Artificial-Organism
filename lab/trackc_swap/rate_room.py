"""P5k: exact room for pre-repair history in the selected reduced machine.

All probabilities are rational; no sampling, learning, or fitted predictor.
The suffix rival is its optimal conditional predictor under the same schedule.
"""
from fractions import Fraction as F
from itertools import product

RATES = (F(1, 50), F(3, 10))
K = 4
ROOM_MIN = F(1, 10000)
DYADIC_SCALE = 2 ** 64
OBS = ("answered", "fired", "unclear")


def conflict(w):
    b = F(1, 250) + (F(1, 5) - F(1, 250)) * F(w, K)
    return 1 - (1 - b) ** 8


def likelihood(obs, w):
    pc = conflict(w)
    fire = F(1, 2) * (F(4, 5) * pc + F(1, 50) * (1 - pc))
    return (F(1, 2) - fire, fire, F(1, 2))[obs]


def initial():
    return tuple(tuple(F(1, 2) if w == 0 else F(0) for w in range(K + 1))
                 for _ in range(2))


def mass(joint):
    return sum((sum(row) for row in joint), F(0))


def age(joint, rates=RATES):
    out = [[F(0) for _ in range(K + 1)] for _ in range(2)]
    for c, row in enumerate(joint):
        for w, p in enumerate(row):
            if w == K:
                out[c][w] += p
            else:
                out[c][w] += p * (1 - rates[c])
                out[c][w + 1] += p * rates[c]
    return tuple(tuple(row) for row in out)


def observe_age(joint, obs, rates=RATES):
    post = tuple(tuple(p * likelihood(obs, w) for w, p in enumerate(row)) for row in joint)
    return age(post, rates)


def repair(joint):
    """Reset wear, preserving each class's unnormalized posterior mass.

    The following downtime has no observation and no aging, so is identity.
    """
    return tuple((sum(row),) + (F(0),) * K for row in joint)


def target_numerator(joint):
    return sum((p * conflict(w) for row in joint for w, p in enumerate(row)), F(0))


def nodes_after(n, start, rates):
    nodes = [((), start)]
    for _ in range(n):
        nodes = [(hist + (obs,), observe_age(joint, obs, rates))
                 for hist, joint in nodes for obs in range(3)]
    return nodes


def law_checks(rates):
    observations = all(sum(likelihood(o, w) for o in range(3)) == 1
                       and all(0 <= likelihood(o, w) <= 1 for o in range(3))
                       for w in range(K + 1))
    transition, reset = True, True
    for c in range(2):
        for w in range(K + 1):
            basis = tuple(tuple(F(int(cc == c and ww == w)) for ww in range(K + 1))
                          for cc in range(2))
            moved = age(basis, rates)
            transition = transition and mass(moved) == 1 and all(
                0 <= p <= 1 for row in moved for p in row)
            fixed = repair(basis)
            reset = reset and all(sum(fixed[cc]) == sum(basis[cc])
                                 and all(p == 0 for p in fixed[cc][1:]) for cc in range(2))
    return {"observation_mass": observations, "stochastic_transitions": transition,
            "repair_preserves_class_and_resets_wear": reset}


def certificate(pre=6, post=2, rates=RATES):
    """Enumerate every history; q predicts conflict at the next active trial.

    The state at the target is after aging on the last observed active trial.
    """
    if pre < 0 or post < 0 or len(rates) != 2:
        raise ValueError("Invalid finite schedule or rate pair")
    rows = []
    groups = {s: {"mass": F(0), "target": F(0), "rows": []}
              for s in product(range(3), repeat=post)}
    for prefix, joint in nodes_after(pre, initial(), rates):
        for suffix, state in nodes_after(post, repair(joint), rates):
            p, num = mass(state), target_numerator(state)
            if p <= 0:
                raise ArithmeticError("Every legal observation history must have positive mass")
            row = {"prefix": prefix, "suffix": suffix, "mass": p, "q": num / p}
            rows.append(row)
            g = groups[suffix]
            g["mass"] += p
            g["target"] += num
            g["rows"].append(row)
    total = sum((r["mass"] for r in rows), F(0))
    bounds = {name: [0, 0] for name in ("room", "full_brier", "suffix_brier")}
    identity, any_positive = True, False
    def accumulate(name, value):
        scaled = value * DYADIC_SCALE
        floor = scaled.numerator // scaled.denominator
        ceil = -((-scaled.numerator) // scaled.denominator)
        bounds[name][0] += floor
        bounds[name][1] += ceil
    group_rows = []
    pair = None
    calibrated = True
    for suffix, g in groups.items():
        q = g["target"] / g["mass"]
        residual = sum((r["mass"] * (r["q"] - q) for r in g["rows"]), F(0))
        calibrated = calibrated and residual == 0
        group_rows.append({"suffix": list(suffix), "mass": str(g["mass"]),
                           "q": str(q), "calibration_residual": str(residual)})
        for r in g["rows"]:
            full_term = r["mass"] * r["q"] * (1 - r["q"])
            rival_term = r["mass"] * (r["q"] * (1 - q) ** 2 + (1 - r["q"]) * q ** 2)
            room_term = r["mass"] * (r["q"] - q) ** 2
            identity = identity and rival_term - full_term == room_term
            any_positive = any_positive or room_term > 0
            accumulate("full_brier", full_term)
            accumulate("suffix_brier", rival_term)
            accumulate("room", room_term)
        low = min(g["rows"], key=lambda r: (r["q"], r["prefix"]))
        high = max(g["rows"], key=lambda r: (r["q"], r["prefix"]))
        gap = high["q"] - low["q"]
        if pair is None or gap > pair["gap"]:
            pair = {"suffix": list(suffix), "prefix_low": list(low["prefix"]),
                    "prefix_high": list(high["prefix"]), "q_low": low["q"],
                    "q_high": high["q"], "gap": gap,
                    "mass_low": low["mass"], "mass_high": high["mass"]}
    checks = {"total_mass_one": total == 1, "suffix_calibrated": calibrated,
              "group_mass_partition": sum((g["mass"] for g in groups.values()), F(0)) == total,
              "probability_bounds": all(0 <= r["mass"] <= 1 and 0 <= r["q"] <= 1 for r in rows)
                  and all(0 < g["mass"] <= 1 and 0 <= g["target"] / g["mass"] <= 1
                          for g in groups.values()),
              "per_leaf_loss_identity": identity,
              "history_count": len(rows) == 3 ** (pre + post),
              "nonnegative_room": bounds["room"][0] >= 0,
              "enclosure_width": all(0 <= hi - lo <= len(rows) for lo, hi in bounds.values())}
    checks.update(law_checks(rates))
    intervals = {name: {"lower": str(F(lo, DYADIC_SCALE)), "upper": str(F(hi, DYADIC_SCALE)),
                        "width": str(F(hi - lo, DYADIC_SCALE)),
                        "midpoint_float": float(F(lo + hi, 2 * DYADIC_SCALE))}
                 for name, (lo, hi) in bounds.items()}
    return {"schedule": {"pre_active": pre, "repair_downtime": 1, "post_active": post},
            "rates": [str(r) for r in rates], "histories": len(rows), "total_mass": str(total),
            "intervals": intervals, "dyadic_scale": str(DYADIC_SCALE),
            "strictly_positive_exact": any_positive,
            "checks": checks, "groups": group_rows,
            "strongest_pair": {k: str(v) if isinstance(v, F) else v for k, v in pair.items()}}


def verdict(alternative, null):
    null_interval = null["intervals"]["room"]
    if (not all(alternative["checks"].values()) or not all(null["checks"].values())
            or F(null_interval["lower"]) != 0 or F(null_interval["upper"]) != 0):
        return "UNRESOLVED"
    interval = alternative["intervals"]["room"]
    if F(interval["lower"]) >= ROOM_MIN:
        return "EXACT_PREDICTIVE_ROOM"
    if F(interval["upper"]) < ROOM_MIN:
        return "NO_PRACTICAL_ROOM_THIS_SCHEDULE"
    return "UNRESOLVED"
