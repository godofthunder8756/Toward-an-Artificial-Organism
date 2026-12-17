"""Standard-library reference for the diagnostic law, decisions and paired gates."""
from collections import Counter
import math
import random
import re

SEEDS = {"engineering": range(28600, 28604), "confirmatory": range(28700, 28732)}
ARMS = ("active", "passive", "cheapest", "one_bit", "bit_plus_context",
        "normalized_lms", "erased", "inverted", "oracle")
SYMBOLS = ("none", "sensor", "world", "both", "abstain")
KEYS = {"S", "T", "M_init", "M_new", "V", "H", "W", "px", "py", "intra"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def finite(x):
    return type(x) in (int, float) and math.isfinite(x)


def close(a, b):
    return finite(a) and abs(a-b) < 1e-12


def reference(seed, family, fault, arm, available):
    rng = random.Random(seed * 1901)
    taps = [1., 0., 0., 0.]
    if family == "blocked":
        taps[0] = 0.
    if family == "mixed":
        taps = [rng.uniform(.4, .95), rng.uniform(.2, .38), .1, 0.]
    rng.shuffle(taps)
    noise = [rng.uniform(-.055, .055) for _ in range(4)]
    passive = {"none": 1., "both": .36, "sensor": .6, "world": .6}[fault]
    ambiguous = fault in ("sensor", "world")
    hypotheses = ({"sensor": [.6]*4, "world": [.6 + .4*x for x in taps]}
                  if ambiguous else {fault: [passive + (.24*x if fault == "both" else 0) for x in taps]})
    port = None
    if ambiguous and arm not in ("passive", "oracle"):
        port = next((i for i, x in enumerate(taps)
                     if available >= .003 + .004*(i+1) and (arm == "cheapest" or .4*x > .11)), None)
    obs = None
    estimate = fault if not ambiguous or arm == "oracle" else "abstain"
    if port is not None:
        actual = taps[(port + int(family == "rerouted")) % 4]
        obs = .6 + (.4*actual if fault == "world" else 0) + noise[port]
        if arm in ("one_bit", "bit_plus_context", "normalized_lms"):
            estimate = "world" if obs >= .6 + .2*taps[port] else "sensor"
        else:
            possible = [f for f in ("sensor", "world") if abs(obs - hypotheses[f][port]) <= .055 + 1e-12]
            estimate = possible[0] if len(possible) == 1 else "abstain"
    code = SYMBOLS.index(estimate)
    action = estimate
    if arm in ("one_bit", "bit_plus_context"):
        code = int(estimate in ("world", "both"))
        if arm == "one_bit":
            action = ("sensor", "world")[code]
    elif arm == "erased":
        code, action = None, "abstain"
    elif arm == "inverted" and estimate in ("sensor", "world"):
        code = 3 - code
        action = SYMBOLS[code]
    return passive, hypotheses, port, obs, estimate, code, action


def validate_trial(row, seed, available):
    family, fault, arm = row["family"], row["fault"], row["arm"]
    passive, predictions, port, obs, estimate, code, action = reference(seed, family, fault, arm, available)
    require(close(row["passive"], passive) and row["estimate"] == estimate, "bad attribution")
    require(set(row["hypotheses"]) == set(predictions), "incomplete alternatives")
    for name, expected in predictions.items():
        require(all(close(a, b) for a, b in zip(row["hypotheses"][name], expected, strict=True)), "forecast")
    require(type(row["port"]) is type(port) and row["port"] == port, "wrong experiment")
    require(close(row["price"], .003 + (0 if port is None else .004*(port+1)))
            and row["price"] <= available, "budget")
    require(row["reading"] is None if obs is None else close(row["reading"], obs), "response")
    slots = row["receipt"]
    require(len(slots) == (2 if arm in ("one_bit", "bit_plus_context") else 5), "address count")
    require(all(finite(v) and (v > 1e-6 if i == code else v == 0) for i, v in enumerate(slots)), "receipt")
    require(row["action"] == action, "wrong delayed decision")
    for measurement in (row["baseline"], row["outcome"]):
        require(all(finite(measurement[k]) and measurement[k] >= 0 for k in ("resource", "motor")), "norm")
        hashes = measurement["hashes"]
        require(set(hashes) == KEYS and all(re.fullmatch("[0-9a-f]{64}", h) for h in hashes.values()), "hash")
    if action in ("none", "abstain"):
        require(row["baseline"] == row["outcome"], "inactive correction changed state")


def evaluate(rows, replays, phase):
    seeds = SEEDS[phase]
    families = ("direct", "blocked") if phase == "engineering" else ("direct", "blocked", "mixed", "rerouted")
    grid = {(f, s, a) for f in families for s in SYMBOLS[:4] for a in ARMS}
    require([r["seed"] for r in rows] == list(seeds), "seed grid")
    require([r["seed"] for r in replays] == [seeds[0], seeds[-1]], "replay grid")
    pairs = {f: Counter({a: 0 for a in ARMS}) for f in families}
    totals = {f: Counter({a: 0 for a in ARMS}) for f in families}
    probe_costs = {f: [] for f in families}
    abstentions = restore = blocked = redirected = 0
    resolvable = [f for f in families if f in ("direct", "mixed")]
    for record in rows:
        seed = record["seed"]
        require(finite(record["available"]) and record["available"] >= .019, "insufficient supply")
        trials = {(t["family"], t["fault"], t["arm"]): t for t in record["trials"]}
        require(set(trials) == grid and len(trials) == len(record["trials"]), "trial grid")
        for t in trials.values():
            validate_trial(t, seed, record["available"])
            totals[t["family"]][t["arm"]] += int(t["action"] == t["fault"])
        for f in families:
            for arm in ARMS:
                a, b = [trials[f, cause, arm] for cause in ("sensor", "world")]
                require(all(a[k] == b[k] for k in ("passive", "hypotheses", "port", "price")), "passive leak")
                pairs[f][arm] += int(a["action"] == "sensor" and b["action"] == "world")
            sensor, world = [trials[f, cause, "active"] for cause in ("sensor", "world")]
            probe_costs[f].append(sensor["price"])
            if f == "blocked":
                abstentions += int(all(t["action"] == "abstain" and t["port"] is None for t in (sensor, world)))
            if f == "rerouted":
                redirected += int(all(t["action"] in (t["fault"], "abstain") for t in (sensor, world)))
            if f in resolvable:
                ok = True
                for t in (sensor, world):
                    cause = t["fault"]
                    cut, inv = trials[f, cause, "erased"], trials[f, cause, "inverted"]
                    require(t["baseline"] == cut["baseline"] == inv["baseline"], "unmatched state")
                    ok &= all(t["baseline"][k] > 1e-8 and t["outcome"][k] < 1e-12
                              for k in ("motor", "resource"))
                    ok &= inv["outcome"]["motor"] > 1e-8 and cut["outcome"] == t["baseline"]
                restore += int(ok)
                blocked += int(trials[f, "none", "active"]["port"] is None
                               and trials[f, "both", "active"]["port"] is None)
    n = len(rows)
    gates = {
        "identifiable_pairs": all(pairs[f]["active"] >= .9*n and pairs[f]["passive"] == 0
                                  for f in resolvable),
        "selective_test": abstentions == n and blocked == n*len(resolvable),
        "delayed_repair": restore >= .9*n*len(resolvable),
        "exact_replays": replays == [rows[0], rows[-1]],
    }
    if phase == "confirmatory":
        gates["unannounced_rerouting"] = redirected >= .9*n
    verdict = "PASS" if all(gates.values()) else "NEGATIVE_OR_INCOMPLETE"
    return dict(phase=phase, verdict=verdict if phase == "confirmatory" else "ENGINEERING_ONLY",
                gates=gates, trials=len(grid)*n, pairs=pairs, exact_actions=totals,
                mean_single_cost={f: sum(v)/n for f, v in probe_costs.items()},
                restored_pairs=restore, blocked_abstention_pairs=abstentions,
                safe_rerouted_pairs=redirected if phase == "confirmatory" else None)
