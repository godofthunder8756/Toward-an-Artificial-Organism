"""Post hoc transfer of logged cost decisions into bounded native F5 steps."""
from __future__ import annotations

import gzip
import hashlib
import json
import platform
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import torch

from lab import aci_stakes as study

base = study.parent.base
SOURCE = study.HERE / "aci_stakes_results.json.gz"
REFERENCE = study.parent.ARCHIVE
END = study.parent.END


def dose(p, loss):
    """Minimize p*(1-d)^2 + (1-p)*(1+loss*d)^2 for a local scalar error."""
    if not 0 <= p <= 1 or loss <= 0:
        raise ValueError("Invalid success probability or cost")
    return max(0., (p - loss * (1 - p)) / (p + loss**2 * (1 - p)))


def actions(values, trial, fit):
    choices = {arm: [float(x) for x in bits] for arm, bits in trial["decisions"].items()}
    loss = fit["losses"][trial["context"]]
    reliability = [fit["reliability"][study.band(v)] for v in values]
    choices["squared_gate"] = [float(v != 0 and p > 1 - 1 / (1 + loss)**2)
                               for v, p in zip(values, reliability, strict=True)]
    choices["dose"] = [dose(p, loss) if v else 0. for v, p in zip(values, reliability, strict=True)]
    choices["bit_dose"] = [dose(fit["coarse"][int(abs(v) == 1)], loss) if v else 0. for v in values]
    choices["pooled_dose"] = [dose(fit["pooled"], loss) if v else 0. for v in values]
    return choices


def transfer(state, record, trials, fit, step, *, subset=None):
    active = tuple(torch.tensor(record["unmeasured"]).T)
    eff = state["intra"][2]
    # Equal worst-case allocation, including reserve and nonproductive work.
    amount = torch.minimum(eff[active] / 10, state["S"][active] / (18 * base.K))
    bill = torch.zeros_like(eff)
    bill[active] = 9 * base.K * amount
    paid = base.debit(state, bill)
    target = step(paid, END + 1)
    values = record["outcomes"]["graded"]["prediction"]
    truth = torch.tensor(record["truth"], dtype=torch.float64)
    direction = torch.tensor(values, dtype=torch.float64).sign()
    rows = []
    for trial in trials:
        policies = actions(values, trial, fit)
        if subset is not None:
            policies = {name: policies[name] for name in subset}
        # Cost and true wiring enter the scorer only after action selection.
        loss = study.COSTS[trial["context"]]
        result = torch.where(direction == truth, 1., -float(loss)).double()
        scores = {}
        cache = {}
        for name, policy in policies.items():
            key = tuple(policy)
            if key not in cache:
                deficit = amount * (1 - torch.tensor(policy, dtype=torch.float64) * result)
                intra = state["intra"].clone()
                intra[2][active] -= deficit
                if (intra[2] < 0).any() or (deficit < 0).any():
                    raise ValueError("Unbounded intervention")
                out = step({**paid, "intra": intra}, END + 1)
                cache[key] = dict(dose=sum(policy) / len(policy), gain=float(deficit.norm()),
                                  motor=float((base.motor(out) - base.motor(target)).norm()),
                                  catalyst=float((base.catalyst(out) - base.catalyst(target)).norm()))
            scores[name] = cache[key]
        rows.append(dict(context=trial["context"], scores=scores))
    return dict(paid=float(bill.sum()), trials=rows)


def charged_state(state, record, order):
    """Replay the actual historical probe bills using only the three measured signs."""
    signal = torch.zeros_like(state["S"])
    coords = sorted(record["anchors"] + record["third"])
    signal[tuple(torch.tensor(coords).T)] = torch.tensor(record["signals"], dtype=signal.dtype)
    for key, cost in (("anchors", "first_cost"), ("third", "third_cost")):
        sites = torch.zeros_like(signal, dtype=torch.bool)
        sites[tuple(torch.tensor(record[key]).T)] = True
        state, observed, paid = study.parent.observe(state, signal, sites, order)
        if paid != record[cost] or not torch.equal(observed[sites], signal[sites]):
            raise ValueError("Reconstructed probe mismatch")
    return state


@torch.no_grad()
def experiment(args):
    row, previous, fit, trials, evaluate = args
    torch.set_num_threads(1)
    seed = row["seed"]
    model = base.model
    meta = model.family_metadata(base.FAMILY, seed)
    xs, ys, dx = model.grid_xy()
    kwargs = dict(k_rim=model.make_gaussian_kernel(dx), k_disk=model.make_disk_kernel(2.2, dx),
                  xs=xs, ys=ys, mode="full_predictive")

    def step(st, t):
        return model.step_organism(st, env=model.ecology_env(meta, t), t=t, **kwargs)

    parent = model.make_initial_state()
    for t in range(1, base.START + 1):
        parent = step(parent, t)
    if base.trace(parent, meta, base.START) != previous["fork"]:
        raise ValueError("Native fork mismatch")
    results = []
    for panel in row["panels"]:
        shape = panel["shape"]
        original = base.layout(parent, previous["normal"], shape)
        state, memory, _, _ = base.acquire(parent, original, previous["order"])
        for t in range(base.START + 1, END + 1):
            state, memory = base.carry(step, state, memory, t)
        for frame, record in panel["frames"].items():
            if "skipped" in record:
                continue
            paid = charged_state(state, record, previous["order"])
            selected = [r for r in trials if r["shape"] == shape and r["frame"] == frame]
            if [r["context"] for r in selected] != list(range(4)):
                raise ValueError("Incomplete context grid")
            results.append(dict(shape=shape, frame=frame,
                                **evaluate(paid, record, selected, fit, step, previous["order"])))
    return dict(seed=seed, cases=results)


def evaluate_all(state, record, trials, fit, step, order):
    return transfer(state, record, trials, fit, step)


def main(evaluate=evaluate_all, source=None):
    data = json.loads(gzip.decompress(SOURCE.read_bytes()))
    rows = study.records()
    panel = data["panels"][0]
    if (data["governance"] != base.FLAGS or panel["costs"] != list(study.COSTS)
            or panel != study.score(rows, list(study.COSTS))):
        raise ValueError("Cost decisions did not reproduce")
    prior = json.loads(REFERENCE.read_bytes())
    if hashlib.sha256(REFERENCE.read_bytes()).hexdigest() != json.loads(
            gzip.decompress(study.SOURCE.read_bytes()))["sha256"][REFERENCE.name]:
        raise ValueError("Carried-map archive mismatch")
    manifest = base.ROOT / "PHASE12A_PREDICTIVE_FIELD_FREEZE_v1.json"
    for path in (manifest, Path(base.__file__), study.HERE / "aci_port_mirror.py"):
        if hashlib.sha256(path.read_bytes()).hexdigest() != prior["sha256"][path.name]:
            raise ValueError(f"Source mismatch: {path.name}")
    for name, digest in json.loads(manifest.read_bytes())["file_hashes_sha256"].items():
        if hashlib.sha256((base.ROOT / name).read_bytes()).hexdigest() != digest:
            raise ValueError(f"Frozen source mismatch: {name}")
    jobs = [(row, prev, panel["fit"], [t for t in panel["trials"] if t["seed"] == row["seed"]], evaluate)
            for row, prev in zip(rows[8:], prior["rows"][8:], strict=True)]
    with ProcessPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(experiment, jobs))
    sources = [Path(__file__), SOURCE]
    if source is not None:
        sources.append(Path(source))
    print(json.dumps(dict(status="engineering_only", governance=base.FLAGS, python=platform.python_version(),
                          torch=torch.__version__, rows=results,
                          sha256={p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                                  for p in sources}), allow_nan=False, separators=(",", ":")))


if __name__ == "__main__":
    main()
