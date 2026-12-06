"""Jointly learn when to renew the calibration and when to change its physical route."""

from pathlib import Path
from statistics import median

import numpy as np

import run_p7aq_shared_world_calibration as shared
from run_p6w_contextual_witness_correction import predict
from tools.engineering_run import run


acquired, signed, recurring = shared.acquired, shared.signed, shared.recurring
relay, chain, FILES = shared.relay, shared.chain, shared.FILES
OUT = Path('p7ar_joint_probe_policy/discovery')
SOURCES = ('../docs/P7AR_JOINT_PROBE_POLICY_PROTOCOL.md', 'run_p7ar_joint_probe_policy.py',
           'test_p7ar_joint_probe_policy.py', *shared.SOURCES)
DEV, HELD = range(5860, 5865), range(5870, 5877)
PHASES = shared.PHASES
KEEP, PROTECT, RENEW, SWITCH = range(4)
MODELS = ('SIGNED', 'MAGNITUDE', 'CURRENT')
ARMS = (*MODELS, 'CLOCK', 'KEEP', 'PROTECT', 'PROBE', 'DISCREPANCY')


def relative_features(offer, model):
    port = offer['port']
    rows = np.arange(len(port))[:, None]
    lanes = np.column_stack((port, 1 - port))
    names = ('content', 'earlier', 'gap', 'history', 'ports')
    ordered = {key: offer[key][rows, lanes] for key in names}
    ordered['condition'] = offer['condition'][rows, np.column_stack((lanes, lanes + 2))]
    return acquired.features(offer | ordered, model)


def absolute(relative, offer, booked):
    actual = np.where(relative == SWITCH, shared.LEFT + 1 - offer['port'], relative)
    return acquired.affordable(actual, offer, booked)


def best(scores, offer, booked):
    values = np.where(np.abs(scores) > 1e-6, scores, 0.)
    action = np.column_stack((np.zeros(len(scores)), values)).argmax(1)
    return absolute(action, offer, booked)


def choose(offer, phase, booked, arm, fit, clock):
    if arm in MODELS:
        return best(predict(relative_features(offer, arm), fit[phase][arm]), offer, booked)
    if arm == 'CLOCK':
        action = shared.choose(offer, phase, booked, 'SIGNED', clock)
        return np.where(action == shared.LEFT + offer['port'], shared.KEEP, action)
    if arm == 'DISCREPANCY':
        discrepancy = np.abs(offer['content'] - offer['earlier'])
        address = discrepancy.argmax(1)
        strong = np.abs(discrepancy[:, 0] - discrepancy[:, 1]) > .08
        return absolute(np.where(strong & (address != offer['port']), SWITCH, RENEW), offer, booked)
    return absolute({'KEEP': KEEP, 'PROTECT': PROTECT, 'PROBE': RENEW}[arm], offer, booked)


def rollout(life, state, phases, booked, arm, fit, clock, repair, motor):
    traces, states = [], []
    for phase in phases:
        states.append(state)
        offer, _ = acquired.observations(life, state, phase)
        action = choose(offer, phase, booked, arm, fit, clock)
        next_state, result = shared.step(life, state, phase, action, repair, motor)
        traces.append(result)
        if phase < PHASES[-1]:
            state = life.age(next_state, phase + 1)
    return traces, states


def paired(life, state, phase, offer, booked, fit, clock, repair, motor):
    costs = []
    for action in (KEEP, PROTECT, RENEW, SWITCH):
        chosen = absolute(action, offer, booked)
        later, current = shared.step(life, state, phase, chosen, repair, motor)
        tape = [current]
        if phase < PHASES[-1]:
            following = tuple(p for p in PHASES if p > phase)
            continuation, _ = rollout(life, life.age(later, phase + 1), following, booked, 'SIGNED', fit, clock, repair, motor)
            tape.extend(continuation)
        costs.append(acquired.value(tape))
    return np.column_stack(costs)


def train(lives, original, booking, repair, ordinary, motor, clock):
    trajectories = []
    for life in lives:
        state, booked = acquired.start_life(life, original, booking, repair, ordinary, motor, 'SCHEDULED')
        offset = int(life.initial.tape['offset'][0])
        rng = np.random.default_rng(np.random.SeedSequence([offset, 90397]))
        lane = {}
        for phase in PHASES:
            offer, _ = acquired.observations(life, state, phase)
            lane[phase] = state, offer
            if phase < PHASES[-1]:
                action = absolute(rng.integers(0, 4, len(booked)), offer, booked)
                successor, _ = shared.step(life, state, phase, action, repair, motor)
                state = life.age(successor, phase + 1)
        trajectories.append((life, booked, lane))

    fits, archive = {}, {}
    for phase in reversed(PHASES):
        records = []
        for life, booked, lane in trajectories:
            state, offer = lane[phase]
            losses = paired(life, state, phase, offer, booked, fits, clock, repair, motor)
            records.append(offer | {'losses': losses, 'active': booked & (offer['balance'] > 0)})
        tape = relay.live.early.concatenate(records)
        losses, use = tape['losses'], tape['active']
        y = losses[:, :1] - losses[:, 1:]
        fits[phase] = {arm: chain.study.ridge(relative_features(tape, arm)[use], y[use]) for arm in MODELS}
        archive.update({f'dev_{phase}_{key}': item for key, item in tape.items()})
        archive.update({f'fit_{phase}_{arm}_{k}': v for arm, fit in fits[phase].items() for k, v in fit.items()})
    return fits, archive


def exchange(scores, offer, condition):
    scores = scores.copy()
    for units in (1, 2):
        for port in (0, 1):
            peers = condition & (offer['balance'] == units) & (offer['port'] == port)
            scores[peers, 1:] = np.roll(scores[peers, 1:], 1, axis=0)
    return scores


def action_value(life, state, booked, fit, clock, still, repair, motor):
    phase = 8
    offer, _ = acquired.observations(life, state, phase)
    active = booked & (offer['balance'] > 0)
    original = {name: predict(relative_features(offer, name), fit[phase][name]) for name in MODELS}
    altered = exchange(original['SIGNED'], offer, active)
    intact = best(original['SIGNED'], offer, booked)
    changed = best(altered, offer, booked)
    _, factual = shared.step(life, state, phase, intact, repair, motor)
    signed.check_same(factual, still, ('choice', 'registered', 'world_choice', 'next_balance'), 'Original scores did not recover the factual action')
    late, compared = shared.step(life, state, phase, changed, repair, motor)
    after, _ = rollout(life, life.age(late, 9), (9,), booked, 'SIGNED', fit, clock, repair, motor)
    signed.check_same(compared, factual, ('raw', 'in_bank', 'routed'), 'A value exchange changed the primary observation, route or available power')
    probe_change = (intact == shared.RENEW) != (changed == shared.RENEW)
    switch_change = (intact >= shared.LEFT) != (changed >= shared.LEFT)
    if np.any((probe_change | switch_change) & ~active):
        raise ValueError('A value exchange reached an unfunded choice')
    losses = paired(life, state, phase, offer, booked, fit, clock, repair, motor)
    return {'eligible': active, 'probe_change': probe_change, 'switch_change': switch_change, 'losses': losses,
            'altered_choice': changed, 'altered_final': after[0]['registered'], **original}


def execute(life, original, booking, repair, ordinary, motor, fit, clock, context):
    initial, booked = acquired.start_life(life, original, booking, repair, ordinary, motor, context)
    arms = {}

    def selector(offer, phase, active):
        return choose(offer, phase, active, 'SIGNED', fit, clock)

    for name in ARMS:
        traces, states = rollout(life, initial, PHASES, booked, name, fit, clock, repair, motor)
        arms[name] = shared.archive(traces)
        if name == 'SIGNED':
            closure = shared.isolate(life, booked, traces, states, repair, motor, selector)
            estimates = action_value(life, states[2], booked, fit, clock, traces[2], repair, motor)
    return arms | {'input': closure | {'booked': booked}, 'value': estimates}


COUNTS = (*shared.COUNTS, 'eligible', 'probe_change', 'switch_change', 'value_terminal', 'closed_path')


def assess(data):
    n, ledger = shared.measure(data, ARMS)
    audit, estimate = data['input'], data['value']
    counts = {key: int(audit[key].sum()) for key in shared.COUNTS}
    counts.update({key: int(estimate[key].sum()) for key in ('eligible', 'probe_change', 'switch_change')})
    records = data['SIGNED']
    use = estimate['eligible']
    terminal = (estimate['altered_final'] != records['registered'][:, -1]).any(1)
    if np.any(terminal & ~use):
        raise ValueError('A value exchange changed the final data outside the targeted offers')
    counts['value_terminal'] = int(terminal.sum())
    counts['closed_path'] = int((audit['joint'] & audit['earned'] & audit['bank_rescue']).sum())
    pull = estimate['losses'][use]
    labels = pull[:, :1] - pull[:, 1:]
    error = {name: float(np.square(estimate[name][use] - labels).mean()) if len(pull) else 0. for name in MODELS}
    gain = min(error[name] for name in ('MAGNITUDE', 'CURRENT')) - error['SIGNED']
    choice = records['choice'][use, 2]
    choice = np.where(choice >= shared.LEFT, SWITCH, choice)
    fixed = float(pull.mean(0).min()) if len(pull) else 0.
    headroom = fixed - float(pull.min(1).mean()) if len(pull) else 0.
    realized = fixed - float(pull[np.arange(len(pull)), choice].mean()) if len(pull) else 0.
    dif = {k: min(row[k] for name, row in ledger.items() if name != 'SIGNED') - ledger['SIGNED'][k] for k in ('verify', 'final')}
    return {'booked': n, 'arms': ledger, 'forecast': gain, 'headroom': headroom, 'realized': realized, **counts, **dif,
            'predicts': counts['eligible'] >= 25 and gain >= .00005,
            'joint_timing': counts['eligible'] >= 25 and counts['probe_change'] >= .10 * counts['eligible']
                            and counts['switch_change'] >= .05 * counts['eligible'] and counts['value_terminal'] >= 1,
            'closes': counts['reached'] >= 15 and counts['allocation'] >= 2 and counts['redirect'] >= 1 and counts['closed_path'] >= 1,
            'sustained': n >= 35 and dif['verify'] >= .003 and dif['final'] >= .01}


def job(bundle, upstream, inherited, witness, behavior, repair_spec, earlier, booking_spec, previous,
        calibration, policy, aged, learned, directory=None):
    args, lineage, options, state = signed.prepare(bundle, upstream, inherited, witness, behavior, repair_spec, earlier,
                                                    booking_spec, previous, calibration, policy, aged)
    seed = args[0]
    if learned['seed'] != seed or learned['lineage'] != lineage:
        raise ValueError('The fixed timing rival came from another carrier')
    clock = recurring.fitted(learned)
    fits, arrays = train(recurring.samples(args, False, DEV, *options), *state, clock)
    row = {'seed': seed, 'lineage': lineage, 'result': {}}
    for law, shifted in relay.LAWS:
        row['result'][law] = {}
        for context in signed.parent.MODES:
            trials = [execute(life, *state, fits, clock, context) for life in recurring.samples(args, shifted, HELD, *options)]
            merged = {k: relay.live.early.concatenate([trial[k] for trial in trials]) for k in trials[0]}
            row['result'][law][context] = assess(merged)
            arrays.update({f'{law}_{context}_{name}_{k}': v for name, fields in merged.items() for k, v in fields.items()})
    if directory is not None:
        row['archive'] = FILES.save_file(directory, seed, 'joint_probe_policy', arrays)
        print(f'{seed}: acquired timing and port changes assessed in the live world', flush=True)
    return row, arrays


def report(rows):
    lines = ['# P7ar jointly acquired probe timing and route', '', f'Audited {len(rows)} substrates.', '']
    for law, _ in relay.LAWS:
        for context in signed.parent.MODES:
            trials = [r['result'][law][context] for r in rows]
            lines += [f'## {law} {context}', '', *(f'{key} {sum(r[key] for r in trials)}/{len(rows)}.'
                      for key in ('predicts', 'joint_timing', 'closes', 'sustained')), '',
                      '| Policy | Verification loss | Final error | Earned | Utility | Wiring rate | Probe rate |',
                      '| --- | ---: | ---: | ---: | ---: | ---: | ---: |']
            for arm in ARMS:
                vals = [median(r['arms'][arm][k] for r in trials) for k in ('verify', 'final', 'earnings', 'utility', 'wiring', 'probe')]
                lines.append(f'| {arm} | ' + ' | '.join(f'{v:.6f}' for v in vals) + ' |')
            lines += ['', *(f'{k} {sum(r[k] for r in trials)}.' for k in ('booked', *COUNTS)), '',
                      *(f'{k} {median(r[k] for r in trials):+.6f}.'
                        for k in ('forecast', 'headroom', 'realized', 'verify', 'final')), '']
    return '\n'.join(lines)


if __name__ == '__main__':
    run('run_p7ar_joint_probe_policy', OUT, SOURCES, recurring.inputs, job, report, FILES.read_file, __doc__)
