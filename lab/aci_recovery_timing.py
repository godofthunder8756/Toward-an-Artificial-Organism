"""Matched native retry debits with immediate and one-operation-late ideal recovery."""
from concurrent.futures import ProcessPoolExecutor
import gzip
import hashlib
import json
from itertools import product

import torch

from lab import aci_write_consequences as cuts

economy = cuts.economy
v6 = economy.v6


def retry(st, t, advance, delayed):
    intact, missed, cost = cuts.cut_step(st, t, advance, with_charge=True)
    # Hold the extra material debit identical across the two branches.
    site = v6.site(intact)
    full = advance(v6.carrier.charge(intact, site, cost), t+1)
    if not delayed:
        return full, cost, 0.
    late = advance(v6.carrier.charge(missed, site, cost), t+1)
    restored = {**late, "intra": torch.cat((late["intra"][:2], full["intra"][2:]))}
    residual = float(torch.stack([restored[k] - full[k] for k in ("px", "py")]).norm())
    return restored, cost, residual


def trajectory(parent, advance, misses, memory, delayed):
    state = parent
    steps = []
    for block in range(8):
        t = 133 + 8*block
        cost = residual = 0.
        if block in misses:
            state, cost, residual = retry(state, t, advance, delayed)
        else:
            state = advance(advance(state, t), t+1)
        for offset in range(2, 8):
            state = advance(state, t+offset)
        holding = economy.GAP_COST if memory and block < 7 else 0.
        if holding:
            state = v6.carrier.charge(state, v6.site(state), holding)
        steps.append(dict(retry=cost, memory=holding, immediate_motor_difference=residual,
                          checkpoint=economy.reuse.snapshot(state)))
    end = advance(advance(state, 197), 198)
    return end, steps


def retry_blocks(payloads, start, switched, remember):
    address = 0
    misses = []
    for i in range(8):
        linked = start ^ int(switched and i >= 4)
        block = tuple(payloads[8*i:8*(i+1)])
        receipt, retry_count, received = economy.deliver(block, address, linked, 1)
        if received != block:
            raise ValueError("Incomplete receipt")
        if retry_count:
            misses.append(i)
        if remember:
            address = receipt
    return tuple(misses)


@torch.no_grad()
def experiment(trace):
    seed, link = trace["seed"], trace["source_link"]
    parent, advance = cuts.continuing(seed, link)
    reference, _ = trajectory(parent, advance, (), False, False)
    if economy.reuse.snapshot(reference) != trace["final"]:
        raise ValueError("Native endpoint did not reproduce")
    records = []
    cache = {}
    for start, switched, remember, delayed in product(range(2), (False, True), (False, True), (False, True)):
        misses = retry_blocks(trace["payloads"], start, switched, remember)
        key = misses, remember, delayed
        if key not in cache:
            cache[key] = trajectory(parent, advance, *key)
        end, steps = cache[key]
        if delayed:
            early = cache[misses, remember, False][0]
            motor = float(torch.stack([end[k] - early[k] for k in ("px", "py")]).norm())
        else:
            motor = 0.
        records.append(dict(start=start, switched=switched, remember=remember, delayed=delayed,
                            misses=misses, steps=steps, final=economy.reuse.snapshot(end),
                            motor_vs_immediate=motor, hashes=v6.body.state_tensor_sha256(end)))
    return dict(seed=seed, source_link=link, initial=trace["initial"]["reserve"],
                free_reference=trace["final"]["reserve"], records=records)


def run():
    raw = cuts.SOURCE.read_bytes()
    data = json.loads(gzip.decompress(raw))
    with ProcessPoolExecutor(max_workers=4) as pool:
        rows = list(pool.map(experiment, [r["trace"] for r in data["rows"]]))
    return dict(status="engineering_only", governance=v6.FLAGS,
                source_sha256=hashlib.sha256(raw).hexdigest(), rows=rows)


if __name__ == "__main__":
    print(json.dumps(run(), allow_nan=False, separators=(",", ":")))
