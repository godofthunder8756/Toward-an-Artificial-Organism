"""Learn the physical value of a paid refresh from matched alternatives."""

import json
from pathlib import Path
from statistics import median

import numpy as np

import run_p7aj_calibration_integrity_witness as predecessor
from run_p6w_contextual_witness_correction import predict
from tools.engineering_run import run


parent = predecessor.parent
relay, chain, FILES = parent.relay, parent.chain, parent.FILES
base = parent.base
OUT = Path('p7ak_refresh_action_value/discovery')
SOURCES = ('../docs/P7AK_REFRESH_ACTION_VALUE_PROTOCOL.md', 'run_p7ak_refresh_action_value.py',
           'test_p7ak_refresh_action_value.py', str(predecessor.OUT / 'raw.json'), *predecessor.SOURCES)
ARMS = ('FULL', 'RISK', 'CURRENT', 'INHERITED', 'PROTECT', 'FRESH', 'SAVE')
MODELS = ARMS[:3]
SAVE, DATA, REFRESH = parent.SAVE, parent.DATA, parent.REFRESH
PHASES = parent.PHASES
INDIFFERENCE = 1e-6


def inputs():
    rows = json.loads((predecessor.OUT / 'raw.json').read_text(encoding='utf-8'))['runs']
    by_seed = {row['seed']: row for row in rows}
    return [(*bundle, by_seed[bundle[1]['seed']]) for bundle in predecessor.inputs()]


def decision_risk(risk, phase):
    return risk | {'PILOT': risk['AGED']} if phase == PHASES[-1] else risk


def features(offer, risk, model):
    observed = parent.parent.parent.features(offer, True)
    excursion = np.log1p(np.abs(offer['content'] - offer['earlier']))
    condition = None if model == 'CURRENT' else offer['condition']
    belief = parent.parent.risk(offer, condition, risk)
    common = np.column_stack((observed, belief, belief * excursion, belief * offer['gap'], offer['balance']))
    if model != 'FULL':
        return common
    assert condition is not None
    return np.column_stack((common, condition, condition * excursion, condition * belief,
                            condition[:, 1] - condition[:, 0]))


def choice(scores, bank):
    distinct = np.where(np.abs(scores) > INDIFFERENCE, scores, 0.)
    actual = np.column_stack((np.zeros(len(scores)), distinct))
    actual[bank <= 0, 1:] = -np.inf
    return actual.argmax(1).astype(np.int8)


def paid_step(life, state, phase, repair, motor, risk, inherited, payment):
    return parent.round_step(life, state, phase, risk, motor, inherited, repair, 'LIVE', fixed_purchase=payment)


def optional_actions(life, state, phase, repair, motor, risk, inherited):
    return [paid_step(life, state, phase, repair, motor, risk, inherited, parent.affordable(state['balance'], i))
            for i in (SAVE, DATA, REFRESH)]


def train(lives, original, booking, repair, ordinary, risk, motor, inherited):
    rows = {p: [] for p in PHASES}
    for life in lives:
        start, booked, _ = life.launch(original, booking, repair, ordinary, 'SCHEDULED')
        seed = int(life.initial.tape['offset'][0])
        rng = np.random.default_rng(np.random.SeedSequence([seed, 87117]))
        for phase in PHASES:
            offer = life.observe(life.age(start, phase), phase)
            candidate = optional_actions(life, start, phase, repair, motor, risk, inherited)
            scores = []
            for continuation, trace, _ in candidate:
                loss = trace['verification']
                if phase != PHASES[-1]:
                    _, future, _ = parent.round_step(life, continuation, phase + 1, risk, motor, inherited, repair, 'LIVE')
                    loss = loss + base.DISCOUNT * future['verification']
                scores.append(loss)
            actions = np.column_stack((scores[SAVE] - scores[DATA], scores[SAVE] - scores[REFRESH]))
            rows[phase].append(offer | {'targets': actions, 'eligible': booked & (offer['balance'] > 0)})
            if phase != PHASES[-1]:
                chosen = parent.affordable(offer['balance'], rng.integers(0, 3, len(booked)))
                start, _, _ = paid_step(life, start, phase, repair, motor, risk, inherited, chosen)

    grouped = {phase: relay.live.early.concatenate(items) for phase, items in rows.items()}
    fits, archive = {model: {} for model in MODELS}, {}
    for phase, items in grouped.items():
        selected = items['eligible']
        for name in MODELS:
            values = features(items, decision_risk(risk, phase), name)
            fits[name][phase] = chain.study.ridge(values[selected], items['targets'][selected])
        archive.update({f'dev_{phase}_{key}': value for key, value in items.items()})
    return fits, archive


def select(offer, model, phase, risk, inherited, learned):
    if model in MODELS:
        return choice(predict(features(offer, decision_risk(risk, phase), model), learned[model][phase]), offer['balance'])
    if model == 'INHERITED':
        return parent.money_values(offer, risk, 'LIVE', inherited['LIVE'][phase]['money']).argmax(1)
    return parent.affordable(offer['balance'], {'PROTECT': DATA, 'FRESH': REFRESH, 'SAVE': SAVE}[model])


def detailed_trial(life, original, booking, repair, ordinary, risk, motor, inherited, learned, context):
    start, booked, _ = life.launch(original, booking, repair, ordinary, context)
    records = {}
    for model in ARMS:
        continuation = start
        periods = []
        for phase in PHASES:
            offer = life.observe(life.age(continuation, phase), phase)
            if model == 'FULL' and phase == PHASES[-1]:
                final_start, final_offer = continuation, offer
            action = select(offer, model, phase, risk, inherited, learned)
            continuation, tape, _ = paid_step(life, continuation, phase, repair, motor, risk, inherited, action)
            periods.append(tape)
        records[model] = base.stack(periods)

    candidates = [row[1] for row in optional_actions(life, final_start, PHASES[-1], repair, motor, risk, inherited)]
    by_action = {key: np.stack([row[key] for row in candidates], axis=1) for key in (
        'verification', 'registered', 'command', 'actions', 'purchase', 'earned_token', 'next_balance')}
    original_scores = {k: predict(features(final_offer, decision_risk(risk, PHASES[-1]), k), learned[k][PHASES[-1]]) for k in MODELS}
    have_power = booked & (final_offer['balance'] > 0)
    interrupted = original_scores['FULL'].copy()
    interrupted[have_power, 1] = np.roll(interrupted[have_power, 1], 1)
    original_action = choice(original_scores['FULL'], final_offer['balance'])
    cut_action = choice(interrupted, final_offer['balance'])
    own = records['FULL']
    _, cut, before = paid_step(life, final_start, PHASES[-1], repair, motor, risk, inherited, cut_action)
    _, rescue, _ = paid_step(life, final_start, PHASES[-1], repair, motor, risk, inherited,
                              choice(original_scores['FULL'], final_offer['balance']))
    if not base.same(before, final_offer, tuple(final_offer)):
        raise ValueError('The pre-action value intervention changed the earlier primary observations or balance')
    for key, outcomes in by_action.items():
        actual = outcomes[np.arange(len(booked)), original_action]
        raw = outcomes[np.arange(len(booked)), cut_action]
        if not (np.allclose(actual, own[key][:, -1], rtol=0., atol=1e-8)
                and np.allclose(actual, rescue[key], rtol=0., atol=1e-8)
                and np.allclose(raw, cut[key], rtol=0., atol=1e-8)):
            raise ValueError(f'Paired physical replay failed at {key}')
    toggled = (original_action == REFRESH) != (cut_action == REFRESH)
    moved = (own['command'][:, -1] != cut['command']) | (own['routed'][:, -1] != cut['routed'])
    changed = (own['registered'][:, -1] != cut['registered']).any(1)
    if np.any((toggled | moved | changed) & ~have_power):
        raise ValueError('The swapped value changed a life outside the switched funded offers')
    loss = by_action['verification']
    reference = []
    for act in (SAVE, REFRESH):
        option = parent.affordable(final_offer['balance'], act)
        _, tape, _ = parent.round_step(life, final_start, PHASES[-1], risk, motor, inherited, repair,
                                       'FIXED_TRUST', fixed_purchase=option)
        reference.append(tape)
    audit = {'booked': booked, 'eligible': have_power, 'losses': loss, 'target': loss[:, :1] - loss[:, 1:],
             'errors': by_action['registered'], 'actual': original_action, 'altered': cut_action, 'toggled': toggled,
             'moved': moved, 'changed': changed, 'forced_motion': candidates[SAVE]['command'] != candidates[REFRESH]['command'],
             'forced_error': (candidates[SAVE]['registered'] != candidates[REFRESH]['registered']).any(1),
             'weighted_motion': reference[0]['command'] != reference[1]['command'],
             'weighted_error': (reference[0]['registered'] != reference[1]['registered']).any(1),
             **{f'forecast_{k}': v for k, v in original_scores.items()}}
    fields = ('verification', 'registered', 'earned_token', 'purchase', 'in_bank')
    return {model: {key: row[key] for key in fields} for model, row in records.items()} | {'input': audit}


def assess(data):
    audit = data['input']
    booked, opportunity = audit['booked'], audit['eligible']
    n, available = int(booked.sum()), int(opportunity.sum())
    table = {}
    for name in ARMS:
        row = data[name]
        feasible = (row['in_bank'] > 0) & booked[:, None]
        fields = {'verify': row['verification'][booked], 'terminal': row['registered'][booked, -1],
                  'earned': row['earned_token'][booked], 'buy': row['purchase'][feasible] == REFRESH}
        table[name] = {k: float(v.mean()) if v.size else 0. for k, v in fields.items()}
    target = audit['target'][opportunity, 1]
    error = {name: float(np.square(audit[f'forecast_{name}'][opportunity, 1] - target).mean()) if available else 0.
             for name in MODELS}
    conditional = audit['losses'][opportunity]
    headroom = float(conditional.mean(0).min() - conditional.min(1).mean()) if available else 0.
    fixed_loss = float(conditional.mean(0).min()) if available else 0.
    physical = float(conditional[np.arange(available), audit['actual'][opportunity]].mean()) if available else 0.
    allocation = fixed_loss - physical
    controls = tuple(name for name in ARMS if name != 'FULL')
    verify = min(table[k]['verify'] for k in controls) - table['FULL']['verify']
    final = min(table[k]['terminal'] for k in controls) - table['FULL']['terminal']
    forecast = min(error['RISK'], error['CURRENT']) - error['FULL']
    toggled, moved, changed = (int(audit[k].sum()) for k in ('toggled', 'moved', 'changed'))
    return {'arms': table, 'mse': error, 'n': n, 'funded': available, 'toggled': toggled, 'moved': moved, 'changed': changed,
            'physical': {k: int(audit[k][opportunity].sum()) for k in ('forced_motion', 'forced_error', 'weighted_motion', 'weighted_error')},
            'value_gain': forecast, 'headroom': headroom, 'value_realized': allocation, 'verify_gain': verify, 'terminal_gain': final,
            'predicts': available >= 25 and forecast >= .00005,
            'causal': available >= 25 and toggled >= .10 * available and changed >= .02 * available,
            'continuity': n >= 35 and verify >= .003 and final >= .01}


def job(bundle, upstream, inherited, witness, behavior_spec, repair_spec, earlier, booking, previous,
        calibration, policy, aged, directory=None):
    args, lineage, variance, threshold, prior = relay.prepared(bundle, upstream, inherited)
    seed = args[0]
    if any(entry['seed'] != seed or entry['lineage'] != lineage
           for entry in (witness, behavior_spec, repair_spec, earlier, booking, previous, calibration, policy, aged)):
        raise ValueError('The earned refresh study mixed distinct carrier lineages')
    monitor, _ = chain.closure.weights_of(witness)
    behavior = chain.weights_of(behavior_spec)
    repair, initial = base.history.parent.models(repair_spec)
    controller = parent.timing.parent.inherited_fit(earlier)
    continuation = predecessor.inherited_policy(policy)
    motor = parent.parent.parent.archive_motor(previous)
    booking_policy = parent.cell.bookings.fit_as_inherited(booking)
    risk = parent.inherited_risk(calibration)
    history = FILES.read_file(aged['archive'])
    risk['AGED'] = {key: history[f'forecast_fit_HISTORY_{key}'] for key in ('center', 'scale', 'weights', 'mean')}

    def ordinary(life, state, phase):
        return base.decide(life.quote(state, phase)[1], phase, 'CHECK', controller)

    params = (variance, threshold, prior, monitor, behavior)
    shared = (initial['LEARNED'], booking_policy, repair, ordinary, risk, motor, continuation)
    fitted, arrays = train(parent.samples(args, False, range(5730, 5737), *params), *shared)
    arrays.update({f'fit_{model}_{phase}_{k}': v for model, rows in fitted.items() for phase, fit in rows.items() for k, v in fit.items()})
    row = {'seed': seed, 'lineage': lineage, 'result': {}}
    for law, shifted in relay.LAWS:
        row['result'][law] = {}
        for mode in parent.MODES:
            records = [detailed_trial(life, *shared, fitted, mode) for life in parent.samples(args, shifted, range(5740, 5747), *params)]
            data = {name: relay.live.early.concatenate([r[name] for r in records]) for name in records[0]}
            row['result'][law][mode] = assess(data)
            arrays.update({f'{law}_{mode}_{name}_{k}': v for name, trace in data.items() for k, v in trace.items()})
    if directory is not None:
        row['archive'] = FILES.save_file(directory, seed, 'refresh_action_value', arrays)
        print(f'{seed}: matched refresh counterfactuals and selective learned-value exchanges complete', flush=True)
    return row, arrays


def report(rows):
    lines = ['# P7ak expected value of paid calibration refresh', '', f'Audited {len(rows)} substrates.', '']
    for law, _ in relay.LAWS:
        for mode in parent.MODES:
            data = [row['result'][law][mode] for row in rows]
            lines += [f'## {law} {mode}', '', *(f'{k} {sum(r[k] for r in data)}/{len(data)}.' for k in ('predicts', 'causal', 'continuity')), '',
                      '| Policy | Verification loss | Final register error | Earned units | Funded refresh | Refresh advantage MSE |',
                      '| --- | ---: | ---: | ---: | ---: | ---: |']
            for arm in ARMS:
                fields = ('verify', 'terminal', 'earned', 'buy')
                cells = [f'{median(row["arms"][arm][k] for row in data):.6f}' for k in fields]
                cells.append(f'{median(row["mse"][arm] for row in data):.6f}' if arm in MODELS else '—')
                lines.append(f'| {arm} | ' + ' | '.join(cells) + ' |')
            lines += ['', *(f'{k} {sum(r[k] for r in data)}.' for k in ('n', 'funded', 'toggled', 'moved', 'changed')), '',
                      *(f'{k} {sum(r["physical"][k] for r in data)}.' for k in ('forced_motion', 'forced_error', 'weighted_motion', 'weighted_error')), '',
                      *(f'{k} {median(r[k] for r in data):+.6f}.' for k in ('value_gain', 'headroom', 'value_realized', 'verify_gain', 'terminal_gain')), '']
    return '\n'.join(lines)


if __name__ == '__main__':
    run('run_p7ak_refresh_action_value', OUT, SOURCES, inputs, job, report, FILES.read_file, __doc__)
