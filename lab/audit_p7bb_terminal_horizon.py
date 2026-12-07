"""Compare four affordable continuations on the archived P7bb sensing returns."""

import json

import numpy as np

from audit_p7aw_earnings_continuation import coefficients, read_runs
from live_continuing_addressed_reliability import samples
from live_paid_assessment_loop import AssessmentLoop, learned, study


def compare(life, loop, parts, booked_context, selected, archived):
    controller, monitor = loop.controller, loop.monitor
    state, quote, booked, eligible = learned.intake(life, parts, controller, booked_context)
    first, probe, last = loop.rollout(life, state, quote, booked, eligible, range(10, 13))
    np.testing.assert_array_equal(first.payment['choice'][selected], archived['first_work'][selected])
    np.testing.assert_array_equal(probe.payment['address'][selected], archived['factual_lane'][selected])
    np.testing.assert_array_equal(last.payment['choice'][selected], archived['terminal_work'][selected])
    keep = np.zeros_like(last.payment['choice'])
    retained, _, _ = learned.spend(life, controller, probe.state, probe.offer, study.MEASURE, keep)
    donor = np.where(selected, life.read_witness(retained), life.read_witness(last.state))
    edited = life.write_witness(last.state, donor)
    paired = learned.plan.sampling.paired_gap_read()
    actual, alternative = [paired(life, s, last.phase, last.offer['elapsed']) for s in (last.state, edited)]
    study.signed.check_same(actual, alternative, tuple(key for key in actual if key != 'witness'),
                            'Adjusting only the witness changed the current offer')
    cut_risk = loop.assess(alternative)
    changed = learned.decide(last.phase, last.offer, booked, eligible, controller, monitor, loop.terminal['TAGGED'],
                             'TAGGED', override=cut_risk)
    requested = {}
    for label, option in zip(('keep', 'protect', 'renew', 'switch'), learned.plan.OPERATIONS, strict=True):
        work = study.joint.absolute(option, last.offer, booked)
        after, current = controller.step(life, last.state, last.phase, work)
        ready, offer = learned.inspect_next(life, after, current, last.offer, last.phase + 1)
        following = loop.rollout(life, ready, offer, booked, eligible, range(last.phase + 1, 19))
        discount = study.acquired.value((current, *(frame.payment for frame in following)))
        requested[label] = current['verification'], discount
    return [{'offset': int(life.initial.tape['offset'][0]), 'bank': int(last.offer['balance'][i]),
             'action': int(last.payment['choice'][i]), 'action_without_renewal': int(changed[i]),
             'assessment_delta': float(np.abs(cut_risk[i] - last.assessment[i]).max()),
             'immediate_and_continued_loss': {label: [float(loss[i]) for loss in pair] for label, pair in requested.items()}}
            for i in np.flatnonzero(selected)]


def replay(spec, trained):
    args, _, options, parts = study.signed.prepare(*spec[:-5])
    acquired, timed, evaluation, reliance, measured = spec[-5:]
    _, _, repair, _, motor = parts
    prior = coefficients(study.FILES.read_file(reliance['archive']), 'fit', ('ASSESS',))['ASSESS']
    controller = study.Controller(study.previous.prior_heads(timed), study.previous.recurring.fitted(acquired),
                                  study.reliance.inherited_heads(evaluation), prior, repair, motor)
    recorded = study.FILES.read_file(measured['archive'])
    monitor = (coefficients(recorded, 'risk', study.evaluator.HEADS), coefficients(recorded, 'risk', ('TAGGED',))['TAGGED'])
    archive = study.FILES.read_file(trained['archive'])
    models = tuple(coefficients(archive, stage, learned.EVIDENCE if stage == 'terminal' else learned.ARMS)
                   for stage in ('terminal', 'late', 'motor', 'early'))
    loop = AssessmentLoop(controller, monitor, models, 'TAGGED')
    rows = []
    for law, shifted in study.relay.LAWS:
        for mode in study.signed.parent.MODES:
            prefix = f'{law}_{mode}_'
            base = {key[len(prefix):]: v for key, v in archive.items() if key.startswith(prefix)}
            offsets = np.unique(base['offset'][base['returned']]).tolist()
            cursor = {k: int(np.searchsorted(base['offset'], k)) for k in offsets}
            for life in samples(args, shifted, offsets, *options, last_phase=18):
                k = int(life.initial.tape['offset'][0])
                first = cursor[k]
                cursor[k] += life.initial.size
                tape = {key: v[first:cursor[k]] for key, v in base.items()}
                if tape['returned'].any():
                    rows.extend({'seed': args[0], 'law': law, 'booking': mode, **r}
                                for r in compare(life, loop, parts, mode, tape['returned'], tape))
    expected = sum(cell['returned'] for law in trained['result'].values() for cell in law.values())
    if len(rows) != expected:
        raise ValueError('Some archived independently selected returns did not replay')
    return rows


def main():
    trained = {r['seed']: r for r in read_runs(learned.OUT)}
    output = []
    for spec in learned.plan.inputs():
        row = trained[spec[1]['seed']]
        if any(cell['returned'] for law in row['result'].values() for cell in law.values()):
            output.extend(replay(spec, row))
    print(json.dumps(output, indent=2))


if __name__ == '__main__':
    main()
