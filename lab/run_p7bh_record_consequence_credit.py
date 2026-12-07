"""Learn ordinary allocation from paired downstream consequences of a paid record."""

from dataclasses import replace
from pathlib import Path
from statistics import median

import numpy as np

from audit_p7aw_earnings_continuation import coefficients, read_runs
from audit_p7bg_earned_trace import foundation_for, next_offer, renewal_stages
from live_continuing_addressed_reliability import samples
from live_paid_assessment_loop import enact_motor, learned, motor_offer, study
from live_shared_world_reliance import SharedWorldReliance, world_read
from live_stationary_paid_assessment import StationaryAssessment, allocator_features
import run_p7bg_earned_consequences_and_linked_renewal as previous
from tools.engineering_run import run


world, upkeep = previous.world, previous.upkeep
OUT = Path('p7bh_record_consequence_credit/discovery')
SOURCES = ('../docs/P7BH_RECORD_CONSEQUENCE_CREDIT_PROTOCOL.md', 'run_p7bh_record_consequence_credit.py',
           'test_p7bh_record_consequence_credit.py', 'audit_p7bg_earned_trace.py', str(previous.OUT / 'raw.json'),
           *previous.SOURCES)
DEVELOP, SCHEDULED, ACQUIRED = range(6780, 6788), range(6800, 6808), range(6810, 6868)
TARGET = 52
ARMS = ('RECORD', 'YOKED', 'HORIZON', 'IMMEDIATE', 'FROZEN')
DISCOUNT = study.signed.base.DISCOUNT
COUNTS = ('risk', 'action', 'earned', 'mediated', 'probe', 'original_probe', 'suppressed_probe',
          'initial_wiring', 'initial_motor', 'three_consumers', 'renewed_wiring', 'renewed_motor',
          'address_return', 'timing_return', 'earlier_original', 'earlier_wiring_only',
          'strict_address', 'strict_timing', 'suppressed_address', 'suppressed_timing')
PATHS = ('original_probe', 'suppressed_probe', 'address_return', 'earlier_original', 'strict_address', 'strict_timing')
METRICS = ('payoff', 'income', 'spent', 'verification', 'error')
TRACE = ('actual_world', 'other_world', 'first_earned', 'other_earned', 'follow_work', 'other_follow_work')


def inputs():
    rows = {r['seed']: r for r in read_runs(previous.OUT)}
    return [(spec, rows[spec[1]['seed']]) for spec in world.inputs()]


def work_branch(life, loop, frame, operation, booked, eligible):
    alternative = study.joint.absolute(operation, frame.offer, booked)
    work = np.where(eligible, alternative, frame.payment['choice'])
    funded, payment, quote = motor_offer(life, frame.state, frame.offer, frame.phase, work)
    x = learned.motor.features(quote, 'TAGGED', frame.assessment, frame.offer)
    command = learned.motor.pulse_choice(study.predict(x, loop.foundation.repair_model))
    with world_read(frame.offer['earlier'], frame.payment['world_weight'], eligible) as receipt:
        after, trace = enact_motor(life, loop.controller, frame.state, frame.phase, funded, payment, command, eligible)
    return replace(frame, after=after, payment=trace | receipt)


def without_paid_record(life, loop, branch, state, quote, eligible):
    use = eligible & branch.payment['bought']
    if not use.any():
        return state, quote, use
    held = world.no_write(life, loop, branch, use, eligible)
    phase = branch.phase + 1
    stored = life.read_witness(state)
    other = life.read_witness(life.age(held, phase))
    cut = life.write_witness(state, np.where(use, other, stored))
    (actual, removed), matched = upkeep.paired_read(life, (state, cut), phase, quote['elapsed'])
    np.testing.assert_allclose(actual['witness'], quote['witness'], rtol=0., atol=4e-6)
    paired = use & matched
    cut = life.write_witness(state, np.where(paired, other, stored))
    return cut, quote | {'witness': np.where(paired, removed['witness'], quote['witness'])}, paired


def continuation_loss(life, loop, frame, ready, quote, booked, eligible):
    first = frame.phase + 1
    future = loop.rollout(life, ready, quote, booked, eligible, range(first, first + 3))
    return study.acquired.value(tuple(r.payment for r in future))


def outcomes(life, loop, frame, booked, eligible):
    rows = []
    for operation in learned.plan.OPERATIONS:
        branch = work_branch(life, loop, frame, operation, booked, eligible)
        ready, quote = next_offer(life, branch)
        late = continuation_loss(life, loop, branch, ready, quote, booked, eligible)
        cut, cut_quote, paired = without_paid_record(life, loop, branch, ready, quote, eligible)
        if paired.any():
            removed = continuation_loss(life, loop, branch, cut, cut_quote, booked, eligible)
        else:
            removed = late
        rows.append((branch.payment['verification'], late, np.where(paired, removed, late), paired))
    return dict(zip(('immediate', 'late', 'without_record', 'paired'),
                    (np.column_stack(items) for items in zip(*rows, strict=True)), strict=True))


def training_targets(data):
    loss = data['immediate'] + DISCOUNT * data['late']
    observed = DISCOUNT * (data['without_record'] - data['late'])
    recorded = np.where(data['paired'], observed, 0.)
    return {'RECORD': loss - recorded, 'YOKED': loss - recorded.mean(axis=0),
            'HORIZON': loss, 'IMMEDIATE': data['immediate']}


def train(lives, parts, loop):
    batches = []
    for life in lives:
        context = learned.development_context(life)
        state, quote, booked, eligible = upkeep.intake(life, parts, loop.controller, context)
        if not eligible.any():
            continue
        history = loop.rollout(life, state, quote, booked, eligible, range(10, 15))
        for frame in history[::2]:
            use = eligible & (frame.offer['balance'] > 0)
            if not use.any():
                continue
            x = allocator_features(frame.offer, frame.assessment, frame.phase, 'DIRECT')
            values = outcomes(life, loop, frame, booked, eligible)
            batches.append({'features': x[use], **{key: v[use] for key, v in values.items()}})
    data = study.relay.live.early.concatenate(batches)
    models = {arm: study.chain.study.ridge(data['features'], learned.plan.score_costs(value))
              for arm, value in training_targets(data).items()}
    return models | {'FROZEN': loop.foundation.allocator}, data


def directions(stages, use, phase):
    observed, alternate = np.zeros_like(use), np.zeros_like(use)
    for following in (phase + 3, phase + 4):
        exchanged = stages.get(f'port_exchanges_work_{following}', False)
        observed |= exchanged & stages.get(f'rollout_timing_return_{following}', False)
        alternate |= exchanged & stages.get(f'wiring_only_timing_return_{following}', False)
    return use & observed, use & alternate


def received(life, loop, history, phase, first, booked, eligible):
    empty = dict.fromkeys(('wire', 'motor_error', 'address', 'observed', 'alternate'), first)
    if not first.any():
        return empty
    index = phase + 2 - upkeep.PHASES[0]
    later = renewal_stages(life, loop, history, index, booked, eligible, first)
    same = first & (later['source'] == phase + 1)
    observed, alternate = directions(later, same, phase)
    return {'wire': same & later['wire'], 'motor_error': same & later['motor_error'],
            'address': same & later['returned'], 'observed': observed, 'alternate': alternate}


def suppressed_history(life, loop, history, phase, mask, booked, eligible):
    index = phase - upkeep.PHASES[0]
    older, current = history[index - 1:index + 1]
    valid, changed, witness, _, _ = world.replace_witness(life, loop, older, current, mask, eligible)
    np.testing.assert_array_equal(valid, mask)
    assessment = np.where(mask[:, None, None], changed, current.assessment)
    cue = current.offer | {'witness': np.where(mask, witness, current.offer['witness'])}
    variant = loop.step(life, current.state, current.offer, phase, booked, eligible, world=assessment, world_cue=cue)
    ready, quote = next_offer(life, variant)
    suffix = loop.rollout(life, ready, quote, booked, eligible, range(phase + 1, phase + 5))
    return [*history[:index], variant, *suffix]


def event(life, loop, history, phase, booked, eligible):
    index = phase - upkeep.PHASES[0]
    earlier, current, following = history[index - 1:index + 2]
    evidence = world.trace(life, loop, earlier, current, following, booked, eligible)
    initial_wiring = previous.local_routing(life, loop, earlier, current, evidence['action'], booked, eligible)
    initial_motor = evidence['motor_error']
    three = initial_wiring & initial_motor
    original = evidence['factual_probe'] & (evidence['first_earned'] > evidence['other_earned'])
    suppressed = evidence['feedback'] & ~evidence['factual_probe'] & (evidence['other_earned'] > evidence['first_earned'])
    first = received(life, loop, history, phase, original, booked, eligible)
    other = suppressed_history(life, loop, history, phase, suppressed, booked, eligible) if suppressed.any() else history
    second = received(life, loop, other, phase, suppressed, booked, eligible)
    return {k: evidence[k] for k in ('risk', 'action', 'earned', 'mediated', 'probe', *TRACE)} | {
        'original_probe': original, 'suppressed_probe': suppressed, 'initial_wiring': initial_wiring,
        'initial_motor': initial_motor, 'three_consumers': three, 'renewed_wiring': first['wire'],
        'renewed_motor': first['motor_error'], 'address_return': first['address'],
        'timing_return': first['observed'] | first['alternate'], 'earlier_original': first['observed'],
        'earlier_wiring_only': first['alternate'], 'strict_address': three & first['motor_error'] & first['address'],
        'strict_timing': three & first['motor_error'] & first['observed'], 'suppressed_address': second['address'],
        'suppressed_timing': second['observed'] | second['alternate'],
    }


def evaluate(life, context, parts, base, models, world_fit):
    ready, quote, booked, eligible = upkeep.intake(life, parts, base.controller, context)
    data = {'eligible': eligible, 'booked': booked}
    for arm in ARMS:
        body = StationaryAssessment(base.controller, base.monitor, models[arm], base.repair_model, 'DIRECT')
        loop = SharedWorldReliance(body, world_fit, 'ASSESS')
        history = loop.rollout(life, ready, quote, booked, eligible, upkeep.PHASES)
        for phase in previous.DECISIONS:
            values = event(life, loop, history, phase, booked, eligible)
            data.update({f'{arm}_{phase}_{k}': v for k, v in values.items()})
        for key, field in (('payoff', 'utility'), ('income', 'earned_token'), ('spent', 'spent')):
            data[f'{arm}_{key}'] = sum(frame.payment[field].astype(float) for frame in history)
        data[f'{arm}_verification'] = study.acquired.value(tuple(frame.payment for frame in history))
        data[f'{arm}_error'] = history[-1].payment['registered']
    return data


def assess(data):
    use = data['eligible']
    n = int(use.sum())
    result = {'eligible': n, 'booked': int(data['booked'].sum())}
    for arm in ARMS:
        marks = {key: np.stack([data[f'{arm}_{p}_{key}'] for p in previous.DECISIONS]) & use for key in COUNTS}
        counts = {key: int(indicators.sum()) for key, indicators in marks.items()}
        lives = {key: int(marks[key].any(0).sum()) for key in PATHS}
        means = {key: float(data[f'{arm}_{key}'][use].mean()) if n else 0. for key in METRICS}
        result[arm] = counts | means | {'lives': lives, 'passes': {key: n >= 35 and value > 0 for key, value in lives.items()}}
    reference = result['RECORD']
    added = reference['lives']['earlier_original'] - max(result[arm]['lives']['earlier_original'] for arm in ARMS[1:])
    better = min(result[arm]['verification'] for arm in ARMS[1:]) - reference['verification']
    return result | {'timing_gain': added, 'verification_gain': better,
                     'causal_advantage': n >= 35 and added >= 2, 'better_verification': n >= 45 and better >= .001}


def job(spec, outcome, directory=None):
    args, options, parts, base = foundation_for(spec, outcome)
    fitted = study.FILES.read_file(outcome['archive'])
    world_fit = coefficients(fitted, 'fit', ('LONG',))['LONG']
    inherited = SharedWorldReliance(base, world_fit, 'ASSESS')
    models, dev = train(samples(args, False, DEVELOP, *options, last_phase=17), parts, inherited)
    archive = {f'dev_{key}': value for key, value in dev.items()}
    archive.update({f'fit_{arm}_{key}': v for arm, fit in models.items() for key, v in fit.items()})
    row = {'seed': args[0], 'lineage': outcome['lineage'], 'result': {}}
    for law, shifted in study.relay.LAWS:
        row['result'][law] = {}
        for context in study.signed.parent.MODES:
            natural = context == 'ACQUIRED'
            cohort = samples(args, shifted, ACQUIRED if natural else SCHEDULED, *options, last_phase=21)

            def score(life):
                data = evaluate(life, context, parts, base, models, world_fit)
                return data, data['eligible']

            sampled = list(learned.plan.sampling.sample_until(cohort, score, TARGET if natural else np.inf))
            data = study.relay.live.early.concatenate(sampled)
            row['result'][law][context] = assess(data) | {'offsets': len(np.unique(data['offset']))}
            archive.update({f'{law}_{context}_{key}': v for key, v in data.items()})
            print(f'{args[0]} {law} {context}: {row["result"][law][context]["eligible"]} eligible lives', flush=True)
    if directory is not None:
        row['archive'] = study.FILES.save_file(directory, args[0], 'record_consequence_credit', archive)
    return row, archive


def report(rows):
    lines = ['# P7bh downstream credit for a paid record', '', f'Audited {len(rows)} substrates.', '']
    for law, _ in study.relay.LAWS:
        for mode in study.signed.parent.MODES:
            cells = [r['result'][law][mode] for r in rows]
            lines += [f'## {law} {mode}', '', f'Eligible lives {sum(c["eligible"] for c in cells)}.', '',
                      *(f'{key} {sum(c[key] for c in cells)}/{len(cells)}.' for key in ('causal_advantage', 'better_verification')), '']
            for arm in ARMS:
                stats = [cell[arm] for cell in cells]
                lines += [f'### {arm}', '', *(f'{key} {sum(r[key] for r in stats)}.' for key in COUNTS), '',
                          *(f'{key} lives {sum(r["lives"][key] for r in stats)}, substrates {sum(r["passes"][key] for r in stats)}/{len(stats)}.'
                            for key in PATHS), '', *(f'{key} {median(r[key] for r in stats):.6f}.' for key in METRICS), '']
    return '\n'.join(lines)


if __name__ == '__main__':
    run('run_p7bh_record_consequence_credit', OUT, SOURCES, inputs, job, report, study.FILES.read_file, __doc__)
