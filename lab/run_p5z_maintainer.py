"""Test a persistent state-dependent maintenance topology with two live consumers."""

import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
import json
import multiprocessing
from pathlib import Path
from statistics import median
import time
from unittest.mock import patch

import numpy as np
import torch

import run_p5q_shared as shared
import run_p5s_streaming as streaming
from run_p5t_restore import clean_training_states
from run_p5u_functional import output_values
from run_p5v_allocation import read_file, save_file
from run_p5w_independent import categorical, independent_runner
from run_p5x_row_local import RowLocalWorld
from tools.provenance import record
from trackc_swap.learned_control import normalize
from trackc_swap.monitor_forecast import SEEDS, sha

OUT = Path("p5z_maintainer/discovery")
OFFSETS = range(1200, 1208)
ARMS = ("FULL", "INTACT", "HALT", "FIXED", "YOKE", "RESCUE", "PULSE")
PAID = ("FULL", "FIXED", "YOKE", "RESCUE", "PULSE")
WIDTH, CONNECTIONS, TICKS, DECAY = 24, 6, 16, np.float32(.75)
MAPS = WIDTH // CONNECTIONS
SOURCES = ("../docs/P5Z_PERSISTENT_MAINTAINER_PROTOCOL.md", "run_p5z_maintainer.py",
           "test_p5z_maintainer.py", *streaming.SOURCES[3:])


def wear(state, first, later, arm):
    """The map controls an amplifier bank with exactly six outputs per tick."""
    h = state.copy()
    spent = np.zeros(len(h), dtype=np.int16)
    if arm == "INTACT":
        return h, h.copy(), spent

    rows = np.arange(len(h))[:, None]
    columns = [m[:, None] * CONNECTIONS + np.arange(CONNECTIONS) for m in (first, later)]
    for tick in range(TICKS):
        h *= DECAY
        if arm in PAID:
            selected = columns[int(tick > 0)]
            h[rows, selected] /= DECAY
            spent += CONNECTIONS
        if tick == 0:
            first_state = h.copy()
    return h, first_state, spent


def features(h):
    return np.concatenate((h, h ** 2), axis=1).astype(np.float64)


def fit(h, losses):
    x = features(h)
    center, scale = x.mean(axis=0), x.std(axis=0).clip(min=.1)
    mean = losses.mean(axis=0)
    normal = (x - center) / scale
    weights = np.linalg.solve(normal.T @ normal / len(h) + .03 * np.eye(normal.shape[1]),
                              normal.T @ (losses - mean) / len(h))
    return {"center": center, "scale": scale, "mean": mean, "weights": weights,
            "fixed": np.array(mean.argmin(), dtype=np.int8)}


def route(h, rules):
    scores = (features(h) - rules["center"]) / rules["scale"] @ rules["weights"] + rules["mean"]
    return scores.argmin(axis=1).astype(np.int8)


def connectivity(arm, state, rules, donor=None, rescue=None):
    default = np.full(len(state), rules["fixed"], dtype=np.int8)
    if arm in ("INTACT", "HALT"):
        empty = np.full(len(state), -1, dtype=np.int8)
        return empty, empty, empty
    if arm == "FIXED":
        return default, default, default
    plan = route(state if donor is None else donor, rules)
    installed = plan if rescue is None else rescue
    return plan, installed, default if arm == "PULSE" else installed


@torch.no_grad()
def head_values(h, raw, controller, stats, params):
    suffix = normalize(shared.original_slots(raw), *stats)[:, 6:9]
    local = torch.from_numpy(raw[:, 6:].reshape(len(raw), 10).astype(np.float32))
    p = tuple(torch.as_tensor(x, dtype=torch.float32) for x in params)
    return output_values(torch.from_numpy(h), suffix, local, controller, p).numpy()


def quality(actual, intact, scale):
    error = ((actual - intact) / scale) ** 2
    return np.column_stack((error[:, 0], error[:, 1:].mean(axis=1)))


def development(seed, controller, stats, params):
    runs = json.loads(streaming.P5R.read_text(encoding="utf-8"))["runs"]
    source = next(r["train"] for r in runs if r["seed"] == seed)
    with np.load(source["path"], allow_pickle=False) as archive:
        raw = archive["trace"]
    h = clean_training_states(raw, controller, stats)
    intact = head_values(h, raw, controller, stats, params)
    scale = intact.std(axis=0).clip(min=.1)
    losses = []
    for m in range(MAPS):
        topology = np.full(len(h), m, dtype=np.int8)
        stable, _, _ = wear(h, topology, topology, "FIXED")
        values = head_values(stable, raw, controller, stats, params)
        losses.append(quality(values, intact, scale).mean(axis=1))
    return fit(h, np.stack(losses, axis=1)) | {"head_scale": scale}


def donors(seed, offset, n):
    rng = np.random.default_rng(np.random.SeedSequence([seed, 80300 + offset, 815]))
    order = rng.permutation(n)
    yoke = np.empty(n, dtype=np.int64)
    yoke[order] = np.roll(order, 1)
    return yoke


def batch(seed, offset, inputs, rules, arm, reference=None):
    state, direction, controller, stats, params = inputs
    n = streaming.CFG.n_envs
    prior = np.full((n, WIDTH), np.nan, dtype=np.float32)
    late, first_state = prior.copy(), prior.copy()
    proposal, installed, later = (np.full(n, -2, dtype=np.int8) for _ in range(3))
    spent = np.full(n, -1, dtype=np.int16)
    yoke = donors(seed, offset, n)
    base = streaming.Carrier

    class MaintainedCarrier(base):
        @torch.no_grad()
        def observe(self, ids, slot, samples):
            rows = ids[slot == 8]
            if len(rows):
                h = self.h[rows].numpy().copy()
                donor = reference["prior"][yoke[rows]] if arm in ("YOKE", "RESCUE") else None
                rescue = reference["installed"][rows] if arm == "RESCUE" else None
                maps = connectivity(arm, h, rules, donor, rescue)
                after, first, units = wear(h, maps[1], maps[2], arm)
                prior[rows], late[rows], first_state[rows] = h, after, first
                proposal[rows], installed[rows], later[rows] = maps
                spent[rows] = units
                self.h[rows] = torch.from_numpy(after)
            super().observe(ids, slot, samples)

    with (patch.object(streaming, "Carrier", MaintainedCarrier),
          patch.object(streaming, "make_runner", independent_runner),
          patch.object(streaming.live, "ConsumerWorld", RowLocalWorld),
          patch.object(torch, "multinomial", categorical)):
        trace, checks = streaming.batch_trace(seed, state, direction, controller, stats, params, "CARRY", offset)
    if not np.isfinite(prior).all() or (spent < 0).any():
        raise ValueError("Maintenance interval missing")
    head = head_values(late, trace["history_audit"], controller, stats, params)
    return {**trace, "prior": prior, "late": late, "first_state": first_state, "proposal": proposal,
            "installed": installed, "later": later, "spent": spent, "yoke": yoke, "head": head}, checks


def paired_audit(traces):
    full = traces["FULL"]
    return {
        "same_initial_state_and_input": all(
            np.array_equal(t[k], full[k]) for t in traces.values()
            for k in ("prior", "history_audit", "clear", "yoke", "batch")),
        "same_cost": all(np.all(t["spent"] == (CONNECTIONS * TICKS if arm in PAID else 0))
                         for arm, t in traces.items()),
        "donor_map_replay": all(
            np.array_equal(traces[arm]["proposal"], full["installed"][traces[arm]["yoke"]])
            for arm in ("YOKE", "RESCUE")),
        "exact_rescue": all(
            np.array_equal(traces["RESCUE"][k], full[k])
            for k in ("installed", "later", "first_state", "late", "head", "choice", "risk", "payoff")),
        "same_first_tick": np.array_equal(traces["PULSE"]["first_state"], full["first_state"]),
    }


def summary(traces, scale):
    intact, full, yoke = (traces[a] for a in ("INTACT", "FULL", "YOKE"))
    clear = intact["clear"]
    intact_choice = (intact["head"][:, 0] > 0).astype(np.int8)
    rows = np.arange(len(clear))
    report_col = intact_choice + 1
    cutoff = np.log(.2 / .8)
    reference = full["head"][rows, report_col] < cutoff
    control = yoke["head"][rows, report_col] < cutoff
    error = {arm: quality(t["head"], intact["head"], scale).mean(axis=0).tolist()
             for arm, t in traces.items()}
    return {
        "map_flip": float((full["installed"] != yoke["installed"]).mean()),
        "repair_flip": float(((full["head"][:, 0] > 0) != (yoke["head"][:, 0] > 0)).mean()),
        "report_flip": float((reference[clear] != control[clear]).mean()),
        "late_mse_pulse": float(((full["late"] - traces["PULSE"]["late"]) ** 2).mean()),
        "late_mse_intact": {arm: float(((t["late"] - t["prior"]) ** 2).mean()) for arm, t in traces.items()},
        "head_errors": error,
        "live": {arm: streaming.measure(t) for arm, t in traces.items()},
    }


def join(parts, key):
    return {k: np.concatenate([batch[key][k] for batch in parts]) for k in parts[0][key]}


def job(seed, directory):
    torch.set_num_threads(1)
    *inputs, source = streaming.load(seed)
    rules = development(seed, *inputs[2:])
    parts = []
    checks = {arm: [] for arm in ARMS}
    for offset in OFFSETS:
        one = {}
        for arm in ARMS:
            one[arm], audit = batch(seed, offset, inputs, rules, arm, one.get("FULL"))
            checks[arm].append(audit)
        parts.append(one)
    traces = {arm: join(parts, arm) for arm in ARMS}
    # Re-index donor rows for the combined archive.
    for t in traces.values():
        t["yoke"] += np.repeat(np.arange(len(parts)) * streaming.CFG.n_envs, streaming.CFG.n_envs)
    audits = paired_audit(traces)
    rates = {arm: sum(r[2] for r in v) / max(1, sum(r[1] for r in v)) for arm, v in checks.items()}
    valid = all(audits.values()) and all(all(r[0] for r in checks[a]) and rates[a] >= .99 for a in ARMS)
    result = {"seed": seed, "source": source, "rules": save_file(directory, seed, "router", rules),
              "arms": {a: save_file(directory, seed, a, t) for a, t in traces.items()},
              "audit": audits, "damage_application": rates, "valid": valid,
              "summary": summary(traces, rules["head_scale"])}
    print(f"{seed}: paired audits {sum(audits.values())}/{len(audits)}", flush=True)
    return result


def score(runs):
    rows = []
    for run in runs:
        s = run["summary"]
        err = s["head_errors"]
        repair, report = np.array(err["HALT"]) - err["FULL"]
        gain = min(np.mean(err[a]) - np.mean(err["FULL"]) for a in ("FIXED", "YOKE"))
        cycle = s["map_flip"] >= .10 and s["repair_flip"] >= .05 and s["report_flip"] >= .025 and s["late_mse_pulse"] >= .005
        rows.append({"seed": run["seed"], **s, "cycle": bool(cycle),
                     "benefit": bool(min(repair, report, gain) >= .005),
                     "gain_vs_halt": [float(repair), float(report)], "gain_vs_rivals": float(gain)})
    cycles, useful = (sum(r[k] for r in rows) for k in ("cycle", "benefit"))
    if tuple(r["seed"] for r in runs) != SEEDS:
        label = "INCOMPLETE"
    elif not all(r["valid"] for r in runs):
        label = "UNDETERMINED"
    elif cycles >= 6:
        label = "BOUNDED_MAINTAINER_CYCLE_DISCOVERY"
    else:
        label = "MAINTAINER_CYCLE_GATE_NOT_MET"
    return {"label": label, "cycle": cycles, "benefit": useful, "rows": rows}


def report(sc):
    lines = ["# P5z persistent maintenance routing", "", f"**{sc['label']}**.", "",
             f"Cycle gate {sc['cycle']}/{len(sc['rows'])}. Separate benefit gate {sc['benefit']}/{len(sc['rows'])}.", "",
             "| Seed | Map change | Repair flip | Report flip | Late MSE vs pulse | Repair gain vs halt | Report gain vs halt | Min gain vs fixed and yoke |",
             "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for row in sc["rows"]:
        repair, release = row["gain_vs_halt"]
        lines.append(f"| {row['seed']} | {row['map_flip']:.2%} | {row['repair_flip']:.2%} | {row['report_flip']:.2%} | "
                     f"{row['late_mse_pulse']:.5f} | {repair:+.5f} | {release:+.5f} | {row['gain_vs_rivals']:+.5f} |")
    if sc["rows"]:
        rows = sc["rows"]
        gain = median(r["live"]["FULL"]["total"] - r["live"]["HALT"]["total"] for r in rows)
        lines.extend(("", f"Median live payoff difference from halted upkeep {gain:+.5f}."))
    return "\n".join(lines) + "\n"


def verify():
    torch.set_num_threads(1)
    raw = json.loads((OUT / "raw.json").read_text(encoding="utf-8"))
    if any(sha(p) != h for p, h in (raw["sources"] | raw["provenance"]["modules_sha256"]).items()):
        raise ValueError("Source hash mismatch")
    for run in raw["runs"]:
        _, _, controller, stats, params, source = streaming.load(run["seed"])
        if source != run["source"]:
            raise ValueError("Checkpoint mismatch")
        rules = read_file(run["rules"])
        if any(not np.array_equal(x, rules[k]) for k, x in development(run["seed"], controller, stats, params).items()):
            raise ValueError("Router replay mismatch")
        traces = {arm: read_file(a) for arm, a in run["arms"].items()}
        full = traces["FULL"]
        for arm, t in traces.items():
            swap = arm in ("YOKE", "RESCUE")
            donor = full["prior"][t["yoke"]] if swap else None
            rescue = full["installed"] if arm == "RESCUE" else None
            maps = connectivity(arm, t["prior"], rules, donor, rescue)
            after, first, spent = wear(t["prior"], maps[1], maps[2], arm)
            checks = zip(("proposal", "installed", "later", "late", "first_state", "spent"),
                         (*maps, after, first, spent))
            if any(not np.array_equal(t[k], x) for k, x in checks):
                raise ValueError("Topology, wear or budget replay mismatch")
            for index, offset in enumerate(OFFSETS):
                selected = t["batch"] == offset
                values = head_values(t["late"][selected], t["history_audit"][selected], controller, stats, params)
                expected = donors(run["seed"], offset, selected.sum()) + index * selected.sum()
                if not np.array_equal(values, t["head"][selected]) or not np.array_equal(expected, t["yoke"][selected]):
                    raise ValueError("Head or donor index replay mismatch")
        if paired_audit(traces) != run["audit"] or summary(traces, rules["head_scale"]) != run["summary"]:
            raise ValueError("Intervention replay mismatch")
    scored = score(raw["runs"])
    if json.loads((OUT / "scores.json").read_text(encoding="utf-8")) != scored:
        raise ValueError("Score replay mismatch")
    if (OUT / "REPORT.md").read_bytes() != report(scored).encode():
        raise ValueError("Report replay mismatch")
    print(f"Replayed {len(raw['runs'])} fitted routers, all wear steps and scores exactly")


def write(raw):
    scored = score(raw["runs"])
    for name, content in (("raw.json", json.dumps(raw, indent=2) + "\n"),
                          ("scores.json", json.dumps(scored, indent=2) + "\n"),
                          ("REPORT.md", report(scored))):
        path = OUT / name
        tmp = path.with_suffix(".tmp")
        tmp.write_bytes(content.encode())
        tmp.replace(path)


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument("--verify", action="store_true")
    if parser.parse_args().verify:
        verify()
        return
    provenance = record("run_p5z_maintainer")
    if not provenance["tracked_tree_clean"]:
        raise SystemExit("Commit design before collection")
    directory = OUT / "artifacts"
    directory.mkdir(parents=True, exist_ok=False)
    raw = {"provenance": provenance, "sources": {p: sha(p) for p in SOURCES}, "runs": []}
    start = time.perf_counter()
    with ProcessPoolExecutor(max_workers=4, mp_context=multiprocessing.get_context("spawn")) as pool:
        for future in as_completed([pool.submit(job, seed, str(directory)) for seed in SEEDS]):
            raw["runs"].append(future.result())
            raw["runs"].sort(key=lambda r: r["seed"])
            raw["wall_seconds"] = time.perf_counter() - start
            write(raw)
    print(score(raw["runs"])["label"])


if __name__ == "__main__":
    main()
