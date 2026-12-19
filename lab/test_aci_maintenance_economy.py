"""Independent checks of the reduced ledger, receipt controls and native cuts."""
from fractions import Fraction
import gzip
import hashlib
from itertools import combinations, product
import json
from pathlib import Path
from statistics import mean

import pytest
import torch

from lab import aci_maintenance_economy as study
from lab import aci_recovery_timing as timing
from lab import aci_write_consequences as cuts


def test_first_attempt_and_recovery_are_different_operations():
    writes = tuple(range(8))
    for delay, port in product(study.DELAYS, (0, 1)):
        assert study.deliver(writes, port, port, delay) == (port, 0, writes)
        assert study.deliver(writes, port, 1-port, delay, False) == (None, delay, ())
        assert study.deliver(writes, port, 1-port, delay) == (1-port, delay, writes)


def test_outcome_history_cannot_beat_chance_without_information():
    for regime in ("masked", "independent"):
        for block in study.probabilities(regime, 8):
            assert block["optimal"] == block["last"] == block["alternate"] == Fraction(1, 2)
    # With a known single but unannounced switch, the final change is predictable
    # if all previous feedback still agrees. The most recent address alone misses it.
    changing = study.probabilities("changing", 8)
    assert changing[-1]["optimal"] == 0
    assert changing[-1]["last"] == Fraction(1, 7)


def test_expected_costs_against_independent_fixed_schedules():
    trace = dict(costs=list(range(1, 65)), payloads=list(range(64)), balances=[{"reserve": 10000}] * 8,
                 initial={"reserve": 10000}, final={"reserve": 10000})
    for regime in ("changing", "stable"):
        routes = study.histories(regime)
        for delay in (1, 8):
            record = study.evaluate(trace, regime, delay, 8)
            payments = [sum(trace["costs"][j:j+delay]) for j in range(0, 64, 8)]
            expected = {mean(sum(cost for cost, prediction, link in zip(payments, schedule, path)
                                 if prediction != link) for path in routes)
                        for schedule in product((0, 1), repeat=8)}
            assert expected == {record["debt"]["fixed"]}
            assert record["debt"]["last"] == pytest.approx(study.replay(trace, regime, delay)["expected_debt"])
            assert record["saving"] <= record["free_history_bound"] <= record["free_oracle_bound"]


def test_archives_and_independent_prefix_arithmetic():
    raw = cuts.SOURCE.read_bytes()
    data = json.loads(gzip.decompress(raw))
    followup = json.loads(gzip.decompress(Path(__file__).with_name("aci_write_consequences_results.json.gz").read_bytes()))
    assert data["source_sha256"] == hashlib.sha256(study.SOURCE.read_bytes()).hexdigest()
    assert followup["source_sha256"] == hashlib.sha256(raw).hexdigest()
    assert followup["governance"] == data["governance"] == study.v6.FLAGS
    assert data["summary"] == study.summarize(data["rows"])
    for row, audit in zip(data["rows"], followup["rows"], strict=True):
        trace = row["trace"]
        assert (trace["seed"], trace["source_link"]) == (audit["seed"], audit["source_link"])
        assert len(trace["costs"]) == len(set(trace["payloads"])) == 64
        assert [r["step"] for r in audit["cuts"]] == list(range(133, 197))
        assert all(r["polarization"] > 0 and r["precursor"] > 0 for r in audit["cuts"])
        assert cuts.rescheduling_bound(trace) == audit["free_scheduling_bound"] < study.TARGET
        assert len(row["panels"]) == 48
        for cell in row["panels"]:
            n, d = cell["n"], cell["delay"]
            charges = [sum(trace["costs"][j:j+d]) for j in range(0, 8*n, 8)]
            assert cell["debt"]["fixed"] == pytest.approx(sum(charges)/2)
            if cell["regime"] in ("stable", "changing"):
                expected = charges[0]/2 + .006*(n-1)
                if cell["regime"] == "changing":
                    expected += sum(charges[1:])/7
                assert cell["debt"]["last"] == pytest.approx(expected)
            if n == 8:
                check = cell["replay"]
                assert check["delivered"] == check["histories"] * 8
                assert check["min_reserve"] > 0
                assert check["expected_debt"] == pytest.approx(cell["debt"]["last"])


def test_reordering_bound_on_a_small_exhaustive_fixture():
    payments = [3, 5, 1, 4, 1, 6, 9, 2, 8, 2]
    maximum = max(sum(c) for c in combinations(payments, 8)) / 200
    assert cuts.rescheduling_bound({"costs": payments, "initial": {"reserve": 100}}) == maximum


def test_native_cut_preserves_charges_and_first_step_body():
    state = study.v6.body.make_initial_state()
    model = study.v6.body
    torch.set_num_threads(1)
    xs, ys, dx = model.grid_xy()
    args = dict(mode="full_predictive", k_rim=model.make_gaussian_kernel(dx),
                k_disk=model.make_disk_kernel(2.2, dx), xs=xs, ys=ys)
    meta = model.family_metadata("F1_bait_trap_corrupt", 29600)

    def step(st, t):
        return model.step_organism(st, env=model.ecology_env(meta, t), t=t, **args)

    full, blocked = cuts.cut_step(state, 1, step)
    assert all(torch.equal(full[k], blocked[k]) for k in full if k != "intra")
    assert torch.equal(full["intra"][:2], blocked["intra"][:2])
    assert not torch.equal(full["intra"][2:], blocked["intra"][2:])


def test_delayed_recovery_and_native_payment_grid():
    data = json.loads(gzip.decompress(Path(__file__).with_name("aci_recovery_timing_results.json.gz").read_bytes()))
    assert data["source_sha256"] == hashlib.sha256(cuts.SOURCE.read_bytes()).hexdigest()
    assert data["governance"] == study.v6.FLAGS
    traces = json.loads(gzip.decompress(cuts.SOURCE.read_bytes()))["rows"]
    for row, reference in zip(data["rows"], traces, strict=True):
        trace = reference["trace"]
        assert (row["seed"], row["source_link"]) == (trace["seed"], trace["source_link"])
        assert row["free_reference"] == trace["final"]["reserve"]
        cells = {(r["start"], r["switched"], r["remember"], r["delayed"]): r for r in row["records"]}
        assert len(cells) == len(row["records"]) == 16
        for start, switched, remember, delayed in product((False, True), repeat=4):
            record = cells[start, switched, remember, delayed]
            missed = [i for i in range(8) if (start ^ (switched and i >= 4)) !=
                      (remember and i > 0 and (start ^ (switched and i > 4)))]
            assert list(timing.retry_blocks(trace["payloads"], start, switched, remember)) == missed
            assert record["misses"] == missed
            assert len(record["steps"]) == 8
            for i, step in enumerate(record["steps"]):
                assert (step["retry"] > 0) == (i in missed)
                assert (step["immediate_motor_difference"] > 0) == (delayed and i in missed)
                assert step["memory"] == (.006 if remember and i < 7 else 0.)
            assert (record["motor_vs_immediate"] > 0) == (delayed and bool(missed))
            if not missed and not remember:
                assert record["final"] == trace["final"]
        for switched, delayed in product((False, True), repeat=2):
            fixed, retained = [mean(cells[j, switched, use, delayed]["final"]["reserve"] for j in (0, 1))
                               for use in (False, True)]
            assert (retained - fixed)/row["initial"] < study.TARGET
