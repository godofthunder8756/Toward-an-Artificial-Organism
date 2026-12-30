"""Engineering only: learn a local access map, transport it, and route a different write."""
from __future__ import annotations

import hashlib
import json
import math
import platform
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from unittest.mock import patch

import torch

from lab.aci_port_mirror import FAMILY, FLAGS, ROOT, SEEDS, model, motor, trace

START = 620
DELAYS = (0, 40, 160)
K = model.COG_UPDATE_COST_K


def catalyst(state):
    return state["intra"][0] + state["intra"][1]


def relative(state):
    x, y, _ = model.grid_xy()
    cx, cy = model.centroid_phys(catalyst(state))
    return x - cx, y - cy


def layout(state, normal, shape):
    x, y = relative(state)
    axis = x * normal[0] + y * normal[1]
    if shape == "quadrants":
        axis *= y * normal[0] - x * normal[1]
    elif shape != "halves":
        raise ValueError("Unknown geometry")
    return torch.where(axis >= 0, 1., -1.).double()


def debit(state, bill):
    if not torch.isfinite(bill).all() or (bill < 0).any() or (bill > state["S"]).any():
        raise ValueError("Unfunded local write")
    return {**state, "S": state["S"] - bill, "W": state["W"] + bill}


def probe(state, access, order, sites=None):
    """Measure an opponent perturbation, then restore the common predictive state."""
    intra = state["intra"]
    pos, neg = intra[3:9], intra[9:15]
    # A calibrated direction with no access to the hidden address.
    direction = torch.sign(pos - neg)
    room = torch.minimum(torch.minimum(pos, neg), 1.25 - torch.maximum(pos, neg)).clamp_min(0)
    delta = direction * room.clamp_max(0.02)
    gate = (catalyst(state) > 0.1).double()
    if sites is not None:
        gate *= sites
    delta *= gate
    readings = []
    bill = 0. * gate
    for i, sign in enumerate((order, -order, -order, order)):
        # Equal total work across both copies and commands, including restoration.
        share = 0.5 + 0.25 * sign * access
        plus, minus = pos + share * delta, neg - share * delta
        signal = ((plus - minus) * direction).mean(0)
        readings.append((torch.round(signal * 1000) + i) * gate)
        bill += K * 4 * delta.abs().sum(0)
    return readings, bill


def learn(readings, order):
    """Local command-response covariance. No access map or forward model is supplied."""
    a, b, c, d = readings
    estimate = order * (a - b - c + d) / 4000
    estimate = torch.where(estimate.abs() > 0.0005, estimate, 0.)
    return torch.stack((estimate.clamp_min(0), (-estimate).clamp_min(0)))


def acquire(state, access, order):
    readings, cost = probe(state, access, order)
    memory = learn(readings, order)
    held = K * memory.sum(0)
    return debit(state, cost + held), memory, float(cost.sum()), float(held.sum())


def carry(step, state, memory, t):
    """Extend both native transport calls without adding channels to the frozen solver."""
    advect = model.advect_tvd_strang_batch
    diffuse = model.diffuse_neumann_batch
    calls = []

    def move(u, vx, vy, dt, dx):
        nonlocal memory
        calls.append("move")
        memory = advect(memory, vx, vy, dt, dx)
        return advect(u, vx, vy, dt, dx)

    def mix(u, diffusivity, dt, dx):
        nonlocal memory
        if u.shape[0] == 19:
            calls.append("mix")
            memory = diffuse(memory, diffusivity[:2], dt, dx)
        return diffuse(u, diffusivity, dt, dx)

    with patch.object(model, "advect_tvd_strang_batch", move), patch.object(model, "diffuse_neumann_batch", mix):
        state = step(state, t)
    if calls != ["move", "mix"]:
        raise ValueError("Unexpected native transport sequence")
    body = catalyst(state) + state["M_init"] + state["M_new"]
    memory = memory * (1 - model.DT * (0.0005 + 0.60 * torch.exp(-5 * body)))
    return state, memory


def reduce_map(state, memory):
    x, y = relative(state)
    signed = memory[0] - memory[1]
    basis = (x, y, x.square() - y.square(), 2 * x * y)
    return tuple(float((signed * b).sum()) for b in basis), float(signed.sum().sign())


def decide(state, memory, stationary, moment, bit, origin):
    x, y = relative(state)
    signed = memory[0] - memory[1]
    route = torch.where(signed.abs() > 1e-6, signed.sign(), 0.)
    old_x, old_y = origin
    n = model.GRID_N
    col = (x + old_x - 0.5).round().long()
    row = (y + old_y - 0.5).round().long()
    known = (row >= 0) & (row < n) & (col >= 0) & (col < n)
    shifted = stationary[row.clamp(0, n-1), col.clamp(0, n-1)] * known
    return {
        "carried": route,
        "one_bit": torch.full_like(route, bit),
        "two_moments": (x * moment[0] + y * moment[1]).sign(),
        "quadratic": ((x.square() - y.square()) * moment[2] + 2 * x * y * moment[3]).sign(),
        "translated_bits": shifted,
        "stationary": stationary,
        "divert": -route,
        "no_history": torch.zeros_like(route),
    }


def repair(state, access, choice, step, t, reference):
    """Route a paid restoration from a half-strength efference field. Zero splits the bill."""
    eff = state["intra"][2]
    amount = torch.minimum(0.5 * eff, state["S"] / (2 * K))
    bill = K * amount
    selected_share = (1 + choice * access) / 2
    restored = debit(state, bill)
    intra = state["intra"].clone()
    intra[2] = eff - amount + selected_share * amount
    restored["intra"] = intra
    out = step(restored, t)
    return dict(delivered=float((selected_share * bill).sum()), paid=float(bill.sum()),
                residual=float((eff - intra[2]).abs().sum()),
                motor_error=float((motor(out) - reference).norm()))


def score(state, choices, layouts, step, t):
    # Undisturbed target with the same debit as each intervention.
    bill = K * torch.minimum(0.5 * state["intra"][2], state["S"] / (2 * K))
    reference = motor(step(debit(state, bill), t))
    outcomes = {}
    for label, access in layouts.items():
        outcomes[label] = {name: repair(state, access, choice, step, t, reference)
                           for name, choice in {**choices, "oracle": access}.items()}
    return outcomes


def fit_template(state, memory, moment):
    """Pick the orientation basis by reconstruction error on active training sites."""
    x, y = relative(state)
    signed = memory[0] - memory[1]
    linear = x * moment[0] + y * moment[1]
    quadratic = (x.square() - y.square()) * moment[2] + 2 * x * y * moment[3]
    scores = [float((signed * field.sign()).sum()) for field in (linear, quadratic)]
    return (0, moment[:2]) if scores[0] >= scores[1] else (1, moment[2:])


def candidates(state, shape_index, coefficients, origin):
    x, y = relative(state)
    cx, cy = model.centroid_phys(catalyst(state))

    def render(a, b):
        if shape_index == 0:
            return (a * coefficients[0] + b * coefficients[1]).sign()
        return ((a.square() - b.square()) * coefficients[0] + 2 * a * b * coefficients[1]).sign()

    body = render(x, y)
    world = render(x + cx - origin[0], y + cy - origin[1])
    return torch.stack((body, world, -body))


def sentinel_sites(state, hypotheses, targeted):
    """Two tests: one where the two frames agree, one where they disagree."""
    c = catalyst(state)
    eligible = c > 0.1
    selected = torch.zeros_like(eligible)
    same = hypotheses[0] == hypotheses[1]
    for group in (same, ~same):
        available = eligible & ~selected
        if targeted and (available & group).any():
            available &= group
        if not available.any():
            break
        selected.view(-1)[int(c.masked_fill(~available, -1.).argmax())] = True
    return selected


def revise(hypotheses, fresh):
    """Average indistinguishable templates; a zero measurement has no vote."""
    mismatches = (hypotheses * fresh < 0).sum((1, 2))
    keep = mismatches == mismatches.min()
    return hypotheses[keep].mean(0), int(keep.sum())


def recheck(state, templates, access, order, step, t, targeted):
    sites = sentinel_sites(state, templates, targeted)
    readings, bill = probe(state, access, order, sites)
    short = learn(readings, order)
    fresh = (short[0] - short[1]).sign()
    paid = debit(state, bill + K * short.sum(0))
    updated, ties = revise(templates, fresh)
    choices = {"old": templates[0], "prior": templates.mean(0), "fresh_only": fresh,
               "revised": updated, "blind": torch.zeros_like(fresh)}
    result = dict(ties=ties, sites=int(sites.sum()), signals=int(fresh.count_nonzero()),
                  cost=float((bill + K * short.sum(0)).sum()),
                  outcomes=score(paid, choices, {"actual": access}, step, t)["actual"])
    if targeted:
        result["challenge"] = challenge(paid, access, sites, updated, order, step, t)
    return result


def challenge(state, access, sites, prediction, order, step, t):
    """Hold a third location out of template selection. Never refit on the check."""
    c = catalyst(state)
    x, y = relative(state)
    distance = torch.stack([(x - x[0, j]).square() + (y - y[i, 0]).square()
                            for i, j in sites.nonzero()]).amin(0)
    eligible = ~sites & (c > 0.1) & (prediction != 0)
    if not eligible.any():
        return {"skipped": "no nonzero prediction at an unmeasured active site"}
    result = {}
    for name, priority in (("central", c), ("spread", distance * c)):
        mask = torch.zeros_like(sites)
        mask.view(-1)[int(priority.masked_fill(~eligible, -1.).argmax())] = True
        readings, bill = probe(state, access, order, mask)
        check = learn(readings, order)
        cost = bill + K * check.sum(0)
        paid = debit(state, cost)
        agrees = bool(((check[0] - check[1]) * prediction)[mask].item() > 0)
        blind = torch.zeros_like(prediction)
        choices = {"unchecked": prediction, "guarded": prediction if agrees else blind, "blind": blind}
        result[name] = dict(agrees=agrees, cost=float(cost.sum()),
                            outcomes=score(paid, choices, {"actual": access}, step, t)["actual"])
    return result


def transfer(parent, normal, shape, order, step):
    original = layout(parent, normal, shape)
    origin = model.centroid_phys(catalyst(parent))
    state, memory, probe_cost, memory_cost = acquire(parent, original, order)
    twin, inverse, _, _ = acquire(parent, -original, order)
    if not torch.equal(inverse, memory.flip(0)) or any(not torch.equal(state[k], twin[k]) for k in state):
        raise ValueError("Paired interventions leak the address through non-memory state")
    stationary = (memory[0] - memory[1]).sign()
    moment, bit = reduce_map(state, memory)
    index, coefficients = fit_template(state, memory, moment)
    times = []
    for delay in range(max(DELAYS) + 1):
        if delay:
            state, memory = carry(step, state, memory, START + delay)
        if delay not in DELAYS:
            continue
        choices = decide(state, memory, stationary, moment, bit, origin)
        moving = layout(state, normal, shape)
        layouts = {"body": moving, "world": original, "reversed": -moving}
        outcomes = score(state, choices, layouts, step, START + delay + 1)
        times.append(dict(delay=delay, centroid=model.centroid_phys(catalyst(state)),
                          memory_mass=float(memory.sum()), outcomes=outcomes))
    templates = candidates(state, index, coefficients, origin)
    # A partial rewiring outside the three candidate transformations.
    x, _ = relative(state)
    checks = {frame: {name: recheck(state, templates, access, order, step, START + max(DELAYS) + 1, targeted)
                      for name, targeted in (("targeted", True), ("central", False))}
              for frame, access in {**layouts, "partial": moving * x.sign()}.items()}
    return dict(shape=shape, probe_cost=probe_cost, memory_cost=memory_cost,
                moment=moment, bit=bit, times=times, fitted_index=index, checks=checks)


@torch.no_grad()
def experiment(seed):
    torch.set_num_threads(1)
    xs, ys, dx = model.grid_xy()
    args = dict(k_rim=model.make_gaussian_kernel(dx), k_disk=model.make_disk_kernel(2.2, dx),
                xs=xs, ys=ys, mode="full_predictive")
    meta = model.family_metadata(FAMILY, seed)

    def step(st, t):
        return model.step_organism(st, env=model.ecology_env(meta, t), t=t, **args)

    parent = model.make_initial_state()
    for t in range(1, START + 1):
        parent = step(parent, t)
    angle = math.pi * ((seed - SEEDS.start) + 0.5) / len(SEEDS)
    normal = (math.cos(angle), math.sin(angle))
    order = 1 if seed % 2 else -1
    return dict(seed=seed, fork=trace(parent, meta, START), order=order, normal=normal,
                panels=[transfer(parent, normal, shape, order, step) for shape in ("halves", "quadrants")])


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
    with ProcessPoolExecutor(max_workers=4) as pool:
        rows = list(pool.map(experiment, SEEDS))
    for r, original in zip(rows, sorted(originals, key=lambda x: x["seed"]), strict=True):
        if r["fork"]["pi"] != original["fork_Pi"] or r["fork"]["target"] != original["fork_target_w_signed"]:
            raise ValueError("Native fork mismatch")
    report = dict(status="engineering_only", governance=FLAGS, python=platform.python_version(),
                  torch=torch.__version__, family=FAMILY, rows=rows,
                  sha256={p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in
                          (Path(__file__), Path(__file__).with_name("aci_port_mirror.py"), manifest, archive)})
    print(json.dumps(report, allow_nan=False, separators=(",", ":")))


if __name__ == "__main__":
    main()
