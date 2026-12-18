"""Two matched ports, one continuous calibration history per hidden link."""
from __future__ import annotations

import random

import torch

from active_self_perception_v5 import study as prior

native = prior.native
carrier = prior.carrier
body = carrier.body
FLAGS = carrier.FLAGS
PHASES = {"engineering": range(29600, 29604), "confirmatory": range(29700, 29732)}
FRAMES = ("stable", "variable", "switched")
ARMS = ("acquired", "first_block", "sensor_only", "sign_only", "fixed", "fixed_full", "acquired_full",
        "exchange", "inverted", "goal_only", "oracle")
BEGIN = 132
BLOCKS = 4
RATIOS = (.75, .90)


def schedule(seed):
    rng = random.Random(seed * 4493)
    q = rng.uniform(.71, .73)
    for _ in range(BLOCKS):
        commands = [(j, a, b) for j in (0, 1) for a in RATIOS for b in RATIOS]
        rng.shuffle(commands)
        for j, a, b in commands:
            yield j, (a, b), q, rng.uniform(.5, 1.), rng.uniform(-.055, .055)


def read(q, ratio, path, noise, full=False):
    case = dict(passive=q*q, s=q*ratio, w=q/ratio, bypass=path, error=noise)
    return prior.transmit(case, "full" if full else "wide_null") - q*q


class Accumulator:
    """Online cross-deviations from one reading and one realized change per step."""

    def __init__(self):
        self.count = [0, 0]
        self.reading = [0., 0.]
        self.change = [0., 0.]
        self.cross = [0., 0.]

    def update(self, port, reading, change):
        self.count[port] += 1
        delta = reading - self.reading[port]
        self.reading[port] += delta / self.count[port]
        self.change[port] += (change - self.change[port]) / self.count[port]
        self.cross[port] += delta * (change - self.change[port])

    def select(self):
        if min(self.count) == 0:
            raise ValueError("Unobserved port")
        return int(self.cross[1]/self.count[1] < self.cross[0]/self.count[0])


def site(state):
    return divmod(int(state["intra"][:2].sum(0).argmax()), body.GRID_N)


def transport(state, step, offset):
    current, bank = carrier.carry(state, site(state), lambda st, t: step(st, t + offset), [0, 1])
    signals = (bank[:, :2] * current["intra"][:2].sum(0)).sum((2, 3))
    if float(signals.amax(1).min()) <= 1e-6:
        raise ValueError("Lost transported receipt")
    return current, signals


def calibrate(parent, seed, link, step):
    state = parent
    free = parent
    history = []
    learner, sign = Accumulator(), Accumulator()
    addresses = {}
    for t, (port, ratios, q, path, noise) in enumerate(schedule(seed), BEGIN+1):
        paid = carrier.charge(state, site(state), native.PRICE)
        debit = float((state["S"] - paid["S"]).sum())
        reading = read(q, ratios[port], path, noise)
        c = paid["intra"][:2].sum(0)
        state = step(paid, t, q/ratios[link])
        free = step(free, t, q/ratios[link])
        change = float(((state["S"]-paid["S"]) * c).sum() / c.sum())
        learner.update(port, reading, change)
        sign.update(port, reading, int(change > 0))
        if t == BEGIN+8:
            addresses["first_block"] = learner.select()
        history.append(dict(port=port, reading=reading, change=change, debit=debit))
    addresses.update(acquired=learner.select(), sign_only=sign.select(),
                     sensor_only=int(learner.reading[1] > learner.reading[0]))
    deposited = carrier.charge(state, site(state), carrier.WRITE)
    current, signals = transport(deposited, step, -carrier.DELAY)
    for t in range(carrier.START-carrier.DELAY+1, carrier.START+1):
        free = step(free, t)
    return current, dict(link=link, history=history, addresses=addresses, address_bank=signals.tolist(),
                         state_hashes=body.state_tensor_sha256(current)), free


def probes(seed, phase):
    rng = random.Random(seed * 6163)
    q = rng.uniform(.71, .73)
    noises = [rng.uniform(-.055, .055) for _ in range(2)]
    for frame in FRAMES[:1] if phase == "engineering" else FRAMES:
        if frame == "variable":
            ratios = (rng.uniform(.74, .79), rng.uniform(.86, .94))
            paths = (rng.uniform(.15, .5), rng.uniform(.5, 1.))
        else:
            ratios, paths = RATIOS, (.35, .85)
        for index, path in enumerate(paths):
            for a in (0, 1):
                for b in (0, 1):
                    yield frame, index, a, b, q, ratios, path, noises[index]


def transfer(parent, trace, other, free, seed, phase, step):
    link, addresses = trace["link"], trace["addresses"]
    held = [int(row[1] > row[0]) for row in trace["address_bank"]]
    selected = held[addresses["acquired"]]
    ports = dict(acquired=selected, first_block=held[addresses["first_block"]],
                 sensor_only=held[addresses["sensor_only"]], sign_only=held[addresses["sign_only"]],
                 fixed=held[0], fixed_full=held[0],
                 acquired_full=selected, exchange=held[other["addresses"]["acquired"]],
                 inverted=1-selected, goal_only=held[0], oracle=link)
    paid = carrier.charge(parent, site(parent), native.PRICE)
    records = []
    branches = {}
    for frame, index, a, b, q, ratios, path, noise in probes(seed, phase):
        pair = (a, b)
        actual = 1-link if frame == "switched" else link
        case = dict(frame=frame, index=index, a=a, b=b, arms={})
        for arm, port in ports.items():
            if arm == "oracle":
                port = actual
            full = arm in ("fixed_full", "acquired_full")
            measurement = read(q, ratios[pair[port]], path, noise, full)
            bit = int(measurement > (.075 if full else .055))
            case["arms"][arm] = dict(port=port, measurement=measurement, bit=bit)
        key = f"{frame}:{pair[actual]}"
        branches[key] = (q*ratios[pair[actual]], q/ratios[pair[actual]])
        case["branch"] = key
        records.append(case)

    current, signals = transport(paid, step, 0)
    for case in records:
        for arm, data in case["arms"].items():
            decision = int(signals[data["bit"]].argmax())
            data["resource"] = "world" if decision and arm != "goal_only" else "sensor"

    _, target = native.repair(current, step, 1., 1., "abstain")
    free, free_signals = transport(carrier.charge(free, site(free), native.PRICE), step, 0)
    for case in records:
        fixed = case["arms"]["fixed_full"]
        case["uncalibrated"] = "world" if int(free_signals[fixed["bit"]].argmax()) else "sensor"
    _, free_target = native.repair(free, step, 1., 1., "abstain")
    outcomes = {}
    for key, (s, w) in branches.items():
        outcomes[key] = {}
        for action in native.ACTIONS:
            _, out = native.repair(current, step, s, w, action)
            _, free_out = native.repair(free, step, s, w, action)
            outcomes[key][action] = dict(
                motor=float(torch.stack([out[k]-target[k] for k in ("px", "py")]).norm()),
                resource=float((out["S"]-target["S"]).norm()),
                common=float((out["S"]-free_target["S"]).norm()),
                free=float((free_out["S"]-free_target["S"]).norm()),
                free_hashes=body.state_tensor_sha256(free_out), hashes=body.state_tensor_sha256(out))
    return dict(trace, receipt_bank=signals.tolist(), free_bank=free_signals.tolist(),
                trials=records, outcomes=outcomes)


@torch.no_grad()
def run_seed(seed, phase):
    if seed not in PHASES[phase]:
        raise ValueError("Seed outside registration")
    torch.set_num_threads(1)
    meta = body.family_metadata("F1_bait_trap_corrupt", seed)
    xs, ys, dx = body.grid_xy()
    kwargs = dict(k_rim=body.make_gaussian_kernel(dx), k_disk=body.make_disk_kernel(2.2, dx),
                  xs=xs, ys=ys, mode="full_predictive")

    def step(st, t, supply=1.):
        env = body.ecology_env(meta, t)
        env["s_amp"] *= supply
        return body.step_organism(st, env=env, t=t, **kwargs)

    parent = body.make_initial_state()
    for t in range(1, BEGIN+1):
        parent = step(parent, t)
    twins = [calibrate(parent, seed, link, step) for link in (0, 1)]
    return dict(seed=seed, twins=[transfer(st, tr, twins[1-j][1], free, seed, phase, step)
                                  for j, (st, tr, free) in enumerate(twins)])
