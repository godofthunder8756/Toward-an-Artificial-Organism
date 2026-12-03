"""Learn when to repair or save the observer's one calibration token."""

import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
import json
import multiprocessing
from pathlib import Path
from statistics import median

import numpy as np
import torch

import run_p6o_live_observer_upkeep as live
from tools.provenance import record
from trackc_swap.calibdisc import auc
from trackc_swap.monitor_forecast import SEEDS, sha

calibration, recurrent, paired = live.calibration, live.recurrent, live.paired
prior = live.prior
OUT = Path("p6p_learned_calibration_timing/discovery")
SOURCE = live.OUT / "raw.json"
SOURCES = ("../docs/P6P_LEARNED_CALIBRATION_TIMING_PROTOCOL.md", "run_p6p_learned_calibration_timing.py",
           "test_p6p_learned_calibration_timing.py", str(SOURCE), *live.SOURCES)
MODES = ("FACTORED", "JOINT_RIDGE", "THRESHOLD_PAIR", "DAMAGE", "PORT", "INHERITED", "ALL_EARLY", "ALL_WAIT",
         "SWAP_DAMAGE", "SWAP_PORT", "HINDSIGHT")


def opportunity(seed, batch, stream, changed):
    fields = {k: np.empty(len(batch), dtype=d) for k, d in
              (("hint", np.float32), ("open", bool), ("jump", np.float32), ("lesion", bool))}
    fields["pulse_noise"] = np.empty((len(batch), 3), dtype=np.float32)
    for b in np.unique(batch):
        ids = np.flatnonzero(batch == b)
        rng = np.random.default_rng(np.random.SeedSequence([seed, int(b), stream, 85290]))
        state = rng.permutation(np.arange(len(ids)) % 2)
        fields["hint"][ids] = state * 2 - 1 + rng.normal(0., .7, len(ids))
        fields["open"][ids] = rng.random(len(ids)) < ((.10 if changed else .20) + .60 * state)
        fields["jump"][ids] = rng.normal(0., .23 if changed else .15, len(ids))
        fields["lesion"][ids] = rng.random(len(ids)) < (.65 if changed else .50)
        fields["pulse_noise"][ids] = rng.normal(0., .035, (len(ids), 3))
    return fields


def covariates(expected, observed):
    residual = np.abs(expected - observed)
    return np.column_stack((residual, residual ** 2, np.abs(expected), np.abs(observed)))


@torch.no_grad()
def paired_cases(seed, tape, config, stream, changed=False):
    args, axes, p, train, _ = config
    pulse_fit, old_cutoff, detector, _ = train
    group = tape["batch"]
    chance = opportunity(seed, group, stream, changed)
    physical = calibration.prefix(seed, tape, args, axes, pulse_fit, stream)
    old_bias, _, _, _, x, permission, first, early, expected, _ = physical
    noise = calibration.sensor(seed, group, stream)[2]
    g = axes[:, 2]
    clean = early @ g
    observed = clean * torch.from_numpy(~chance["lesion"]) + noise[:, 1]
    payload = calibration.remove(early, g)
    new_bias = (old_bias + torch.from_numpy(chance["jump"])).clamp(-.85, .85)
    late_pulse = new_bias[:, None] + new_bias.new_tensor([-1., .5, 1.]) + torch.from_numpy(chance["pulse_noise"])
    center, estimator, offset = pulse_fit
    late_measured = (late_pulse - center) @ estimator + offset
    ev = paired.previous.events_for(seed, group, stream + 1)
    shells = {k: calibration.final_carrier(x, permission, first, payload + prior_g[:, None] * g, args, axes)
              for k, prior_g in (("EARLY", expected), ("WAIT", observed))}
    donor = (shells["EARLY"][0] + torch.from_numpy(ev["jitter"])).numpy()
    out = {}
    for k, (nominal, physical_cal, late) in shells.items():
        if k == "WAIT":
            physical_cal = torch.where(torch.from_numpy(chance["open"]), late_measured, physical_cal)
        current = recurrent.fault(nominal, ev, np.arange(len(group)), donor)
        raw = nominal @ p + new_bias[:, None] * nominal.new_tensor([1., -1.])
        raw = raw + torch.from_numpy(ev["witness_noise"])
        residual = (calibration.replay_calibration(raw, physical_cal) - current @ p).abs()
        f = paired.previous.witness.predict(residual.numpy(), detector)
        valid = (torch.all(first.sum(1) * 16 == 96) and torch.all(late.sum(1) * 16 == 96)
                 and not (late.bool() & (~permission[:, 1] | first.bool())).any())
        if not valid:
            raise ValueError("Calibration scheduler exceeded the matched upkeep budget")
        out[k] = {"loss": (physical_cal - new_bias).square().numpy(), "fault_probability": f}
    return {"batch": group, "a": out["EARLY"], "b": out["WAIT"], "hint": chance["hint"], "open": chance["open"],
            "fault": ev["type"], "evidence": covariates(expected.numpy(), observed.numpy()),
            "old_alarm": np.abs((expected - observed).numpy()) > old_cutoff}


def joint_evidence(e, hint):
    return np.column_stack((e, hint, e * hint[:, None]))


def train_policy(cases):
    e, h, a = (np.concatenate([c[k] for c in cases]) for k in ("evidence", "hint", "open"))
    y = np.concatenate([c["a"]["loss"] - c["b"]["loss"] for c in cases])
    models = {"OPEN": paired.previous.witness.fit_logistic(h[:, None], a.astype(np.float64)),
              "CLOSED_DELTA": prior.fit(e[~a], y[~a, None]), "OPEN_DELTA": prior.fit(e[a], y[a, None]),
              "DAMAGE": prior.fit(e, y[:, None]), "PORT": prior.fit(h[:, None], y[:, None]),
              "JOINT_RIDGE": prior.fit(joint_evidence(e, h), y[:, None])}
    grid = np.r_[-1., np.quantile(e[:, 0], np.linspace(0., 1., 21)), 10.]
    cut = [min(grid, key=lambda t: (y[rows] * (e[rows, 0] > t)).mean()) for rows in (h < 0., h >= 0.)]
    return models, np.array(cut)


def linear(x, model):
    scaled = (prior.features(x) - model["center"]) / model["scale"]
    return (scaled @ model["weights"] + model["mean"]).ravel()


def factored(e, hint, models):
    chance = paired.previous.witness.predict(hint[:, None], models["OPEN"])
    closed = linear(e, models["CLOSED_DELTA"])
    opened = linear(e, models["OPEN_DELTA"])
    return (1. - chance) * closed + chance * opened < 0.


def shuffled(seed, group):
    out = np.empty(len(group), dtype=np.int64)
    for b in np.unique(group):
        i = np.flatnonzero(group == b)
        out[i] = i[prior.donors(seed, int(b) + 85291, len(i))]
    return out


def decisions(seed, tape, models, cut):
    e, hint = tape["evidence"], tape["hint"]
    order = shuffled(seed, tape["batch"])
    return {"FACTORED": factored(e, hint, models), "JOINT_RIDGE": linear(joint_evidence(e, hint), models["JOINT_RIDGE"]) < 0.,
            "THRESHOLD_PAIR": e[:, 0] > cut[(hint >= 0.).astype(np.int8)],
            "DAMAGE": linear(e, models["DAMAGE"]) < 0., "PORT": linear(hint[:, None], models["PORT"]) < 0.,
            "INHERITED": tape["old_alarm"], "ALL_EARLY": np.ones(len(e), bool), "ALL_WAIT": np.zeros(len(e), bool),
            "SWAP_DAMAGE": factored(e[order], hint, models), "SWAP_PORT": factored(e, hint[order], models),
            "HINDSIGHT": tape["a"]["loss"] < tape["b"]["loss"]}


def summarize(tape, choices):
    f = tape["fault"]
    arms = {}
    for k, m in choices.items():
        scores = np.where(m, tape["a"]["fault_probability"], tape["b"]["fault_probability"])
        mse = np.where(m, tape["a"]["loss"], tape["b"]["loss"])
        arms[k] = {"mse": float(mse.mean()), "auc": [auc(scores[f == v], scores[f == 0]) for v in (1, 2)],
                   "early": float(m.mean()), "remeasure": float((~m & tape["open"]).mean())}
    relevant = ("DAMAGE", "PORT", "INHERITED", "ALL_EARLY", "ALL_WAIT")
    focal = arms["FACTORED"]["mse"]
    gain = min(arms[z]["mse"] for z in relevant) - focal
    flip = {k: float((choices[k] != choices["FACTORED"]).mean()) for k in ("SWAP_DAMAGE", "SWAP_PORT")}
    return {"valid": bool(all(m.dtype == bool and len(m) == len(f) for m in choices.values())),
            "arms": arms, "minimum_gain": float(gain), "comparative": bool(gain >= .004),
            "swaps": flip, "open_rate": float(tape["open"].mean())}


def source_rows():
    rows = json.loads(SOURCE.read_text(encoding="utf-8"))["runs"]
    if tuple(r["seed"] for r in rows) != SEEDS or not all(r["valid"] for r in rows):
        raise ValueError("P6o archive incomplete")
    return live.source_rows()


def job(row, directory=None):
    torch.set_num_threads(1)
    test, (world, _) = row
    seed = test["seed"]
    config, lineage = live.references(row)
    read = live.live.continued.read_file
    development = read(world["traces"]["HEALTHY"])
    evaluation = read(test["traces"]["HEALTHY"])
    train = [paired_cases(seed, development, config, 28_100 + i * 10) for i in range(8)]
    fit, cut = train_policy(train)
    archive = {"cutoff": cut}
    archive.update({f"{k}::{a}": v for k, r in fit.items() for a, v in r.items()})
    results = {}
    for name, shifted, stream in (("MATCHED", False, 28_200), ("SHIFTED", True, 28_300)):
        tape = paired_cases(seed, evaluation, config, stream, shifted)
        choose = decisions(seed, tape, fit, cut)
        results[name] = summarize(tape, choose)
        archive.update({f"{name}_{k}": a for k, a in choose.items()})
        archive.update({f"{name}_{k}_{j}": tape[k][j] for k in ("a", "b") for j in tape[k]})
    valid = all(r["valid"] for r in results.values())
    out = {"seed": seed, "lineage": lineage, "valid": valid, "result": results}
    if directory is not None:
        out["artifact"] = live.live.continued.save_file(directory, seed, "timing", archive)
        print(f"{seed}: matched {results['MATCHED']['comparative']}, shifted {results['SHIFTED']['comparative']}", flush=True)
    return out, archive


def report(runs):
    n = len(runs)
    valid = tuple(r["seed"] for r in runs) == SEEDS and all(r["valid"] for r in runs)
    lines = ["# P6p learned calibration timing", "", f"Complete and valid {valid}.", ""]
    for condition in ("MATCHED", "SHIFTED"):
        rows = [r["result"][condition] for r in runs]
        lines += [f"## {condition}", "", f"Comparative gate {sum(r['comparative'] for r in rows)}/{n}. "
                  f"Median gain over strongest restricted rival {median(r['minimum_gain'] for r in rows):+.5f}.", "",
                  "| Policy | Calibration MSE | Overwrite / erasure AUROC | Early tokens |",
                  "| --- | ---: | ---: | ---: |"]
        for a in MODES:
            v = [r["arms"][a] for r in rows]
            aucs = " / ".join(f"{median(r['auc'][i] for r in v):.4f}" for i in (0, 1))
            lines.append(f"| {a} | {median(r['mse'] for r in v):.5f} | {aucs} | {median(r['early'] for r in v):.2%} |")
        lines.append("")
        for a in ("SWAP_DAMAGE", "SWAP_PORT"):
            lines.append(f"{a} median allocation change {median(r['swaps'][a] for r in rows):.2%}.")
        lines.append("")
    return "\n".join(lines)


def verify():
    raw = json.loads((OUT / "raw.json").read_text(encoding="utf-8"))
    if any(sha(p) != h for p, h in (raw["sources"] | raw["provenance"]["modules_sha256"]).items()):
        raise ValueError("Source hash mismatch")
    for row, saved in zip(source_rows(), raw["runs"], strict=True):
        scored, data = job(row)
        old = live.live.continued.read_file(saved["artifact"])
        if scored != {k: v for k, v in saved.items() if k != "artifact"} or any(not np.array_equal(v, old[k]) for k, v in data.items()):
            raise ValueError("Fitted schedule or credit assignment differs")
    if (OUT / "REPORT.md").read_text(encoding="utf-8") != report(raw["runs"]):
        raise ValueError("Report differs")
    print("Replayed learned timing, physical calibration outcomes and cue swaps in both access laws")


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument("--verify", action="store_true")
    if parser.parse_args().verify:
        verify()
        return
    provenance = record("run_p6p_learned_calibration_timing")
    if not provenance["tracked_tree_clean"]:
        raise SystemExit("Commit protocol before collecting evaluation worlds")
    directory = OUT / "artifacts"
    directory.mkdir(parents=True, exist_ok=False)
    raw = {"provenance": provenance, "sources": {p: sha(p) for p in SOURCES}, "runs": []}
    with ProcessPoolExecutor(max_workers=4, mp_context=multiprocessing.get_context("spawn")) as pool:
        for f in as_completed(pool.submit(job, row, str(directory)) for row in source_rows()):
            raw["runs"].append(f.result()[0])
    raw["runs"].sort(key=lambda r: r["seed"])
    (OUT / "raw.json").write_bytes((json.dumps(raw, indent=2) + "\n").encode())
    (OUT / "REPORT.md").write_bytes(report(raw["runs"]).encode())
    print(report(raw["runs"]))


if __name__ == "__main__":
    main()
