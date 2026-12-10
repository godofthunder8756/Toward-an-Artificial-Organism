"""Unit, isolation, governance, and fixture replay tests for Gate H1 (w1_n2_v1)."""
from __future__ import annotations

from pathlib import Path

import pytest
import torch

from w1_n2_v1 import data, models, runner

ROOT = Path(__file__).resolve().parents[1]
FIXTURE_SEED = 9001


def test_factorized_rnn_has_zero_cross_stream_gradient() -> None:
    """R1 stream-isolation invariant: changing Y observations cannot alter pX, and vice versa."""
    torch.manual_seed(FIXTURE_SEED)
    r1 = models.FactorizedRNN(8)
    obs_a = torch.zeros((4, 8))
    obs_b = obs_a.clone()
    obs_b[:, 1::2] = 1.0  # flip all Y observations
    out_a, out_b = r1(obs_a), r1(obs_b)
    assert torch.equal(out_a[:, 0], out_b[:, 0])  # pX identical!

    obs_c = obs_a.clone()
    obs_c[:, 0::2] = 1.0  # flip all X observations
    out_c = r1(obs_c)
    assert torch.equal(out_a[:, 1], out_c[:, 1])  # pY identical!


def test_population_table_and_i2_pairs_match_w1_certificate() -> None:
    pop = data.load_population_table()
    assert abs(float(pop["probs"].sum()) - 1.0) < 1e-12
    assert len(pop["cov_pairs"]) == 84
    assert len(pop["marg_pairs"]) == 3748
    # Exact Bayes posteriors achieve exact certificate Bayes risk
    bayes_r = data.exact_population_brier(pop["true_post"].float(), pop)
    assert bayes_r["sum"] == pytest.approx(pop["bayes_risk"]["sum"], abs=1e-6)


def test_h1_refuses_without_approved_freeze(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(runner, "FREEZE", "NONEXISTENT_H1_FREEZE.json")
    with pytest.raises(RuntimeError, match="Gate H1"):
        runner.require_freeze()
    monkeypatch.undo()
    if (ROOT / runner.FREEZE).exists():
        assert runner.require_freeze()["human_approved"] is True


def test_fixture_seed_run_and_checkpoint_replay(tmp_path: Path) -> None:
    torch.set_num_threads(1)
    pop = data.load_population_table()
    res = runner.run_seed(FIXTURE_SEED, hidden_dim=8, pop=pop, checkpoint_dir=tmp_path)
    assert res["risks"]["w1_rnn"]["sum"] < res["risks"]["current_only"]["sum"]
    assert res["risks"]["w1_rnn"]["XOR"] < res["risks"]["factorized_rnn"]["XOR"]
    assert (tmp_path / f"w1_rnn_seed_{FIXTURE_SEED}_h8.npz").exists()
