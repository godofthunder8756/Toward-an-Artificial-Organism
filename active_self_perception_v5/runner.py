"""Prospective first-measurement runner. Never overwrite a registered panel."""
import argparse
from concurrent.futures import ProcessPoolExecutor
import gzip
import json
import platform
import sys

import torch

from active_self_perception_v3.runner import ROOT, SOURCES as PARENT, git, hashes, save, timestamp
from . import evaluate, study

OUTPUT = ROOT / "active_self_perception_results_v5"
FREEZE = ROOT / "ACTIVE_SELF_PERCEPTION_FREEZE_v5.json"
SOURCES = PARENT + ["ACTIVE_SELF_PERCEPTION_PROTOCOL_v5.md"] + [
    "active_self_perception_v5/" + name + ".py"
    for name in ("__init__", "study", "evaluate", "runner", "test_study")]
TRAIN = "active_self_perception_results_v5/engineering/raw.json.gz"


def registration():
    return dict(governance=study.FLAGS, seeds={k: list(v) for k, v in study.PHASES.items()},
                source=hashes(SOURCES))


def seal():
    result = verify("engineering")
    if not all(result["gates"].values()):
        raise ValueError("Engineering checks failed")
    save(FREEZE, dict(created_utc=timestamp(), parent=git("rev-parse", "HEAD"),
                      file_hashes_sha256=hashes([*SOURCES, TRAIN]), policy=result["table"],
                      governance=study.FLAGS, seeds=registration()["seeds"]))


def committed():
    manifest = json.loads(FREEZE.read_bytes())
    commit = git("log", "-1", "--format=%H", "--", FREEZE.name)
    files = [*SOURCES, TRAIN]
    if (not commit or git("rev-parse", commit + "^") != manifest["parent"]
            or manifest["file_hashes_sha256"] != hashes(files)
            or manifest["governance"] != study.FLAGS or manifest["seeds"] != registration()["seeds"]
            or set(git("ls-tree", "-r", "--name-only", commit, "--", *files).splitlines()) != set(files)
            or git("diff", "--name-only", commit, "--", FREEZE.name, *files)
            or manifest["policy"] != verify("engineering")["table"]):
        raise ValueError("Missing, altered or uncommitted registration")
    return commit, manifest


def verify(phase):
    folder = OUTPUT / phase
    data = json.loads(gzip.decompress((folder / "raw.json.gz").read_bytes()))
    if (data["phase"] != phase or data["started"] > data["finished"]
            or any(data[k] != v for k, v in registration().items())):
        raise ValueError("Archive provenance mismatch")
    if phase == "confirmatory":
        commit, manifest = committed()
        if data["freeze"] != commit or data["started"] <= manifest["created_utc"]:
            raise ValueError("Invalid chronology")
        table = manifest["policy"]
    else:
        table = evaluate.fit(data["rows"])
    verdict = evaluate.evaluate(data["rows"], data["replays"], phase, table)
    if verdict != json.loads((folder / "summary.json").read_bytes()):
        raise ValueError("Summary mismatch")
    return verdict


def run(phase):
    commit = table = None
    if phase == "confirmatory":
        commit, manifest = committed()
        if git("rev-parse", "HEAD") != commit or timestamp() <= manifest["created_utc"]:
            raise ValueError("Confirmation requires the local freeze")
        table = manifest["policy"]
    folder = OUTPUT / phase
    folder.mkdir(parents=True, exist_ok=False)
    seeds = study.PHASES[phase]
    data = dict(phase=phase, freeze=commit, started=timestamp(), workers=4, threads_per_worker=1,
                python=sys.version, torch=torch.__version__, platform=platform.platform(), **registration())
    with ProcessPoolExecutor(max_workers=4) as pool:
        rows = list(pool.map(study.run_seed, seeds, [phase]*len(seeds), [table]*len(seeds)))
    replays = [study.run_seed(s, phase, table) for s in (seeds[0], seeds[-1])]
    save(folder / "raw.json.gz", dict(data, rows=rows, replays=replays, finished=timestamp()))
    if phase == "engineering":
        table = evaluate.fit(rows)
    save(folder / "summary.json", evaluate.evaluate(rows, replays, phase, table))
    return verify(phase)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--run", choices=study.PHASES)
    group.add_argument("--verify", choices=study.PHASES)
    group.add_argument("--seal", action="store_true")
    args = parser.parse_args()
    if args.seal:
        seal()
    else:
        result = run(args.run) if args.run else verify(args.verify)
        print(result["verdict"], result["gates"], result["wins"])
        print(result["table"]["selected"])
        for arm, scores in result["pooled"].items():
            print(arm, scores)
