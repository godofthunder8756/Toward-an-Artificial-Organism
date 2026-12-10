"""Unit, anti-shortcut, freeze-refusal, deletion-control, and exact-replay tests for Gate H5-A v2.6."""
from __future__ import annotations

from pathlib import Path

import pytest
import torch

from c5_self_world_v2_6 import runner
from c5_self_world_v2_5.substrate import (
    DESTINATIONS, N_COG_BITS, N_EVAL_BITS, N_SELF_BITS, REPAIR_BITS,
    SELF_HID, SELF_IN, C5V25Layout, SelfGateNet, decode_self_model,
    quantize_self_model,
)
from sub_a1_phase_a_v2.runner import TrainConfig as R21Config
from w1_n2_v1.data import load_population_table


def test_layout_zero_overlap_and_exact_5055_traces() -> None:
    layout = C5V25Layout.create(12345)
    assert DESTINATIONS == 5055
    assert SELF_IN == 2
    assert int(layout.logical_to_physical.unique().numel()) == DESTINATIONS
    assert int(layout.eval_mask.sum()) == 3 * N_EVAL_BITS
    assert int(layout.self_mask.sum()) == 3 * N_SELF_BITS
    assert int(layout.repair_mask.sum()) == 3 * REPAIR_BITS
    assert not torch.any(layout.eval_mask & layout.self_mask)
    assert not torch.any(layout.self_mask & layout.repair_mask)


def test_self_quantize_decode_and_anti_shortcut() -> None:
    layout = C5V25Layout.create(54321)
    torch.manual_seed(7)
    snet = SelfGateNet()
    sb = quantize_self_model(snet)
    v = layout.pack(
        torch.full((N_COG_BITS,), 4.0),
        torch.full((N_EVAL_BITS,), 4.0),
        sb,
        torch.full((REPAIR_BITS,), 4.0),
    )
    s_dec = decode_self_model(v, layout)
    x_s = torch.tensor([1.0, 0.0])
    s0 = torch.zeros(SELF_HID)
    _, lg_ref = snet.step(x_s, s0)
    _, lg_dec = s_dec.step(x_s, s0)
    assert abs(float(lg_ref.item()) - float(lg_dec.item())) < 0.08
    assert snet.out.in_features == SELF_HID
    assert snet.wz.in_features == SELF_IN + SELF_HID


def test_deletion_control_exact_stillness() -> None:
    pop = load_population_table()
    dc = runner.deletion_control(99999, pop)
    assert dc["zero_state_stays_zero"] is True
    assert abs(float(dc["zero_state_sum_brier"]) - 0.75) < 1e-6
    assert abs(float(dc["zero_state_eval_output"]) - 0.50) < 1e-6
    assert abs(float(dc["zero_state_self_output"]) - 0.50) < 1e-6


def test_refuses_without_freeze(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(runner, "FREEZE", "NONEXISTENT_C5V26_FREEZE.json")
    with pytest.raises(RuntimeError, match="freeze"):
        runner.require_freeze()
    with pytest.raises(RuntimeError, match="freeze"):
        runner.engineering(tmp_path / "eng")


def test_disjoint_seed_ranges_and_smoke_exact_replay(tmp_path: Path) -> None:
    prior = set(range(0, 12732))
    eng = set(runner.ENGINEERING_SEEDS)
    conf = set(runner.CONFIRMATORY_SEEDS)
    assert eng.isdisjoint(prior) and conf.isdisjoint(prior) and eng.isdisjoint(conf)
    assert set(runner.AUDIT_SEEDS).issubset(conf)
    pop = load_population_table()
    fast_r21 = R21Config(meta_updates=8, traj_length=16, lr=0.05)
    cb, eb, sb, r21, meta = runner.train_seed_components(
        77777, pop, 570, allow_unfrozen_fixture=True,
        cog_n_train=200, cog_epochs=2, r21_cfg=fast_r21,
        eval_dev_half_ok=4, eval_dev_half_surge=2, eval_dev_ticks=4, eval_epochs=20,
        self_n_seq=8, self_steps=20, self_restarts=1, self_epochs=10,
    )
    assert meta["persistent_cross_episode_identity"] is False
    assert meta["persistent_global_valence_broadcast"] is False
    res = runner.evaluate_c5_v2_6_suite(
        77777, cb, eb, sb, r21, 570, pop,
        epochs=12, ticks_per_half=4, w1_start_range=(2, 3), w1_len=2, gap_range=(2, 3), w2_len=2,
        trace_dir=tmp_path,
    )
    assert set(res["arms"].keys()) == set(runner.ARMS)
    assert len(res["criteria"]) == 7
    rep = runner.evaluate_c5_v2_6_suite(
        77777, cb, eb, sb, r21, 570, pop,
        epochs=12, ticks_per_half=4, w1_start_range=(2, 3), w1_len=2, gap_range=(2, 3), w2_len=2,
    )
    for arm in runner.ARMS:
        assert rep["arms"][arm]["trace_sha256"] == res["arms"][arm]["trace_sha256"]
