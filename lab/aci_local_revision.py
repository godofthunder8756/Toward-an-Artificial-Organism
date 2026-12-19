"""Exploratory local correction after the third paid carried-map reading."""
from __future__ import annotations

import hashlib
import json
import math
import platform
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import torch

from lab import aci_carried_map as base

HERE = Path(__file__).parent
ARCHIVE = HERE / "aci_carried_map_results.json"
END = base.START + max(base.DELAYS)


def squared_distances(mask):
    rows, cols = torch.where(mask)
    y = torch.arange(mask.shape[0])[:, None]
    x = torch.arange(mask.shape[1])[None, :]
    return (y - rows[:, None, None]).square() + (x - cols[:, None, None]).square()


def revise(prior, anchors, check):
    """Use just the initial prediction, two readings and a disjoint third reading."""
    if (anchors * check).any() or anchors.count_nonzero() != 2 or check.count_nonzero() != 1:
        raise ValueError("Expected two anchors and a separate challenge")
    fresh = anchors + check
    seen = fresh != 0
    distances = squared_distances(seen).double()
    weights = 1 / distances.clamp_min(1)
    interpolation = (weights * fresh[seen][:, None, None]).sum(0) / weights.sum(0)
    blind = torch.zeros_like(prior)
    opposed = bool((check * prior < 0).any())
    # A correction is about the old rule, not the raw sign at the new site.
    # Keep equidistant sites neutral between the two competing explanations.
    if opposed:
        d_check = squared_distances(check != 0)[0].double()
        d_old = squared_distances(anchors != 0).amin(0).double()
        contrast = (d_check - d_old) / (d_check + d_old)
        disputed = d_check < d_old
    else:
        contrast = torch.ones_like(prior)
        disputed = torch.zeros_like(seen)
    predictions = {
        "split": blind,
        "unchanged": prior,
        "global_veto": blind if opposed else prior,
        "local_veto": prior.masked_fill(disputed, 0.),
        "local_flip": prior * contrast.sign(),
        "graded": prior * contrast,
        "interpolate": interpolation,
    }
    # Measured locations receive the same action in every arm. No arm gets
    # credit for copying the three observed answers into its scored region.
    return {name: torch.where(seen, fresh, value) for name, value in predictions.items()}


def observe(state, access, sites, order):
    readings, bill = base.probe(state, access, order, sites)
    memory = base.learn(readings, order)
    cost = bill + base.K * memory.sum(0)
    return base.debit(state, cost), (memory[0] - memory[1]).sign(), float(cost.sum())


def evaluate(state, prior, anchors, check, access, step):
    predictions = revise(prior, anchors, check)
    unmeasured = (base.catalyst(state) > 0.1) & (anchors == 0) & (check == 0)
    if not unmeasured.any():
        raise ValueError("No unmeasured sites")
    eff = state["intra"][2]
    amount = torch.minimum(0.5 * eff, state["S"] / (2 * base.K))
    paid = base.debit(state, base.K * amount)
    target = step(paid, END + 1)
    outcomes = {}
    for name, estimate in predictions.items():
        # Same efference repair as the parent study. Observe catalyst transport
        # as well as polarization on this very same step.
        share = (1 + estimate * access) / 2
        intra = state["intra"].clone()
        intra[2] = eff - amount + share * amount
        out = step({**paid, "intra": intra}, END + 1)
        outcomes[name] = dict(
            prediction=estimate[unmeasured].tolist(),
            delivery=float((share * amount).sum() / amount.sum()),
            motor_error=float((base.motor(out) - base.motor(target)).norm()),
            catalyst_error=float((base.catalyst(out) - base.catalyst(target)).norm()),
        )
    return dict(unmeasured=unmeasured.nonzero().tolist(), truth=access[unmeasured].tolist(),
                repair_paid=float((base.K * amount).sum()), outcomes=outcomes)


def branch(state, templates, access, order, step, historical):
    sites = base.sentinel_sites(state, templates, True)
    charged, anchors, first_cost = observe(state, access, sites, order)
    prior, ties = base.revise(templates, anchors)
    c = base.catalyst(charged)
    eligible = ~sites & (c > 0.1) & (prior != 0)
    if not eligible.any():
        if historical is not None and "skipped" not in historical:
            raise ValueError("Unexpected skipped historical case")
        return dict(skipped="no testable third location", ties=ties, first_cost=first_cost)
    priority = squared_distances(sites).amin(0) * c
    third = torch.zeros_like(sites)
    third.view(-1)[int(priority.masked_fill(~eligible, -1.).argmax())] = True
    paid, check, last_cost = observe(charged, access, third, order)
    opposed = bool((check * prior < 0).any())
    if historical is not None:
        old = historical["spread"]
        if old["agrees"] == opposed or last_cost != old["cost"]:
            raise ValueError("Historical probe mismatch")
        # Validate the old action before matching the measured sites across arms.
        reference = base.score(paid, {"unchecked": prior}, {"actual": access}, step, END + 1)
        if reference["actual"]["unchecked"] != old["outcomes"]["unchecked"]:
            raise ValueError("Historical motor branch mismatch")
    return dict(ties=ties, opposed=opposed, first_cost=first_cost, third_cost=last_cost,
                anchors=sites.nonzero().tolist(), third=third.nonzero().tolist(),
                signals=(anchors + check)[sites | third].tolist(),
                **evaluate(paid, prior, anchors, check, access, step))


def panel(parent, seed, shape, normal, order, step, previous):
    original = base.layout(parent, normal, shape)
    origin = base.model.centroid_phys(base.catalyst(parent))
    state, memory, _, _ = base.acquire(parent, original, order)
    moments, _ = base.reduce_map(state, memory)
    index, coefficients = base.fit_template(state, memory, moments)
    for t in range(base.START + 1, END + 1):
        state, memory = base.carry(step, state, memory, t)
    templates = base.candidates(state, index, coefficients, origin)
    moving = base.layout(state, normal, shape)
    x, y = base.relative(state)
    # New changes are withheld from the controller, not new ecological families.
    angle = 2 * math.pi * ((seed * 7) % 16) / 16
    radius2 = (x - 2 * math.cos(angle)).square() + (y - 2 * math.sin(angle)).square()
    rng = torch.Generator().manual_seed(71000 + seed)
    signs = 2 * torch.randint(2, moving.shape, generator=rng) - 1
    layouts = dict(body=moving, world=original, reversed=-moving,
                   partial=moving * x.sign(), island=moving * (radius2 - 4).sign(),
                   mosaic=moving * signs)
    frames = {}
    for frame, access in layouts.items():
        prior = previous["checks"][frame]["targeted"]["challenge"] if frame in previous["checks"] else None
        frames[frame] = branch(state, templates, access, order, step, prior)
    return dict(shape=shape, frames=frames)


@torch.no_grad()
def experiment(previous):
    torch.set_num_threads(1)
    seed = previous["seed"]
    model = base.model
    xs, ys, dx = model.grid_xy()
    args = dict(k_rim=model.make_gaussian_kernel(dx), k_disk=model.make_disk_kernel(2.2, dx),
                xs=xs, ys=ys, mode="full_predictive")
    meta = model.family_metadata(base.FAMILY, seed)

    def step(state, t):
        return model.step_organism(state, env=model.ecology_env(meta, t), t=t, **args)

    parent = model.make_initial_state()
    for t in range(1, base.START + 1):
        parent = step(parent, t)
    if base.trace(parent, meta, base.START) != previous["fork"]:
        raise ValueError("F5 fork mismatch")
    return dict(seed=seed, panels=[
        panel(parent, seed, p["shape"], previous["normal"], previous["order"], step, p)
        for p in previous["panels"]])


def main():
    source = json.loads(ARCHIVE.read_bytes())
    if source["governance"] != base.FLAGS or [r["seed"] for r in source["rows"]] != list(base.SEEDS):
        raise ValueError("Unexpected carried-map archive")
    manifest = base.ROOT / "PHASE12A_PREDICTIVE_FIELD_FREEZE_v1.json"
    for name, digest in json.loads(manifest.read_bytes())["file_hashes_sha256"].items():
        if hashlib.sha256((base.ROOT / name).read_bytes()).hexdigest() != digest:
            raise ValueError(f"Frozen source mismatch: {name}")
    for path in (manifest, Path(base.__file__), HERE / "aci_port_mirror.py"):
        if hashlib.sha256(path.read_bytes()).hexdigest() != source["sha256"][path.name]:
            raise ValueError(f"Parent source mismatch: {path.name}")
    with ProcessPoolExecutor(max_workers=4) as pool:
        rows = list(pool.map(experiment, source["rows"]))
    hashes = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in (Path(__file__), ARCHIVE)}
    print(json.dumps(dict(status="engineering_only", governance=base.FLAGS, python=platform.python_version(),
                          torch=torch.__version__, family=base.FAMILY, rows=rows, sha256=hashes),
                     separators=(",", ":"), allow_nan=False))


if __name__ == "__main__":
    main()
