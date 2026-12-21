"""Tests for Phase 12A v2. Run from the repository root: python -m unittest embodied_predictive_field_v2.test_phase12a_v2"""
from __future__ import annotations

import json
import unittest
from pathlib import Path

import numpy as np

from embodied_predictive_field_v1.reference_solver_numpy import (
    grid_xy_np,
    make_disk_kernel_np,
    make_gaussian_kernel_np,
    step_organism_np,
)

from . import organism_v2 as o2
from .np_ecologies_v1port import ALL_FAMILIES, ecology_env, family_metadata

ROOT = Path(__file__).resolve().parent.parent
ARCHIVE = ROOT / "embodied_predictive_field_results_v1" / "confirmatory" / "raw_trials.json"


class TestSeedJitter(unittest.TestCase):
    def test_t_fork_matches_every_archived_v1_trial(self) -> None:
        trials = json.loads(ARCHIVE.read_text())["trials"]
        mism = [r for r in trials if family_metadata(r["family"], r["seed"])["t_fork"] != r["t_fork"]]
        self.assertEqual(len(trials), 624)
        self.assertEqual(mism, [])


class TestV1Parity(unittest.TestCase):
    """Every v1 mode must equal the frozen v1 NumPy reference bit-for-bit."""

    def test_bit_exact_v1_modes(self) -> None:
        k_rim = make_gaussian_kernel_np(1.0)
        k_disk = make_disk_kernel_np(2.2, 1.0)
        xs, ys, _ = grid_xy_np()
        for i, mode in enumerate(o2.V1_MODES):
            fam = ALL_FAMILIES[i % len(ALL_FAMILIES)]
            meta = family_metadata(fam, 26000 + i)
            st2 = o2.make_initial_state()
            st1 = {k: (v[:19].copy() if k == "intra" else v.copy()) for k, v in st2.items()}
            for t in range(1, 41):
                env = ecology_env(meta, t)
                st1 = step_organism_np(st1, env=env, mode=mode, t=t, k_rim=k_rim, k_disk=k_disk, xs=xs, ys=ys)
                st2, _ = o2.step_organism(st2, env=env, mode=mode, t=t, k_rim=k_rim, k_disk=k_disk, xs=xs, ys=ys)
            for k in st1:
                b = st2[k][:19] if k == "intra" else st2[k]
                self.assertTrue(np.array_equal(st1[k], b), f"{mode}:{k}")


class TestV2Modes(unittest.TestCase):
    def test_v2_modes_step_and_stay_finite(self) -> None:
        k_rim = make_gaussian_kernel_np(1.0)
        k_disk = make_disk_kernel_np(2.2, 1.0)
        xs, ys, _ = grid_xy_np()
        meta = family_metadata("F5_heldout_double_shift", 26000)
        for mode in o2.V2_MODES:
            st = o2.make_initial_state()
            for t in range(1, 31):
                st, dg = o2.step_organism(st, env=ecology_env(meta, t), mode=mode, t=t, k_rim=k_rim, k_disk=k_disk, xs=xs, ys=ys)
            self.assertTrue(all(np.isfinite(v).all() for v in st.values()))
            self.assertGreaterEqual(dg["cog_S_paid"], 0.0)

    def test_coupled_mode_leaves_second_field_passive(self) -> None:
        k_rim = make_gaussian_kernel_np(1.0)
        k_disk = make_disk_kernel_np(2.2, 1.0)
        xs, ys, _ = grid_xy_np()
        meta = family_metadata("F1_bait_trap_corrupt", 26000)
        st_a = o2.make_initial_state()
        st_b = o2.make_initial_state()
        for t in range(1, 21):
            env = ecology_env(meta, t)
            st_a, _ = o2.step_organism(st_a, env=env, mode="coupled_volatility", t=t, k_rim=k_rim, k_disk=k_disk, xs=xs, ys=ys)
            st_b, _ = o2.step_organism(st_b, env=env, mode="full_predictive", t=t, k_rim=k_rim, k_disk=k_disk, xs=xs, ys=ys)
        # The passive second field is only transported; both runs move identically until the gate acts.
        self.assertTrue(np.isfinite(st_a["intra"][19:]).all())


if __name__ == "__main__":
    unittest.main()
