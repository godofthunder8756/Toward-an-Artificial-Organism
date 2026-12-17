"""Local two-commit runner. Confirmation requires an already committed source freeze."""
from __future__ import annotations

import argparse
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timezone
import gzip
import hashlib
import json
from pathlib import Path
import platform
import subprocess
import sys

import torch

from . import evaluate, study

ROOT = Path(__file__).resolve().parents[1]
FREEZE = ROOT / "ACTIVE_SELF_PERCEPTION_FREEZE_v1.json"
OUTPUT = ROOT / "active_self_perception_results_v1"
SOURCES = ["ACTIVE_SELF_PERCEPTION_PROTOCOL_v1.md", "PRECAUTIONARY_ETHICS_CHARTER_v3.md"]
SOURCES += ["active_self_perception_v1/" + name + ".py"
            for name in ("__init__", "study", "evaluate", "runner", "test_study")]
SOURCES += ["embodied_predictive_field_v1/" + name + ".py"
            for name in ("__init__", "organism", "ecologies", "topology")]


def git(*args):
    return subprocess.check_output(["git", "--no-pager", *args], cwd=ROOT, text=True).strip()


def hashes():
    return {name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest() for name in SOURCES}


def timestamp():
    return datetime.now(timezone.utc).isoformat()


def save(path, data):
    raw = json.dumps(data, allow_nan=False, indent=None if path.suffix == ".gz" else 2) + "\n"
    with path.open("xb") as stream:
        stream.write(gzip.compress(raw.encode(), mtime=0) if path.suffix == ".gz" else raw.encode())


def seal():
    engineering = verify("engineering")
    if not all(engineering["gates"].values()):
        raise ValueError("Engineering prerequisites failed")
    save(FREEZE, dict(created_utc=timestamp(), parent=git("rev-parse", "HEAD"),
                      file_hashes_sha256=hashes(), governance=study.FLAGS,
                      seeds={k: list(v) for k, v in study.PHASES.items()}))


def checked_freeze():
    manifest = json.loads(FREEZE.read_bytes())
    if (manifest["file_hashes_sha256"] != hashes() or manifest["governance"] != study.FLAGS
            or manifest["seeds"] != {k: list(v) for k, v in study.PHASES.items()}):
        raise ValueError("Source or registration mismatch")
    commit = git("log", "-1", "--format=%H", "--", FREEZE.name)
    if (not commit or git("rev-parse", commit + "^") != manifest["parent"]
            or set(git("ls-tree", "-r", "--name-only", commit, "--", *SOURCES).splitlines()) != set(SOURCES)
            or git("diff", "--name-only", commit, "--", FREEZE.name, *SOURCES)):
        raise ValueError("Commit the complete prospective freeze before confirmation")
    return commit


def verify(phase):
    folder = OUTPUT / phase
    data = json.loads(gzip.decompress((folder / "raw.json.gz").read_bytes()))
    if (data["source_hashes"] != hashes() or data["phase"] != phase or data["governance"] != study.FLAGS
            or data["started_utc"] > data["completed_utc"]):
        raise ValueError("Archive provenance mismatch")
    if phase == "confirmatory":
        if (data["freeze_commit"] != checked_freeze()
                or data["started_utc"] <= json.loads(FREEZE.read_bytes())["created_utc"]):
            raise ValueError("Invalid freeze chronology")
    verdict = evaluate.evaluate(data["rows"], data["replays"], phase)
    if verdict != json.loads((folder / "summary.json").read_bytes()):
        raise ValueError("Summary does not reproduce")
    return verdict


def run(phase):
    commit = checked_freeze() if phase == "confirmatory" else None
    if phase == "confirmatory" and commit != git("rev-parse", "HEAD"):
        raise ValueError("Run at the prospective freeze commit")
    folder = OUTPUT / phase
    folder.mkdir(parents=True, exist_ok=False)
    stamp, source = timestamp(), hashes()
    seeds = study.PHASES[phase]
    with ProcessPoolExecutor(max_workers=4) as pool:
        rows = list(pool.map(study.run_seed, seeds, [phase] * len(seeds)))
    replays = [study.run_seed(seed, phase) for seed in (seeds[0], seeds[-1])]
    data = dict(phase=phase, governance=study.FLAGS, started_utc=stamp, completed_utc=timestamp(),
                freeze_commit=commit, source_hashes=source, python=sys.version, torch=torch.__version__,
                platform=platform.platform(), workers=4, threads_per_worker=1, rows=rows, replays=replays)
    save(folder / "raw.json.gz", data)
    save(folder / "summary.json", evaluate.evaluate(rows, replays, phase))
    return verify(phase)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    command = parser.add_mutually_exclusive_group(required=True)
    command.add_argument("--run", choices=study.PHASES)
    command.add_argument("--seal", action="store_true")
    command.add_argument("--verify", choices=study.PHASES)
    args = parser.parse_args()
    if args.seal:
        seal()
    else:
        print(json.dumps(run(args.run) if args.run else verify(args.verify), indent=2))
