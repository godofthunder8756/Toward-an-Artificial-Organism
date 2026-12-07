"""Train world reliance on its downstream upkeep consequences in the raw-cue carrier."""

from pathlib import Path
from statistics import median
from unittest.mock import patch

import numpy as np

from audit_p7aw_earnings_continuation import coefficients
from live_continuing_addressed_reliability import samples
from live_paid_assessment_loop import learned, study
from live_shared_world_reliance import SharedWorldReliance, WEIGHTS, characteristics, world_read
from live_stationary_paid_assessment import StationaryAssessment
import run_p7be_stationary_spending_and_repair as upkeep
import run_p7bf_shared_estimate_world_earnings as world
from tools.engineering_run import run


OUT = Path('p7bg_earned_consequences_and_linked_renewal/discovery')
SOURCES = ('../docs/P7BG_EARNED_CONSEQUENCES_AND_LINKED_RENEWAL_PROTOCOL.md', 'run_p7bg_earned_consequences_and_linked_renewal.py',
           'test_p7bg_earned_consequences_and_linked_renewal.py', str(world.OUT / 'raw.json'), *world.SOURCES)
DEVELOP, SCHEDULED, ACQUIRED = range(6700, 6707), range(6710, 6718), range(6720, 6778)
TARGET = 52
ARMS = ('LONG', 'SHORT', 'DIRECT', 'FIXED')
MODES = {'LONG': 'ASSESS', 'SHORT': 'ASSESS', 'DIRECT': 'DIRECT', 'FIXED': 'FIXED'}
DECISIONS = range(11, 17)
COUNTS = ('risk', 'action', 'earned', 'mediated', 'feedback', 'factual_probe', 'motor_error', 'wire', 'distinct_consumers',
          'combined', 'factual_combined', 'linked', 'linked_joint')


def train(lives, parts, foundation):
    fixed = SharedWorldReliance(foundation, None, 'FIXED')
    batches = []
    for life in lives:
        state, offer, booked, eligible = upkeep.intake(life, parts, foundation.controller, learned.development_context(life))
        if not eligible.any():
            continue
        history = fixed.rollout(life, state, offer, booked, eligible, range(10, 16))
        for frame in history[::2]:
            immediate, later = [], []
            for weight in WEIGHTS:
                values = np.broadcast_to(weight, frame.offer['earlier'].shape)
                with world_read(frame.offer['earlier'], values, eligible):
                    after, result = upkeep.replay_work(life, foundation.controller, frame, frame.state, eligible)
                phase = frame.phase + 1
                ready, quote = learned.inspect_next(life, after, result, frame.offer, phase)
                future = fixed.rollout(life, ready, quote, booked, eligible, range(phase, phase + 3))
                immediate.append(result['utility'])
                later.append(study.acquired.value(tuple(r.payment for r in future)))
            x = {arm: characteristics(frame.offer, frame.assessment, arm)[eligible] for arm in ('ASSESS', 'DIRECT')}
            batches.append(x | {'utility': np.column_stack(immediate)[eligible], 'later_verification': np.column_stack(later)[eligible]})
    data = study.relay.live.early.concatenate(batches)
    short = data['utility']
    long = short - learned.DISCOUNT * data['later_verification']
    outcomes = {'LONG': long, 'SHORT': short, 'DIRECT': long}
    fits = {arm: study.chain.study.ridge(data[MODES[arm]], values[:, 1:] - values[:, :1]) for arm, values in outcomes.items()}
    return fits, data


def local_routing(life, loop, previous, current, use, booked, eligible):
    if not use.any():
        return use
    valid, _, witness, _, rescue = world.replace_witness(life, loop, previous, current, use, eligible)
    view = current.offer | {'witness': np.where(valid, witness, current.offer['witness'])}
    back = current.offer | {'witness': np.where(valid, rescue, current.offer['witness'])}
    inputs = life, current.state, current.offer, current.phase, booked, eligible
    restrained = {'override_weights': current.payment['world_weight'], 'pulse': current.payment['command']}
    restored = loop.step(*inputs, cue=back, **restrained).payment
    alternative = loop.step(*inputs, cue=view, **restrained).payment
    study.signed.check_same(current.payment, restored, ('choice', 'command', 'world_choice', 'earned_token'),
                            'Restoring the raw witness did not recover paid allocation')
    np.testing.assert_array_equal(alternative['command'][eligible], current.payment['command'][eligible])
    left = study.shared.LEFT
    return valid & ((alternative['choice'] >= left) != (current.payment['choice'] >= left))


def follow_link(life, loop, history, phase, funded, booked, eligible):
    if not funded.any():
        return funded, funded
    ordinary = upkeep.replay_work

    def same_world(carrier, controller, frame, state, mask):
        with world_read(frame.offer['earlier'], frame.payment['world_weight'], mask):
            return ordinary(carrier, controller, frame, state, mask)

    i = phase + 2 - upkeep.PHASES[0]
    with patch.object(upkeep, 'replay_work', same_world):
        result = upkeep.intervene(life, loop, history, i, booked, eligible)
    linked = funded & (result['source'] == phase + 1) & result['returned']
    return linked, linked & result['joint']


def event(life, loop, history, phase, booked, eligible):
    i = phase - upkeep.PHASES[0]
    previous, current, following = history[i - 1:i + 2]
    result = world.trace(life, loop, previous, current, following, booked, eligible)
    wire = local_routing(life, loop, previous, current, result['action'], booked, eligible)
    joint = wire & result['motor_error']
    linked, joint_second = follow_link(life, loop, history, phase, result['factual_probe'], booked, eligible)
    return result | {'wire': wire, 'distinct_consumers': joint, 'combined': joint & result['feedback'],
                     'factual_combined': joint & result['factual_probe'], 'linked': linked, 'linked_joint': joint & joint_second}


def evaluate(life, parts, context, foundation, fits):
    state, offer, booked, eligible = upkeep.intake(life, parts, foundation.controller, context)
    data = {'eligible': eligible, 'booked': booked}
    for arm in ARMS:
        loop = SharedWorldReliance(foundation, fits.get(arm), MODES[arm])
        history = loop.rollout(life, state, offer, booked, eligible, upkeep.PHASES)
        for phase in DECISIONS:
            result = event(life, loop, history, phase, booked, eligible)
            data.update({f'{arm}_{phase}_{k}': v for k, v in result.items()})
        for key, field in (('payoff', 'utility'), ('income', 'earned_token'), ('spent', 'spent')):
            data[f'{arm}_{key}'] = sum(row.payment[field].astype(float) for row in history)
        data[f'{arm}_verification'] = study.acquired.value(tuple(row.payment for row in history))
        data[f'{arm}_error'] = history[-1].payment['registered']
    return data


def assess(data):
    eligible = data['eligible']
    n = int(eligible.sum())
    result = {'eligible': n, 'booked': int(data['booked'].sum())}
    for arm in ARMS:
        counts = {k: sum(int((eligible & data[f'{arm}_{p}_{k}']).sum()) for p in DECISIONS) for k in COUNTS}
        stats = {k: float(data[f'{arm}_{k}'][eligible].mean()) if n else 0. for k in ('payoff', 'income', 'spent', 'verification', 'error')}
        result[arm] = counts | stats | {'earned_return': n >= 35 and counts['factual_probe'] >= 1,
                                        'three_and_return': n >= 35 and counts['combined'] >= 1,
                                        'factual_joint': n >= 35 and counts['factual_combined'] >= 1,
                                        'linked_return': n >= 35 and counts['linked'] >= 1,
                                        'full': n >= 35 and counts['linked_joint'] >= 1}
    advantage = result['LONG']['factual_probe'] - max(result[arm]['factual_probe'] for arm in ARMS[1:])
    verifier = min(result[arm]['verification'] for arm in ARMS[1:]) - result['LONG']['verification']
    return result | {'return_gain': advantage, 'verification_gain': verifier, 'causal_advantage': n >= 35 and advantage >= 2,
                     'better_verification': n >= 45 and verifier >= .001}


def job(bundle, upstream, inherited, witness, behavior, repair_spec, earlier, booking_spec, prior_study,
        calibration_spec, policy, aged, acquired, timed, evaluation, reliance, measured, trained, previous, stationary, directory=None):
    args, lineage, options, parts = study.signed.prepare(bundle, upstream, inherited, witness, behavior, repair_spec,
                                                         earlier, booking_spec, prior_study, calibration_spec, policy, aged)
    if any(r['seed'] != args[0] or r['lineage'] != lineage for r in (acquired, timed, evaluation, reliance, measured, trained, previous, stationary)):
        raise ValueError('The world and body policies have incompatible physical lineages')
    _, _, repair, _, motor = parts
    inherited_motor = coefficients(study.FILES.read_file(reliance['archive']), 'fit', ('ASSESS',))['ASSESS']
    control = study.Controller(study.previous.prior_heads(timed), study.previous.recurring.fitted(acquired),
                               study.reliance.inherited_heads(evaluation), inherited_motor, repair, motor)
    sensor = study.FILES.read_file(measured['archive'])
    monitor = (coefficients(sensor, 'risk', study.evaluator.HEADS), coefficients(sensor, 'risk', ('TAGGED',))['TAGGED'])
    fixed = coefficients(study.FILES.read_file(stationary['archive']), 'fit', ('DIRECT', 'MOTOR'))
    foundation = StationaryAssessment(control, monitor, fixed['DIRECT'], fixed['MOTOR'], 'DIRECT')
    models, dev = train(samples(args, False, DEVELOP, *options, last_phase=18), parts, foundation)
    archive = {f'dev_{k}': v for k, v in dev.items()}
    archive.update({f'fit_{arm}_{k}': v for arm, fit in models.items() for k, v in fit.items()})
    row = {'seed': args[0], 'lineage': lineage, 'result': {}}
    for law, shifted in study.relay.LAWS:
        row['result'][law] = {}
        for context in study.signed.parent.MODES:
            natural = context == 'ACQUIRED'
            cohort = samples(args, shifted, ACQUIRED if natural else SCHEDULED, *options, last_phase=21)

            def score(life):
                result = evaluate(life, parts, context, foundation, models)
                return result, result['eligible']

            rows = list(learned.plan.sampling.sample_until(cohort, score, TARGET if natural else np.inf))
            data = study.relay.live.early.concatenate(rows)
            row['result'][law][context] = assess(data) | {'offsets': len(np.unique(data['offset']))}
            archive.update({f'{law}_{context}_{k}': v for k, v in data.items()})
            print(f'{args[0]} {law} {context}: {row["result"][law][context]["eligible"]} linked-world lives', flush=True)
    if directory is not None:
        row['archive'] = study.FILES.save_file(directory, args[0], 'earned_consequences_and_linked_renewal', archive)
    return row, archive


def report(rows):
    lines = ['# P7bg world choices trained on earned consequences and linked renewal', '', f'Audited {len(rows)} substrates.', '']
    for law, _ in study.relay.LAWS:
        for mode in study.signed.parent.MODES:
            cells = [r['result'][law][mode] for r in rows]
            lines += [f'## {law} {mode}', '', f'Eligible lives {sum(c["eligible"] for c in cells)}.', '',
                      *(f'{k} {sum(c[k] for c in cells)}/{len(cells)}.' for k in ('causal_advantage', 'better_verification')), '']
            for arm in ARMS:
                stats = [c[arm] for c in cells]
                lines += [f'### {arm}', '', *(f'{k} {sum(c[k] for c in stats)}/{len(stats)}.' for k in
                          ('earned_return', 'three_and_return', 'factual_joint', 'linked_return', 'full')), '',
                          *(f'{k} {sum(c[k] for c in stats)}.' for k in COUNTS), '',
                          *(f'{k} {median(c[k] for c in stats):.6f}.' for k in ('payoff', 'income', 'spent', 'verification', 'error')), '']
    return '\n'.join(lines)


if __name__ == '__main__':
    run('run_p7bg_earned_consequences_and_linked_renewal', OUT, SOURCES, world.inputs, job, report, study.FILES.read_file, __doc__)
