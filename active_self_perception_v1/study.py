"""A two-stage transducer, one paid measurement, and a delayed native repair."""
from __future__ import annotations

import random
from unittest.mock import patch

import torch

from embodied_predictive_field_v1 import organism as body

PHASES = {"engineering": range(28600, 28604), "confirmatory": range(28700, 28732)}
FAMILIES = ("direct", "blocked", "mixed", "rerouted")
ARMS = ("active", "passive", "cheapest", "one_bit", "bit_plus_context",
        "normalized_lms", "erased", "inverted", "oracle")
FAULTS = ("none", "sensor", "world", "both")
SYMBOLS = FAULTS + ("abstain",)
PORT_COST = (0.004, 0.008, 0.012, 0.016)
WRITE = 0.003
NOISE = 0.055
START = 180
DELAY = 16
FLAGS = dict(bounded_finite_horizon=True, minimal_distress_exposure=True,
             sandboxed_research_world=True, open_ended_goal_preservation=False,
             physical_hardware_fabricated=False, physical_biochemistry_synthesized=False,
             thermodynamic_closure_claimed=False, c7_phenomenal_claim_made=False)


def gains(fault):
    if fault not in FAULTS:
        raise ValueError("Unknown causal intervention")
    return (0.6 if fault in ("sensor", "both") else 1.,
            0.6 if fault in ("world", "both") else 1.)


def ports(seed, family):
    rng = random.Random(1901 * seed)
    if family in ("direct", "rerouted"):
        weights = [1., 0., 0., 0.]
    elif family == "mixed":
        weights = [rng.uniform(.4, .95), rng.uniform(.2, .38), .1, 0.]
    elif family == "blocked":
        weights = [0.] * 4
    else:
        raise ValueError("Unknown probe family")
    rng.shuffle(weights)
    actual = weights[1:] + weights[:1] if family == "rerouted" else weights[:]
    return weights, actual, [rng.uniform(-NOISE, NOISE) for _ in weights]


def predict(passive, weights):
    return {candidate: [passive + fraction * (gains(candidate)[0] - passive)
                        for fraction in weights]
            for candidate in FAULTS if abs(gains(candidate)[0] * gains(candidate)[1] - passive) < 1e-10}


def select(hypotheses, available, arm):
    if len(hypotheses) == 1 or arm in ("passive", "oracle"):
        return None
    left, right = hypotheses.values()
    for j, price in enumerate(PORT_COST):
        if price + WRITE <= available and (arm == "cheapest" or abs(left[j] - right[j]) > 2 * NOISE):
            return j
    return None


def transduce(sensor, world, port, actual, noise):
    if port is None:
        return None
    bypass = actual[port]
    return sensor * (world * (1 - bypass) + bypass) + noise[port]


def infer(hypotheses, port, reading, arm, weights, passive):
    if len(hypotheses) == 1:
        return next(iter(hypotheses))
    if port is None or weights[port] == 0:
        return "abstain"
    if arm == "normalized_lms":
        # One normalized least-mean-squares update of sensor gain from 0.8.
        x = weights[port]
        residual = reading - (passive * (1 - x) + 0.8 * x)
        gain = 0.8 + residual * x / (x*x + 1e-12)
        return "sensor" if gain < 0.8 else "world"
    if arm in ("one_bit", "bit_plus_context"):
        center = passive + weights[port] * (0.8 - passive)
        return "sensor" if reading < center else "world"
    plausible = [name for name, responses in hypotheses.items()
                 if abs(responses[port] - reading) <= NOISE + 1e-12]
    return plausible[0] if len(plausible) == 1 else "abstain"


def encode(decision, arm):
    if arm in ("one_bit", "bit_plus_context"):
        # No third symbol for a missing bit. Only the refreshed arm rereads context.
        return int(decision in ("world", "both"))
    return SYMBOLS.index(decision)


def decode(symbol, arm, context=None):
    if arm == "one_bit":
        return ("sensor", "world")[symbol]
    if arm == "bit_plus_context":
        passive, testable = context
        if passive != .6:
            return "both" if passive < .6 else "none"
        return ("sensor", "world")[symbol] if testable else "abstain"
    return SYMBOLS[symbol]


def charge(state, site, price):
    if float(state["S"][site]) < price:
        raise ValueError("Insufficient precursor for the measurement and receipt")
    debit = torch.zeros_like(state["S"])
    debit[site] = price
    return {**state, "S": state["S"] - debit, "W": state["W"] + debit}


def carry(paid, site, step, symbols):
    """Deposit requested symbols before the delay, batching identical trials."""
    n = len(SYMBOLS)
    count = len(symbols)
    pulse = paid["S"].new_zeros((count*n, *paid["S"].shape))
    addresses = torch.arange(count) * n + torch.tensor(symbols)
    pulse[addresses, site[0], site[1]] = WRITE / body.COG_UPDATE_COST_K
    move, diffuse = body.advect_tvd_strang_batch, body.diffuse_neumann_batch
    calls = []

    def advect(u, vx, vy, dt, dx):
        nonlocal pulse
        calls.append("move")
        pulse = move(pulse, vx, vy, dt, dx)
        return move(u, vx, vy, dt, dx)

    def mix(u, diffusivity, dt, dx):
        nonlocal pulse
        if u.shape[0] == 19:
            calls.append("mix")
            pulse = diffuse(pulse, diffusivity[:1], dt, dx)
        return diffuse(u, diffusivity, dt, dx)

    with patch.object(body, "advect_tvd_strang_batch", advect), patch.object(body, "diffuse_neumann_batch", mix):
        for t in range(START + 1, START + DELAY + 1):
            paid = step(paid, t)
            material = paid["intra"][:2].sum(0) + paid["M_init"] + paid["M_new"]
            pulse *= 1 - body.DT * (0.0005 + 0.60 * torch.exp(-5 * material))
    if calls != ["move", "mix"] * DELAY:
        raise RuntimeError("Incomplete channel transport")
    return paid, pulse.reshape(count, n, *pulse.shape[1:])


def repair(state, fault, decision, step):
    # A separate task: compensate motion cancellation and/or environmental supply.
    sensor, world = gains(fault)
    a = sensor + .4 * (decision in ("sensor", "both"))
    b = world + .4 * (decision in ("world", "both"))
    intra = state["intra"].clone()
    intra[2] *= a
    out = step({**state, "intra": intra}, START + DELAY + 1, b)
    return step(out, START + DELAY + 2)


@torch.no_grad()
def run_seed(seed, phase):
    if seed not in PHASES[phase]:
        raise ValueError("Seed outside phase")
    torch.set_num_threads(1)
    meta = body.family_metadata("F1_bait_trap_corrupt", seed)
    xs, ys, dx = body.grid_xy()
    kwargs = dict(mode="full_predictive", k_rim=body.make_gaussian_kernel(dx),
                  k_disk=body.make_disk_kernel(2.2, dx), xs=xs, ys=ys)

    def step(st, t, supply=1.):
        env = body.ecology_env(meta, t)
        env["s_amp"] *= supply
        return body.step_organism(st, env=env, t=t, **kwargs)

    state = body.make_initial_state()
    for t in range(1, START + 1):
        state = step(state, t)
    site = divmod(int(state["intra"][:2].sum(0).argmax()), body.GRID_N)
    available = float(state["S"][site])
    batches, outputs = {}, {}
    for family in FAMILIES[:2] if phase == "engineering" else FAMILIES:
        weights, actual, noise = ports(seed, family)
        for fault in FAULTS:
            sensor, world = gains(fault)
            passive = sensor * world
            hypotheses = predict(passive, weights)
            for arm in ARMS:
                port = select(hypotheses, available, arm)
                price = WRITE + (0 if port is None else PORT_COST[port])
                if price not in batches:
                    batches[price] = (charge(state, site, price), {})
                reading = transduce(sensor, world, port, actual, noise)
                estimate = fault if arm == "oracle" else infer(hypotheses, port, reading, arm, weights, passive)
                symbol = encode(estimate, arm)
                context = (passive, port is not None) if arm == "bit_plus_context" else None
                record = dict(family=family, fault=fault, arm=arm, passive=passive, hypotheses=hypotheses,
                              port=port, price=price, reading=reading, estimate=estimate)
                batches[price][1].setdefault(symbol, []).append((record, context))
    trials = []
    for price, (paid, groups) in batches.items():
        current, bank = carry(paid, site, step, list(groups))
        target = repair(current, "none", "none", step)
        for deposited, cases in zip(bank, groups.values(), strict=True):
            for record, context in cases:
                arm, fault = record["arm"], record["fault"]
                channels = deposited[:2] if arm in ("one_bit", "bit_plus_context") else deposited
                if arm == "erased":
                    channels = torch.zeros_like(channels)
                elif arm == "inverted":
                    channels = channels[[0, 2, 1, 3, 4]]
                read = (channels * current["intra"][:2].sum(0)).sum((1, 2))
                action = decode(int(read.argmax()), arm, context) if float(read.max()) > 1e-6 else "abstain"
                for choice in ("none", action):
                    key = (price, fault, choice)
                    if key not in outputs:
                        out = repair(current, fault, choice, step)
                        outputs[key] = dict(
                            motor=float(torch.stack([out[k]-target[k] for k in ("px", "py")]).norm()),
                            resource=float((out["S"]-target["S"]).norm()),
                            hashes=body.state_tensor_sha256(out))
                trials.append(dict(record, receipt=read.tolist(), action=action,
                                   baseline=outputs[price, fault, "none"], outcome=outputs[price, fault, action]))
    return dict(seed=seed, site=list(site), available=available, trials=trials)
