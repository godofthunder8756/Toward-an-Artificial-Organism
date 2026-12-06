"""Learn whether an internal error forecast should change paid maintenance."""

import json
from pathlib import Path
from statistics import median

import numpy as np

import run_p7as_calibration_reliability as evaluator
from run_p6w_contextual_witness_correction import predict
from tools.engineering_run import run


joint, shared, signed, acquired, recurring = evaluator.joint, evaluator.shared, evaluator.signed, evaluator.acquired, evaluator.recurring
relay, chain, FILES = evaluator.relay, evaluator.chain, evaluator.FILES
OUT = Path('p7at_reliability_guided_upkeep/discovery')
SOURCES = ('../docs/P7AT_RELIABILITY_GUIDED_UPKEEP_PROTOCOL.md', 'run_p7at_reliability_guided_upkeep.py',
           'test_p7at_reliability_guided_upkeep.py', str(evaluator.OUT / 'raw.json'), *evaluator.SOURCES)
DEV, HELD = range(5900, 5905), range(5910, 5917)
PHASES = joint.PHASES
MODELS = ('ASSESS', 'DIRECT', 'SIGNED', 'RAW')
ARMS = (*MODELS, 'INHERITED', 'CLOCK', 'PROBE', 'DISCREPANCY')


def inputs():
    rows = json.loads((evaluator.OUT / 'raw.json').read_text(encoding='utf-8'))['runs']
    by_seed = {row['seed']: row for row in rows}
    return [(*spec, by_seed[spec[1]['seed']]) for spec in evaluator.inputs()]


def forecast_heads(previous):
    tape = FILES.read_file(previous['archive'])
    return {name: {key: tape[f'fit_{name}_{key}'] for key in ('center', 'scale', 'weights', 'mean')}
            for name in evaluator.MODELS}


def offer_state(life, state, phase, elapsed):
    offer, _ = acquired.observations(life, state, phase)
    return offer | {'elapsed': elapsed, 'corrected': signed.affine(offer['content'], offer['condition'])}


def features(offer, model, forecast, *, exchanged=None):
    if model == 'RAW':
        return np.column_stack((joint.relative_features(offer, 'CURRENT'), offer['elapsed']))
    original = joint.relative_features(offer, 'SIGNED')
    if model == 'SIGNED':
        return np.column_stack((original, offer['elapsed']))
    direct = (original, offer['elapsed'], offer['witness'], offer['witness'] * offer['elapsed'],
              offer['witness'][:, None] * np.abs(offer['corrected'] - offer['earlier']))
    if model == 'DIRECT':
        return np.column_stack(direct)
    confidence = evaluator.risk(offer, 'WITNESS', forecast) if exchanged is None else exchanged
    port = offer['port']
    lanes = np.column_stack((port, 1 - port))
    ordered = np.take_along_axis(confidence, lanes, axis=1)
    return np.column_stack((*direct, ordered, np.square(ordered)))


def choose(offer, phase, booked, arm, fit, prior, clock, forecast):
    if arm in MODELS:
        return joint.best(predict(features(offer, arm, forecast), fit[phase][arm]), offer, booked)
    selected = 'SIGNED' if arm == 'INHERITED' else arm
    return joint.choose(offer, phase, booked, selected, prior, clock)


def advance(life, state, phase, elapsed, action, repair, motor):
    state, trace = shared.step(life, state, phase, action, repair, motor)
    elapsed = np.where(trace['bought'], 1, elapsed + 1)
    return state, trace, elapsed


def train(lives, original, booking, repair, ordinary, motor, prior, clock, forecast):
    rows = {phase: [] for phase in PHASES}
    for life in lives:
        state, booked, elapsed = evaluator.start_life(life, original, booking, repair, ordinary, motor, 'SCHEDULED')
        offset = int(life.initial.tape['offset'][0])
        rng = np.random.default_rng(np.random.SeedSequence([offset, 97531]))
        for phase in PHASES:
            offer = offer_state(life, state, phase, elapsed)
            losses = joint.paired(life, state, phase, offer, booked, prior, clock, repair, motor)
            rows[phase].append(offer | {'losses': losses, 'active': booked & (offer['balance'] > 0)})
            if phase < PHASES[-1]:
                actual = joint.absolute(rng.integers(0, 4, len(booked)), offer, booked)
                next_state, _, elapsed = advance(life, state, phase, elapsed, actual, repair, motor)
                state = life.age(next_state, phase + 1)
    fits, arrays = {}, {}
    for phase, observations in rows.items():
        tape = relay.live.early.concatenate(observations)
        losses, active = tape['losses'], tape['active']
        y = losses[:, :1] - losses[:, 1:]
        fits[phase] = {arm: chain.study.ridge(features(tape, arm, forecast)[active], y[active]) for arm in MODELS}
        arrays.update({f'dev_{phase}_{k}': v for k, v in tape.items()})
        arrays.update({f'fit_{phase}_{arm}_{k}': v for arm, coefficients in fits[phase].items() for k, v in coefficients.items()})
    return fits, arrays


def rollout(life, initial, phases, booked, elapsed, controller, repair, motor):
    states, traces = [], []
    for phase in phases:
        offered = offer_state(life, initial, phase, elapsed)
        states.append((initial, elapsed))
        action = controller(offered, phase, booked)
        final, trace, elapsed = advance(life, initial, phase, elapsed, action, repair, motor)
        traces.append(trace)
        if phase < PHASES[-1]:
            initial = life.age(final, phase + 1)
    return traces, states


def exchange_risk(probability, offer, eligible):
    altered = probability.copy()
    ages, selected = np.minimum(offer['elapsed'], 4), offer['port']
    for age in np.unique(ages):
        for bank in np.unique(offer['balance']):
            for port in (0, 1):
                peers = eligible & (ages == age) & (offer['balance'] == bank) & (selected == port)
                altered[peers] = np.roll(probability[peers], 1, axis=0)
    return altered


def examine(life, states, trace, booked, controller, fit, prior, clock, forecast, repair, motor):
    phase = 8
    factual, elapsed = states[2]
    offer = offer_state(life, factual, phase, elapsed)
    eligible = booked & (offer['balance'] > 0)
    posterior = evaluator.risk(offer, 'WITNESS', forecast)
    alternative = exchange_risk(posterior, offer, eligible)
    normal_scores = {arm: predict(features(offer, arm, forecast), fit[phase][arm]) for arm in MODELS}
    changed = predict(features(offer, 'ASSESS', forecast, exchanged=alternative), fit[phase]['ASSESS'])
    action = joint.best(changed, offer, booked)
    control = joint.best(normal_scores['ASSESS'], offer, booked)
    recovered, original_decision, _ = advance(life, factual, phase, elapsed, control, repair, motor)
    after, redirected, next_elapsed = advance(life, factual, phase, elapsed, action, repair, motor)
    signed.check_same(original_decision, trace[2], ('choice', 'command', 'registered', 'world_choice', 'next_balance'),
                      'Restoring the original reliability estimate failed to recover the factual choice')
    if not np.array_equal(recovered['balance'], trace[2]['next_balance']):
        raise ValueError('A probability exchange changed the earned balance in the reference branch')
    signed.check_same(redirected, trace[2], ('raw', 'in_bank', 'routed'), 'Reliability exchange changed the primary offer')
    late, _ = rollout(life, life.age(after, 9), (9,), booked, next_elapsed, controller, repair, motor)
    timing = (action == shared.RENEW) != (control == shared.RENEW)
    routing = (action >= shared.LEFT) != (control >= shared.LEFT)
    changed_data = shared.differs(late[0], trace[-1], 'registered')
    later_redirect = late[0]['bought'] & trace[-1]['bought'] & shared.differs(late[0], trace[-1], 'address')
    if np.any((timing | routing | changed_data | later_redirect) & ~eligible):
        raise ValueError('An assessment exchange altered an untargeted funded decision')

    losses = joint.paired(life, factual, phase, offer, booked, prior, clock, repair, motor)
    return {'eligible': eligible, 'timing_change': timing, 'routing_change': routing, 'exchange_error': changed_data,
            'later_redirect': later_redirect,
            'losses': losses, 'alternative_posterior': alternative, 'posterior': posterior, 'altered_choice': action, **normal_scores}


def paid_witness(life, initial, elapsed, booked, trace, controller, repair, motor):
    live, first, old_age = advance(life, initial, 6, elapsed, trace[0]['choice'], repair, motor)
    signed.check_same(first, trace[0], ('adc', 'command', 'world_choice', 'registered', 'earned_token', 'next_balance'),
                      'The first paid calibration did not replay')
    target = booked & first['bought']
    from_paid = life.read_witness(live)
    blocked = life.write_witness(live, np.where(target, life.read_witness(initial), from_paid))
    next_state = life.age(blocked, 7)
    cut, _ = rollout(life, next_state, PHASES[1:], booked, old_age, controller, repair, motor)
    restored = life.write_witness(blocked, from_paid)
    rescue, _ = rollout(life, life.age(restored, 7), PHASES[1:], booked, old_age, controller, repair, motor)
    for observed, expected in zip(rescue, trace[1:], strict=True):
        signed.check_same(observed, expected, ('choice', 'command', 'registered', 'world_choice', 'earned_token', 'next_balance'),
                          'Restoring just the paid witness failed to restore subsequent upkeep and outcomes')
    decision = shared.differs(cut[0], trace[1], 'choice')
    renewal = cut[0]['bought'] != trace[1]['bought']
    terminal = shared.differs(cut[-1], trace[-1], 'registered')
    if np.any((decision | renewal | terminal) & ~target):
        raise ValueError('An intercepted witness changed work outside a genuine paid calibration')
    linked = renewal & terminal
    allocation_rescue = np.zeros_like(linked)
    if np.any(linked):
        purchase = np.where(linked, trace[1]['choice'], cut[0]['choice'])
        restored_next, _, elapsed_next = advance(life, next_state, 7, old_age, purchase, repair, motor)
        tail, _ = rollout(life, life.age(restored_next, 8), PHASES[2:], booked, elapsed_next, controller, repair, motor)
        allocation_rescue = linked & ~shared.differs(tail[-1], trace[-1], 'registered')
    return {'target': target, 'decision': decision, 'renewal': renewal, 'terminal': terminal,
            'joint_feedback': linked, 'allocation_rescue': allocation_rescue,
            'renewal_alt': cut[0]['choice'], 'terminal_alt': cut[-1]['registered']}


def execute(life, original, booking, repair, ordinary, motor, fits, prior, clock, forecast, context):
    initial, booked, elapsed = evaluator.start_life(life, original, booking, repair, ordinary, motor, context)
    arms = {}
    for arm in ARMS:
        def selector(offer, phase, active):
            return choose(offer, phase, active, arm, fits, prior, clock, forecast)

        trace, states = rollout(life, initial, PHASES, booked, elapsed, selector, repair, motor)
        arms[arm] = shared.archive(trace)
        if arm == 'ASSESS':
            exchange_result = examine(life, states, trace, booked, selector, fits, prior, clock, forecast, repair, motor)
            retention = paid_witness(life, initial, elapsed, booked, trace, selector, repair, motor)
    return arms | {'input': {'booked': booked}, 'value': exchange_result, 'feedback': retention}


def assess(data):
    values, feedback = data['value'], data['feedback']
    n, ledger = shared.measure(data, ARMS)
    eligible = values['eligible']
    losses = values['losses'][eligible]
    benefit = losses[:, :1] - losses[:, 1:]
    mse = {arm: float(np.square(values[arm][eligible] - benefit).mean()) if len(losses) else 0. for arm in MODELS}
    gain = min(mse[arm] for arm in MODELS if arm != 'ASSESS') - mse['ASSESS']
    counts = {key: int(values[key].sum()) for key in ('eligible', 'timing_change', 'routing_change', 'exchange_error', 'later_redirect')}
    counts.update({key: int(feedback[key].sum()) for key in ('target', 'decision', 'renewal', 'terminal', 'joint_feedback', 'allocation_rescue')})
    verification, error = (min(m[k] for arm, m in ledger.items() if arm != 'ASSESS') - ledger['ASSESS'][k] for k in ('verify', 'final'))
    return {'booked': n, 'arms': ledger, 'forecast': gain, 'verify': verification, 'error': error, **counts,
            'predicts': counts['eligible'] >= 25 and gain >= .00005,
            'uses': counts['eligible'] >= 25 and counts['timing_change'] >= .05 * counts['eligible']
                    and counts['routing_change'] >= .03 * counts['eligible'] and counts['exchange_error'] >= 1,
            'feedback': counts['target'] >= 20 and counts['renewal'] >= .05 * counts['target'] and counts['allocation_rescue'] >= 1,
            'sustained': n >= 35 and verification >= .003 and error >= .01}


def job(bundle, upstream, inherited, witness, behavior, repair_spec, earlier, booking_spec, previous,
        calibration, policy, aged, learned, timed, evaluation, directory=None):
    args, lineage, options, state = signed.prepare(bundle, upstream, inherited, witness, behavior, repair_spec, earlier,
                                                    booking_spec, previous, calibration, policy, aged)
    seed = args[0]
    if any(item['seed'] != seed or item['lineage'] != lineage for item in (learned, timed, evaluation)):
        raise ValueError('A fitted assessor or controller came from a different carrier')
    prior, clock, forecast = evaluator.prior_heads(timed), recurring.fitted(learned), forecast_heads(evaluation)
    fits, arrays = train(evaluator.samples(args, False, DEV, *options), *state, prior, clock, forecast)
    row = {'seed': seed, 'lineage': lineage, 'result': {}}
    for law, shifted in relay.LAWS:
        row['result'][law] = {}
        for context in signed.parent.MODES:
            trials = [execute(life, *state, fits, prior, clock, forecast, context)
                      for life in evaluator.samples(args, shifted, HELD, *options)]
            merged = {key: relay.live.early.concatenate([r[key] for r in trials]) for key in trials[0]}
            row['result'][law][context] = assess(merged)
            arrays.update({f'{law}_{context}_{arm}_{k}': v for arm, trace in merged.items() for k, v in trace.items()})
    if directory is not None:
        row['archive'] = FILES.save_file(directory, seed, 'reliability_guided_upkeep', arrays)
        print(f'{seed}: paid upkeep evaluated with an independently learned sense of sensor error', flush=True)
    return row, arrays


def report(rows):
    lines = ['# P7at predicted reliability and acquired upkeep', '', f'Audited {len(rows)} substrates.', '']
    for law, _ in relay.LAWS:
        for context in signed.parent.MODES:
            data = [row['result'][law][context] for row in rows]
            lines += [f'## {law} {context}', '', *(f'{key} {sum(row[key] for row in data)}/{len(rows)}.'
                      for key in ('predicts', 'uses', 'feedback', 'sustained')), '',
                      '| Policy | Verification loss | Final error | Earned units | Wiring rate | Probe rate |',
                      '| --- | ---: | ---: | ---: | ---: | ---: |']
            for arm in ARMS:
                vals = [median(r['arms'][arm][k] for r in data) for k in ('verify', 'final', 'earnings', 'wiring', 'probe')]
                lines.append(f'| {arm} | ' + ' | '.join(f'{v:.6f}' for v in vals) + ' |')
            keys = ('booked', 'eligible', 'timing_change', 'routing_change', 'exchange_error', 'later_redirect',
                    'target', 'decision', 'renewal', 'terminal', 'joint_feedback', 'allocation_rescue')
            lines += ['', *(f'{k} {sum(r[k] for r in data)}.' for k in keys), '',
                      *(f'{k} {median(r[k] for r in data):+.6f}.' for k in ('forecast', 'verify', 'error')), '']
    return '\n'.join(lines)


if __name__ == '__main__':
    run('run_p7at_reliability_guided_upkeep', OUT, SOURCES, inputs, job, report, FILES.read_file, __doc__)
