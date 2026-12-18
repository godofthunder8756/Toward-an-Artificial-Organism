"""Post hoc schedule sensitivity on v6 engineering histories only."""
from __future__ import annotations

from concurrent.futures import ProcessPoolExecutor
import gzip
import hashlib
import json
from pathlib import Path
from statistics import mean

import torch

from active_self_perception_v6 import study as v6

ARCHIVE = Path(__file__).resolve().parents[1] / "active_self_perception_results_v6" / "engineering" / "raw.json.gz"


def calendars(schedule):
    early = []
    for port in (0, 1):
        early.extend([j for j, event in enumerate(schedule) if event[0] == port][:2])
    return {"first_four_balanced": sorted(early), "first_eight": list(range(8)),
            "last_eight": list(range(24, 32)), "first_sixteen": list(range(16)), "all": list(range(32))}


def budget(parent, step, schedule, link, slots, seed, twin):
    state = parent
    memory = v6.Accumulator()
    for i, (port, ratios, q, path, noise) in enumerate(schedule):
        if i in slots:
            state = v6.carrier.charge(state, v6.site(state), v6.native.PRICE)
            reading = v6.read(q, ratios[port], path, noise)
        out = step(state, v6.BEGIN+i+1, q/ratios[link])
        if i in slots:
            c = state["intra"][:2].sum(0)
            change = float(((out["S"]-state["S"]) * c).sum()/c.sum())
            memory.update(port, reading, change)
        state = out
    selected = memory.select()
    deposited = v6.carrier.charge(state, v6.site(state), v6.carrier.WRITE)
    current, address = v6.transport(deposited, step, -v6.carrier.DELAY)
    if len(slots) == 32 and v6.body.state_tensor_sha256(current) != twin["state_hashes"]:
        raise ValueError("Full-cost trajectory did not reproduce")
    port = int(address[selected].argmax())
    paid = v6.carrier.charge(current, v6.site(current), v6.native.PRICE)
    current, bits = v6.transport(paid, step, 0)
    errors = {}
    scored = []
    for _, _, a, b, q, ratios, path, noise in v6.probes(seed, "engineering"):
        pair = (a, b)
        ratio = ratios[pair[link]]
        bit = int(v6.read(q, ratios[pair[port]], path, noise) > .055)
        action = "world" if int(bits[bit].argmax()) else "sensor"
        scored.append((pair[link], action))
        if pair[link] not in errors:
            errors[pair[link]] = {}
            for choice in v6.native.ACTIONS:
                _, out = v6.native.repair(current, step, q*ratio, q/ratio, choice)
                errors[pair[link]][choice] = out["S"]
    return dict(port=port, charge=(len(slots)+1)*v6.native.PRICE+v6.carrier.WRITE,
                slots=slots, decisions=scored), errors


@torch.no_grad()
def experiment(record):
    seed = record["seed"]
    if seed not in v6.PHASES["engineering"]:
        raise ValueError("Engineering histories only")
    torch.set_num_threads(1)
    meta = v6.body.family_metadata("F1_bait_trap_corrupt", seed)
    xs, ys, dx = v6.body.grid_xy()
    kwargs = dict(mode="full_predictive", k_rim=v6.body.make_gaussian_kernel(dx),
                  k_disk=v6.body.make_disk_kernel(2.2, dx), xs=xs, ys=ys)

    def step(state, t, supply=1.):
        env = v6.body.ecology_env(meta, t)
        env["s_amp"] *= supply
        return v6.body.step_organism(state, env=env, t=t, **kwargs)

    parent = v6.body.make_initial_state()
    for t in range(1, v6.BEGIN+1):
        parent = step(parent, t)
    schedule = list(v6.schedule(seed))
    rows = []
    for twin in record["twins"]:
        link = twin["link"]
        free = parent
        for i, (_, ratios, q, _, _) in enumerate(schedule):
            free = step(free, v6.BEGIN+i+1, q/ratios[link])
        for t in range(165, 181):
            free = step(free, t)
        free, _ = v6.transport(v6.carrier.charge(free, v6.site(free), v6.native.PRICE), step, 0)
        _, intact = v6.native.repair(free, step, 1., 1., "abstain")
        fixed = mean(twin["outcomes"][t["branch"]][t["uncalibrated"]]["free"]
                     / twin["outcomes"][t["branch"]]["abstain"]["free"] for t in twin["trials"])
        methods = {}
        for name, slots in calendars(schedule).items():
            result, fields = budget(parent, step, schedule, link, slots, seed, twin)
            losses = {}
            for i, options in fields.items():
                ref = twin["outcomes"][f"stable:{i}"]
                losses[i] = {}
                for choice, value in options.items():
                    err = float((value-intact["S"]).norm())
                    if name == "all" and abs(err-ref[choice]["common"]) > 1e-12:
                        raise ValueError("Full-cost repair did not reproduce")
                    losses[i][choice] = err/ref["abstain"]["free"]
            methods[name] = dict(result, errors=losses,
                                 mean=mean(losses[i][action] for i, action in result["decisions"]),
                                 floor=mean(min(options.values()) for options in losses.values()))
        rows.append(dict(seed=seed, link=link, fixed=fixed, methods=methods))
    return rows


def run():
    raw = ARCHIVE.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    if digest != "65d7a86c0abde48cb55fc5d4af2b72165cc3bd4a43f29129000a401db6abd7c7":
        raise ValueError("Engineering archive changed")
    with ProcessPoolExecutor(max_workers=4) as pool:
        groups = list(pool.map(experiment, json.loads(gzip.decompress(raw))["rows"]))
    return dict(status="engineering_only", archive_sha256=digest, governance=v6.FLAGS,
                rows=[r for group in groups for r in group])


if __name__ == "__main__":
    print(json.dumps(run(), allow_nan=False, indent=2))
