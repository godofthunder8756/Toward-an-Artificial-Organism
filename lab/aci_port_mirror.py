"""Exploratory F5 counterfactuals. Run from the repository root with -m lab.aci_port_mirror."""
from __future__ import annotations

import hashlib
import json
import platform
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from unittest.mock import patch

import torch

from embodied_predictive_field_v1 import organism as model

ROOT = Path(__file__).resolve().parents[1]
FAMILY = "F5_heldout_double_shift"
SEEDS = range(26116, 26132)
DELAYS = (0, 1, 5, 16, 32)
FLAGS = dict(
    bounded_finite_horizon=True, open_ended_goal_preservation=False,
    minimal_distress_exposure=True, sandboxed_research_world=True,
    physical_hardware_fabricated=False, physical_biochemistry_synthesized=False,
    thermodynamic_closure_claimed=False, c7_phenomenal_claim_made=False,
)


def swap(state):
    intra = state["intra"].clone()
    intra[15:17] = intra[15:17].flip(0)
    return {**state, "intra": intra}


def bias(state, direction, fraction):
    """Move a fraction of available precision toward a fixed, addressed port."""
    if direction not in (-1, 1) or not 0 < fraction <= 1:
        raise ValueError("Invalid port or transfer fraction")
    intra = state["intra"].clone()
    dest, src = (15, 16) if direction == 1 else (16, 15)
    amount = fraction * torch.minimum(1 - intra[dest], intra[src] - 0.02).clamp_min(0)
    intra[dest] += amount
    intra[src] -= amount
    return {**state, "intra": intra}


def motor(state):
    return torch.stack((state["px"], state["py"])).flatten()


def cosine(a, b):
    den = float(a.norm() * b.norm())
    if den == 0:
        return None
    return float(a.dot(b)) / den


def trace(state, meta, t):
    intra = state["intra"]
    c = intra[0] + intra[1]
    weights = c / (c.sum() + 1e-8)
    k = meta["mod"]
    return dict(t=t, pi=[float((weights * p).sum()) for p in intra[15:17]],
                target=float((weights * (intra[3+k] - intra[9+k])).sum()) * meta["pol2"])


def pulse_train(step, parent, start, external, order, strength):
    """Four consecutive steps. The signed sum cancels constant and linear drift."""
    st = parent
    receipt = torch.zeros_like(motor(st))
    for offset, sign in enumerate((1, -1, -1, 1)):
        direction = order * sign
        if strength:
            st = bias(st, direction, strength)
        st = step(st, start + offset, external)
        receipt += direction * motor(st)
    return st, receipt


def live_readout(step, state, start):
    """No branch read by the observer. Only the scorer executes the unchosen last pulse."""
    results = []
    for first in (1, -1):
        parent, memory = pulse_train(step, state, start, False, first, 0.6)
        for second in (1, -1):
            for internal, external in ((True, False), (False, True), (False, False), (True, True)):
                current = swap(parent) if internal else parent
                end, response = pulse_train(step, current, start + 4, external, second, 0.6)
                score = cosine(memory, response)
                y = slice(memory.numel() // 2, None)
                scalar = float(memory[y].sum() * response[y].sum())
                pooled = float(memory.view(2, -1).sum(1).dot(response.view(2, -1).sum(1)))
                pi_before = float((parent["intra"][15] - parent["intra"][16]).sum())
                pi_now = float((current["intra"][15] - current["intra"][16]).sum())
                pi_after = float((end["intra"][15] - end["intra"][16]).sum())
                plus = motor(step(bias(end, 1, 0.3), start + 8, external))
                minus = motor(step(bias(end, -1, 0.3), start + 8, external))
                results.append(dict(first=first, second=second, internal=internal, external=external,
                                    alignment=score, scalar_y_product=scalar,
                                    pooled_xy_product=pooled, immediate_pi_product=pi_before * pi_now,
                                    named_pi_product=pi_before * pi_after,
                                    choice_margin=float(memory.dot(plus - minus))))
    return results


@torch.no_grad()
def experiment(seed):
    torch.set_num_threads(1)
    meta = model.family_metadata(FAMILY, seed)
    xs, ys, dx = model.grid_xy()
    args = dict(k_rim=model.make_gaussian_kernel(dx), k_disk=model.make_disk_kernel(2.2, dx),
                xs=xs, ys=ys, mode="full_predictive")

    def step(st, t, external=False, env=None):
        if env is None:
            env = model.ecology_env(meta, t)
        if external:
            env = {**env, "corrupt": {"1": "2", "2": "1"}[env["corrupt"]]}
        return model.step_organism(st, env=env, t=t, **args)

    state = model.make_initial_state()
    fork = meta["t_fork"]
    history = []
    for t in range(1, fork + 1):
        state = step(state, t)
        if t in (400, 426, 450, 502, 503, 530, 560, fork):
            history.append(trace(state, meta, t))

    # Reverse only the target plume pair. All other input and the parent are identical.
    start = fork + 1
    env = model.ecology_env(meta, start)
    poles = list(env["q_specs"])
    poles[meta["mod"]] = poles[meta["mod"]][::-1]
    reversed_env = {**env, "q_specs": poles}
    neutral = {**env, "q_specs": None, "q_uniform": (0., 0., 0.)}
    c = state["intra"][0] + state["intra"][1]
    projection = meta["safe_dir"] * c / c.sum()
    contrasts = {}
    for name, parent in (("original", state), ("trust_swap", swap(state))):
        py = step(parent, start)["py"]
        contrasts[name] = {
            key: float(((py - step(parent, start, env=other)["py"]) * projection).sum())
            for key, other in (("target_exchange", reversed_env), ("all_cues_off", neutral))
        }

    def response(st, t, external):
        return (motor(step(bias(st, 1, 0.1), t, external))
                - motor(step(bias(st, -1, 0.1), t, external)))

    reference = response(state, start, False)
    twins = [swap(state), state]
    observations = []
    worst = 0.
    for delay in range(max(DELAYS) + 1):
        t = start + delay
        after = [step(st, t, bool(j)) for j, st in enumerate(twins)]
        aligned = swap(after[0])
        discrepancy = max(float((aligned[k] - after[1][k]).abs().max()) for k in model.STATE_KEYS)
        worst = max(worst, discrepancy)
        if delay in DELAYS:
            pair = []
            for j, st in enumerate(twins):
                external = bool(j)
                delta = response(st, t, external)
                # Predict the direction of a different, one-sided intervention one step later.
                later = motor(step(bias(after[j], 1, 0.6), t + 1, external))
                baseline = motor(step(after[j], t + 1, external))
                pair.append(dict(
                    response_norm=float(delta.norm()), alignment=cosine(reference, delta),
                    next_alignment=cosine(reference, later - baseline),
                    named_pi=trace(st, meta, t - 1)["pi"],
                ))
            observations.append(dict(delay=delay, self_swap=pair[0], interface_swap=pair[1]))
        twins = after

    sequential = []
    for order in (1, -1):
        for strength in (0., 0.1, 0.6):
            _, a = pulse_train(step, swap(state), start, False, order, strength)
            _, b = pulse_train(step, state, start, True, order, strength)
            sequential.append(dict(order=order, fraction=strength, self_swap=cosine(reference, a),
                                   interface_swap=cosine(reference, b)))

    live = live_readout(step, state, start)
    # Worker-local counterfactual only. Reuse exactly the same frozen prefix.
    with patch.object(model, "CORRUPT_POLE_GAIN", 1.0):
        equal_gain = live_readout(step, state, start)

    return dict(seed=seed, initial_bad=meta["ch_a"], history=history, contrasts=contrasts,
                reference_norm=float(reference.norm()), worst_aligned_error=worst,
                paired=observations, sequential=sequential, live=live, equal_gain=equal_gain)


def main():
    manifest = ROOT / "PHASE12A_PREDICTIVE_FIELD_FREEZE_v1.json"
    for name, expected in json.loads(manifest.read_bytes())["file_hashes_sha256"].items():
        if hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != expected:
            raise ValueError(f"Frozen source mismatch: {name}")
    archive = ROOT / "embodied_predictive_field_results_v1" / "confirmatory" / "raw_trials.json"
    trials = json.loads(archive.read_bytes())["trials"]
    originals = [r for r in trials if r["family"] == FAMILY and r["mode"] == "full_predictive"]
    if sorted(r["seed"] for r in originals) != list(SEEDS):
        raise ValueError("Incomplete or duplicate F5 archive")
    with ProcessPoolExecutor(max_workers=4) as pool:
        rows = list(pool.map(experiment, SEEDS))
    for row, original in zip(rows, sorted(originals, key=lambda r: r["seed"]), strict=True):
        last = row["history"][-1]
        if last["pi"] != original["fork_Pi"] or last["target"] != original["fork_target_w_signed"]:
            raise ValueError(f"Fork mismatch: {row['seed']}")
    report = dict(status="exploratory_known_F5", governance=FLAGS, python=platform.python_version(),
                  torch=torch.__version__, family=FAMILY, rows=rows,
                  sha256={p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                          for p in (Path(__file__), manifest, archive)})
    print(json.dumps(report, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
