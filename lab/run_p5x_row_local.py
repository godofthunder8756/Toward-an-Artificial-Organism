"""Remove shared environmental random-stream advancement for P5w's replay."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from contextlib import ExitStack
import json
import multiprocessing
from pathlib import Path
from unittest.mock import patch

import numpy as np

import run_p5s_streaming as streaming
import run_p5w_independent as independent
from tools.provenance import record
from trackc_swap.monitor_forecast import SEEDS, sha

OUT = Path("p5x_row_local/discovery")
OFFSETS = range(520, 524)
SOURCES = ("../docs/P5X_ROW_LOCAL_REPLAY_PROTOCOL.md", "run_p5x_row_local.py", "test_p5x_row_local.py",
           *independent.SOURCES)
STREAMS = ("rng_register", "rng_evidence", "rng_drain", "rng_steer", "rng_split")


class Interoception:
    def __init__(self, world):
        self.world = world

    def normal(self, loc, scale, n):
        return self.world.step_rng(10).normal(loc, scale, n)


class RowLocalWorld(streaming.live.ConsumerWorld):
    def __init__(self, n, cfg, seed_seq, **kwargs):
        self.keys = tuple(seed_seq.entropy)
        self.running = False
        super().__init__(n, cfg, seed_seq, **kwargs)

    def step_rng(self, stream):
        return np.random.default_rng(np.random.SeedSequence([*self.keys, 809, stream, self.t]))

    def step(self, action):
        self.running = True
        try:
            with ExitStack() as stack:
                for index, name in enumerate(STREAMS):
                    stack.enter_context(patch.object(self, name, self.step_rng(index)))
                stack.enter_context(patch.object(self, "rng_intero", Interoception(self)))
                return super().step(action)
        finally:
            self.running = False

    def _place(self, k, mask):
        if not self.running:
            return super()._place(k, mask)
        cfg = self.cfg
        draws = self.step_rng(20 + k).random(self.n)
        grid_x, grid_y = np.indices((cfg.grid, cfg.grid))
        for i in np.flatnonzero(mask):
            legal = np.maximum(np.abs(grid_x - self.x[i]), np.abs(grid_y - self.y[i])) >= cfg.min_respawn_dist
            for j in range(cfg.n_food):
                if j != k and self.ftimer[i, j] == 0:
                    legal[self.fx[i, j], self.fy[i, j]] = False
            allowed = np.flatnonzero(legal)
            chosen = allowed[int(draws[i] * len(allowed))]
            self.fx[i, k], self.fy[i, k] = np.unravel_index(chosen, legal.shape)


def job(seed, directory):
    with patch.object(streaming.live, "ConsumerWorld", RowLocalWorld), patch.object(independent, "OFFSETS", OFFSETS):
        return independent.job(seed, directory)


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument("--verify", action="store_true")
    if parser.parse_args().verify:
        with patch.object(independent, "OUT", OUT):
            independent.verify()
        return
    provenance = record("run_p5x_row_local")
    if not provenance["tracked_tree_clean"]:
        raise SystemExit("Commit design before collection")
    directory = OUT / "artifacts"
    directory.mkdir(parents=True, exist_ok=False)
    with ProcessPoolExecutor(max_workers=4, mp_context=multiprocessing.get_context("spawn")) as pool:
        runs = list(pool.map(job, SEEDS, [str(directory)] * len(SEEDS)))
    raw = {"provenance": provenance, "sources": {p: sha(p) for p in SOURCES}, "runs": runs}
    (OUT / "raw.json").write_bytes((json.dumps(raw, indent=2) + "\n").encode())
    (OUT / "REPORT.md").write_bytes(independent.report(raw).encode())
    print(independent.report(raw))


if __name__ == "__main__":
    main()
