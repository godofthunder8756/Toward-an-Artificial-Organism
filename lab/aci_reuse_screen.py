"""Engineering screen on v6 histories. Reuse a single link over eight consecutive repairs."""
from __future__ import annotations

from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import json
import math
import sys

import torch

from active_self_perception_v6 import study as v6
from lab.aci_calibration_budget import calendars

model = v6.body
HORIZONS = (1, 4, 8)
PLANS = ("sensor", "world", "fixed_full", "first_four_balanced", "first_eight", "all",
         "incidental", "paid_oracle", "free_oracle")


def material(st):
    return sum(float(st[k].sum()) for k in ("S", "M_init", "M_new", "V", "H", "W")) + float(st["intra"][:2].sum())


def snapshot(st):
    c = st["intra"][:2].sum(0)
    m = st["M_init"] + st["M_new"]
    cx, cy = model.centroid_phys(c)
    xs, ys, _ = model.grid_xy()
    window = (3 - abs(xs-cx)).clamp(0, 1) * (3 - abs(ys-cy)).clamp(0, 1)
    if not math.isclose(float(window.sum()), 25., abs_tol=1e-10):
        raise ValueError("Reserve stencil clipped at boundary")
    enclosed = model.flood_fill_enclosure(c, m, tau=.25)["enclosed_C_frac"]
    return dict(reserve=float((st["S"] * window).sum()), material=material(st),
                catalyst=float(c.sum()), membrane=float(m.sum()), enclosed=enclosed,
                viable=bool(c.sum() >= 10 and m.sum() >= 20 and enclosed >= .45))


class Ledger:
    """Observe native flows before the original solver clears waste at the boundary."""

    def __init__(self, start):
        self.initial = material(start)
        self.flows = Counter()

    def observe(self, frame, event, result):
        if event != "return" or result is None:
            return
        if frame.f_code is model.diffuse_neumann_batch.__code__ and len(result) == 7:
            w = result[-1]
            self.flows["efflux"] += float(w.sum() - w[1:-1, 1:-1].sum())
        elif frame.f_code is model.step_organism.__code__:
            loc = frame.f_locals
            dt = loc["dt"]
            source = torch.maximum(loc["p_s"], loc["p_d"])
            # Invert the final piecewise affine S update to separate gross flows.
            final = loc["S"]
            pre = torch.where(final < 1.5 * (1 - .045*dt),
                              (final - 1.5*dt*source) / (1 - dt*(source+.045)),
                              final / (1 - .045*dt))
            self.flows["influx"] += float((dt*source*(1.5-pre).clamp_min(0)).sum())
            self.flows["loss"] += float((.045*dt*pre).sum())
            self.flows["movement"] += float(loc["mot_paid"].sum())
            self.flows["plasticity"] += float(loc["cog_paid"].sum())
            self.flows["synthesis_and_upkeep"] += float((loc["tot_S"]*loc["ss"]).sum())
            self.flows["steps"] += 1

    def pay(self, st, price):
        charged = v6.carrier.charge(st, v6.site(st), price)
        self.flows["diagnostic"] += float((st["S"] - charged["S"]).sum())
        return charged

    def record(self, st):
        net = self.flows["influx"] - self.flows["efflux"] - self.flows["loss"]
        discrepancy = material(st) - self.initial - net
        if abs(discrepancy) > 1e-8:
            raise ValueError(f"Open material balance error {discrepancy}")
        return dict(self.flows, discrepancy=discrepancy)


def setup(seed):
    if seed not in v6.PHASES["engineering"]:
        raise ValueError("Known development seeds only")
    torch.set_num_threads(1)
    meta = model.family_metadata("F1_bait_trap_corrupt", seed)
    xs, ys, dx = model.grid_xy()
    args = dict(k_rim=model.make_gaussian_kernel(dx), k_disk=model.make_disk_kernel(2.2, dx),
                mode="full_predictive", xs=xs, ys=ys)

    def step(st, t, supply=1.):
        env = model.ecology_env(meta, t)
        env["s_amp"] *= supply
        return model.step_organism(st, env=env, t=t, **args)

    st = model.make_initial_state()
    for t in range(1, v6.BEGIN+1):
        st = step(st, t)
    return st, step


def prepare(parent, step, seed, link, plan, ledger):
    schedule = list(v6.schedule(seed))
    options = calendars(schedule)
    slots = options.get(plan, [])
    state = parent
    learner = v6.Accumulator()
    for i, (port, ratios, q, path, noise) in enumerate(schedule):
        if i in slots:
            state = ledger.pay(state, v6.native.PRICE)
        out = step(state, v6.BEGIN+i+1, q/ratios[link])
        if i in slots or plan == "incidental":
            c = state["intra"][:2].sum(0)
            change = float(((out["S"]-state["S"])*c).sum()/c.sum())
            learner.update(port, v6.read(q, ratios[port], path, noise), change)
        state = out
    if slots or plan == "incidental":
        state = ledger.pay(state, v6.carrier.WRITE)
        state, bank = v6.transport(state, step, -v6.carrier.DELAY)
        port = int(bank[learner.select()].argmax())
    else:
        for t in range(165, 181):
            state = step(state, t)
        port = 0
    for t in (181, 182):
        state = step(state, t)
    return state, port


def advance(st, step, n, q, k, action):
    # Reindex the two-step v3 repair to the current continuing state.
    def shifted(state, t, supply=1.):
        return step(state, t - 16 + 2*n, supply)
    return v6.native.repair(st, shifted, q*k, q/k, action)[1]


def trajectory(parent, step, seed, link, plan, switch):
    ledger = Ledger(parent)
    old = sys.getprofile()
    sys.setprofile(ledger.observe)
    try:
        state, port = prepare(parent, step, seed, link, plan, ledger)
        checkpoints = []
        hits, viable = 0, True
        for n, (_, _, a, b, q, ratios, path, noise) in enumerate(v6.probes(seed, "engineering"), 1):
            actual = link ^ int(switch and n > 4)
            k = ratios[(a, b)[actual]]
            preferred = "sensor" if k == .75 else "world"
            if plan in ("world", "sensor"):
                action = plan
            elif plan == "free_oracle":
                action = preferred
            else:
                state = ledger.pay(state, v6.native.PRICE)
                active = actual if plan == "paid_oracle" else port
                full = plan == "fixed_full"
                reading = v6.read(q, ratios[(a, b)[active]], path, noise, full)
                action = "world" if reading > (.075 if full else .055) else "sensor"
            state = advance(state, step, n, q, k, action)
            hits += int(action == preferred)
            point = snapshot(state)
            viable &= point["viable"]
            if n in HORIZONS:
                checkpoints.append(dict(n=n, hits=hits, viable_history=viable, flows=ledger.record(state),
                                        snapshot=point))
        return dict(plan=plan, switch=switch, port=port, checkpoints=checkpoints)
    finally:
        sys.setprofile(old)


def ceiling(state, step, seed, link, switch, paid):
    """Exact enumeration only for this prefix, payment schedule and binary menu."""
    offers = list(v6.probes(seed, "engineering"))
    leaves = []

    def visit(st, prefix, hits, viable):
        n = len(prefix)+1
        _, _, a, b, q, ratios, _, _ = offers[n-1]
        k = ratios[(a, b)[link ^ int(switch and n > 4)]]
        if paid:
            st = v6.carrier.charge(st, v6.site(st), v6.native.PRICE)
        for action in ("sensor", "world"):
            out = advance(st, step, n, q, k, action)
            obs = snapshot(out)
            choices = prefix + action[0]
            score = hits + int((action == "sensor") == (k == .75))
            safe = viable and obs["viable"]
            if n in HORIZONS:
                leaves.append(dict(actions=choices, hits=score, viable=safe, reserve=obs["reserve"]))
            if n < 8:
                visit(out, choices, score, safe)

    visit(state, "", 0, True)
    return leaves


@torch.no_grad()
def run_pair(job):
    seed, link = job
    st, step = setup(seed)
    trajectories = [trajectory(st, step, seed, link, p, switch)
                    for p in PLANS for switch in (False, True)]
    trees = []
    if seed == 29600:
        for paid in (False, True):
            plan = "first_four_balanced" if paid else "sensor"
            prefix, _ = prepare(st, step, seed, link, plan, Ledger(st))
            for switch in (False, True):
                trees.append(dict(switch=switch, paid=paid,
                                  leaves=ceiling(prefix, step, seed, link, switch, paid)))
    return dict(seed=seed, link=link, initial=snapshot(st), trajectories=trajectories, trees=trees)


def run():
    jobs = [(seed, j) for seed in v6.PHASES["engineering"] for j in (0, 1)]
    with ProcessPoolExecutor(max_workers=4) as pool:
        return dict(status="engineering_only", governance=v6.FLAGS, rows=list(pool.map(run_pair, jobs)))


if __name__ == "__main__":
    print(json.dumps(run(), allow_nan=False, separators=(",", ":")))
