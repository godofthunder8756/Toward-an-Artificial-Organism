"""Learn to spend on maintenance whose effects reach later upkeep decisions."""

from pathlib import Path
from statistics import median

import numpy as np

from audit_p7aw_earnings_continuation import coefficients
from live_continuing_addressed_reliability import samples
from live_paid_assessment_loop import AssessmentLoop, learned, study
import run_p7bc_recurrent_paid_assessment as recurring
from tools.engineering_run import run


OUT = Path('p7bd_horizon_credit_for_maintenance/discovery')
SOURCES = ('../docs/P7BD_HORIZON_CREDIT_FOR_MAINTENANCE_PROTOCOL.md', 'run_p7bd_horizon_credit_for_maintenance.py',
           'test_p7bd_horizon_credit_for_maintenance.py', *recurring.SOURCES)
DEVELOP, SCHEDULED, ACQUIRED = range(6420, 6429), range(6440, 6449), range(6450, 6510)
TARGET, HORIZON = 52, 6
ARMS = ('LONG', 'SHORT', 'FROZEN')
DECISIONS = (12, 15)
COUNTS = ('eligible_repeat', 'purchased', 'changed_estimate', 'changed_work', 'changed_payment', 'changed_route')


def substitute_terminal(controller, monitor, models, fit):
    terminal, *others = models
    return AssessmentLoop(controller, monitor, (terminal | {'TAGGED': fit}, *others), 'TAGGED')


def paired_returns(life, loop, frame, booked, eligible):
    immediate, long = [], []
    for operation in learned.plan.OPERATIONS:
        work = study.joint.absolute(operation, frame.offer, booked)
        after, trace = loop.controller.step(life, frame.state, frame.phase, work)
        ready, quote = learned.inspect_next(life, after, trace, frame.offer, frame.phase + 1)
        future = loop.rollout(life, ready, quote, booked, eligible, range(frame.phase + 1, frame.phase + HORIZON + 1))
        long.append(study.acquired.value((trace, *(r.payment for r in future))))
        immediate.append(trace['verification'])
    return np.column_stack(immediate), np.column_stack(long)


def train(lives, parts, controller, monitor, models):
    loop = AssessmentLoop(controller, monitor, models, 'TAGGED')
    rows = []
    for life in lives:
        state, offer, booked, eligible = learned.intake(life, parts, controller, learned.development_context(life))
        if not eligible.any():
            continue
        replay = loop.rollout(life, state, offer, booked, eligible, range(10, 16))
        for phase in DECISIONS:
            frame = replay[phase - 10]
            use = eligible & (frame.offer['balance'] > 0)
            if not use.any():
                continue
            short, long = paired_returns(life, loop, frame, booked, eligible)
            observed = learned.features(study.REEVALUATE, frame.offer, monitor, 'TAGGED')
            rows.append({'features': observed[use], 'SHORT': short[use], 'LONG': long[use]})
    data = study.relay.live.early.concatenate(rows)
    fits = {arm: study.chain.study.ridge(data['features'], learned.plan.score_costs(data[arm]))
            for arm in ('LONG', 'SHORT')}
    return fits | {'FROZEN': models[0]['TAGGED']}, data


def response(life, loop, measured, offer, booked, eligible):
    valid = eligible & (offer.offer['balance'] > 0)
    use = valid & measured.payment['bought']
    fields = {key: np.zeros(len(use), dtype=bool) for key in COUNTS}
    fields.update(eligible_repeat=valid, purchased=use, actual_work=offer.payment['choice'],
                  actual_bank=offer.offer['balance'], work_without_record=offer.payment['choice'])
    if not use.any():
        return fields

    retained = recurring.no_new_record(life, loop.controller, measured, use)
    aged = life.age(retained, offer.phase)
    observed = life.read_witness(offer.state)
    held = np.where(use, life.read_witness(aged), observed)
    cut = life.write_witness(offer.state, held)
    restored = life.write_witness(cut, observed)
    read = recurring.paired_observations()
    original, alternative, recovered = [read(life, s, offer.phase, offer.offer['elapsed'])
                                        for s in (offer.state, cut, restored)]
    fixed = tuple(key for key in original if key != 'witness')
    for q in (alternative, recovered):
        study.signed.check_same(original, q, fixed, 'Only the purchased reliability record may be removed')
    base, without, rescue = [loop.assess(q) for q in (original, alternative, recovered)]
    np.testing.assert_allclose(base, offer.assessment, atol=4e-6, rtol=0.)
    np.testing.assert_allclose(rescue, offer.assessment, atol=4e-6, rtol=0.)
    changed = use & study.changed_risk(base, without)
    if not changed.any():
        return fields
    removed = np.where(changed[:, None, None], without, offer.assessment)
    repaired = loop.step(life, offer.state, offer.offer, offer.phase, booked, eligible, router=rescue).payment
    study.signed.check_same(offer.payment, repaired, ('choice', 'command', 'next_balance'),
                            'Restoring the paid record did not reproduce the actual choice')
    alternate = loop.step(life, offer.state, offer.offer, offer.phase, booked, eligible, router=removed).payment
    actual = offer.payment
    work = changed & (actual['choice'] != alternate['choice']) & (actual['spent'] | alternate['spent'])
    fields.update(changed_estimate=changed, changed_work=work, changed_payment=work & (actual['spent'] != alternate['spent']),
                  changed_route=work & ((actual['choice'] >= study.shared.LEFT) != (alternate['choice'] >= study.shared.LEFT)),
                  work_without_record=alternate['choice'])
    return fields


def evaluate(life, context, parts, controller, monitor, models, terminal):
    state, offer, booked, eligible = learned.intake(life, parts, controller, context)
    record = {'eligible': eligible, 'booked': booked}
    for arm in ARMS:
        loop = substitute_terminal(controller, monitor, models, terminal[arm])
        history = loop.rollout(life, state, offer, booked, eligible, range(10, 19))
        switches = []
        for phase in DECISIONS:
            data = response(life, loop, history[phase - 11], history[phase - 10], booked, eligible)
            record.update({f'{arm}_{phase}_{key}': val for key, val in data.items()})
            switches.append(data['changed_work'])
        record[f'{arm}_repeat'] = switches[0] & switches[1]
        record[f'{arm}_value'] = study.acquired.value(tuple(frame.payment for frame in history[2:]))
        record[f'{arm}_error'] = history[-1].payment['registered']
        record[f'{arm}_spent'] = sum(frame.payment['spent'].astype(int) for frame in history)
    return record


def assess(data):
    use = data['eligible']
    n = int(use.sum())
    output = {'eligible': n, 'booked': int(data['booked'].sum())}
    for arm in ARMS:
        counts = {key: sum(int((data[f'{arm}_{phase}_{key}'] & use).sum()) for phase in DECISIONS) for key in COUNTS}
        repeated = int((data[f'{arm}_repeat'] & use).sum())
        output[arm] = counts | {'repeated': repeated, 'used': n >= 35 and counts['changed_work'] >= 2,
                                'used_twice': n >= 35 and repeated >= 1,
                                **{key: float(data[f'{arm}_{key}'][use].mean()) if n else 0. for key in ('value', 'error', 'spent')}}
    gain = min(output[arm]['value'] for arm in ('SHORT', 'FROZEN')) - output['LONG']['value']
    isolated_gain = output['LONG']['changed_work'] - max(output[arm]['changed_work'] for arm in ('SHORT', 'FROZEN'))
    return output | {'gain': gain, 'isolation_gain': isolated_gain, 'useful': n >= 45 and gain >= .001,
                     'causal_advantage': n >= 35 and isolated_gain >= 2}


def job(bundle, upstream, inherited, witness, behavior, repair_spec, earlier, booking_spec, prior_study,
        calibration_spec, policy, aged, acquired, timed, evaluation, reliance, measured, trained, directory=None):
    args, lineage, options, parts = study.signed.prepare(bundle, upstream, inherited, witness, behavior, repair_spec,
                                                         earlier, booking_spec, prior_study, calibration_spec, policy, aged)
    seed = args[0]
    if any(row['seed'] != seed or row['lineage'] != lineage for row in (acquired, timed, evaluation, reliance, measured, trained)):
        raise ValueError('The fitted terminal policy and carrier must share a lineage')
    _, _, repair, _, motor = parts
    previous = coefficients(study.FILES.read_file(reliance['archive']), 'fit', ('ASSESS',))['ASSESS']
    controller = study.Controller(study.previous.prior_heads(timed), study.previous.recurring.fitted(acquired),
                                  study.reliance.inherited_heads(evaluation), previous, repair, motor)
    source = study.FILES.read_file(measured['archive'])
    monitor = (coefficients(source, 'risk', study.evaluator.HEADS), coefficients(source, 'risk', ('TAGGED',))['TAGGED'])
    frozen = study.FILES.read_file(trained['archive'])
    models = tuple(coefficients(frozen, stage, learned.EVIDENCE if stage == 'terminal' else ('TAGGED',))
                   for stage in ('terminal', 'late', 'motor', 'early'))
    terminal, data = train(samples(args, False, DEVELOP, *options, last_phase=21), parts, controller, monitor, models)
    archive = {f'dev_{key}': val for key, val in data.items()}
    archive.update({f'fit_{arm}_{key}': val for arm, fit in terminal.items() for key, val in fit.items()})
    end = {'seed': seed, 'lineage': lineage, 'result': {}}
    for law, shifted in study.relay.LAWS:
        end['result'][law] = {}
        for context in study.signed.parent.MODES:
            natural = context == 'ACQUIRED'
            cohort = samples(args, shifted, ACQUIRED if natural else SCHEDULED, *options, last_phase=18)

            def stage(life):
                observed = evaluate(life, context, parts, controller, monitor, models, terminal)
                return observed, observed['eligible']

            tapes = list(learned.plan.sampling.sample_until(cohort, stage, TARGET if natural else np.inf))
            data = study.relay.live.early.concatenate(tapes)
            end['result'][law][context] = assess(data) | {'offsets': len(np.unique(data['offset']))}
            archive.update({f'{law}_{context}_{key}': value for key, value in data.items()})
            print(f'{seed} {law} {context}: {end["result"][law][context]["eligible"]} eligible horizon decisions', flush=True)
    if directory is not None:
        end['archive'] = study.FILES.save_file(directory, seed, 'horizon_credit_for_maintenance', archive)
    return end, archive


def report(rows):
    lines = ['# P7bd delayed consequences of a paid upkeep decision', '', f'Audited {len(rows)} substrates.', '']
    for law, _ in study.relay.LAWS:
        for mode in study.signed.parent.MODES:
            cells = [row['result'][law][mode] for row in rows]
            lines += [f'## {law} {mode}', '', f'Eligible lives {sum(c["eligible"] for c in cells)}.', '',
                      *(f'{key} {sum(c[key] for c in cells)}/{len(cells)}.' for key in ('causal_advantage', 'useful')), '',
                      f'Median verification gain {median(c["gain"] for c in cells):+.6f}.', '']
            for arm in ARMS:
                values = [cell[arm] for cell in cells]
                lines += [f'### {arm}', '', *(f'{key} {sum(c[key] for c in values)}/{len(cells)}.' for key in
                          ('used', 'used_twice')), '', *(f'{key} {sum(c[key] for c in values)}.' for key in (*COUNTS, 'repeated')),
                          '', *(f'{key} {median(c[key] for c in values):.6f}.' for key in ('value', 'error', 'spent')), '']
    return '\n'.join(lines)


if __name__ == '__main__':
    run('run_p7bd_horizon_credit_for_maintenance', OUT, SOURCES, recurring.inputs, job, report, study.FILES.read_file, __doc__)
