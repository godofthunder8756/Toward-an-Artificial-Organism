"""Unit, parameter-parity, partition-isolation, freeze-refusal, and smoke/audit/replay tests for Gate H5-B (C6)."""
from __future__ import annotations

from pathlib import Path

import pytest
import torch

from c6_theory_matrix_v1 import models, runner
from sub_a1_phase_a_v2.runner import TrainConfig as R21Config
from w1_n2_v1.data import load_population_table
from w1_n2_v1.models import W1RNN


def test_c6_model_parities_partition_and_seed_disjointness() -> None:
    assert sum(p.numel() for p in models.FFHistNet().parameters()) == sum(p.numel() for p in W1RNN(4).parameters()) == 123
    assert sum(p.numel() for p in models.SplitChannelRNN().parameters()) == models.SPLIT_PARAMS == 135
    assert models.IIT_DESTINATIONS == 4158 and models.IIT_BANK0_LEN == models.IIT_BANK1_LEN == 2079

    # Verify D-IIT zero cross-bank repair coupling: zeroing R_0 leaves Bank 1 deltas completely unaffected!
    lay = models.PartitionedIITLayout.create(9001)
    vals = torch.full((1, models.IIT_DESTINATIONS), 4.0)
    d_full = models.propose_delta_partitioned_iit(vals, lay)
    vals_cut = vals.clone()
    vals_cut[0, lay.r0_mask] = 0.0
    d_cut = models.propose_delta_partitioned_iit(vals_cut, lay)
    assert float(d_cut[0, : models.IIT_BANK0_LEN].abs().max()) == 0.0
    assert torch.equal(d_cut[0, models.IIT_BANK0_LEN :], d_full[0, models.IIT_BANK0_LEN :])

    prior = set(range(0, 8532)) | set(range(9001, 9017))
    conf = set(runner.CONFIRMATORY_SEEDS)
    assert conf.isdisjoint(prior) and len(conf) == 32
    assert set(runner.AUDIT_SEEDS).issubset(conf)


def test_c6_refuses_without_freeze(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(runner, "FREEZE", "NONEXISTENT_C6_FREEZE.json")
    with pytest.raises(RuntimeError, match="freeze"):
        runner.require_freeze()
    with pytest.raises(RuntimeError, match="freeze"):
        runner.confirmatory(tmp_path / "conf")


def test_c6_fixture_smoke_train_eval_audit_and_replay(tmp_path: Path) -> None:
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    pop = load_population_table()
    bundle = runner.train_c6_seed(
        9001, pop,
        allow_unfrozen_fixture=True,
        cog_n_train=1024, cog_epochs=4,
        r21_cfg=R21Config(meta_updates=8, traj_length=16, lr=0.05),
        eval_dev_half_ok=4, eval_dev_half_surge=2, eval_dev_ticks=4, eval_epochs=20,
    )
    res = runner.evaluate_c6_seed(
        9001, bundle, pop,
        epochs=6, ticks_per_epoch=8, surge_start_range=(2, 3), surge_len=2, incip_win=2, i4_eq_half=4,
        trace_dir=tmp_path,
    )
    for key in runner.AUDIT_KEYS:
        assert runner.audit_c6_trace(tmp_path / f"trace_c6_9001_{key}.jsonl", res["arms"][key], 6)["passed"]
    rep = runner.evaluate_c6_seed(
        9001, bundle, pop,
        epochs=6, ticks_per_epoch=8, surge_start_range=(2, 3), surge_len=2, incip_win=2, i4_eq_half=4,
    )
    for key in runner.AUDIT_KEYS:
        assert rep["arms"][key]["trace_sha256"] == res["arms"][key]["trace_sha256"]
