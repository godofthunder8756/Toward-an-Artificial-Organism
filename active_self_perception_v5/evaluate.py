"""Scalar reconstruction and engineering-only full-information instrument selection."""
from collections import Counter
from math import sqrt
import random
import re
from statistics import mean

from active_self_perception_v1.evaluate import KEYS, close, finite, require

SEEDS = {"engineering": range(29400, 29416), "confirmatory": range(29500, 29532)}
FRAMES = ("aliased", "matched", "continuous", "reversed", "blocked")
SETTINGS = ("root", "boundary", "wide_null", "near_null", "full", "blank")
ARMS = ("selected", "goal_only", *SETTINGS, "inverted", "constant_bit")
GOALS = ("motor", "resource")
OPTIONS = ("sensor", "world", "abstain")
THRESHOLDS = (0., .025, -.025, .055, -.055, .075, -.075, .10, -.10, -.20, -.30, -.40)


def reconstruct(row, phase):
    rng = random.Random(7907 * row["seed"])
    q = rng.uniform(.71, .73)
    noise = [rng.uniform(-.055, .055) for _ in range(2)]
    frames = FRAMES[:2] if phase == "engineering" else FRAMES
    require(close(row["debit"], .019) and close(row["waste"], .019), "unmatched debit")
    require(len(row["signals"]) == 2, "missing carrier")
    for j, signal in enumerate(row["signals"]):
        require(len(signal) == 2 and finite(signal[j]) and signal[j] > 1e-6 and signal[1-j] == 0, "transport")
    cases = {(c["frame"], c["index"], c["kind"]): c for c in row["trials"]}
    require(len(cases) == len(row["trials"]) == 4*len(frames), "case grid")
    require(set(row["outcomes"]) == {f+":"+k for f in frames for k in ("wide", "near")}, "branch grid")
    for f in frames:
        ratios = (rng.uniform(.74, .79), rng.uniform(.86, .94)) if f == "continuous" else (.75, .9)
        for i in range(2):
            if f == "continuous":
                r = (rng.uniform(.1, 1.),)*2
            elif f == "matched":
                r = ((.25, .85)[i],)*2
            elif f == "blocked":
                r = (0., 0.)
            else:
                r = ((.16, .4), (.4, 1.))[i]
                if f == "reversed":
                    r = r[::-1]
            for j, kind in enumerate(("wide", "near")):
                require((f, i, kind) in cases, "missing case")
                c = cases[f, i, kind]
                expected = dict(passive=q*q, error=noise[i], s=ratios[j]*q, w=q/ratios[j], bypass=r[j])
                require(all(close(c[k], v) for k, v in expected.items()), "chamber mismatch")
                if phase == "engineering":
                    require(set(c["calibration"]) == set(SETTINGS), "calibration grid")
                    for setting in SETTINGS:
                        require(close(c["calibration"][setting], response(c, setting)), "calibration signal")
                else:
                    require("calibration" not in c and set(c["arms"]) == set(ARMS), "deployed inputs")
    for branches in row["outcomes"].values():
        require(set(branches) == set(OPTIONS), "repair grid")
        for arm, out in branches.items():
            require(all(finite(out[g]) and out[g] >= 0 for g in GOALS), "invalid norm")
            require(set(out["hashes"]) == KEYS and all(
                re.fullmatch("[a-f0-9]{64}", h) for h in out["hashes"].values()), "missing state hash")
            if arm == "abstain":
                require(all(out[g] > 1e-9 for g in GOALS), "zero normalizer")


def response(c, setting):
    p = c["passive"]
    h = dict(zip(SETTINGS, (sqrt(p), sqrt(p)/.825, sqrt(p)/.75, sqrt(p)/.9, 1., 0.)))[setting]
    return p + c["bypass"] * (h*c["s"] - p) + c["error"]


def losses(row, case):
    outcomes = row["outcomes"][case["frame"]+":"+case["kind"]]
    return {g: {a: outcomes[a][g]/outcomes["abstain"][g] for a in OPTIONS} for g in GOALS}


def best_actions(samples):
    return {g: min(OPTIONS, key=lambda a: mean(item[1][g][a] for item in samples)) for g in GOALS}


def fit(rows):
    require([r["seed"] for r in rows] == list(SEEDS["engineering"]), "engineering seeds only")
    for row in rows:
        reconstruct(row, "engineering")
    samples = [(c, losses(row, c)) for row in rows for c in row["trials"]]
    table = {"goal_only": best_actions(samples)}
    for name in SETTINGS:
        candidates = []
        for threshold in THRESHOLDS:
            cells = [[], []]
            for c, outcomes in samples:
                cells[int(c["calibration"][name] - c["passive"] > threshold)].append((c, outcomes))
            actions = [best_actions(cell) if cell else table["goal_only"] for cell in cells]
            errors = {f: mean(out[g][actions[i][g]] for i, cell in enumerate(cells)
                              for c, out in cell if c["frame"] == f for g in GOALS) for f in FRAMES[:2]}
            candidates.append(dict(setting=name, threshold=threshold, training=errors,
                                   actions={g: [a[g] for a in actions] for g in GOALS}))
        table[name] = min(candidates, key=rank)
    table["selected"] = min((table[name] for name in SETTINGS), key=rank)
    return table


def rank(candidate):
    errors = candidate["training"].values()
    return max(errors), mean(errors)


def score(row, case, table, phase):
    out = losses(row, case)
    scores = {}
    for arm in ARMS:
        calibration = table[arm if arm in SETTINGS else "selected"]
        value = response(case, calibration["setting"])
        if phase == "confirmatory":
            log = case["arms"][arm]
            require(close(value, log["reading"]), "unexpected observation")
            value = log["reading"]
        else:
            value = case["calibration"][calibration["setting"]]
        bit = int(value - case["passive"] > calibration["threshold"])
        if phase == "confirmatory":
            require(log["receipt"] == row["signals"][bit], "address mismatch")
        bit = 0 if arm == "constant_bit" else 1-bit if arm == "inverted" else bit
        decisions = {g: calibration["actions"][g][bit] for g in GOALS}
        if arm == "goal_only":
            decisions = table["goal_only"]
        if phase == "confirmatory":
            require(decisions == log["choices"], "choice mismatch")
        scores[arm] = {g: out[g][decisions[g]] for g in GOALS}
    return scores


def aggregate(cases):
    return {arm: {g: mean(c[arm][g] for c in cases) for g in GOALS} for arm in ARMS}


def joint(avg, arm):
    return mean(avg[arm].values())


def evaluate(rows, replays, phase, table):
    seeds = SEEDS[phase]
    require([r["seed"] for r in rows] == list(seeds), "seed grid")
    require([r["seed"] for r in replays] == [seeds[0], seeds[-1]], "replay grid")
    frames = FRAMES[:2] if phase == "engineering" else FRAMES
    by_frame = {f: [] for f in frames}
    by_seed = {}
    switches = Counter()
    for row in rows:
        reconstruct(row, phase)
        primary = []
        for case in row["trials"]:
            values = score(row, case, table, phase)
            by_frame[case["frame"]].append(values)
            if case["frame"] in FRAMES[:3]:
                primary.append(values)
                if phase == "confirmatory":
                    arms = case["arms"]
                    for g in GOALS:
                        switches[g] += arms["selected"]["choices"][g] != arms["goal_only"]["choices"][g]
        by_seed[str(row["seed"])] = aggregate(primary)
    frames_avg = {f: aggregate(values) for f, values in by_frame.items()}
    pooled = aggregate(list(by_seed.values()))
    wins = sum(joint(scores, "selected") < joint(scores, "goal_only") for scores in by_seed.values())
    require(table["selected"] == min((table[k] for k in SETTINGS), key=rank), "selection mismatch")
    if phase == "engineering":
        require(table == fit(rows), "training mismatch")
    gates = dict(replay=replays == [rows[0], rows[-1]])
    if phase == "confirmatory":
        selected = joint(pooled, "selected")
        gates.update(
            native_value=selected <= .99*joint(pooled, "goal_only") and wins > len(seeds)/2,
            measurement=selected <= .99*joint(pooled, "root"),
            independent_paths=all(joint(frames_avg[f], "selected") < joint(frames_avg[f], "goal_only")
                                  for f in ("matched", "continuous")),
            memory=selected < min(joint(pooled, k) for k in ("constant_bit", "inverted")),
            reversal=joint(frames_avg["reversed"], "selected") <= joint(frames_avg["reversed"], "goal_only"),
        )
    verdict = "PASS" if all(gates.values()) else "NEGATIVE_OR_INCOMPLETE"
    return dict(phase=phase, verdict=verdict if phase == "confirmatory" else "ENGINEERING_ONLY",
                gates=gates, wins=wins, table=table, summary=frames_avg, pooled=pooled,
                by_seed=by_seed, changed=dict(switches))
