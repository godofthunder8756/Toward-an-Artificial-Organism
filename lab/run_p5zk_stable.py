"""Reexecute the frozen live-basis study with group-invariant scoring."""

import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
from contextlib import contextmanager
import json
import multiprocessing
from pathlib import Path
import time
from unittest.mock import patch

import numpy as np

import run_p5z_maintainer as prior
import run_p5zh_specialists as study
import run_p5zk_live_subspaces as reference
from tools.provenance import record
from trackc_swap.monitor_forecast import SEEDS, sha

OUT = Path("p5zk_live_subspaces_stable/discovery")
FIRST = reference.OUT / "raw.json"
SOURCES = ("../docs/P5ZK_NUMERICAL_ERRATUM.md", "run_p5zk_stable.py", "test_p5zk_stable.py",
           str(FIRST), *reference.SOURCES)


def stable_scores(h, rules):
    x = (prior.features(h) - rules["center"]) / rules["scale"]
    values = np.einsum("ij,jk->ik", x, rules["weights"]) + rules["mean"]
    return values.reshape(-1, 2, prior.WIDTH)


@contextmanager
def corrected():
    with patch.object(study, "contact_scores", stable_scores), patch.object(reference, "OUT", OUT):
        yield


def job(seed, directory):
    with corrected():
        return reference.job(seed, directory)


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument("--verify", action="store_true")
    if parser.parse_args().verify:
        with corrected():
            reference.verify()
        return
    provenance = record("run_p5zk_stable")
    if not provenance["tracked_tree_clean"]:
        raise SystemExit("Commit correction before collecting the rerun")
    directory = OUT / "artifacts"
    directory.mkdir(parents=True, exist_ok=False)
    raw = {"provenance": provenance, "sources": {p: sha(p) for p in SOURCES}, "runs": []}
    start = time.perf_counter()
    with ProcessPoolExecutor(max_workers=4, mp_context=multiprocessing.get_context("spawn")) as pool:
        for future in as_completed([pool.submit(job, s, str(directory)) for s in SEEDS]):
            raw["runs"].append(future.result())
            raw["runs"].sort(key=lambda r: r["seed"])
            raw["wall_seconds"] = time.perf_counter() - start
            for name, value in (("raw.json", json.dumps(raw, indent=2) + "\n"),
                                ("REPORT.md", reference.report(raw["runs"]))):
                dest = OUT / name
                tmp = dest.with_suffix(".tmp")
                tmp.write_bytes(value.encode())
                tmp.replace(dest)
    print(reference.report(raw["runs"]))


if __name__ == "__main__":
    main()
