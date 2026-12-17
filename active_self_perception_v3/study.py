"""One bounded mixed pulse, a transported receipt, and two late repair objectives."""
from __future__ import annotations

import random

import torch

from active_self_perception_v1 import study as carrier
from lab import aci_null_bridge as bridge

PHASES = {"engineering": range(29000, 29008), "confirmatory": range(29100, 29132)}
FLAGS = carrier.FLAGS
FRAMES = ("clear", "blocked", "biased", "partial", "biased_block", "overrun")
ARMS = ("root", "unguarded", "balanced", "constant", "erased", "inverted")
ACTIONS = ("sensor", "world", "abstain")
PRICE = .019


def challenges(seed, phase):
    rng = random.Random(1327 * seed)
    wide = rng.uniform(.5, .57), rng.uniform(.93, 1.)
    near = rng.uniform(.62, .73), rng.uniform(.76, .84)
    tie = rng.uniform(.5, 1.)
    for label, (low, high) in (("wide", wide), ("near", near), ("tie", (tie, tie))):
        error = rng.uniform(-.055, .055)
        bias = rng.choice((-.02, .02))
        leak = rng.uniform(.15, .85)
        for frame in FRAMES[:3] if phase == "engineering" else FRAMES:
            path = {"clear": 1., "blocked": 0., "biased": 1., "partial": leak,
                    "biased_block": 0., "overrun": 0.}[frame]
            offset = {"biased": bias, "biased_block": bias, "overrun": 4*bias}.get(frame, 0.)
            passive = min(1., low*high + offset)
            for side in ("low_sensor", "low_world") if label != "tie" else ("equal",):
                s, w = (high, low) if side == "low_world" else (low, high)
                yield dict(label=label, side=side, frame=frame, s=s, w=w, passive=passive,
                           bypass=path, error=error)


def observe(case, arm):
    if arm not in ARMS:
        raise ValueError("Unregistered policy")
    q = case["passive"]
    h = .75 if arm == "constant" else bridge.setting(q, "balanced" if arm == "balanced" else "dominant")
    response = bridge.response(case["s"], case["w"], case["bypass"], h, 1., case["error"])
    estimate = bridge.decision(q, 1., response, 0. if arm == "unguarded" else .02)
    return dict(setting=h, reading=response, estimate=estimate)


def repair(current, step, s, w, action):
    """One standard intervention restores half the missing gain on the chosen stage."""
    if action not in ACTIONS:
        raise ValueError("Unknown repair")
    sensor = (1 + s)/2 if action == "sensor" else s
    world = (1 + w)/2 if action == "world" else w
    intra = current["intra"].clone()
    intra[2] *= sensor
    out = step({**current, "intra": intra}, carrier.START + carrier.DELAY + 1, world)
    return sensor * world, step(out, carrier.START + carrier.DELAY + 2)


def commit_actions(table, symbol, inverted):
    return {goal: dict(weakest=symbol, task_only=mapping["all"], task_receipt=mapping[symbol],
                       one_bit=mapping["yes" if symbol == "sensor" else "no"],
                       erased=mapping["abstain"], inverted=mapping[inverted])
            for goal, mapping in table.items()}


@torch.no_grad()
def run_seed(seed, phase, table=None):
    if seed not in PHASES[phase]:
        raise ValueError("Seed outside phase")
    if (phase == "engineering") != (table is None):
        raise ValueError("Use the sealed table only during confirmation")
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
    for t in range(1, carrier.START + 1):
        state = step(state, t)
    site = divmod(int(state["intra"][:2].sum(0).argmax()), body.GRID_N)
    paid = carrier.charge(state, site, PRICE)
    trials = []
    groups = {}
    for case in challenges(seed, phase):
        case["arms"] = {}
        for arm in ARMS:
            reading = observe(case, arm)
            case["arms"][arm] = reading
            groups.setdefault(carrier.SYMBOLS.index(reading["estimate"]), []).append((arm, reading))
        trials.append(case)
    current, bank = carrier.carry(paid, site, step, list(groups))
    for channels, recipients in zip(bank, groups.values(), strict=True):
        strength = (channels * current["intra"][:2].sum(0)).sum((1, 2))
        for arm, reading in recipients:
            signal = strength
            if arm == "inverted":
                signal = signal[[0, 2, 1, 3, 4]]
            elif arm == "erased":
                signal = torch.zeros_like(signal)
            reading["receipt"] = signal.tolist()
            reading["decoded"] = carrier.SYMBOLS[int(signal.argmax())] if float(signal.max()) > 1e-6 else "abstain"

    if table is not None:
        for case in trials:
            arms = case["arms"]
            case["commitments"] = commit_actions(table, arms["root"]["decoded"], arms["inverted"]["decoded"])

    # Branch only after every decision is committed.
    _, target = repair(current, step, 1., 1., "abstain")
    outcomes = {}
    for case in trials:
        key = case["label"] + ":" + case["side"]
        if key in outcomes:
            continue
        outcomes[key] = {}
        for action in ACTIONS:
            product, out = repair(current, step, case["s"], case["w"], action)
            outcomes[key][action] = dict(
                product=product,
                motor=float(torch.stack([out[k]-target[k] for k in ("px", "py")]).norm()),
                resource=float((out["S"]-target["S"]).norm()), hashes=body.state_tensor_sha256(out))
    return dict(seed=seed, debit=float((state["S"] - paid["S"]).sum()),
                waste=float((paid["W"] - state["W"]).sum()), trials=trials, outcomes=outcomes)
