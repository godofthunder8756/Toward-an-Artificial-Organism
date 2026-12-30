"""Retrospective single-write cuts on the continuing A1b reference histories."""
from __future__ import annotations

from concurrent.futures import ProcessPoolExecutor
import gzip
import hashlib
import json
from pathlib import Path
import sys

import torch

from lab import aci_maintenance_economy as economy

v6 = economy.v6
SOURCE = Path(__file__).with_name("aci_maintenance_economy_results.json.gz")


def apply_write(loc, fraction):
    """Reconstruct the paid update or block it after transport, retaining passive decay."""
    old = loc["intra"]
    rate = loc["c_fr"] * fraction
    eff_decay = .0015 + .50 * torch.exp(-5 * (loc["C"] + loc["M"]))
    eff = (old[2] + rate * loc["dW_eff"] - eff_decay * old[2] * loc["dt"]).clamp(0, 4.5)
    pos = (old[3:9] + rate * loc["dW_p"] - loc["do_mem"] * old[3:9]).clamp(0, 1.25)
    neg = (old[9:15] + rate * loc["dW_n"] - loc["do_mem"] * old[9:15]).clamp(0, 1.25)
    pi = old[15:17]
    confidence = (pi + rate * torch.stack((loc["dPi_1"], loc["dPi_2"]))
                  - .001 * (pi - .5) * loc["dt"] - loc["do_mem"] * pi).clamp(.02, 1)
    drives = (old[17:19] + rate * torch.stack((loc["dA_M"], loc["dA_S"]))
              - loc["do"] * old[17:19]).clamp(0, 1.2)
    return torch.cat((eff[None], pos, neg, confidence, drives))


def cut_step(state, t, advance, *, with_charge=False):
    captured = []

    def capture(frame, event, result):
        if event == "return" and frame.f_code is v6.body.step_organism.__code__ and result is not None:
            loc = frame.f_locals
            if loc["t"] != t or not torch.equal(apply_write(loc, 1), result["intra"][2:]):
                raise ValueError("Write reconstruction diverged from the native solver")
            captured.append((apply_write(loc, 0), float(loc["cog_paid"].sum())))

    previous = sys.getprofile()
    sys.setprofile(capture)
    try:
        updated = advance(state, t)
    finally:
        sys.setprofile(previous)
    (blocked, charge), = captured
    cut = {**updated, "intra": torch.cat((updated["intra"][:2], blocked))}
    return (updated, cut, charge) if with_charge else (updated, cut)


def rescheduling_bound(trace):
    # No coupling policy can recover more waste than an unbiased, costless
    # first guess incurs in expectation. Each first-write position is distinct.
    charges = sorted(trace["costs"], reverse=True)
    return sum(charges[:8]) / (2 * trace["initial"]["reserve"])


def continuing(seed, link):
    state, step = economy.reuse.setup(seed)
    exposure = list(v6.schedule(seed))
    offers = list(v6.probes(seed, "engineering"))

    def advance(st, t):
        if t <= 164:
            _, ratios, q, _, _ = exposure[t-133]
            return step(st, t, q/ratios[link])
        if t >= 183 and t % 2 == 1:
            _, _, a, b, q, ratios, _, _ = offers[(t-183)//2]
            return step({**st, "intra": scaled(st, q*ratios[(a, b)[link]])}, t, q/ratios[(a, b)[link]])
        return step(st, t)

    def scaled(st, gain):
        fields = st["intra"].clone()
        fields[2] *= (1+gain)/2
        return fields

    return state, advance


@torch.no_grad()
def experiment(trace):
    seed, link = trace["seed"], trace["source_link"]
    state, advance = continuing(seed, link)
    cuts = []
    for t in range(133, 197):
        state, cut = cut_step(state, t, advance)
        digest = hashlib.sha256(state["intra"][2:].contiguous().numpy().tobytes()).hexdigest()
        if digest != trace["payloads"][t-133]:
            raise ValueError("Continuing history changed")
        intact = advance(state, t+1)
        impaired = advance(cut, t+1)
        motor = float(torch.stack([intact[k]-impaired[k] for k in ("px", "py")]).norm())
        cuts.append(dict(step=t, increment=float((state["intra"]-cut["intra"]).norm()),
                         polarization=motor, precursor=float((intact["S"]-impaired["S"]).norm())))
    return dict(seed=seed, source_link=link, free_scheduling_bound=rescheduling_bound(trace), cuts=cuts)


def run():
    raw = SOURCE.read_bytes()
    data = json.loads(gzip.decompress(raw))
    if data["governance"] != v6.FLAGS or data["status"] != "engineering_and_analytic_only":
        raise ValueError("Unexpected screen")
    with ProcessPoolExecutor(max_workers=4) as pool:
        rows = list(pool.map(experiment, [r["trace"] for r in data["rows"]]))
    return dict(status="retrospective_engineering_only", governance=v6.FLAGS,
                source_sha256=hashlib.sha256(raw).hexdigest(), rows=rows)


if __name__ == "__main__":
    print(json.dumps(run(), allow_nan=False, separators=(",", ":")))
