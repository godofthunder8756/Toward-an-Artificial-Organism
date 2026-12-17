"""Commit-bound v2 execution and independent verdict checks."""
import argparse
from concurrent.futures import ProcessPoolExecutor
import gzip
import hashlib
import json
import platform
import sys

import torch

from active_self_perception_v1.runner import ROOT, SOURCES as PARENT, git, save, timestamp
from . import evaluate, study

OUTPUT = ROOT / "active_self_perception_results_v2"
FREEZE = ROOT / "ACTIVE_SELF_PERCEPTION_FREEZE_v2.json"
SOURCES = PARENT + ["ACTIVE_SELF_PERCEPTION_PROTOCOL_v2.md"] + [
    "active_self_perception_v2/" + name + ".py"
    for name in ("__init__", "study", "evaluate", "runner", "test_study")]


def registration():
    return dict(file_hashes_sha256={n: hashlib.sha256((ROOT / n).read_bytes()).hexdigest() for n in SOURCES},
                governance=study.FLAGS, seeds={p: list(s) for p, s in study.PHASES.items()})


def committed():
    manifest = json.loads(FREEZE.read_bytes())
    commit = git("log", "-1", "--format=%H", "--", FREEZE.name)
    if (not commit or git("rev-parse", commit + "^") != manifest["parent"]
            or any(manifest[k] != v for k, v in registration().items())
            or set(git("ls-tree", "-r", "--name-only", commit, "--", *SOURCES).splitlines()) != set(SOURCES)
            or git("diff", "--name-only", commit, "--", FREEZE.name, *SOURCES)):
        raise ValueError("Missing or changed committed v2 freeze")
    return commit, manifest["created_utc"]


def verify(phase):
    folder = OUTPUT / phase
    data = json.loads(gzip.decompress((folder / "raw.json.gz").read_bytes()))
    if (data["phase"] != phase or data["started"] > data["finished"]
            or any(data[k] != v for k, v in registration().items())):
        raise ValueError("Provenance mismatch")
    if phase == "confirmatory":
        commit, stamp = committed()
        if data["freeze"] != commit or data["started"] <= stamp:
            raise ValueError("Confirmation must follow the local freeze")
    verdict = evaluate.evaluate(data["rows"], data["replays"], phase)
    if verdict != json.loads((folder / "summary.json").read_bytes()):
        raise ValueError("Archived summary mismatch")
    return verdict


def run(phase):
    commit = None
    if phase == "confirmatory":
        commit, stamp = committed()
        if git("rev-parse", "HEAD") != commit or timestamp() <= stamp:
            raise ValueError("Run only after committing the freeze and before recording results")
    folder = OUTPUT / phase
    folder.mkdir(parents=True, exist_ok=False)
    seeds = study.PHASES[phase]
    data = dict(phase=phase, freeze=commit, started=timestamp(), platform=platform.platform(),
                python=sys.version, torch=torch.__version__, workers=4, threads_per_worker=1, **registration())
    with ProcessPoolExecutor(max_workers=4) as pool:
        rows = list(pool.map(study.run_seed, seeds, [phase]*len(seeds)))
    replays = [study.run_seed(s, phase) for s in (seeds[0], seeds[-1])]
    save(folder / "raw.json.gz", dict(data, rows=rows, replays=replays, finished=timestamp()))
    save(folder / "summary.json", evaluate.evaluate(rows, replays, phase))
    return verify(phase)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    command = parser.add_mutually_exclusive_group(required=True)
    command.add_argument("--seal", action="store_true")
    command.add_argument("--run", choices=study.PHASES)
    command.add_argument("--verify", choices=study.PHASES)
    args = parser.parse_args()
    if args.seal:
        if not all(verify("engineering")["gates"].values()):
            raise ValueError("Engineering gates failed")
        save(FREEZE, dict(created_utc=timestamp(), parent=git("rev-parse", "HEAD"), **registration()))
    else:
        result = run(args.run) if args.run else verify(args.verify)
        print(result["verdict"], result["trials"], result["gates"], result["restored"])
        for family, counts in result["metrics"].items():
            print(family, dict(counts["paired"]))
