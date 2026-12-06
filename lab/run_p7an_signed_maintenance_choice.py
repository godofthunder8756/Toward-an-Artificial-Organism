"""Learn when to spend earned power on a directionally useful calibration."""

from pathlib import Path
from statistics import median

import numpy as np

import run_p7am_signed_calibration as signed
from run_p6w_contextual_witness_correction import predict
from tools.engineering_run import run


relay, chain, FILES = signed.relay, signed.chain, signed.FILES
OUT = Path('p7an_signed_maintenance_choice/discovery')
SOURCES = ('../docs/P7AN_SIGNED_MAINTENANCE_CHOICE_PROTOCOL.md', 'run_p7an_signed_maintenance_choice.py',
           'test_p7an_signed_maintenance_choice.py', *signed.SOURCES)
PHASES = signed.PHASES
SAVE, PROTECT, REFRESH = signed.cell.SAVE, signed.cell.PROTECT, signed.cell.REFRESH
MODELS = ('FULL', 'RISK', 'CURRENT')
ARMS = (*MODELS, 'CLOCK', 'REFRESH', 'PROTECT', 'SAVE')
DEV, HELD = range(5780, 5786), range(5790, 5797)


def features(offer, model):
    common = (signed.features(offer, 'RAW'), offer['balance'], offer['ports'], offer['fee'])
    if model == 'CURRENT':
        return np.column_stack(common)
    delta = signed.affine(offer['content'], offer['condition']) - offer['content']
    deviation = np.abs(offer['earlier'] - offer['content'])
    risk = (np.abs(delta), np.abs(delta) * deviation)
    if model == 'RISK':
        return np.column_stack((*common, *risk))
    return np.column_stack((*common, *risk, offer['condition'], delta, delta * deviation))


def feasible(action, balance, booked):
    return np.where(booked & (balance > 0), action, SAVE).astype(np.int8)


def pick(scores, balance, booked):
    favorite = np.column_stack((np.zeros(len(scores)), np.where(np.abs(scores) > 1e-6, scores, 0.))).argmax(1)
    return feasible(favorite, balance, booked)


def choose(offer, phase, booked, arm, fitted):
    bank = offer['balance']
    if arm in MODELS:
        return pick(predict(features(offer, arm), fitted[phase][arm]), bank, booked)
    if arm == 'CLOCK':
        return signed.scheduled_purchase(offer, phase, booked, 'AFFINE')
    return feasible({'REFRESH': REFRESH, 'PROTECT': PROTECT, 'SAVE': SAVE}[arm], bank, booked)


def apply(life, aged, phase, action, repair, motor, *, cut=None, keep_reading=None):
    funded, paid = life.calibrate(aged, phase, action, 'AFFINE', cut=cut)
    offer, reference = life.sense(funded, phase)
    corrected = signed.affine(offer['content'], offer['condition']) if keep_reading is None else keep_reading
    return signed.motor_step(life, funded, phase, paid, offer, corrected, reference, repair, motor)


def trace_step(life, state, phase, booked, arm, fitted, repair, motor, *, action=None):
    aged = life.age(state, phase)
    offer, _ = life.sense(aged, phase)
    if action is None:
        action = choose(offer, phase, booked, arm, fitted)
    state, trace = apply(life, aged, phase, action, repair, motor)
    return state, trace, offer


def paired_options(life, state, phase, booked, repair, motor):
    aged = life.age(state, phase)
    offer, _ = life.sense(aged, phase)
    alternatives = []
    for candidate in (SAVE, PROTECT, REFRESH):
        action = feasible(candidate, aged['balance'], booked)
        successor, trace = apply(life, aged, phase, action, repair, motor)
        score = trace['verification']
        if phase < PHASES[-1]:
            _, later, _ = trace_step(life, successor, phase + 1, booked, 'REFRESH', None, repair, motor)
            score = score + signed.base.DISCOUNT * later['verification']
        alternatives.append(score)
    return offer, np.column_stack(alternatives)


def train(lives, original, booking, repair, ordinary, motor):
    rows = {p: [] for p in PHASES}
    for life in lives:
        state, booked = life.launch(original, booking, repair, ordinary, 'SCHEDULED')
        offset = int(life.initial.tape['offset'][0])
        rng = np.random.default_rng(np.random.SeedSequence([offset, 87221]))
        for phase in PHASES:
            offer, losses = paired_options(life, state, phase, booked, repair, motor)
            active = (offer['balance'] > 0) & booked
            rows[phase].append(offer | {'active': active, 'losses': losses})
            if phase < PHASES[-1]:
                paid = feasible(rng.integers(0, 3, len(booked)), state['balance'], booked)
                state, _, _ = trace_step(life, state, phase, booked, 'FULL', None, repair, motor, action=paid)
    fits, arrays = {}, {}
    for phase, parts in rows.items():
        data = relay.live.early.concatenate(parts)
        use, losses = data['active'], data['losses']
        labels = losses[:, :1] - losses[:, 1:]
        fits[phase] = {name: chain.study.ridge(features(data, name)[use], labels[use]) for name in MODELS}
        for model, fit in fits[phase].items():
            arrays.update({f'fit_{phase}_{model}_{k}': v for k, v in fit.items()})
        arrays.update({f'dev_{phase}_{k}': v for k, v in data.items()})
    return fits, arrays


def rollout(life, state, phases, booked, arm, fitted, repair, motor):
    traces, states = [], [state]
    for phase in phases:
        state, trace, _ = trace_step(life, state, phase, booked, arm, fitted, repair, motor)
        traces.append(trace)
        states.append(state)
    signed.continuation.balance_check(states[0], states[-1], traces)
    return traces, states


def exchange(scores, active, balance):
    result = scores.copy()
    for units in (1, 2):
        peer = active & (balance == units)
        result[peer, 1] = np.roll(result[peer, 1], 1)
    return result


def policy_effect(life, state, phase, booked, fixed, fitted, repair, motor):
    offer, losses = paired_options(life, state, phase, booked, repair, motor)
    bank = offer['balance']
    active = booked & (bank > 0)
    estimates = {k: predict(features(offer, k), fitted[phase][k]) for k in MODELS}
    perturbed = exchange(estimates['FULL'], active, bank)
    aged = life.age(state, phase)
    actual = pick(estimates['FULL'], bank, booked)
    alternative = pick(perturbed, bank, booked)
    _, cut = apply(life, aged, phase, alternative, repair, motor)
    _, rescued = apply(life, aged, phase, actual, repair, motor)
    signed.check_same(cut, fixed, ('raw', 'reference', 'in_bank', 'routed'), 'Value exchange changed the offer or route')
    signed.check_same(rescued, fixed, ('raw', 'purchase', 'command', 'registered', 'next_balance'), 'Restoring value did not rescue the decision')
    different = {'refresh_switch': (alternative == REFRESH) != (actual == REFRESH),
                 'command_switch': cut['command'] != fixed['command'],
                 'error_switch': (cut['registered'] != fixed['registered']).any(1)}
    if any(np.any(mask & ~active) for mask in different.values()):
        raise ValueError('Intervened spending reached an unfunded or unbooked case')
    return {'active': active, 'losses': losses, 'actual': actual, 'alternative': alternative, **different, **estimates}


def retained_effect(life, states, traces, booked, fitted, repair, motor):
    first, second = traces[:2]
    target = booked & first['bought']
    aged = life.age(states[0], PHASES[0])
    interrupted, paired = apply(life, aged, PHASES[0], first['purchase'], repair, motor, cut=target, keep_reading=first['corrected'])
    fixed = ('raw', 'routed', 'adc', 'purchase', 'command', 'registered', 'earned_token', 'next_balance')
    signed.check_same(paired, first, fixed, 'The earlier calibration cut changed the work or payment in that round')
    tail, _ = rollout(life, interrupted, PHASES[1:], booked, 'FULL', fitted, repair, motor)
    restored = interrupted | {'state': signed.world.live.write(interrupted['state'], life.storage, first['full_write'])}
    rescue, _ = rollout(life, restored, PHASES[1:], booked, 'FULL', fitted, repair, motor)
    results = ('purchase', 'command', 'routed', 'registered', 'earned_token', 'next_balance')
    for observed, expected in zip(rescue, traces[1:], strict=True):
        signed.check_same(observed, expected, results, 'Restoring the retained write did not recover the continuation')
    changed = target & (tail[0]['bought'] != second['bought'])
    ending = (tail[-1]['registered'] != traces[-1]['registered']).any(1)
    if np.any(ending & ~target):
        raise ValueError('The delayed calibration write altered an untargeted life')
    mediated = changed & ending
    restored_by_purchase = np.zeros_like(target)
    if np.any(mediated):
        forced = np.where(mediated, second['purchase'], tail[0]['purchase'])
        after, switched, _ = trace_step(life, interrupted, PHASES[1], booked, 'FULL', fitted, repair, motor, action=forced)
        recovered, _ = rollout(life, after, PHASES[2:], booked, 'FULL', fitted, repair, motor)
        signed.continuation.balance_check(interrupted, after, [switched])
        restored_by_purchase = mediated & (recovered[-1]['registered'] == traces[-1]['registered']).all(1)
    return {'target': target, 'renewal': changed, 'ending': ending, 'joint': mediated, 'rescued': restored_by_purchase}


def execute(life, original, booking, repair, ordinary, motor, fitted, context):
    start, booked = life.launch(original, booking, repair, ordinary, context)
    traces = {}
    for model in ARMS:
        traces[model], states = rollout(life, start, PHASES, booked, model, fitted, repair, motor)
        if model == 'FULL':
            intact = states
    learned = traces['FULL']
    value = policy_effect(life, intact[1], PHASES[1], booked, learned[1], fitted, repair, motor)
    retained = retained_effect(life, intact, learned, booked, fitted, repair, motor)
    keys = ('verification', 'registered', 'purchase', 'command', 'read_loss', 'earned_token', 'in_bank')
    return {name: {k: np.stack([t[k] for t in stages], axis=1) for k in keys} for name, stages in traces.items()} | {
        'value': value, 'retention': retained, 'input': {'booked': booked}}


def assess(data):
    booked = data['input']['booked']
    use = data['value']['active']
    ledger = {}
    for arm in ARMS:
        r = data[arm]
        fields = {'verify': r['verification'][booked], 'final': r['registered'][booked, -1],
                  'refresh': r['purchase'][booked] == REFRESH, 'protect': r['purchase'][booked] == PROTECT,
                  'earned': r['earned_token'][booked]}
        ledger[arm] = {name: float(v.mean()) if v.size else 0. for name, v in fields.items()}
    n, funded = int(booked.sum()), int(use.sum())
    losses = data['value']['losses'][use]
    label = losses[:, 0] - losses[:, 2]
    accuracy = {k: float(np.square(data['value'][k][use, 1] - label).mean()) if funded else 0. for k in MODELS}
    prior = float(losses.mean(0).min()) if funded else 0.
    attainable = prior - float(losses.min(1).mean()) if funded else 0.
    realized = prior - float(losses[np.arange(funded), data['value']['actual'][use]].mean()) if funded else 0.
    context = min(accuracy[name] for name in ('RISK', 'CURRENT')) - accuracy['FULL']
    improvements = {key: min(ledger[k][key] for k in ARMS if k != 'FULL') - ledger['FULL'][key] for key in ('verify', 'final')}
    counts = {key: int(data['value'][key].sum()) for key in ('refresh_switch', 'command_switch', 'error_switch')}
    counts.update({key: int(mask.sum()) for key, mask in data['retention'].items()})
    return {'booked': n, 'funded': funded, 'arms': ledger, 'mse': accuracy, 'headroom': attainable, 'realized': realized,
            'predictive_gain': context, **improvements, **counts,
            'predicts': funded >= 25 and context >= .00005,
            'causal_use': funded >= 25 and counts['refresh_switch'] >= .10 * funded and counts['error_switch'] >= .02 * funded,
            'feedback': counts['target'] >= 25 and counts['renewal'] >= .10 * counts['target'] and counts['rescued'] >= 1,
            'sustained': n >= 35 and improvements['verify'] >= .003 and improvements['final'] >= .01}


def job(bundle, upstream, inherited, witness, behavior, repair_spec, earlier, booking_spec, previous,
        calibration, policy, aged, directory=None):
    args, lineage, options, shared = signed.prepare(bundle, upstream, inherited, witness, behavior, repair_spec, earlier,
                                                     booking_spec, previous, calibration, policy, aged)
    seed = args[0]
    fits, arrays = train(signed.samples(args, False, DEV, *options), *shared)
    row = {'seed': seed, 'lineage': lineage, 'result': {}}
    for law, shifted in relay.LAWS:
        row['result'][law] = {}
        for context in signed.parent.MODES:
            runs = [execute(life, *shared, fits, context) for life in signed.samples(args, shifted, HELD, *options)]
            grouped = {name: relay.live.early.concatenate([r[name] for r in runs]) for name in runs[0]}
            row['result'][law][context] = assess(grouped)
            arrays.update({f'{law}_{context}_{name}_{key}': values for name, fields in grouped.items() for key, values in fields.items()})
    if directory is not None:
        row['archive'] = FILES.save_file(directory, seed, 'maintenance_choice', arrays)
        print(f'{seed}: physically paired value estimates and continuous acquired upkeep complete', flush=True)
    return row, arrays


def report(rows):
    lines = ['# P7an choosing when to fund signed calibration', '', f'Audited {len(rows)} substrates.', '']
    for law, _ in relay.LAWS:
        for context in signed.parent.MODES:
            trials = [r['result'][law][context] for r in rows]
            lines += [f'## {law} {context}', '', *(f'{k} {sum(r[k] for r in trials)}/{len(rows)}.'
                      for k in ('predicts', 'causal_use', 'feedback', 'sustained')), '',
                      '| Policy | Verification loss | Final error | Refresh rate | Protect rate | Earned units |',
                      '| --- | ---: | ---: | ---: | ---: | ---: |']
            for arm in ARMS:
                vals = [median(r['arms'][arm][k] for r in trials) for k in ('verify', 'final', 'refresh', 'protect', 'earned')]
                lines.append(f'| {arm} | ' + ' | '.join(f'{v:.6f}' for v in vals) + ' |')
            names = ('booked', 'funded', 'refresh_switch', 'command_switch', 'error_switch', 'target', 'renewal', 'ending', 'joint', 'rescued')
            lines += ['', *(f'{k} {sum(r[k] for r in trials)}.' for k in names), '',
                      *(f'{k} {median(r[k] for r in trials):+.6f}.'
                        for k in ('predictive_gain', 'headroom', 'realized', 'verify', 'final')), '']
    return '\n'.join(lines)


if __name__ == '__main__':
    run('run_p7an_signed_maintenance_choice', OUT, SOURCES, signed.continuation.counterfactual.inputs, job, report, FILES.read_file, __doc__)
