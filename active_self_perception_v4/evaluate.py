"""Independent chamber reconstruction, fitted action tables and paired evaluation."""
from collections import defaultdict
import random
import re
from statistics import mean

from active_self_perception_v1.evaluate import KEYS, close, finite, require

SEEDS = {"engineering": range(29200, 29208), "confirmatory": range(29300, 29332)}
FRAMES = ("stable", "intermediate", "exchanged")
PRICES = {"low": .004, "high": .016}
GOALS = ("motor", "resource")
ARMS = ("selective", "never", "always", "goal_only", "blank_only", "no_memory",
        "inverted", "sham", "simple")
OPTIONS = ("sensor", "world", "abstain")


def reconstruct(row, phase):
    rng = random.Random(3109 * row["seed"])
    q = rng.uniform(.71, .73)
    first_noise, second_noise = rng.uniform(-.055, .055), rng.uniform(-.055, .055)
    frames = FRAMES if phase == "confirmatory" else FRAMES[:1]
    grid = {(t["family"], t["contrast"], t["kind"]): t for t in row["trials"]}
    require(len(grid) == len(row["trials"]) == 4 * len(frames), "trial grid")
    require(close(row["initial"], .019), "first bill")
    for price, cost in PRICES.items():
        require(close(row["extra"][price], cost) and close(row["waste"][price], cost), "second bill")
    for family in frames:
        contrasts = (rng.uniform(.045, .065), rng.uniform(.075, .095)) if family == "intermediate" else (.04, .10)
        for i, contrast in enumerate(contrasts):
            passive = q*q
            first = round(passive*(1-contrast) + first_noise, 12)
            bit = int(first < .93*passive)
            for kind, ratio in (("wide", .75), ("near", .9)):
                require((family, i, kind) in grid, "missing case")
                case = grid[family, i, kind]
                original = contrast / (1-ratio)
                other = contrast / (.1 if kind == "wide" else .25)
                late = other if family == "exchanged" else original
                expected = dict(s=q*ratio, w=q/ratio, passive=passive, bypass=original,
                                second_bypass=late, first=first,
                                blank=round(passive*(1-late) + second_noise, 12))
                require(all(close(case[k], v) for k, v in expected.items()), "invalid chamber")
                receipt = case["receipt"]
                require(len(receipt) == 2 and finite(receipt[bit]) and receipt[bit] > 1e-6
                        and receipt[1-bit] == 0, "missing or wrong bit")
            a, b = grid[family, i, "wide"], grid[family, i, "near"]
            require(all(a[k] == b[k] for k in ("first", "passive", "receipt")), "first-read leakage")
    require(set(row["outcomes"]) == {"wide", "near"}, "outcome grid")
    for group in row["outcomes"].values():
        require(set(group) == {"skip", *PRICES}, "missing price branch")
        for branch in group.values():
            require(set(branch) == set(OPTIONS), "repair grid")
            for out in branch.values():
                require(all(finite(out[g]) and out[g] >= 0 for g in GOALS), "bad native norm")
                require(set(out["hashes"]) == KEYS and all(re.fullmatch("[a-f0-9]{64}", x)
                        for x in out["hashes"].values()), "hash grid")
        require(all(group["skip"]["abstain"][g] > 1e-9 for g in GOALS), "invalid baseline")


def inputs(case):
    bit = str(int(case["receipt"][1] > 0))
    level = "low" if case["blank"] >= .37 else "middle" if case["blank"] >= .15 else "high"
    return bit, level


def loss(out, price, action, goal):
    return out[price][action][goal] / out["skip"]["abstain"][goal]


def fit_cell(samples, price, goal):
    def best(rows, branch):
        require(bool(rows), "empty fit cell")
        return min(OPTIONS, key=lambda a: mean(loss(out, branch, a, goal) for _, out in rows))

    skip, blind = best(samples, "skip"), best(samples, price)
    read = {key: best([(k, o) for k, o in samples if k == key], price)
            for key in ("low", "middle", "high")}
    before = mean(loss(o, "skip", skip, goal) for _, o in samples)
    paid = mean(loss(o, price, blind, goal) for _, o in samples)
    informed = mean(loss(o, price, read[k], goal) for k, o in samples)
    return dict(skip=skip, blind=blind, read=read, buy=informed < min(before, paid),
                skip_error=before, blind_error=paid, read_error=informed)


def fit(rows):
    require([r["seed"] for r in rows] == list(SEEDS["engineering"]), "fit must use engineering only")
    cells = defaultdict(list)
    for row in rows:
        reconstruct(row, "engineering")
        for case in row["trials"]:
            bit, level = inputs(case)
            for key in (bit, "all"):
                cells[key].append((level, row["outcomes"][case["kind"]]))
    require(set(cells) == {"0", "1", "all"}, "incomplete bit support")
    return {p: {g: {k: fit_cell(v, p, g) for k, v in cells.items()} for g in GOALS} for p in PRICES}


def choices(case, price, goal, table):
    cells = table[price][goal]
    bit, level = inputs(case)
    results = {}
    for arm in ARMS:
        if arm == "simple":
            buy = goal == "resource" and price == "low"
            results[arm] = [buy, "world" if buy and level == "high" else "sensor"]
            continue
        key = {"inverted": str(1-int(bit)), "no_memory": "all", "blank_only": "all"}.get(arm, bit)
        cell = cells[key]
        buy = {"never": False, "always": True, "blank_only": True,
               "goal_only": cells["all"]["buy"]}.get(arm, cell["buy"])
        action = cell["skip"]
        if buy:
            action = cell["blind"] if arm == "sham" else cell["read"][level]
        results[arm] = [buy, action]
    return results


def evaluate(rows, replays, phase, table):
    seeds = SEEDS[phase]
    require([r["seed"] for r in rows] == list(seeds), "seed grid")
    require([r["seed"] for r in replays] == [seeds[0], seeds[-1]], "replay grid")
    if phase == "engineering":
        require(fit(rows) == table, "training mismatch")
    frames = FRAMES if phase == "confirmatory" else FRAMES[:1]
    groups = defaultdict(list)
    for row in rows:
        reconstruct(row, phase)
        for case in row["trials"]:
            if phase == "confirmatory":
                require(set(case["choices"]) == set(PRICES), "missing price")
            for price in PRICES:
                if phase == "confirmatory":
                    require(set(case["choices"][price]) == set(GOALS), "missing goal")
                for goal in GOALS:
                    expected = choices(case, price, goal, table)
                    if phase == "confirmatory":
                        saved = case["choices"][price][goal]
                        require(saved == expected and all(type(v[0]) is bool for v in saved.values()), "policy")
                    for arm, (buy, action) in expected.items():
                        value = loss(row["outcomes"][case["kind"]], price if buy else "skip", action, goal)
                        groups[case["family"], arm].append((row["seed"], price, goal, buy, value))

    def summarize(records):
        return dict(error=mean(v for *_, v in records), purchases=sum(b for *_, b, _ in records),
                    extra=mean(PRICES[p] if b else 0. for _, p, _, b, _ in records),
                    by_price_goal={p+"_"+g: mean(v for _, x, y, _, v in records if (x, y) == (p, g))
                                   for p in PRICES for g in GOALS})

    summary = {f: {a: summarize(groups[f, a]) for a in ARMS} for f in frames}
    main = [f for f in frames if f != "exchanged"]
    pooled = {a: summarize([item for f in main for item in groups[f, a]]) for a in ARMS}
    by_seed = {str(s): {a: mean(v for f in main for k, *_, v in groups[f, a] if k == s)
                        for a in ARMS} for s in seeds}
    wins = sum(r["selective"] < r["never"] for r in by_seed.values())
    active = pooled["selective"]
    # Record validation above rejects mismatched twins rather than scoring them.
    gates = dict(replay=replays == [rows[0], rows[-1]],
                 paid_control=all(groups[f, "selective"][i][:4] == item[:4] for f in frames
                                  for i, item in enumerate(groups[f, "sham"])))
    if phase == "confirmatory":
        gates.update(
            added_value=active["error"] <= .99*pooled["never"]["error"] and wins > len(seeds)/2,
            information=active["error"] <= .99*pooled["sham"]["error"],
            selective=0 < active["purchases"] <= pooled["always"]["purchases"]/2
                      and active["error"] <= pooled["always"]["error"],
            transfer=summary["intermediate"]["selective"]["error"] < summary["intermediate"]["never"]["error"],
        )
    verdict = "PASS" if all(gates.values()) else "NEGATIVE_OR_INCOMPLETE"
    return dict(phase=phase, verdict=verdict if phase == "confirmatory" else "ENGINEERING_ONLY",
                table=table, gates=gates, pooled=pooled, by_seed=by_seed, summary=summary, wins=wins)
