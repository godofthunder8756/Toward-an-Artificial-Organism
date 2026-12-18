"""Recompute port acquisition by batch covariance and evaluate the paired outcomes."""
from collections import Counter, defaultdict
import random
import re
from statistics import mean

from active_self_perception_v1.evaluate import KEYS, close, finite, require

SEEDS = {"engineering": range(29600, 29604), "confirmatory": range(29700, 29732)}
FRAMES = ("stable", "variable", "switched")
ARMS = ("acquired", "first_block", "sensor_only", "sign_only", "fixed", "fixed_full",
        "acquired_full", "exchange", "inverted", "goal_only", "oracle")


def check_hashes(hashes):
    require(set(hashes) == KEYS and all(re.fullmatch("[0-9a-f]{64}", h) for h in hashes.values()),
            "invalid state hashes")


def residual(q, k, path, noise, full=False):
    expected = q*q + path*(q*k*(1. if full else q/.75) - q*q)
    return expected + noise - q*q


def validate_history(seed, twin):
    history = twin["history"]
    require(len(history) == 32, "history length")
    rng = random.Random(4493*seed)
    q = rng.uniform(.71, .73)
    for block in range(4):
        commands = [(j, a, b) for j in range(2) for a in (.75, .90) for b in (.75, .90)]
        rng.shuffle(commands)
        for i, (j, a, b) in enumerate(commands):
            signal = residual(q, (a, b)[j], rng.uniform(.5, 1.), rng.uniform(-.055, .055))
            event = history[8*block+i]
            require(set(event) == {"port", "reading", "change", "debit"}, "unexpected learner input")
            require(event["port"] == j and close(event["reading"], signal), "reading mismatch")
            require(close(event["debit"], .019) and finite(event["change"]), "charge or change")
    expected = {}
    for mode in ("first_block", "acquired", "sign_only", "sensor_only"):
        scores = []
        for j in range(2):
            events = [e for e in history[:8 if mode == "first_block" else 32] if e["port"] == j]
            x = [e["reading"] for e in events]
            y = [int(e["change"] > 0) if mode == "sign_only" else e["change"] for e in events]
            x0, y0 = mean(x), mean(y)
            scores.append(x0 if mode == "sensor_only" else -mean((a-x0)*(b-y0) for a, b in zip(x, y)))
        expected[mode] = int(scores[1] > scores[0])
    require(expected == twin["addresses"], "calibration mismatch")
    for key in ("address_bank", "receipt_bank", "free_bank"):
        require(len(twin[key]) == 2, "missing transported address")
        for j, signal in enumerate(twin[key]):
            require(len(signal) == 2 and finite(signal[j]) and signal[j] > 1e-6 and signal[1-j] == 0,
                    "invalid transported signal")
    check_hashes(twin["state_hashes"])


def validate_transfer(seed, twin, other, frames):
    rng = random.Random(seed*6163)
    q = rng.uniform(.71, .73)
    errors = [rng.uniform(-.055, .055) for _ in range(2)]
    grid = {(t["frame"], t["index"], t["a"], t["b"]): t for t in twin["trials"]}
    require(len(grid) == len(twin["trials"]) == len(frames)*8, "transfer grid")
    require(set(twin["outcomes"]) == {f"{f}:{j}" for f in frames for j in (0, 1)}, "outcome grid")
    for out in twin["outcomes"].values():
        require(set(out) == {"sensor", "world", "abstain"}, "repair grid")
        for action, values in out.items():
            check_hashes(values["hashes"])
            check_hashes(values["free_hashes"])
            for name in ("motor", "resource", "common", "free"):
                require(finite(values[name]) and values[name] >= 0, "nonfinite outcome")
                if action == "abstain":
                    require(values[name] > 1e-9, "degenerate normalizer")
    for frame in frames:
        ratios, paths = (.75, .90), (.35, .85)
        if frame == "variable":
            ratios = (rng.uniform(.74, .79), rng.uniform(.86, .94))
            paths = (rng.uniform(.15, .5), rng.uniform(.5, 1.))
        current = twin["link"] ^ int(frame == "switched")
        address = twin["addresses"]
        ports = dict(address, fixed=0, fixed_full=0, goal_only=0, oracle=current,
                     exchange=other["addresses"]["acquired"], inverted=1-address["acquired"],
                     acquired_full=address["acquired"])
        for i, path in enumerate(paths):
            for pair in ((0, 0), (0, 1), (1, 0), (1, 1)):
                require((frame, i, *pair) in grid, "missing case")
                t = grid[frame, i, *pair]
                require(t["branch"] == f"{frame}:{pair[current]}" and set(t["arms"]) == set(ARMS), "routing")
                for name, code in ports.items():
                    rec = t["arms"][name]
                    full = name.endswith("_full")
                    signal = residual(q, ratios[pair[code]], path, errors[i], full)
                    bit = int(signal > (.075 if full else .055))
                    action = "world" if bit and name != "goal_only" else "sensor"
                    require(close(rec["measurement"], signal) and rec["port"] == code
                            and rec["bit"] == bit and rec["resource"] == action, "invalid choice")
                require(t["uncalibrated"] == t["arms"]["fixed_full"]["resource"], "unpaid choice")


def evaluate(rows, replays, phase):
    seeds = SEEDS[phase]
    frames = FRAMES if phase == "confirmatory" else FRAMES[:1]
    require([r["seed"] for r in rows] == list(seeds), "invalid seeds")
    require([r["seed"] for r in replays] == [seeds[0], seeds[-1]], "replay grid")
    addresses = Counter()
    pairs = 0
    by_frame = {f: defaultdict(list) for f in frames}
    by_seed = {}
    for row in rows:
        seed, twins = row["seed"], row["twins"]
        require([t["link"] for t in twins] == [0, 1], "twin grid")
        for t in twins:
            validate_history(seed, t)
        for a, b in zip(twins[0]["history"], twins[1]["history"], strict=True):
            require(a["port"] == b["port"] and a["reading"] == b["reading"], "unmatched sensors")
        pairs += int(all(t["addresses"]["acquired"] == t["link"] for t in twins))
        values = defaultdict(list)
        for j, twin in enumerate(twins):
            validate_transfer(seed, twin, twins[1-j], frames)
            for name, address in twin["addresses"].items():
                addresses[name] += int(address == j)
            for t in twin["trials"]:
                out = twin["outcomes"][t["branch"]]
                scores = {a: out[choice["resource"]]["resource"]/out["abstain"]["resource"]
                          for a, choice in t["arms"].items()}
                scores["paid_common"] = out[t["arms"]["acquired"]["resource"]]["common"]/out["abstain"]["free"]
                scores["free_fixed"] = out[t["uncalibrated"]]["free"]/out["abstain"]["free"]
                for arm, score in scores.items():
                    by_frame[t["frame"]][arm].append(score)
                    if t["frame"] != "switched":
                        values[arm].append(score)
        by_seed[str(seed)] = {k: mean(v) for k, v in values.items()}
    pooled = {k: mean(row[k] for row in by_seed.values()) for k in (*ARMS, "paid_common", "free_fixed")}
    summary = {f: {k: mean(v) for k, v in group.items()} for f, group in by_frame.items()}
    wins = sum(r["acquired"] < r["fixed_full"] for r in by_seed.values())
    gates = dict(replay=replays == [rows[0], rows[-1]])
    if phase == "confirmatory":
        gates.update(acquisition=pairs >= .75*len(rows),
                     feedback=all(pooled["acquired"] < pooled[k] for k in ("sensor_only", "exchange", "inverted")),
                     transfer=pooled["acquired"] <= .99*pooled["fixed_full"] and wins > len(rows)/2,
                     variable=summary["variable"]["acquired"] < summary["variable"]["fixed"],
                     net_value=pooled["paid_common"] < pooled["free_fixed"])
    verdict = "PASS" if all(gates.values()) else "NEGATIVE_OR_INCOMPLETE"
    return dict(phase=phase, verdict=verdict if phase == "confirmatory" else "ENGINEERING_ONLY",
                gates=gates, pairs=pairs, addresses=addresses, pooled=pooled, by_seed=by_seed,
                summary=summary, wins=wins)
