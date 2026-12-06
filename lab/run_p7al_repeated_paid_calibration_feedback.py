"""Follow consecutive paid renewals of the same calibration in a longer life."""

import json
from pathlib import Path
from statistics import median

import numpy as np

import run_p7ak_refresh_action_value as counterfactual
from tools.engineering_run import run


parent = counterfactual.parent
base, cell, world = parent.base, parent.cell, parent.cell.world
relay, chain, FILES = parent.relay, parent.chain, parent.FILES
OUT = Path('p7al_repeated_paid_calibration_feedback/discovery')
SOURCES = ('../docs/P7AL_REPEATED_PAID_CALIBRATION_FEEDBACK_PROTOCOL.md', 'run_p7al_repeated_paid_calibration_feedback.py',
           'test_p7al_repeated_paid_calibration_feedback.py', str(counterfactual.OUT / 'raw.json'), *counterfactual.SOURCES)
PHASES = (5, 6, 7, 8)
REFRESH = parent.REFRESH
ARMS = ('INHERITED', 'FULL', 'RISK', 'CURRENT', 'PROTECT', 'FRESH', 'SAVE')


class LongCalibration(cell.PersistentCalibration):
    def __init__(self, initial, axes, seed, offset, shifted, monitor, behavior):
        super().__init__(initial, axes, seed, offset, shifted, monitor, behavior)
        rng = np.random.default_rng(np.random.SeedSequence([seed, offset, 87139]))
        late = PHASES[2:]
        n = len(late)
        size = initial.size
        self.schedules.extend(world.base.cycle.Schedule(initial, seed, offset, shifted, phase) for phase in late)
        current = .035 if shifted else .020
        checksum = .065 if shifted else .040
        actuation = .030 if shifted else .018
        for name, stdev in (('pre_current', current), ('pre_check', checksum), ('post_adc', current), ('map_noise', .04),
                            ('write_noise', actuation), ('aux_noise', checksum), ('actuation', actuation),
                            ('receipt_noise', .09 if shifted else .06), ('voltage_noise', .055 if shifted else .04),
                            ('calibration_read', .025 if shifted else .015), ('pilot_noise', current)):
            original = getattr(self, name)
            extension = rng.normal(0., stdev, (n, *original.shape[1:]))
            setattr(self, name, np.concatenate((original, extension)))
        for name, rate in (('address_lost', .34 if shifted else .26), ('calibration_failure', .30 if shifted else .20)):
            original = getattr(self, name)
            setattr(self, name, np.concatenate((original, rng.random((n, *original.shape[1:])) < rate)))
        switched = np.logical_xor.accumulate(rng.random((n, size)) < (.31 if shifted else .23), axis=0)
        self.reversed = np.concatenate((self.reversed, self.reversed[-1] ^ switched))
        reference = initial.tape['targets'][:, None, :] + rng.normal(0., .21 if shifted else .13, (size, n, 2))
        self.verifier_reference = np.concatenate((self.verifier_reference, reference), axis=1)
        self.verifier_adc = np.concatenate((self.verifier_adc, rng.normal(0., current, (size, n, 2))), axis=1)


def inputs():
    raw = json.loads((counterfactual.OUT / 'raw.json').read_text(encoding='utf-8'))['runs']
    fitted = {row['seed']: row for row in raw}
    return [(*episode, fitted[episode[1]['seed']]) for episode in counterfactual.inputs()]


def samples(args, shifted, offsets, variance, threshold, prior, monitor, behavior):
    axes = parent.parent.parent.geometry(args)
    for trial in chain.study.sample(args, shifted, offsets, variance, threshold, prior):
        offset = int(trial.tape['offset'][0])
        yield LongCalibration(trial, axes, args[0], offset, shifted, monitor, behavior)


def inherited_value(row):
    tape = FILES.read_file(row['archive'])
    model = ('center', 'scale', 'weights', 'mean')
    return {name: {phase: {key: tape[f'fit_{name}_{phase}_{key}'] for key in model}
                   for phase in parent.PHASES} for name in counterfactual.MODELS}


def controller_phase(phase):
    return min(phase, parent.PHASES[-1])


def unfold(life, start, phase, repair, motor, risk, inherited, value, arm, *, forced=None):
    aged = life.age(start, phase)
    offer = life.observe(aged, phase)
    at = controller_phase(phase)
    action = counterfactual.select(offer, arm, at, risk, inherited, value) if forced is None else forced
    funded, paid = life.fund(aged, phase, action)
    observed = life.observe(funded, phase)
    confidence = parent.parent.risk(observed, observed['condition'], risk)
    trust = parent.choose_trust(observed, action, risk, 'LIVE', inherited['LIVE'][at]['trust'])
    return life.act_prepared(funded, phase, paid, observed, trust, confidence, repair, motor)


def isolate_refresh(life, starting, phase, mask, intact, repair, motor):
    aged = life.age(starting, phase)
    controlled, paid = life.fund(aged, phase, intact['purchase'], mask)
    # Preserve the presently applied feedback while changing its persistent physical source.
    measure = life.observe(controlled, phase, intact['evidence'])
    state, actual = life.act_prepared(controlled, phase, paid, measure, intact['reliance'], intact['risk'], repair, motor)
    fixed = ('purchase', 'in_bank', 'spent', 'command', 'routed', 'actual', 'actions', 'registered', 'earned_token', 'pilots', 'next_balance')
    if not base.same(intact, actual, fixed):
        raise ValueError('Calibration diversion changed the current decision, evidence use or earned payment')
    return state, actual


def rollout(life, start, after, repair, motor, risk, inherited, value, arm):
    here, records, contexts = start, [], []
    for phase in PHASES[after:]:
        contexts.append(here)
        here, trace = unfold(life, here, phase, repair, motor, risk, inherited, value, arm)
        records.append(trace)
    return records, contexts + [here]


def balance_check(start, final, tape):
    expected = start['balance'].astype(int).copy()
    for r in tape:
        if not np.array_equal(expected, r['in_bank']):
            raise ValueError('A later repair used funds from outside the continuous life')
        expected -= r['spent'].astype(int)
        if np.any(expected < 0):
            raise ValueError('A repair spent a unit before earning it')
        expected += r['earned_token'] - r['spilled']
    if not np.array_equal(expected, final['balance']):
        raise ValueError('The repeated budget failed to balance against actual world payments')


def execute(life, original, booking, repair, ordinary, risk, motor, inherited, value, context):
    start, booked, _ = life.launch(original, booking, repair, ordinary, context)
    traces = {}
    for arm in ARMS:
        traces[arm], states = rollout(life, start, 0, repair, motor, risk, inherited, value, arm)
        balance_check(start, states[-1], traces[arm])
        if arm == 'INHERITED':
            original_states = states
    whole = traces['INHERITED']
    target = booked & whole[0]['bought']
    interrupted, first = isolate_refresh(life, start, PHASES[0], target, whole[0], repair, motor)
    following, interrupted_states = rollout(life, interrupted, 1, repair, motor, risk, inherited, value, 'INHERITED')
    traces['CUT'] = [first, *following]
    balance_check(start, interrupted_states[-1], traces['CUT'])
    held = world.live.projection(original_states[1]['state'], life.pending).numpy()
    restored = interrupted | {'state': world.live.write(interrupted['state'], life.pending, held)}
    rescue, resume_states = rollout(life, restored, 1, repair, motor, risk, inherited, value, 'INHERITED')
    balance_check(start, resume_states[-1], [first, *rescue])
    for actual, expected in zip(rescue, whole[1:], strict=True):
        if not base.same(actual, expected, ('purchase', 'reliance', 'command', 'routed', 'actions', 'registered', 'earned_token', 'next_balance')):
            raise ValueError('Restoring only retained calibration did not recover the full continuation')

    first_change = target & (whole[1]['bought'] != following[0]['bought'])
    chained, damaged, repeated, allocation_rescue, third_add = (np.zeros_like(booked) for _ in range(5))
    for source, before, traces_of_branch in (('INTACT', original_states[1], whole[1:]), ('DIVERTED', interrupted, following)):
        linked = first_change & traces_of_branch[0]['bought']
        next_state, second = isolate_refresh(life, before, PHASES[1], linked, traces_of_branch[0], repair, motor)
        tail, tail_states = rollout(life, next_state, 2, repair, motor, risk, inherited, value, 'INHERITED')
        balance_check(before, tail_states[-1], [second, *tail])
        fixed = ('purchase', 'command', 'registered', 'earned_token', 'next_balance')
        for perturbed, factual in zip(tail, traces_of_branch[1:], strict=True):
            if not base.same({k: perturbed[k][~linked] for k in fixed}, {k: factual[k][~linked] for k in fixed}, fixed):
                raise ValueError('The second write diversion reached an untargeted life')
        traces[f'SECOND_FROM_{source}'] = [whole[0] if source == 'INTACT' else first, second, *tail]
        next_change = (tail[0]['purchase'] != traces_of_branch[1]['purchase']) & linked
        switched_refresh = (tail[0]['bought'] != traces_of_branch[1]['bought']) & linked
        lost_error = (tail[-1]['registered'] != traces_of_branch[-1]['registered']).any(1) & linked
        chained |= next_change
        repeated |= switched_refresh
        third_add |= switched_refresh & traces_of_branch[1]['bought']
        damaged |= lost_error
        restore_action = next_change & lost_error
        recovery = tail
        if np.any(restore_action):
            phase = PHASES[2]
            action = np.where(restore_action, traces_of_branch[1]['purchase'], tail[0]['purchase'])
            after_action, override = unfold(life, next_state, phase, repair, motor, risk, inherited, value,
                                            'INHERITED', forced=action)
            rescued, last = rollout(life, after_action, 3, repair, motor, risk, inherited, value, 'INHERITED')
            balance_check(before, last[-1], [second, override, *rescued])
            allocation_rescue |= restore_action & (rescued[-1]['registered'] == traces_of_branch[-1]['registered']).all(1)
            recovery = [override, *rescued]
        traces[f'ALLOCATION_RESCUE_FROM_{source}'] = [*traces[f'SECOND_FROM_{source}'][:2], *recovery]
    physical_difference = (whole[-1]['registered'] != following[-1]['registered']).any(1)
    if np.any(physical_difference & ~target):
        raise ValueError('Final error changed outside the original physically diverted calibration')
    audit = {'booked': booked, 'target': target, 'responsive': first_change, 'chain': chained,
             'renewal': repeated, 'chain_error': damaged, 'first_error': physical_difference,
             'joint': repeated & damaged, 'allocation_rescue': allocation_rescue,
             'renewal_rescue': repeated & allocation_rescue, 'first_add': first_change & whole[1]['bought'],
             'third_add': third_add}
    keys = ('verification', 'registered', 'purchase', 'in_bank', 'earned_token', 'command', 'delivered')
    return {model: {key: np.stack([row[key] for row in rows], axis=1) for key in keys} for model, rows in traces.items()} | {'input': audit}


def assess(cases):
    audit = cases['input']
    use = audit['booked']
    n = int(use.sum())
    ledger = {}
    for arm in (*ARMS, 'CUT'):
        v = cases[arm]
        funded = use[:, None] & (v['in_bank'] > 0)
        fields = {'verify': v['verification'][use], 'error': v['registered'][use, -1], 'income': v['earned_token'][use],
                  'refresh': v['purchase'][funded] == REFRESH}
        ledger[arm] = {key: float(v.mean()) if v.size else 0. for key, v in fields.items()}
        ledger[arm]['course'] = [float(v['registered'][use, i].mean()) if n else 0. for i in range(len(PHASES))]
    names = ('target', 'responsive', 'chain', 'renewal', 'chain_error', 'first_error', 'joint', 'allocation_rescue',
             'renewal_rescue', 'first_add', 'third_add')
    counts = {key: int(audit[key].sum()) for key in names}
    controls = tuple(arm for arm in ARMS if arm != 'FULL')
    verify = min(ledger[k]['verify'] for k in controls) - ledger['FULL']['verify']
    error = min(ledger[k]['error'] for k in controls) - ledger['FULL']['error']
    return {'arms': ledger, 'booked': n, **counts, 'verify_gain': verify, 'error_gain': error,
            'response': counts['target'] >= 25 and counts['responsive'] >= .10 * counts['target'],
            'repeat': counts['responsive'] >= 10 and counts['chain'] >= .10 * counts['responsive']
                      and counts['renewal_rescue'] >= 1,
            'continuity': n >= 35 and verify >= .003 and error >= .01}


def job(bundle, upstream, inherited, witness, behavior_spec, repair_spec, earlier, booking, previous,
        calibration, policy, aged, actions, directory=None):
    args, lineage, variance, threshold, prior = relay.prepared(bundle, upstream, inherited)
    seed = args[0]
    if any(entry['seed'] != seed or entry['lineage'] != lineage for entry in
           (witness, behavior_spec, repair_spec, earlier, booking, previous, calibration, policy, aged, actions)):
        raise ValueError('The continued life used earlier evidence from a different carrier')
    monitor, _ = chain.closure.weights_of(witness)
    behavior = chain.weights_of(behavior_spec)
    repair, initial = base.history.parent.models(repair_spec)
    first = parent.timing.parent.inherited_fit(earlier)
    continuation = counterfactual.predecessor.inherited_policy(policy)
    motor = parent.parent.parent.archive_motor(previous)
    reservation = cell.bookings.fit_as_inherited(booking)
    risk = parent.inherited_risk(calibration)
    tape = FILES.read_file(aged['archive'])
    risk['AGED'] = {k: tape[f'forecast_fit_HISTORY_{k}'] for k in ('center', 'scale', 'weights', 'mean')}
    updated = inherited_value(actions)

    def ordinary(life, state, phase):
        return base.decide(life.quote(state, phase)[1], phase, 'CHECK', first)

    params = (variance, threshold, prior, monitor, behavior)
    shared = (initial['LEARNED'], reservation, repair, ordinary, risk, motor, continuation, updated)
    row = {'seed': seed, 'lineage': lineage, 'result': {}}
    arrays = {}
    for law, shifted in relay.LAWS:
        row['result'][law] = {}
        for mode in parent.MODES:
            collected = [execute(life, *shared, mode) for life in samples(args, shifted, range(5750, 5758), *params)]
            combined = {name: relay.live.early.concatenate([run[name] for run in collected]) for name in collected[0]}
            row['result'][law][mode] = assess(combined)
            arrays.update({f'{law}_{mode}_{arm}_{k}': v for arm, records in combined.items() for k, v in records.items()})
    if directory is not None:
        row['archive'] = FILES.save_file(directory, seed, 'repeated_feedback', arrays)
        print(f'{seed}: uninterrupted four-decision life and consecutive physical calibration diversions complete', flush=True)
    return row, arrays


def report(rows):
    lines = ['# P7al repeated paid calibration feedback', '', f'Audited {len(rows)} substrates.', '']
    for law, _ in relay.LAWS:
        for mode in parent.MODES:
            data = [r['result'][law][mode] for r in rows]
            lines += [f'## {law} {mode}', '', *(f'{key} {sum(r[key] for r in data)}/{len(data)}.' for key in ('response', 'repeat', 'continuity')), '',
                      '| Policy | Verification loss | Final error | Earned units | Funded refresh | Error 5 | Error 6 | Error 7 | Error 8 |',
                      '| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |']
            for arm in (*ARMS, 'CUT'):
                stats = [r['arms'][arm] for r in data]
                values = [median(r[k] for r in stats) for k in ('verify', 'error', 'income', 'refresh')]
                values.extend(median(r['course'][i] for r in stats) for i in range(len(PHASES)))
                lines.append(f'| {arm} | ' + ' | '.join(f'{value:.6f}' for value in values) + ' |')
            names = ('booked', 'target', 'responsive', 'chain', 'renewal', 'chain_error', 'first_error',
                     'joint', 'allocation_rescue', 'renewal_rescue', 'first_add', 'third_add')
            lines += ['', *(f'{name} {sum(r[name] for r in data)}.' for name in names), '',
                      *(f'{key} {median(r[key] for r in data):+.6f}.' for key in ('verify_gain', 'error_gain')), '']
    return '\n'.join(lines)


if __name__ == '__main__':
    run('run_p7al_repeated_paid_calibration_feedback', OUT, SOURCES, inputs, job, report, FILES.read_file, __doc__)
