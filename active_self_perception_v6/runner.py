"""Registration and non-overwriting runner for the within-run calibration experiment."""
import argparse
from concurrent.futures import ProcessPoolExecutor
import gzip
import json
import platform
import sys

import torch

from active_self_perception_v3.runner import ROOT, SOURCES as PARENT, git, hashes, save, timestamp
from . import evaluate, study

OUTPUT = ROOT / "active_self_perception_results_v6"
FREEZE = ROOT / "ACTIVE_SELF_PERCEPTION_FREEZE_v6.json"
SOURCES = PARENT + ["active_self_perception_v5/__init__.py", "active_self_perception_v5/study.py",
                    "ACTIVE_SELF_PERCEPTION_PROTOCOL_v6.md"]
SOURCES += ["active_self_perception_v6/" + name + ".py"
            for name in ("__init__", "study", "evaluate", "runner", "test_study")]


def registration():
    return dict(governance=study.FLAGS, seeds={k: list(v) for k, v in study.PHASES.items()},
                file_hashes_sha256=hashes(SOURCES))


def seal():
    if not all(verify("engineering")["gates"].values()):
        raise ValueError("Engineering checks failed")
    save(FREEZE, dict(created_utc=timestamp(), parent=git("rev-parse", "HEAD"), **registration()))


def committed():
    manifest = json.loads(FREEZE.read_bytes())
    commit = git("log", "-1", "--format=%H", "--", FREEZE.name)
    if (not commit or git("rev-parse", commit + "^") != manifest["parent"]
            or any(manifest[k] != v for k, v in registration().items())
            or set(git("ls-tree", "-r", "--name-only", commit, "--", *SOURCES).splitlines()) != set(SOURCES)
            or git("diff", "--name-only", commit, "--", FREEZE.name, *SOURCES)):
        raise ValueError("Missing, altered or uncommitted registration")
    return commit, manifest["created_utc"]


def verify(phase):
    folder = OUTPUT / phase
    data = json.loads(gzip.decompress((folder / "raw.json.gz").read_bytes()))
    if (data["phase"] != phase or data["started"] > data["finished"]
            or any(data[k] != v for k, v in registration().items())):
        raise ValueError("Archive provenance mismatch")
    if phase == "confirmatory":
        commit, frozen = committed()
        if data["freeze"] != commit or data["started"] <= frozen:
            raise ValueError("Invalid chronology")
    verdict = evaluate.evaluate(data["rows"], data["replays"], phase)
    if verdict != json.loads((folder / "summary.json").read_bytes()):
        raise ValueError("Summary mismatch")
    return verdict


def run(phase):
    commit = None
    if phase == "confirmatory":
        commit, frozen = committed()
        if git("rev-parse", "HEAD") != commit or timestamp() <= frozen:
            raise ValueError("Confirmation requires the local freeze")
    folder = OUTPUT / phase
    folder.mkdir(parents=True, exist_ok=False)
    seeds = study.PHASES[phase]
    data = dict(phase=phase, freeze=commit, started=timestamp(), workers=4, threads_per_worker=1,
                python=sys.version, torch=torch.__version__, platform=platform.platform(), **registration())
    with ProcessPoolExecutor(max_workers=4) as pool:
        rows = list(pool.map(study.run_seed, seeds, [phase]*len(seeds)))
    replays = [study.run_seed(s, phase) for s in (seeds[0], seeds[-1])]
    save(folder / "raw.json.gz", dict(data, rows=rows, replays=replays, finished=timestamp()))
    save(folder / "summary.json", evaluate.evaluate(rows, replays, phase))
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
        print(result["verdict"], result["gates"], result["pairs"], result["wins"])
        print(result["addresses"], result["pooled"])
