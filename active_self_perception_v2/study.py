"""V2: probe the probe using signed transmissions through the same two stages."""
from __future__ import annotations

import random

import torch

from active_self_perception_v1 import study as v1

PHASES = {"engineering": range(28800, 28804), "confirmatory": range(28900, 28932)}
FAMILIES = ("direct", "rotated", "blocked", "distant", "switch", "leak", "interleaved")
ARMS = ("paired", "nominal", "split_two", "scan_only", "signed", "parallel",
        "paired_fixed", "reverse_order", "erased", "inverted")
PRICE = .016 + v1.WRITE
FLAGS = v1.FLAGS


def chamber(seed, family, fault):
    """Return just the nominal address and a metered observation function."""
    if family not in FAMILIES or fault not in ("world", "sensor"):
        raise ValueError("Unknown chamber")
    sensor, world = v1.gains(fault)
    rng = random.Random(9137 * seed)
    nominal = rng.randrange(4)
    offset = rng.choice((2, 3))
    errors = [rng.uniform(-v1.NOISE, v1.NOISE) for _ in range(6)]
    location = (nominal - {"direct": 0, "rotated": 1, "blocked": 0, "distant": offset,
                           "switch": 0, "leak": offset, "interleaved": 0}[family]) % 4
    history = []

    def transmit(address, phase, amount):
        if (address not in range(4) or phase not in (-1, 1) or not 0 < amount <= 1
                or len(history) >= 6 or sum(x[2] for x in history) + amount > 1):
            raise ValueError("Invalid or over-budget pulse")
        live = (location + int(family == "switch" and bool(history))) % 4
        bypass = 0.
        if address == live and family != "blocked":
            bypass = .75 if family == "leak" else 1.
            if family == "interleaved":
                bypass = (.75, 0., .75)[min(len(history), 2)]
        y = amount * sensor * ((1 - bypass) * world + phase * bypass) + errors[len(history)]
        history.append([address, phase, amount, y])
        return y

    return nominal, transmit, history


def infer_pair(positive, negative, plus, minus):
    """Intersect the two admissible bypass intervals for each possible internal gain."""
    fits = []
    for name, sensor in (("sensor", .6), ("world", 1.)):
        low, high = 0., 1.
        for observed, slope, amplitude in ((positive, sensor - .6, plus), (negative, -sensor - .6, minus)):
            residual = observed - amplitude * .6
            if not slope:
                if abs(residual) > v1.NOISE + 1e-12:
                    high = -1.
            else:
                a, b = sorted(((residual - v1.NOISE) / (amplitude * slope),
                               (residual + v1.NOISE) / (amplitude * slope)))
                low, high = max(low, a), min(high, b)
        if low <= high + 1e-12:
            fits.append(name)
    return fits[0] if len(fits) == 1 else "abstain"


def classify(y, amplitude):
    fits = [name for name, gain in (("sensor", .6), ("world", 1.))
            if abs(y - amplitude * gain) <= v1.NOISE + 1e-12]
    return fits[0] if len(fits) == 1 else "abstain"


def diagnose(arm, nominal, transmit):
    if arm not in ARMS:
        raise ValueError("Unknown arm")
    order = [(nominal - i) % 4 for i in range(4)]
    if arm == "nominal":
        return classify(transmit(nominal, 1, 1.), 1.)
    if arm == "split_two":
        y = sum(transmit(j, 1, .5) for j in order[:2])
        return "sensor" if y < .7 else "world"
    if arm == "parallel":
        hits = [-transmit(j, -1, .25) for j in order]
        return classify(max(hits), .25)
    if arm == "paired_fixed":
        address, remaining = nominal, 1.
    else:
        for i, address in enumerate(order, 1):
            if transmit(address, -1, .125) < 0:
                remaining = 1 - .125 * i
                break
        else:
            return "abstain"
    if arm == "scan_only":
        return classify(transmit(address, 1, remaining), remaining)
    if arm == "signed":
        return classify(-transmit(address, -1, remaining), remaining)
    plus = remaining * 2 / 3
    minus = remaining - plus
    if arm == "reverse_order":
        n = transmit(address, -1, minus)
        return infer_pair(transmit(address, 1, plus), n, plus, minus)
    return infer_pair(transmit(address, 1, plus), transmit(address, -1, minus), plus, minus)


@torch.no_grad()
def run_seed(seed, phase):
    if seed not in PHASES[phase]:
        raise ValueError("Seed outside registered phase")
    torch.set_num_threads(1)
    body = v1.body
    xs, ys, dx = body.grid_xy()
    meta = body.family_metadata("F1_bait_trap_corrupt", seed)
    kwargs = dict(k_rim=body.make_gaussian_kernel(dx), k_disk=body.make_disk_kernel(2.2, dx),
                  mode="full_predictive", xs=xs, ys=ys)

    def step(st, t, supply=1.):
        env = body.ecology_env(meta, t)
        env["s_amp"] *= supply
        return body.step_organism(st, env=env, t=t, **kwargs)

    state = body.make_initial_state()
    for t in range(1, v1.START + 1):
        state = step(state, t)
    site = divmod(int(state["intra"][:2].sum(0).argmax()), body.GRID_N)
    paid = v1.charge(state, site, PRICE)
    groups = {}
    for family in FAMILIES[:3] if phase == "engineering" else FAMILIES:
        for fault in ("sensor", "world"):
            for arm in ARMS:
                nominal, transmit, history = chamber(seed, family, fault)
                estimate = diagnose(arm, nominal, transmit)
                groups.setdefault(v1.SYMBOLS.index(estimate), []).append(
                    dict(family=family, fault=fault, arm=arm, nominal=nominal,
                         pulses=history, estimate=estimate))
    delayed, bank = v1.carry(paid, site, step, list(groups))
    target = v1.repair(delayed, "none", "none", step)
    trials, outcomes = [], {}
    for channels, records in zip(bank, groups.values(), strict=True):
        receipt = (channels * delayed["intra"][:2].sum(0)).sum((1, 2))
        for record in records:
            read = receipt
            if record["arm"] == "erased":
                read = torch.zeros_like(read)
            elif record["arm"] == "inverted":
                read = read[[0, 2, 1, 3, 4]]
            action = v1.SYMBOLS[int(read.argmax())] if float(read.max()) > 1e-6 else "abstain"
            fault = record["fault"]
            for choice in ("abstain", action):
                if (fault, choice) not in outcomes:
                    out = v1.repair(delayed, fault, choice, step)
                    outcomes[fault, choice] = dict(
                        motor=float(torch.stack([out[k] - target[k] for k in ("px", "py")]).norm()),
                        resource=float((out["S"] - target["S"]).norm()),
                        hashes=body.state_tensor_sha256(out))
            trials.append(dict(record, receipt=read.tolist(), action=action,
                               baseline=outcomes[fault, "abstain"], outcome=outcomes[fault, action]))
    return dict(seed=seed, site=list(site), debit=float((state["S"] - paid["S"]).sum()),
                waste=float((paid["W"] - state["W"]).sum()), trials=trials)
