"""Measure the physical value of the four alternatives at acquired P7ax offers."""

from concurrent.futures import ProcessPoolExecutor
import json

import numpy as np

import run_p7ax_acquired_reliability_replication as replication


study = replication.study
FIRST_OFFSETS = 8


def collect(life, original, booking, ordinary, controller, monitor, fits):
    prepared = controller.before_decision(life, original, booking, ordinary, replication.CONTEXT)
    offer, funded = replication.intake_data(life, prepared)
    state = life.age(prepared[0], study.DECIDE)
    booked = prepared[2]
    if not funded.any():
        return np.empty((0, 4)), np.empty(0), np.empty((0, 4), dtype=bool), funded
    arms = (study.joint.KEEP, study.joint.PROTECT, study.joint.RENEW, study.joint.SWITCH)
    continuation = [controller.follow(life, state, booked, study.joint.absolute(arm, offer, booked)) for arm in arms]
    loss = np.column_stack([study.acquired.value((a, b)) for _, a, _, b in continuation])
    probes = np.column_stack([b['bought'] for _, _, _, b in continuation])
    probability = study.compare_risks(offer, monitor)
    chosen = study.select(offer, booked, 'ASSESS', fits, probability)
    actions = np.where(chosen >= study.shared.LEFT, study.joint.SWITCH, chosen)
    enacted = loss[np.arange(len(offer['port'])), actions]
    return loss[funded], enacted[funded], probes[funded], funded


def replay(spec, row):
    args, _, options, parts = study.signed.prepare(*spec[:-5])
    learned, timed, evaluation, reliance_record, evidence = spec[-5:]
    original, booking, repair, ordinary, motor = parts
    source = study.FILES.read_file(evidence['archive'])
    tape = study.FILES.read_file(row['archive'])
    monitor = replication.coefficients(source, 'monitor', study.evaluator.HEADS)
    fits = replication.coefficients(source, 'value', study.MODELS)
    older = study.FILES.read_file(reliance_record['archive'])
    old_motor = replication.coefficients(older, 'fit', ('ASSESS',))['ASSESS']
    controller = study.Controller(study.previous.prior_heads(timed), study.previous.recurring.fitted(learned),
                                  study.reliance.inherited_heads(evaluation), old_motor, repair, motor)
    records = {}
    for law, shifted in study.relay.LAWS:
        offsets = [int(offset) for offset in np.unique(tape[f'{law}_offset'])[:FIRST_OFFSETS]]
        obs = [collect(life, original, booking, ordinary, controller, monitor, fits)
               for life in study.samples(args, shifted, offsets, *options)]
        loss, realized, probes, funded = [np.concatenate(x) for x in zip(*obs, strict=True)]
        same = np.isin(tape[f'{law}_offset'], offsets)
        expected = tape[f'{law}_funded'][same]
        np.testing.assert_array_equal(funded, expected)
        np.testing.assert_allclose(realized, tape[f'{law}_loss_ASSESS'][same][expected], rtol=0., atol=1e-10)
        records[law] = loss, realized, probes
    return records


def summarize(loss, realized, probes):
    switch = loss[:, study.joint.SWITCH]
    other = loss[:, :study.joint.SWITCH].min(1)
    useful = other - switch > .001
    return {'paired_offers': len(loss), 'switch_better_by_.001': int(useful.sum()),
            'switch_better_and_later_probe': int((useful & probes[:, study.joint.SWITCH]).sum()),
            'actions_with_identical_loss': int((np.ptp(loss, axis=1) < 1e-8).sum()),
            'best_fixed_loss': float(loss.mean(0).min()), 'best_option_per_case_loss': float(loss.min(1).mean()),
            'assessor_loss': float(realized.mean())}


def main():
    rows = replication.read_runs(replication.OUT)
    with ProcessPoolExecutor(max_workers=3) as pool:
        jobs = [pool.submit(replay, spec, row) for spec, row in zip(replication.inputs(), rows, strict=True)]
        records = [future.result() for future in jobs]
    result = {}
    for law, _ in study.relay.LAWS:
        values = [np.concatenate(column) for column in zip(*(r[law] for r in records), strict=True)]
        result[law] = summarize(*values)
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
