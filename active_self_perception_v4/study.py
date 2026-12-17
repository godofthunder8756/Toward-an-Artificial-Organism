"""Can the cost of a second reading be justified by a late repair objective?"""
from __future__ import annotations

import random
import torch

from active_self_perception_v3 import study as previous

carrier = previous.carrier
FLAGS = previous.FLAGS
PHASES = {"engineering": range(29200, 29208), "confirmatory": range(29300, 29332)}
FAMILIES = ("stable", "intermediate", "exchanged")
GOALS = ("motor", "resource")
ARMS = ("selective", "never", "always", "goal_only", "blank_only", "no_memory",
        "inverted", "sham", "simple")
PRICES = {"low": .004, "high": .016}


def chamber(seed, phase):
    rng = random.Random(3109 * seed)
    q = rng.uniform(.71, .73)
    noise = [rng.uniform(-.055, .055) for _ in range(2)]
    for family in FAMILIES[:1] if phase == "engineering" else FAMILIES:
        contrasts = (.04, .10) if family != "intermediate" else (rng.uniform(.045, .065), rng.uniform(.075, .095))
        for i, contrast in enumerate(contrasts):
            for kind, k in (("wide", .75), ("near", .90)):
                s, w = q*k, q/k
                r = contrast/(1-k)
                second = contrast/(.10 if kind == "wide" else .25) if family == "exchanged" else r
                # Quantization prevents floating-point differences revealing which twin acted.
                first = round(previous.bridge.response(s, w, r, q, 1., noise[0]), 12)
                blank = round(previous.bridge.response(s, w, second, 0., 1., noise[1]), 12)
                yield dict(family=family, contrast=i, kind=kind, s=s, w=w, passive=q*q,
                           bypass=r, second_bypass=second, first=first, blank=blank)


def bin_reading(value):
    return "high" if value < .15 else "middle" if value < .37 else "low"


def request(table, price, goal, bit, arm):
    if arm == "never":
        return False
    if arm == "always" or arm == "blank_only":
        return True
    if arm == "simple":
        return goal == "resource" and price == "low"
    key = "all" if arm in ("goal_only", "no_memory") else bit
    return table[price][goal][key]["buy"]


def choose(table, goal, bit, arm, reading):
    if arm == "simple":
        return "world" if reading is not None and reading < .15 else "sensor"
    policy = table[goal][bit]
    if arm == "sham" and reading is not None:
        raise ValueError("Sham cannot read the signal")
    if reading is None:
        return policy["skip"]
    return policy["read"][bin_reading(reading)]


def commit(table, price, bit, blank):
    if bit not in ("0", "1"):
        raise ValueError("Expected a transported bit")
    result = {}
    for goal in GOALS:
        actions = {}
        for arm in ARMS:
            key = bit
            if arm == "inverted":
                key = str(1 - int(bit))
            elif arm in ("blank_only", "no_memory"):
                key = "all"
            buy = request(table, price, goal, key, arm)
            # Only a committed purchase exposes the reading. A sham pays but never sees it.
            observation = blank if buy and arm != "sham" else None
            if arm == "sham" and buy:
                action = table[price][goal][key]["blind"]
            else:
                action = choose(table[price], goal, key, arm, observation)
            actions[arm] = [buy, action]
        result[goal] = actions
    return result


@torch.no_grad()
def run_seed(seed, phase, table=None):
    if seed not in PHASES[phase] or (phase == "engineering") != (table is None):
        raise ValueError("Unexpected study phase, seed or lookup table")
    torch.set_num_threads(1)
    body = carrier.body
    meta = body.family_metadata("F1_bait_trap_corrupt", seed)
    xs, ys, dx = body.grid_xy()
    args = dict(mode="full_predictive", k_rim=body.make_gaussian_kernel(dx),
                k_disk=body.make_disk_kernel(2.2, dx), xs=xs, ys=ys)

    def step(st, t, supply=1.):
        env = body.ecology_env(meta, t)
        env["s_amp"] *= supply
        return body.step_organism(st, env=env, t=t, **args)

    state = body.make_initial_state()
    for t in range(1, carrier.START+1):
        state = step(state, t)
    site = divmod(int(state["intra"][:2].sum(0).argmax()), body.GRID_N)
    paid = carrier.charge(state, site, previous.PRICE)
    trials = list(chamber(seed, phase))
    groups = {}
    for case in trials:
        bit = int(case["passive"] - case["first"] > .07 * case["passive"])
        groups.setdefault(bit, []).append(case)
    current, bank = carrier.carry(paid, site, step, list(groups))
    late_site = divmod(int(current["intra"][:2].sum(0).argmax()), body.GRID_N)
    bought = {price: carrier.charge(current, late_site, cost) for price, cost in PRICES.items()}
    for channels, cases in zip(bank, groups.values(), strict=True):
        read = (channels[:2] * current["intra"][:2].sum(0)).sum((1, 2))
        if float(read.max()) <= 1e-6:
            raise ValueError("Missing first measurement")
        for case in cases:
            case["receipt"] = read.tolist()
            if table is not None:
                case["choices"] = {p: commit(table, p, str(int(read.argmax())), case["blank"])
                                   for p in PRICES}

    # One common, intact, no-extra-debit target. Purchases cannot hide their cost.
    _, reference = previous.repair(current, step, 1., 1., "abstain")
    outcomes = {}
    for trial in trials:
        if trial["kind"] in outcomes:
            continue
        branches = {}
        for label, parent in {"skip": current, **bought}.items():
            branches[label] = {}
            for action in previous.ACTIONS:
                _, out = previous.repair(parent, step, trial["s"], trial["w"], action)
                branches[label][action] = dict(
                    motor=float(torch.stack([out[k]-reference[k] for k in ("px", "py")]).norm()),
                    resource=float((out["S"]-reference["S"]).norm()), hashes=body.state_tensor_sha256(out))
        outcomes[trial["kind"]] = branches
    return dict(seed=seed, initial=float((state["S"]-paid["S"]).sum()),
                extra={p: float((current["S"]-st["S"]).sum()) for p, st in bought.items()},
                waste={p: float((st["W"]-current["W"]).sum()) for p, st in bought.items()},
                trials=trials, outcomes=outcomes)
