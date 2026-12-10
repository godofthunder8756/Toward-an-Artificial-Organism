"""Unit, boundary, freeze-refusal, and fixture smoke/audit/replay tests for Gate H3 v1.1."""
from __future__ import annotations

from pathlib import Path

import pytest
import torch

from aco_bridge_v1_1 import runner, substrate
from sub_a1_phase_a_v2.runner import TrainConfig as R21Config
from w1_n2_v1.data import load_population_table
from w1_n2_v1.models import W1RNN


def test_h3_v1_1_substrate_exact_bit_accounting_and_seed_disjointness() -> None:
    net = W1RNN(4)
    n_params = sum(p.numel() for p in net.parameters())
    assert n_params == substrate.COG_PARAMS == 123
    assert substrate.N_COG_BITS == 123 * 8 == 984
    assert substrate.TOTAL_BITS == 984 + 21 == 1005
    assert substrate.DESTINATIONS == 3015
    assert substrate.BANK0_LEN == 1506 and substrate.BANK1_LEN == 1509
    assert substrate.BANK0_LEN + substrate.BANK1_LEN == substrate.DESTINATIONS

    layout = substrate.BridgeLayoutV11.create(9001 + runner.LAYOUT_OFFSET)
    assert int(layout.repair_mask.sum().item()) == 63
    assert int((layout.repair_mask & ~layout.bank1_mask).sum().item()) == 30
    assert int((layout.repair_mask & layout.bank1_mask).sum().item()) == 33
    assert int((~layout.repair_mask & ~layout.bank1_mask).sum().item()) == 1476
    assert int((~layout.repair_mask & layout.bank1_mask).sum().item()) == 1476

    # Check quantization round-trip max error <= W_MAX / 256 = 0.015625
    torch.manual_seed(9001)
    bits = substrate.quantize_cog_model(net)
    assert bits.shape == (984,) and torch.all(bits.abs() == substrate.DOMAIN_BOUND)
    r21 = torch.full((21,), substrate.DOMAIN_BOUND)
    vals = layout.pack(bits, r21)
    dec = substrate.decode_cog_model(vals, layout)
    w_orig = torch.cat([p.detach().flatten() for p in net.parameters()]).clamp(-substrate.W_MAX, substrate.W_MAX)
    w_dec = torch.cat([p.detach().flatten() for p in dec.parameters()])
    assert float((w_orig - w_dec).abs().max().item()) <= substrate.W_MAX / 256.0 + 1e-6

    # Verify strict seed disjointness from all prior blocks (0..7131 and 9001..9016)
    prior = set(range(0, 7132)) | set(range(9001, 9017))
    eng = set(runner.ENGINEERING_SEEDS)
    conf = set(runner.CONFIRMATORY_SEEDS)
    assert eng.isdisjoint(prior) and conf.isdisjoint(prior) and eng.isdisjoint(conf)
    assert len(eng) == 8 and len(conf) == 32
    assert set(runner.AUDIT_SEEDS).issubset(conf)


def test_h3_v1_1_complete_deletion_and_propose_boundary() -> None:
    pop = load_population_table()
    dc = runner.deletion_control(9001, pop)
    assert dc["zero_state_stays_zero"] is True
    assert abs(dc["zero_state_sum_brier"] - 0.75) < 1e-6

    layout = substrate.BridgeLayoutV11.create(9001 + runner.LAYOUT_OFFSET)
    wiring_fields = set(layout.wiring.__dataclass_fields__.keys())
    assert wiring_fields == {"r_addresses", "peer1", "peer2"}


def test_h3_v1_1_refuses_without_freeze(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(runner, "FREEZE", "NONEXISTENT_FREEZE_v1_1.json")
    with pytest.raises(RuntimeError, match="freeze"):
        runner.require_freeze()
    with pytest.raises(RuntimeError, match="freeze"):
        runner.engineering(tmp_path / "eng")


def test_h3_v1_1_fixture_smoke_train_eval_replay_and_audit(tmp_path: Path) -> None:
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    pop = load_population_table()
    cog_bits, r21_dep, r1_sd, meta = runner.train_seed_components(
        9001,
        allow_unfrozen_fixture=True,
        cog_n_train=1024,
        cog_epochs=5,
        r21_cfg=R21Config(meta_updates=8, traj_length=16, lr=0.05),
    )
    assert meta["optimizer_state_retained_at_assay"] is False
    assert meta["hazard_labels_used_in_training"] is False

    res = runner.evaluate_bridge_suite(
        9001, cog_bits, r21_dep, r1_sd, 250, pop,
        epochs=4, ticks_per_epoch=8, trace_dir=tmp_path,
    )
    for arm in runner.ARMS:
        aud = runner.audit_epoch_trace(tmp_path / f"trace_9001_{arm}.jsonl", res["arms"][arm], 4)
        assert aud["passed"] is True

    rep = runner.evaluate_bridge_suite(
        9001, cog_bits, r21_dep, r1_sd, 250, pop,
        epochs=4, ticks_per_epoch=8,
    )
    for arm in runner.ARMS:
        assert rep["arms"][arm]["trace_sha256"] == res["arms"][arm]["trace_sha256"]
        assert abs(rep["arms"][arm]["lq_sum_brier"] - res["arms"][arm]["lq_sum_brier"]) < 1e-12
