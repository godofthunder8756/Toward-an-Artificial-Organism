"""Rebuild each specialist-and-return case and see whether the earlier P7ay returns persist."""

import json

import numpy as np

from audit_p7aw_earnings_continuation import coefficients, read_runs
import run_p7ba_shared_evaluation_specialists as current


study, addressed = current.study, current.addressed
KEYS = ('original_job', 'alternate_job', 'original_pulse', 'alternate_pulse', 'actual_later_lane',
        'alternate_later_lane', 'motor', 'joint', 'probe', 'natural', 'return', 'endogenous', 'combined_return',
        'changed_motor_error')


def visit(life, parts, controller, monitor, router, motors, mode, label, known, mask, start):
    new = current.execute(life, parts, controller, monitor, router, motors, mode)
    rows = start + np.flatnonzero(mask)
    if label == 'new joint specialist use':
        for k in KEYS:
            np.testing.assert_array_equal(new[k][mask], known[k][rows])
    else:
        np.testing.assert_array_equal(new['original_job'][mask], known['chosen'][rows])
        np.testing.assert_array_equal(new['alternate_job'][mask], known['alternative'][rows])
    original, booking, _, ordinary, _ = parts
    state, offer, booked, eligible = addressed.intake(life, original, booking, ordinary, controller, mode)
    downstream = []
    for operation in (new['original_job'], new['alternate_job']):
        funded, payment, _ = current.funded_quote(life, state, offer, operation)
        _, _, later = current.continue_motor(life, controller, state, funded, payment, booked, new['original_pulse'], eligible)
        downstream.append(later)
    return [{'offset': int(life.initial.tape['offset'][0]), 'cohort': label, 'row': start + int(i),
             'later_bank': [int(t['in_bank'][i]) for t in downstream],
             'later_jobs': [int(t['choice'][i]) for t in downstream],
             **{key: new[key][i].item() for key in KEYS}} for i in np.flatnonzero(mask)]


def case_scan(args, options, parts, controller, monitor, router, motors, tape, law, shifted, mode, offsets, label):
    prefix = f'{law}_{mode}_'
    known = {k[len(prefix):]: val for k, val in tape.items() if k.startswith(prefix)}
    field = 'joint' if label == 'new joint specialist use' else 'endogenous'
    mask = known[field]
    if not mask.any():
        return []
    if offsets is None:
        offsets = [int(k) for k in np.unique(known['offset'])]
    last = int(np.flatnonzero(mask)[-1])
    offset = 0
    examples = []
    for life in addressed.samples(args, shifted, offsets, *options):
        end = offset + life.initial.size
        selected = mask[offset:end]
        if selected.any():
            examples.extend(visit(life, parts, controller, monitor, router, motors, mode, label, known, selected, offset))
        offset = end
        if offset > last:
            break
    if len(examples) != int(mask.sum()):
        raise ValueError('Some archived cases were absent from the replay')
    return [{'seed': args[0], 'law': law, 'booking': mode, **row} for row in examples]


def replay(spec, row):
    args, _, options, parts = study.signed.prepare(*spec[:-5])
    learned, timed, evaluation, reliance, measured = spec[-5:]
    _, _, repair, _, motor = parts
    early = coefficients(study.FILES.read_file(reliance['archive']), 'fit', ('ASSESS',))['ASSESS']
    controller = study.Controller(study.previous.prior_heads(timed), study.previous.recurring.fitted(learned),
                                  study.reliance.inherited_heads(evaluation), early, repair, motor)
    past = study.FILES.read_file(measured['archive'])
    here = study.FILES.read_file(row['archive'])
    monitor = (coefficients(past, 'risk', study.evaluator.HEADS), coefficients(past, 'risk', ('TAGGED',))['TAGGED'])
    router = coefficients(past, 'action', ('TAGGED',))['TAGGED']
    motors = coefficients(here, 'fit', current.MODELS)
    outcomes = []
    for law, shifted in study.relay.LAWS:
        for mode in study.signed.parent.MODES:
            common = (args, options, parts, controller, monitor, router, motors)
            outcomes.extend(case_scan(*common, past, law, shifted, mode, addressed.HELD, 'earlier acquired or scheduled return'))
            outcomes.extend(case_scan(*common, here, law, shifted, mode, None, 'new joint specialist use'))
    return outcomes


def main():
    results = []
    for spec, row in zip(current.prior.inputs(), read_runs(current.OUT), strict=True):
        previous = any(d['endogenous'] for mode in spec[-1]['result'].values() for d in mode.values())
        joint = any(d['joint'] for mode in row['result'].values() for d in mode.values())
        if previous or joint:
            results.extend(replay(spec, row))
    print(json.dumps(results, indent=2))


if __name__ == '__main__':
    main()
