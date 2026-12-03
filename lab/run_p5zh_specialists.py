"""Learn which shared carrier coordinates to maintain for each consumer."""

import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
import json
import multiprocessing
from pathlib import Path
from statistics import median
import time

import numpy as np
import torch

import run_p5z_maintainer as prior
import run_p5zd_updates as timing
import run_p5ze_live as reference
from run_p5za_recurring import advance, criteria
from run_p5zb_expanded import BANK
from run_p5zc_decision import decision_quality, fidelity
from tools.provenance import record
from trackc_swap.monitor_forecast import SEEDS, sha

OUT = Path("p5zh_specialists/discovery")
OFFSETS = range(1800, 1808)
SOURCES = ("../docs/P5ZH_SPECIALIST_CONTACTS_PROTOCOL.md", "run_p5zh_specialists.py",
           "test_p5zh_specialists.py", str(timing.OUT / "raw.json"), *prior.SOURCES)
ARMS = ("SPLIT", "REPAIR_SWAP", "REPORT_SWAP", "SHARED", "SHARED_REPAIR_SWAP", "SHARED_REPORT_SWAP",
        "POOL", "FIXED", "CATALOG", "YOKE_EARLY", "RESCUE")


def training_masks():
    rng = np.random.default_rng(82101)
    blocks, previous = [], set()
    while len(blocks) < 4:
        template = rng.choice(prior.WIDTH, prior.CONNECTIONS, replace=False)
        block = [tuple(sorted((template + j) % prior.WIDTH)) for j in range(prior.WIDTH)]
        if len(set(block)) == prior.WIDTH and previous.isdisjoint(block):
            blocks.append(block)
            previous.update(block)
    return np.array(blocks, dtype=np.int8).reshape(-1, prior.CONNECTIONS)


MASKS = training_masks()


def maintain(h, contacts):
    if contacts.shape != (len(h), prior.CONNECTIONS):
        raise ValueError("Expected a full set of powered contacts")
    live = h.copy()
    cost = timing.powered(live, (np.arange(len(live))[:, None], contacts), prior.TICKS)
    return live, cost


def contributions(losses):
    selected = (MASKS[:, :, None] == np.arange(prior.WIDTH)).any(axis=1)
    contrast = (~selected) / (~selected).sum(axis=0) - selected / selected.sum(axis=0)
    return np.einsum("nmc,md->ncd", losses, contrast)


def banks(gain):
    strength = np.abs(gain).mean(axis=0)
    relative = strength / strength.sum(axis=1, keepdims=True).clip(min=1e-8)
    ranked = np.argsort(relative[0] - relative[1], kind="stable")[::-1]
    return np.sort(ranked.reshape(2, 12), axis=1).astype(np.int8)


def contact_scores(h, rules):
    x = (prior.features(h) - rules["center"]) / rules["scale"]
    return (x @ rules["weights"] + rules["mean"]).reshape(-1, 2, prior.WIDTH)


def top(cost, addresses, count):
    index = np.argsort(cost[:, addresses], axis=1, kind="stable")[:, :count]
    return np.sort(addresses[index], axis=1).astype(np.int8)


def choose(scores, partition, mode):
    pooled = scores.mean(axis=1)
    if mode == "POOL":
        return top(pooled, np.arange(prior.WIDTH), prior.CONNECTIONS)
    return np.column_stack([top(pooled if mode == "SHARED" else scores[:, j], bank, 3)
                            for j, bank in enumerate(partition)])


def development(seed, inputs, main):
    _, _, controller, stats, params = inputs
    early, _, _ = main
    records = json.loads(prior.streaming.P5R.read_text(encoding="utf-8"))["runs"]
    entry = next(r["train"] for r in records if r["seed"] == seed)
    with np.load(entry["path"], allow_pickle=False) as z:
        raw = z["trace"]
    h0, slots = timing.encoded(raw, controller, stats)
    ideal = prior.head_values(advance(h0, slots, controller), raw, controller, stats, params)
    scale = ideal.std(axis=0).clip(min=.1)
    first = prior.route(h0, early)
    blocks = [timing.middle(h0, slots, m, "DISTRIBUTED", controller)[0] for m in
              (first, first[prior.donors(seed, OFFSETS.start, len(first))])]

    def loss(mid, mask):
        h, _ = maintain(mid, np.broadcast_to(mask, (len(mid), prior.CONNECTIONS)))
        return decision_quality(prior.head_values(h, raw, controller, stats, params), ideal, scale)

    costs = [np.stack([loss(h, mask) for mask in MASKS], axis=1) for h in blocks]
    benefits = contributions(np.concatenate(costs))
    partition = banks(benefits)
    target = -benefits.reshape(len(benefits), -1)
    rules = prior.fit(np.concatenate(blocks), target)
    means = rules["mean"].reshape(1, 2, prior.WIDTH)
    ranked = [choose(means, partition, m)[0] for m in ("POOL", "SPLIT")]
    candidates = [*MASKS, *ranked]
    errors = list(np.mean([c.mean(axis=(0, 2)) for c in costs], axis=0))
    errors.extend(np.mean([loss(h, mask).mean() for h in blocks]) for mask in ranked)
    return rules | {"partition": partition, "fixed_contacts": np.sort(candidates[int(np.argmin(errors))])}


def topology(seed, t, inputs, main, rules):
    _, _, controller, stats, _ = inputs
    h0, slots = timing.encoded(t["history_audit"], controller, stats)
    first = prior.route(h0, main[0])
    yoke = np.empty(len(h0), dtype=np.int64)
    for b in np.unique(t["batch"]):
        ids = np.flatnonzero(t["batch"] == b)
        yoke[ids] = ids[prior.donors(seed, int(b), len(ids))]
    h, work = timing.middle(h0, slots, first, "DISTRIBUTED", controller)
    altered, altered_work = timing.middle(h0, slots, first[yoke], "DISTRIBUTED", controller)
    if work != 96 or altered_work != work:
        raise ValueError("Mismatched early budget")
    scores = contact_scores(h, rules)
    partition = rules["partition"]
    arms = {m: choose(scores, partition, m) for m in ("SPLIT", "POOL", "SHARED")}
    for m, prefix in (("SPLIT", ""), ("SHARED", "SHARED_")):
        repair, report = np.split(arms[m], 2, axis=1)
        arms[prefix + "REPAIR_SWAP"] = np.column_stack((repair[yoke], report))
        arms[prefix + "REPORT_SWAP"] = np.column_stack((repair, report[yoke]))
    arms["FIXED"] = np.tile(rules["fixed_contacts"], (len(h), 1))
    arms["CATALOG"] = BANK[prior.route(h, main[1])]
    arms["YOKE_EARLY"] = choose(contact_scores(altered, rules), partition, "SPLIT")
    arms["RESCUE"] = arms["SPLIT"]
    return h, altered, first, yoke, arms


def replay(seed, t, inputs, main, rules):
    _, _, controller, stats, params = inputs
    h, altered, first, yoke, arms = topology(seed, t, inputs, main, rules)
    saved = {"middle": h, "altered": altered, "first": first, "yoke": yoke}
    for a in ARMS:
        before = altered if a in ("YOKE_EARLY", "RESCUE") else h
        chosen = arms[a]
        if not np.all(np.diff(np.sort(chosen, axis=1), axis=1) > 0):
            raise ValueError("A coordinate cannot consume two competing contacts")
        after, work = maintain(before, chosen)
        if work != 96:
            raise ValueError("Mismatched late budget")
        saved[f"{a}_contacts"] = chosen
        saved[f"{a}_head"] = prior.head_values(after, t["history_audit"], controller, stats, params)
    return saved


def summarize(t, saved):
    clear = t["clear"]
    rows = np.arange(len(clear))
    col = (t["head"][:, 0] > 0).astype(np.int8) + 1
    boundary = np.log(.2 / .8)
    heads = {a: saved[f"{a}_head"] for a in ARMS}

    def flips(a, b):
        u, v = heads[a], heads[b]
        return [float(((u[:, 0] > 0) != (v[:, 0] > 0)).mean()),
                float(((u[rows, col] < boundary) != (v[rows, col] < boundary))[clear].mean())]

    def specialized(base, prefix):
        a = flips(base, prefix + "REPAIR_SWAP")
        b = flips(base, prefix + "REPORT_SWAP")
        return {"repair_swap": a, "report_swap": b,
                "pass": bool(a[0] >= .03 and b[1] >= .02 and a[0] - b[0] >= .01 and b[1] - a[1] >= .01)}

    def bank_checks(base, prefix):
        m, a, b = (saved[f"{k}_contacts"] for k in (base, prefix + "REPAIR_SWAP", prefix + "REPORT_SWAP"))
        return (np.array_equal(m[:, 3:], a[:, 3:]) and np.array_equal(m[:, :3], b[:, :3])
                and np.array_equal(m[saved["yoke"], :3], a[:, :3])
                and np.array_equal(m[saved["yoke"], 3:], b[:, 3:]))

    repair, report = flips("YOKE_EARLY", "RESCUE")
    chain = {"first_map_flip": float((saved["first"] != saved["first"][saved["yoke"]]).mean()),
             "intermediate_mse": float(np.square(saved["middle"] - saved["altered"]).mean()),
             "second_map_flip": float((saved["YOKE_EARLY_contacts"] != saved["SPLIT_contacts"]).any(axis=1).mean()),
             "repair_flip": repair, "report_flip": report}
    agreement = {a: fidelity(t, {"head": h}) for a, h in heads.items()}
    relative = min(agreement["SPLIT"][2] - agreement[a][2] for a in ("FIXED", "CATALOG"))
    return {"specialist": specialized("SPLIT", ""), "shared": specialized("SHARED", "SHARED_"),
            "agreement": agreement, "chain": chain, "value_pass": relative >= .01,
            "valid": bank_checks("SPLIT", "") and bank_checks("SHARED", "SHARED_")
            and np.array_equal(saved["SPLIT_contacts"], saved["RESCUE_contacts"])}


def collect(seed, inputs):
    items, checks = zip(*(prior.batch(seed, b, inputs, {"fixed": np.array(0)}, "INTACT") for b in OFFSETS))
    t = {k: np.concatenate([v[k] for v in items]) for k in items[0]}
    return t, all(c[0] for c in checks)


def job(seed, directory):
    torch.set_num_threads(1)
    *inputs, source = prior.streaming.load(seed)
    main, digest = reference.load_rules(seed)
    rules = development(seed, inputs, main)
    t, valid = collect(seed, inputs)
    treatment = replay(seed, t, inputs, main, rules)
    scores = summarize(t, treatment)
    print(f"{seed}: specialist selectivity {scores['specialist']['pass']}; fixed-context audit {scores['valid']}", flush=True)
    return {"seed": seed, "source": source, "early_reference": digest, "valid": valid and scores["valid"],
            "world": prior.save_file(directory, seed, "world", t),
            "readouts": prior.save_file(directory, seed, "readouts", treatment),
            "fitted": prior.save_file(directory, seed, "fitted", rules), "outcomes": scores}


def report(records):
    n = len(records)
    rows = [r["outcomes"] for r in records]
    valid = tuple(r["seed"] for r in records) == SEEDS and all(r["valid"] for r in records)
    lines = ["# P5zh specialist maintenance contacts", "", f"Complete and valid {valid}.", ""]
    if n:
        counts = (sum(r["specialist"]["pass"] for r in rows), sum(r["shared"]["pass"] for r in rows),
                  sum(r["value_pass"] for r in rows), sum(criteria(r["chain"]) for r in rows))
        lines.extend((f"Specialist gate {counts[0]}/{n}. Shared-objective gate {counts[1]}/{n}.",
                      f"Value {counts[2]}/{n}. Recurring-cycle gate {counts[3]}/{n}.", "",
                      "| Controller | Median repair agreement | Median clear report agreement | Median both |",
                      "| --- | ---: | ---: | ---: |"))
        for a in ("SPLIT", "SHARED", "POOL", "FIXED", "CATALOG"):
            v = " | ".join(f"{median(r['agreement'][a][j] for r in rows):.2%}" for j in range(3))
            lines.append(f"| {a} | {v} |")
        for name in ("specialist", "shared"):
            a, b = [[median(r[name][swap][j] for r in rows) for j in range(2)] for swap in ("repair_swap", "report_swap")]
            lines.append(f"\n{name.title()} flip rates: repair swap {a[0]:.2%}, {a[1]:.2%}; report swap {b[0]:.2%}, {b[1]:.2%}.")
    return "\n".join(lines) + "\n"


def verify():
    torch.set_num_threads(1)
    raw = json.loads((OUT / "raw.json").read_text(encoding="utf-8"))
    if any(sha(p) != h for p, h in (raw["sources"] | raw["provenance"]["modules_sha256"]).items()):
        raise ValueError("Source hash mismatch")
    for r in raw["runs"]:
        *inputs, source = prior.streaming.load(r["seed"])
        main, digest = reference.load_rules(r["seed"])
        rules = development(r["seed"], inputs, main)
        fit = prior.read_file(r["fitted"])
        if source != r["source"] or digest != r["early_reference"] or any(not np.array_equal(v, fit[k]) for k, v in rules.items()):
            raise ValueError("Fitted controller mismatch")
        t = prior.read_file(r["world"])
        recorded = prior.read_file(r["readouts"])
        again = replay(r["seed"], t, inputs, main, fit)
        if any(not np.array_equal(v, recorded[k]) for k, v in again.items()) or summarize(t, again) != r["outcomes"]:
            raise ValueError("Readout or selector replay mismatch")
    if (OUT / "REPORT.md").read_bytes() != report(raw["runs"]).encode():
        raise ValueError("Report replay mismatch")
    print("Replayed all fits, contact interventions, and readouts exactly")


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument("--verify", action="store_true")
    if parser.parse_args().verify:
        verify()
        return
    provenance = record("run_p5zh_specialists")
    if not provenance["tracked_tree_clean"]:
        raise SystemExit("Commit design before collection")
    directory = OUT / "artifacts"
    directory.mkdir(parents=True, exist_ok=False)
    raw = {"provenance": provenance, "sources": {p: sha(p) for p in SOURCES}, "runs": []}
    start = time.perf_counter()
    with ProcessPoolExecutor(max_workers=4, mp_context=multiprocessing.get_context("spawn")) as pool:
        for future in as_completed([pool.submit(job, s, str(directory)) for s in SEEDS]):
            raw["runs"].append(future.result())
            raw["runs"].sort(key=lambda r: r["seed"])
            raw["wall_seconds"] = time.perf_counter() - start
            for name, value in (("raw.json", json.dumps(raw, indent=2) + "\n"), ("REPORT.md", report(raw["runs"]))):
                dest = OUT / name
                tmp = dest.with_suffix(".tmp")
                tmp.write_bytes(value.encode())
                tmp.replace(dest)
    print(report(raw["runs"]))


if __name__ == "__main__":
    main()
