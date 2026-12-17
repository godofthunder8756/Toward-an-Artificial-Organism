"""Independent scalar reconstruction, including the geometry of the two response lines."""
from collections import Counter
import random
import re

from active_self_perception_v1.evaluate import KEYS, SYMBOLS, close, finite, require

ARMS = ("paired", "nominal", "split_two", "scan_only", "signed", "parallel",
        "paired_fixed", "reverse_order", "erased", "inverted")
FAMILIES = ("direct", "rotated", "blocked", "distant", "switch", "leak", "interleaved")
SEEDS = {"engineering": range(28800, 28804), "confirmatory": range(28900, 28932)}


def intersects(p, n, a, b, gain):
    """Does the response segment intersect a noise box? Test endpoints and edge crossings."""
    x, y = a * .6, b * .6
    dx, dy = a * (gain - .6), -b * (gain + .6)
    candidates = [0., 1.]
    for center, start, slope in ((p, x, dx), (n, y, dy)):
        if slope:
            candidates.extend((center - start + e) / slope for e in (-.055, .055))
    return any(-1e-12 <= r <= 1 + 1e-12
               and max(abs(x + r*dx - p), abs(y + r*dy - n)) <= .055 + 1e-12 for r in candidates)


def reference(seed, row):
    family, arm = row["family"], row["arm"]
    rng = random.Random(seed * 9137)
    origin = rng.randrange(4)
    require(row["nominal"] == origin, "nominal port")
    remote = rng.choice((2, 3))
    position = (origin - {"rotated": 1, "distant": remote, "leak": remote}.get(family, 0)) % 4
    signal = .6 if row["fault"] == "sensor" else 1.
    pulses = row["pulses"]
    require(1 <= len(pulses) <= 6 and sum(x[2] for x in pulses) <= 1 + 1e-12, "pulse budget")
    for i, (address, sign, amount, value) in enumerate(pulses):
        require(type(address) is int and 0 <= address < 4 and type(sign) is int and sign in (-1, 1)
                and finite(amount) and amount > 0, "pulse format")
        tap = 0.
        connected = (position + (1 if family == "switch" and i else 0)) % 4
        if address == connected and family != "blocked":
            tap = {"leak": .75, "interleaved": 0. if i == 1 else .75}.get(family, 1.)
        expected = amount * (.6 + tap * (sign*signal - .6)) + rng.uniform(-.055, .055)
        require(close(value, expected), "unreproducible response")

    def single(response, scale):
        possible = [name for name, gain in (("world", 1.), ("sensor", .6))
                    if abs(response - scale * gain) <= .055 + 1e-12]
        return possible[0] if len(possible) == 1 else "abstain"

    commands = [x[:3] for x in pulses]
    if arm == "nominal":
        require(commands == [[origin, 1, 1.]], "nominal policy")
        return single(pulses[0][3], 1.)
    if arm in ("parallel", "split_two"):
        size = 4 if arm == "parallel" else 2
        require(commands == [[(origin-j) % 4, -1 if size == 4 else 1, 1/size]
                             for j in range(size)], "split policy")
        readings = [x[3] for x in pulses]
        if size == 4:
            return single(-min(readings), .25)
        return "sensor" if sum(readings) < .7 else "world"
    address, consumed = origin, 0
    if arm != "paired_fixed":
        for j in range(4):
            address = (origin-j) % 4
            require(j < len(pulses) and commands[j] == [address, -1, .125], "scan order")
            if pulses[j][3] < 0:
                consumed = j + 1
                break
        else:
            require(len(pulses) == 4, "excess pulse")
            return "abstain"
    energy = (8-consumed)/8
    if arm in ("signed", "scan_only"):
        sign = -1 if arm == "signed" else 1
        require(commands[consumed:] == [[address, sign, energy]], "single test")
        return single(sign * pulses[-1][3], energy)
    a, b = 2*energy/3, energy/3
    require(len(pulses) == consumed+2, "paired count")
    pos, neg = (pulses[-1], pulses[-2]) if arm == "reverse_order" else pulses[-2:]
    require(pos[:2] == [address, 1] and neg[:2] == [address, -1]
            and close(pos[2], a) and close(neg[2], b), "paired test")
    possible = [name for name, gain in (("world", 1.), ("sensor", .6))
                if intersects(pos[3], neg[3], a, b, gain)]
    return possible[0] if len(possible) == 1 else "abstain"


def evaluate(rows, replays, phase):
    seeds = SEEDS[phase]
    families = FAMILIES if phase == "confirmatory" else FAMILIES[:3]
    keys = {(f, a, c) for f in families for a in ARMS for c in ("sensor", "world")}
    require([r["seed"] for r in rows] == list(seeds), "seed grid")
    require([r["seed"] for r in replays] == [seeds[0], seeds[-1]], "replay grid")
    metrics = {f: {a: Counter(pairs=0, wrong=0, abstain=0, correct=0, readings=0)
                   for a in ARMS} for f in families}
    restored = 0
    for record in rows:
        require(close(record["debit"], .019) and close(record["waste"], .019), "charge")
        grid = {(r["family"], r["arm"], r["fault"]): r for r in record["trials"]}
        require(set(grid) == keys and len(grid) == len(record["trials"]), "trial grid")
        for (family, arm, cause), row in grid.items():
            estimate = reference(record["seed"], row)
            require(estimate == row["estimate"], "estimate")
            action = estimate
            if arm == "erased":
                action = "abstain"
            elif arm == "inverted":
                action = {"sensor": "world", "world": "sensor"}.get(estimate, estimate)
            require(action == row["action"], "delayed decision")
            slot = -1 if arm == "erased" else SYMBOLS.index(action)
            require(len(row["receipt"]) == 5 and all(finite(x) and (x > 1e-6 if i == slot else x == 0)
                    for i, x in enumerate(row["receipt"])), "receipt")
            for item in (row["baseline"], row["outcome"]):
                require(all(finite(item[k]) and item[k] >= 0 for k in ("motor", "resource")), "error norm")
                require(set(item["hashes"]) == KEYS and all(re.fullmatch("[a-f0-9]{64}", v)
                        for v in item["hashes"].values()), "hash grid")
            require(row["baseline"] == grid[family, "paired", cause]["baseline"], "unmatched control")
            metric = metrics[family][arm]
            metric["readings"] += len(row["pulses"])
            if action == "abstain":
                require(row["outcome"] == row["baseline"], "abstention")
                metric["abstain"] += 1
            elif action == cause:
                metric["correct"] += 1
                if arm == "paired" and all(row["baseline"][k] > 1e-8 and row["outcome"][k] < 1e-12
                                            for k in ("motor", "resource")):
                    inv = grid[family, "inverted", cause]
                    if inv["outcome"]["motor"] > 1e-8 and grid[family, "erased", cause]["action"] == "abstain":
                        restored += 1
            else:
                metric["wrong"] += 1
        for f in families:
            for arm in ARMS:
                metrics[f][arm]["pairs"] += int(all(grid[f, arm, c]["action"] == c for c in ("sensor", "world")))
    n = len(rows)
    stable = [f for f in families if f != "interleaved"]
    gates = dict(
        reliable_paths=all(metrics[f]["paired"]["pairs"] >= .75*n for f in ("direct", "rotated")),
        no_wrong_stable=all(metrics[f]["paired"]["wrong"] == 0 for f in stable),
        blocked=metrics["blocked"]["paired"]["abstain"] == 2*n,
        transfer=restored == sum(m["paired"]["correct"] for m in metrics.values()) and restored > 0,
        replays=[rows[0], rows[-1]] == replays,
    )
    if phase == "confirmatory":
        gates.update(distant_and_leak=all(metrics[f]["paired"]["correct"] >= n for f in ("distant", "leak")),
                     switched=metrics["switch"]["paired"]["abstain"] == 2*n,
                     within_pair_stability=metrics["interleaved"]["paired"]["wrong"] == 0)
    verdict = "PASS" if all(gates.values()) else "NEGATIVE_OR_INCOMPLETE"
    return dict(phase=phase, trials=n*len(keys), gates=gates, restored=restored, metrics=metrics,
                verdict=verdict if phase == "confirmatory" else "ENGINEERING_ONLY")
