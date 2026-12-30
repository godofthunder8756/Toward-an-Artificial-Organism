"""Bounded engineering assay: route a future write using the effect of a current one."""
from __future__ import annotations

import hashlib
import json
import math
import platform
import sys
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict, dataclass
from pathlib import Path

import torch

from lab.aci_port_mirror import FAMILY, FLAGS, ROOT, SEEDS, model, trace

TIMES = (400, 426, 450, 502, 503, 530, 560, 620, 621, 650)
ARMS = ("receipt", "pooled", "midpoint", "no_interaction", "no_receipt", "divert",
        "rescue", "passive", "follow_motion", "recompute")
K = model.COG_UPDATE_COST_K


def dot(a, b):
    return math.fsum(x * y for x, y in zip(a, b, strict=True))


def clip(value):
    return max(-1.2, min(1.2, value))


@dataclass(frozen=True)
class Write:
    positive: tuple[float, ...]
    negative: tuple[float, ...]
    dp: tuple[float, ...]
    dn: tuple[float, ...]
    cues: tuple[tuple[float, ...], tuple[float, ...]]

    @property
    def price(self):
        return K * math.fsum(map(abs, self.dp + self.dn))

    def read(self, fraction, interface):
        def apply(base, increment):
            return max(0., min(1.25, base + fraction * increment))

        signed = [apply(p, dp) - apply(n, dn) for p, n, dp, dn in
                  zip(self.positive, self.negative, self.dp, self.dn, strict=True)]
        return clip(dot(signed, self.cues[interface]))

    def coefficients(self):
        w = [p - n for p, n in zip(self.positive, self.negative, strict=True)]
        dw = [p - n for p, n in zip(self.dp, self.dn, strict=True)]
        return tuple((dot(w, x), dot(dw, x)) for x in self.cues)


def capture(local, site):
    def vector(x):
        return tuple(x[:, site[0], site[1]].tolist())

    decay = 1 - local["do_mem"][site]
    # W_p and W_n have already been rebound at return. The transported fields
    # in intra are still the pre-write values.
    intra = local["intra"]
    alternate = local["w2_p"] * local["phi1"] + local["w1_p"] * local["phi2"]
    return Write(vector(intra[3:9] * decay), vector(intra[9:15] * decay),
                 vector(local["dW_p"]), vector(local["dW_n"]),
                 (vector(local["phi_f"]), vector(alternate)))


@torch.no_grad()
def extract(seed):
    torch.set_num_threads(1)
    meta = model.family_metadata(FAMILY, seed)
    xs, ys, dx = model.grid_xy()
    args = dict(k_rim=model.make_gaussian_kernel(dx), k_disk=model.make_disk_kernel(2.2, dx),
                xs=xs, ys=ys, mode="full_predictive")
    state = model.make_initial_state()
    totals = dict(demand=0., paid=0., short_cells=0, max_error=0.)
    samples = {}

    def observe(frame, event, result):
        if event != "return" or frame.f_code is not model.step_organism.__code__ or result is None:
            return
        loc = frame.f_locals
        demand, paid = loc["cog_dem"], loc["cog_paid"]
        totals["demand"] += float(demand.sum())
        totals["paid"] += float(paid.sum())
        totals["short_cells"] += int((paid < demand).sum())
        t = loc["t"]
        if t in TIMES:
            site = divmod(int(loc["C"].argmax()), model.GRID_N)
            speed = math.hypot(float(loc["vx"][site]), float(loc["vy"][site]))
            motion = (speed, 0.5 * speed)
            samples[t] = dict(t=t, site=site, supply=float(result["S"][site]),
                              motion=motion if (seed + t) % 2 else motion[::-1])
        for at in (t - 1, t):
            if at not in samples:
                continue
            sample = samples[at]
            site = sample["site"]
            write = capture(loc, site)
            sample["probe" if at == t else "next"] = write
            weights = result["intra"][3:9] - result["intra"][9:15]
            actual = float((weights * loc["phi_f"]).sum(0)[site].clamp(-1.2, 1.2))
            error = abs(write.read(float(loc["c_fr"][site]), 0) - actual)
            totals["max_error"] = max(totals["max_error"], error)

    old = sys.getprofile()
    sys.setprofile(observe)
    try:
        for t in range(1, max(TIMES) + 2):
            state = model.step_organism(state, env=model.ecology_env(meta, t), t=t, **args)
            if t == meta["t_fork"]:
                totals["fork"] = trace(state, meta, t)
    finally:
        sys.setprofile(old)
    if totals["max_error"] > 1e-12 or len(samples) != len(TIMES):
        raise ValueError("Incomplete or inaccurate native write reconstruction")
    return seed, totals, list(samples.values())


def predict(write, fractions, arm):
    """Return an address x interface forecast before either probe outcome is visible."""
    coefficients = write.coefficients()
    table = []
    for g in fractions:
        if arm == "pooled":
            row = [clip(b + g * slope) for b, slope in coefficients]
        elif arm == "no_interaction":
            delta = write.read(g, 0) - write.read(0, 0)
            row = [clip(write.read(0, j) + delta) for j in range(2)]
        elif arm == "no_receipt":
            row = [write.read(0, j) for j in range(2)]
        else:
            row = [write.read(g, j) for j in range(2)]
        table.append(row)
    if arm == "divert":
        table.reverse()
    return table


def decide(table, observation, limited):
    """A tied component is unresolved. Do not purchase a repair on a guess."""
    candidates = [(i, j) for i in range(2) for j in range(2)]
    errors = [abs(round(table[i][j], 4) - observation) for i, j in candidates]
    best = [pair for pair, error in zip(candidates, errors) if error <= min(errors) + 1e-12]
    routes, interfaces = map(set, zip(*best))
    route = routes.pop() if len(routes) == 1 else None
    interface = interfaces.pop() if len(interfaces) == 1 else None
    return route if limited else None, interface


def midpoint_choice(coefficients, observation, limited, order):
    mid = [round(clip(b + 0.5 * slope), 4) for b, slope in coefficients]
    distance = [abs(x - observation) for x in mid]
    if abs(distance[0] - distance[1]) < 1e-12:
        return None, None
    j = distance.index(min(distance))
    high = (observation - mid[j]) * coefficients[j][1]
    if not limited or high == 0:
        return None, j
    return (1 - order if high > 0 else order), j


def trial(sample, route, interface, limited, order, arm):
    if arm not in ARMS:
        raise ValueError(f"Unknown intervention: {arm}")
    probe, future = sample["probe"], sample["next"]
    fractions = (0.25, 0.75) if order == 0 else (0.75, 0.25)
    if arm == "passive":
        fractions = (0.5, 0.5)
    table = None if arm == "recompute" else predict(probe, fractions, arm)
    # All arms reserve the same storage budget, including cuts and unused slots.
    storage = K * sum(abs(x) for row in probe.coefficients() for x in row)
    probe_paid = sum(fractions) * probe.price
    packet = 0.5 * future.price
    required = storage + probe_paid + 2 * future.price
    if required > sample["supply"]:
        raise ValueError("Local precursor cannot cover the constructed escrow")
    readings = [probe.read(g, interface) for g in fractions]
    observed = round(readings[route], 4)
    if arm == "recompute":
        table = predict(probe, fractions, "receipt")
    elif arm == "rescue":
        # Replace the entire disconnected forecast with a four-scalar reconstruction.
        table = predict(probe, fractions, "pooled")
    if arm == "midpoint":
        selected, flip = midpoint_choice(probe.coefficients(), observed, limited, order)
    else:
        selected, flip = decide(table, observed, limited)
    if arm == "follow_motion" and limited:
        left, right = sample["motion"]
        selected = int(right > left) if left != right else None

    # Decisions are sealed before the second write. Each account can fund its
    # local copy, but only the connected copy reaches the common readout.
    balances = [0.5 if limited else 1., 0.5 if limited else 1.]
    if selected is not None:
        balances[selected] += 0.5
    fraction = balances[route] if future.price else 1.
    outputs = [future.read(g, interface ^ int(flip == 1)) for g in balances]
    output = outputs[route]
    target = future.read(1., 0)
    paid = storage + probe_paid + sum(balances) * future.price
    return dict(selected=selected, flip=flip, observed=observed, fraction=fraction,
                error=abs(output - target), paid=paid, remaining=sample["supply"] - paid,
                packet=packet if selected is not None else 0.)


def run_sample(sample):
    cases = []
    for route in (0, 1):
        for interface in (0, 1):
            for limited in (False, True):
                for order in (0, 1):
                    outcomes = {a: trial(sample, route, interface, limited, order, a) for a in ARMS}
                    cases.append(dict(route=route, interface=interface, limited=limited,
                                      order=order, outcomes=outcomes))
    return {**sample, "probe": asdict(sample["probe"]), "next": asdict(sample["next"]), "cases": cases}


def main():
    manifest = ROOT / "PHASE12A_PREDICTIVE_FIELD_FREEZE_v1.json"
    for name, expected in json.loads(manifest.read_bytes())["file_hashes_sha256"].items():
        if hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != expected:
            raise ValueError(f"Frozen source mismatch: {name}")
    archive = ROOT / "embodied_predictive_field_results_v1" / "confirmatory" / "raw_trials.json"
    originals = [r for r in json.loads(archive.read_bytes())["trials"]
                 if r["family"] == FAMILY and r["mode"] == "full_predictive"]
    if sorted(r["seed"] for r in originals) != list(SEEDS):
        raise ValueError("Unexpected F5 archive grid")
    rows = []
    with ProcessPoolExecutor(max_workers=4) as pool:
        for seed, native, samples in pool.map(extract, SEEDS):
            original = next(r for r in originals if r["seed"] == seed)
            if (native["fork"]["pi"] != original["fork_Pi"]
                    or native["fork"]["target"] != original["fork_target_w_signed"]):
                raise ValueError(f"Native fork mismatch: {seed}")
            rows.append(dict(seed=seed, native=native, samples=[run_sample(s) for s in samples]))
    report = dict(status="engineering_only", governance=FLAGS, python=platform.python_version(),
                  torch=torch.__version__, family=FAMILY, rows=rows,
                  sha256={p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in
                          (Path(__file__), Path(__file__).with_name("aci_port_mirror.py"), manifest, archive)})
    print(json.dumps(report, allow_nan=False, separators=(",", ":")))


if __name__ == "__main__":
    main()
