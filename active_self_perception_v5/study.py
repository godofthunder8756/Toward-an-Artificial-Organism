"""Choose a measurement before the goal, then act on its transported bit."""
from __future__ import annotations

from math import sqrt
import random

import torch

from active_self_perception_v3 import study as native

carrier = native.carrier
FLAGS = native.FLAGS
PHASES = {"engineering": range(29400, 29416), "confirmatory": range(29500, 29532)}
FRAMES = ("aliased", "matched", "continuous", "reversed", "blocked")
SETTINGS = ("root", "boundary", "wide_null", "near_null", "full", "blank")
ARMS = ("selected", "goal_only", *SETTINGS, "inverted", "constant_bit")
GOALS = ("motor", "resource")


def chamber(seed, phase):
    rng = random.Random(seed * 7907)
    q = rng.uniform(.71, .73)
    noise = [rng.uniform(-.055, .055) for _ in range(2)]
    for frame in FRAMES[:2] if phase == "engineering" else FRAMES:
        ratios = (.75, .90)
        if frame == "continuous":
            ratios = rng.uniform(.74, .79), rng.uniform(.86, .94)
        for index, contrast in enumerate((.04, .10)):
            if frame == "continuous":
                shared = rng.uniform(.1, 1.)
            elif frame == "matched":
                shared = (.25, .85)[index]
            else:
                shared = 0.
            for j, k in enumerate(ratios):
                if frame in ("aliased", "reversed"):
                    bypass = contrast / (1 - ratios[1-j if frame == "reversed" else j])
                else:
                    bypass = shared
                yield dict(frame=frame, index=index, kind=("wide", "near")[j], s=q*k, w=q/k,
                           bypass=min(bypass, 1.), passive=q*q, error=noise[index])


def instrument(passive, setting):
    q = sqrt(passive)
    return {"root": q, "boundary": q/.825, "wide_null": q/.75,
            "near_null": q/.90, "full": 1., "blank": 0.}[setting]


def transmit(case, setting):
    h = instrument(case["passive"], setting)
    return round(native.bridge.response(case["s"], case["w"], case["bypass"], h, 1., case["error"]), 12)


def encode(passive, reading, threshold):
    return int(reading - passive > threshold)


def plan(arm, table):
    return table["selected" if arm in ("goal_only", "inverted", "constant_bit") else arm]


def choose(arm, table, bit):
    if arm == "goal_only":
        return table["goal_only"].copy()
    if arm == "inverted":
        bit = 1-bit
    if arm == "constant_bit":
        bit = 0
    return {g: plan(arm, table)["actions"][g][bit] for g in GOALS}


@torch.no_grad()
def run_seed(seed, phase, table=None):
    if seed not in PHASES[phase] or (table is None) != (phase == "engineering"):
        raise ValueError("Wrong phase, seed or controller")
    torch.set_num_threads(1)
    body = carrier.body
    meta = body.family_metadata("F1_bait_trap_corrupt", seed)
    xs, ys, dx = body.grid_xy()
    kwargs = dict(k_rim=body.make_gaussian_kernel(dx), k_disk=body.make_disk_kernel(2.2, dx),
                  xs=xs, ys=ys, mode="full_predictive")

    def step(st, t, supply=1.):
        env = body.ecology_env(meta, t)
        env["s_amp"] *= supply
        return body.step_organism(st, env=env, t=t, **kwargs)

    parent = body.make_initial_state()
    for t in range(1, carrier.START+1):
        parent = step(parent, t)
    site = divmod(int(parent["intra"][:2].sum(0).argmax()), body.GRID_N)
    paid = carrier.charge(parent, site, native.PRICE)
    trials = list(chamber(seed, phase))
    groups = {0: [], 1: []}
    for case in trials:
        if table is None:
            # Counterfactual calibration sweeps are not available to the deployed rule.
            case["calibration"] = {name: transmit(case, name) for name in SETTINGS}
            continue
        case["arms"] = {}
        for arm in ARMS:
            policy = plan(arm, table)
            reading = transmit(case, policy["setting"])
            bit = encode(case["passive"], reading, policy["threshold"])
            obs = dict(reading=reading)
            case["arms"][arm] = obs
            groups[bit].append((arm, obs))

    # Only two possible deposits; the paid native trajectory is independent of address.
    current, bank = carrier.carry(paid, site, step, list(groups))
    signals = []
    for channels, events in zip(bank, groups.values(), strict=True):
        signal = (channels[:2] * current["intra"][:2].sum(0)).sum((1, 2))
        if float(signal.max()) <= 1e-6:
            raise ValueError("No transported signal")
        signals.append(signal.tolist())
        for arm, obs in events:
            bit = int(signal.argmax())
            obs.update(receipt=signal.tolist(), choices=choose(arm, table, bit))

    _, target = native.repair(current, step, 1., 1., "abstain")
    outcomes = {}
    for case in trials:
        key = case["frame"] + ":" + case["kind"]
        if key in outcomes:
            continue
        outcomes[key] = {}
        for action in native.ACTIONS:
            _, out = native.repair(current, step, case["s"], case["w"], action)
            outcomes[key][action] = dict(
                motor=float(torch.stack([out[k]-target[k] for k in ("px", "py")]).norm()),
                resource=float((out["S"]-target["S"]).norm()), hashes=body.state_tensor_sha256(out))
    return dict(seed=seed, debit=float((parent["S"]-paid["S"]).sum()),
                waste=float((paid["W"]-parent["W"]).sum()), signals=signals, trials=trials, outcomes=outcomes)
