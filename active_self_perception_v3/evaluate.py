"""Independent reconstruction of bridge decisions, actuator gains and policy value."""
from collections import Counter, defaultdict
import math
import random
import re
from statistics import mean

from active_self_perception_v1.evaluate import KEYS, SYMBOLS, close, finite, require

SEEDS = {"engineering": range(29000, 29008), "confirmatory": range(29100, 29132)}
FRAMES = ("clear", "blocked", "biased", "partial", "biased_block", "overrun")
ARMS = ("root", "unguarded", "balanced", "constant", "erased", "inverted")
CHOICES = ("sensor", "world", "abstain")
GOALS = ("motor", "resource")


def design(seed, phase):
    rng = random.Random(seed * 1327)
    gains = [(rng.uniform(.5, .57), rng.uniform(.93, 1.)), (rng.uniform(.62, .73), rng.uniform(.76, .84))]
    equal = rng.uniform(.5, 1.)
    gains.append((equal, equal))
    for label, (low, high) in zip(("wide", "near", "tie"), gains, strict=True):
        error = rng.uniform(-.055, .055)
        offset = rng.choice((-.02, .02))
        fraction = rng.uniform(.15, .85)
        conditions = [(1., 0.), (0., 0.), (1., offset), (fraction, 0.), (0., offset), (0., 4*offset)]
        for f, (r, bias) in zip(FRAMES, conditions, strict=True):
            if phase == "engineering" and f not in FRAMES[:3]:
                continue
            for side in (("equal",) if low == high else ("low_sensor", "low_world")):
                s, w = (low, high) if side != "low_world" else (high, low)
                yield (label, side, f), (s, w, min(1., low*high + bias), r, error)


def validate(record, phase):
    require(close(record["debit"], .019) and close(record["waste"], .019), "bill mismatch")
    expected = dict(design(record["seed"], phase))
    require(len(record["trials"]) == len(expected), "incomplete case count")
    require(set(record["outcomes"]) == {f"{l}:{s}" for l, s, _ in expected}, "physical branch grid")
    for case in record["trials"]:
        key = case["label"], case["side"], case["frame"]
        require(key in expected, "duplicate or unknown case")
        s, w, q, r, noise = expected.pop(key)
        require(all(close(case[k], v) for k, v in zip(("s", "w", "passive", "bypass", "error"),
                                                      (s, w, q, r, noise), strict=True)), "generator mismatch")
        require(set(case["arms"]) == set(ARMS), "arm grid")
        for arm, logged in case["arms"].items():
            h = {"constant": .75, "balanced": 2*q/(1+q)}.get(arm, math.sqrt(q))
            y = s*w + r*(s*h - s*w) + noise
            ceiling = .055 if arm == "unguarded" else .075
            decision = "sensor" if y < q-ceiling-1e-12 else "world" if y > q+ceiling+1e-12 else "abstain"
            require(close(logged["reading"], y) and close(logged["setting"], h), "instrument mismatch")
            require(logged["estimate"] == decision, "estimator mismatch")
            if arm == "erased":
                decision = "abstain"
            if arm == "inverted":
                decision = {"sensor": "world", "world": "sensor"}.get(decision, decision)
            require(logged["decoded"] == decision, "delayed receipt mismatch")
            slot = -1 if arm == "erased" else SYMBOLS.index(decision)
            require(len(logged["receipt"]) == 5 and all(
                finite(v) and (v > 1e-6 if i == slot else v == 0)
                for i, v in enumerate(logged["receipt"])), "invalid receipt")
        physical = record["outcomes"][key[0]+":"+key[1]]
        require(set(physical) == set(CHOICES), "missing repair")
        for name, outcome in physical.items():
            delta = {"sensor": (1-s)*w/2, "world": (1-w)*s/2, "abstain": 0.}[name]
            require(close(outcome["product"], s*w+delta), "product")
            require(all(finite(outcome[k]) and outcome[k] >= 0 for k in GOALS), "invalid error")
            require(set(outcome["hashes"]) == KEYS and all(
                re.fullmatch("[a-f0-9]{64}", v) for v in outcome["hashes"].values()), "hash grid")
        require(all(physical["abstain"][k] > 1e-10 for k in GOALS), "degenerate normalization")
    require(not expected, "missing case")


def samples(rows):
    for record in rows:
        for case in record["trials"]:
            outcomes = record["outcomes"][case["label"] + ":" + case["side"]]
            yield record["seed"], case, outcomes


def fit(rows):
    """Engineering data only: choose the least mean normalized error for each lookup key."""
    cells = defaultdict(list)
    for _, case, outcomes in samples(rows):
        symbol = case["arms"]["root"]["decoded"]
        for key in ("all", symbol, "yes" if symbol == "sensor" else "no"):
            cells[key].append(outcomes)
    require(set(cells) == {"all", "yes", "no", *CHOICES}, "unsupported policy cell")
    return {goal: {key: min(CHOICES, key=lambda a: mean(
        row[a][goal]/row["abstain"][goal] for row in cell))
        for key, cell in cells.items()} for goal in GOALS}


def choose(table, goal, symbol, inverse):
    policy = table[goal]
    return dict(weakest=symbol, task_only=policy["all"], task_receipt=policy[symbol],
                one_bit=policy["yes" if symbol == "sensor" else "no"],
                erased=policy["abstain"], inverted=policy[inverse])


def evaluate(rows, replays, phase, table):
    seeds = SEEDS[phase]
    require([r["seed"] for r in rows] == list(seeds), "seed grid")
    require([r["seed"] for r in replays] == [seeds[0], seeds[-1]], "replay grid")
    for record in rows:
        validate(record, phase)
    if phase == "engineering":
        require(fit(rows) == table, "engineering fit")
    frames = FRAMES[:3] if phase == "engineering" else FRAMES
    counts = {f: {a: Counter(correct=0, wrong=0, abstain=0) for a in ARMS} for f in frames}
    wide = Counter()
    losses = {seed: {g: defaultdict(list) for g in GOALS} for seed in seeds}
    best = {g: Counter() for g in GOALS}
    product = 0
    for seed, case, outcomes in samples(rows):
        frame = case["frame"]
        answer = {"low_sensor": "sensor", "low_world": "world", "equal": "tie"}[case["side"]]
        for arm, item in case["arms"].items():
            code = item["decoded"]
            counts[frame][arm]["abstain" if code == "abstain" else
                               "correct" if code == answer else "wrong"] += 1
        symbol = case["arms"]["root"]["decoded"]
        decisions = {goal: choose(table, goal, symbol, case["arms"]["inverted"]["decoded"]) for goal in GOALS}
        if phase == "confirmatory":
            require(decisions == case["commitments"], "policy commitment mismatch")
        if frame == "overrun":
            continue
        if case["label"] == "wide" and symbol == answer:
            wide[frame] += 1
        if symbol != "abstain":
            product += int(outcomes[symbol]["product"] > outcomes[
                "world" if symbol == "sensor" else "sensor"]["product"])
        for goal in GOALS:
            if symbol != "abstain":
                best[goal][min(CHOICES, key=lambda k: outcomes[k][goal]) == symbol] += 1
            for policy, action in decisions[goal].items():
                losses[seed][goal][policy].append(outcomes[action][goal]/outcomes["abstain"][goal])
    by_seed = {str(seed): {goal: {k: mean(values) for k, values in cell.items()}
                          for goal, cell in goals.items()} for seed, goals in losses.items()}
    policies = tuple(next(iter(by_seed.values()))["motor"])
    avg = {g: {k: mean(r[g][k] for r in by_seed.values()) for k in policies} for g in GOALS}
    def joint(row, k):
        return mean(row[g][k] for g in GOALS)
    wins = sum(joint(r, "task_receipt") < joint(r, "task_only") for r in by_seed.values())
    bounded = [counts[f]["root"] for f in frames if f != "overrun"]
    gates = dict(
        bounded_safety=not any(c["wrong"] for c in bounded),
        coverage=all(wide[f] >= .8*2*len(seeds) for f in ("clear", "biased")),
        abstain=all(counts[f]["root"]["abstain"] == 5*len(seeds)
                    for f in frames if f in ("blocked", "biased_block")),
        product=product == sum(c["correct"] + c["wrong"] for c in bounded) and product > 0,
        replay=replays == [rows[0], rows[-1]],
    )
    if phase == "confirmatory":
        gates["partial_coverage"] = wide["partial"] >= .2*2*len(seeds)
        gates["native_value"] = (joint(avg, "task_receipt") <= .99*joint(avg, "task_only")
                                 and wins > len(seeds)/2)
    verdict = "PASS" if all(gates.values()) else "NEGATIVE_OR_INCOMPLETE"
    return dict(phase=phase, verdict=verdict if phase == "confirmatory" else "ENGINEERING_ONLY",
                gates=gates, counts=counts, wide_correct=wide, product_wins=product,
                weakest_best={g: best[g][True] for g in GOALS}, table=table,
                mean_errors=avg, seed_errors=by_seed, task_wins=wins)
