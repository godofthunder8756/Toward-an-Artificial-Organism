"""Learn the use and renewal of a physically retained estimate of read reliability."""

import json
from pathlib import Path
from statistics import median

import numpy as np

import live_persistent_readout_calibration as cell
from run_p6w_contextual_witness_correction import predict
from tools.engineering_run import run


parent, base, timing = cell.predecessor, cell.base, cell.timing
relay, chain, FILES = parent.relay, parent.chain, parent.FILES
OUT = Path('p7ai_paid_calibration_retention/discovery')
SOURCES = ('../docs/P7AI_PAID_CALIBRATION_RETENTION_PROTOCOL.md', 'run_p7ai_paid_calibration_retention.py',
           'live_persistent_readout_calibration.py', 'test_p7ai_paid_calibration_retention.py', str(parent.OUT / 'raw.json'), *parent.SOURCES)
MODES = ('SCHEDULED', 'ACQUIRED')
MODELS = ('LIVE', 'CURRENT', 'TASK')
ARMS = (*MODELS, 'PROTECT', 'FRESH', 'FIXED_TRUST')
PHASES = cell.PAID_ROUNDS
SAVE, DATA, REFRESH = cell.SAVE, cell.PROTECT, cell.REFRESH
PRIMARY, WEIGHTED = cell.PRIMARY, cell.WEIGHTED


def inputs():
    collected = json.loads((parent.OUT / 'raw.json').read_text(encoding='utf-8'))['runs']
    learned = {item['seed']: item for item in collected}
    return [(*episode, learned[episode[1]['seed']]) for episode in parent.parent.inputs()]


def inherited_risk(record):
    tape = FILES.read_file(record['archive'])
    keys = ('center', 'scale', 'weights', 'mean')
    return {name: {key: tape[f'risk_{name}_fit_{key}'] for key in keys} for name in ('CURRENT', 'PILOT')}


def samples(args, shifted, offsets, variance, threshold, prior, monitor, behavior):
    axes = parent.parent.geometry(args)
    for trial in chain.study.sample(args, shifted, offsets, variance, threshold, prior):
        offset = int(trial.tape['offset'][0])
        yield cell.PersistentCalibration(trial, axes, args[0], offset, shifted, monitor, behavior)


def affordable(bank, wanted):
    return np.where(bank > 0, wanted, SAVE).astype(np.int8)


def details(offer, original_risk, model):
    condition = None if model == 'CURRENT' else offer['condition']
    belief = parent.risk(offer, condition, original_risk)
    return np.column_stack((parent.input_vector(offer, condition), belief, offer['balance']))


def money_values(offer, original_risk, model, fitted):
    values = predict(details(offer, original_risk, model), fitted)
    values[offer['balance'] < 1, 1:] = -np.inf
    return values


def choose_trust(offer, paid, original_risk, model, fitted):
    x = np.column_stack((details(offer, original_risk, model), paid == REFRESH, paid == DATA))
    return (predict(x, fitted).ravel() > 0.).astype(np.int8)


def value(model, trace):
    if model == 'TASK':
        return trace['utility']
    return -trace['verification']


def develop(episodes, original, previous, repair, ordinary, risk, motor):
    decisions = {phase: [] for phase in PHASES}
    for life in episodes:
        start, booked, _ = life.launch(original, previous, repair, ordinary, 'SCHEDULED')
        seed = int(life.initial.tape['offset'][0])
        explore = np.random.default_rng(np.random.SeedSequence([seed, 86891]))
        for phase in PHASES:
            aged = life.age(start, phase)
            offered = life.observe(aged, phase)
            case = []
            for choice in (SAVE, DATA, REFRESH):
                paid = affordable(aged['balance'], choice)
                before, account = life.fund(aged, phase, paid)
                observed = life.observe(before, phase)
                risk_here = parent.risk(observed, observed['condition'], risk)
                states = [life.act_prepared(before, phase, account, observed, np.full(len(paid), use), risk_here, repair, motor)
                          for use in (PRIMARY, WEIGHTED)]
                case.append((paid, observed, states))
            decisions[phase].append((life, offered, booked, case))
            if phase != PHASES[-1]:
                paid = affordable(aged['balance'], explore.integers(0, 3, len(booked)))
                before, account = life.fund(aged, phase, paid)
                seen = life.observe(before, phase)
                estimate = parent.risk(seen, seen['condition'], risk)
                chosen = explore.integers(0, 2, len(booked))
                start, _ = life.act_prepared(before, phase, account, seen, chosen, estimate, repair, motor)

    fitted, archive = {name: {} for name in MODELS}, {}
    for phase in reversed(PHASES):
        for model in MODELS:
            money_x, money_y, reliance_x, reliance_y = [], [], [], []
            for life, offered, booked, groups in decisions[phase]:
                earned = booked & (offered['balance'] > 0)
                money_x.append(details(offered, risk, model)[earned])
                entries = []
                for paid, observed, states in groups:
                    outcomes = []
                    for successor, trace in states:
                        worth = value(model, trace)
                        if phase != PHASES[-1]:
                            later = life.observe(life.age(successor, phase + 1), phase + 1)
                            available = money_values(later, risk, model, fitted[model][phase + 1]['money'])
                            worth = worth + base.DISCOUNT * available.max(1)
                        outcomes.append(worth)
                    entries.append(np.mean(outcomes, axis=0))
                    trust_x = np.column_stack((details(observed, risk, model), paid == REFRESH, paid == DATA))
                    reliance_x.append(trust_x[booked])
                    reliance_y.append((outcomes[WEIGHTED] - outcomes[PRIMARY])[booked])
                money_y.append(np.column_stack(entries)[earned])
            pair = (np.concatenate(money_x), np.concatenate(money_y), np.concatenate(reliance_x), np.concatenate(reliance_y)[:, None])
            fitted[model][phase] = {'money': chain.study.ridge(*pair[:2]), 'trust': chain.study.ridge(*pair[2:])}
            archive.update({f'{phase}_{model}_{name}': array for name, array in zip(('money_x', 'money_y', 'trust_x', 'trust_y'), pair, strict=True)})
    return fitted, archive


def round_step(life, start, phase, risk, motor, fitted, repair, arm, *, ghost=None, fixed_purchase=None,
               early_condition=None, primary=False):
    aged = life.age(start, phase)
    initial = life.observe(aged, phase, early_condition)
    kind = 'LIVE' if arm == 'FIXED_TRUST' else arm
    if fixed_purchase is not None:
        payment = fixed_purchase
    elif arm in ('PROTECT', 'FRESH'):
        payment = affordable(initial['balance'], DATA if arm == 'PROTECT' else REFRESH)
    else:
        payment = money_values(initial, risk, kind, fitted[kind][phase]['money']).argmax(1)

    funded, receipt = life.fund(aged, phase, payment, ghost)
    # A paid fresh reading takes precedence over a rescue of the previous readout.
    post = life.observe(funded, phase)
    if early_condition is not None:
        condition = np.where(receipt['bought'][:, None], post['condition'], early_condition)
        post = post | {'condition': condition}
    estimate = parent.risk(post, post['condition'], risk)
    if primary:
        trust = np.full(len(payment), PRIMARY)
    elif arm in ('PROTECT', 'FRESH', 'FIXED_TRUST'):
        trust = np.full(len(payment), WEIGHTED)
    else:
        trust = choose_trust(post, payment, risk, kind, fitted[kind][phase]['trust'])
    continued, trace = life.act_prepared(funded, phase, receipt, post, trust, estimate, repair, motor)
    return continued, trace, initial


def execute(life, original, previous, repair, ordinary, risk, motor, fitted, context):
    start, booked, original_calibration = life.launch(original, previous, repair, ordinary, context)
    outcomes = {}
    for arm in ARMS:
        cloned = start
        periods = []
        for phase in PHASES:
            cloned, trace, offered = round_step(life, cloned, phase, risk, motor, fitted, repair, arm)
            periods.append((trace, offered))
            if arm == 'LIVE' and phase == PHASES[0]:
                alive = cloned
        outcomes[arm] = periods
    early, later = (period[0] for period in outcomes['LIVE'])
    later_offer = outcomes['LIVE'][1][1]
    diverted = booked & early['bought']
    aged = life.age(start, PHASES[0])
    funded, receipt = life.fund(aged, PHASES[0], early['purchase'], diverted)
    held = life.observe(funded, PHASES[0], early['evidence'])
    cut_state, prior = life.act_prepared(funded, PHASES[0], receipt, held, early['reliance'], early['risk'], repair, motor)
    stable = ('routed', 'command', 'actual', 'actions', 'registered', 'next_balance', 'pilots', 'in_bank', 'spent')
    if not base.same(early, prior, stable):
        raise ValueError('A later retention lesion changed the paid pilot or its current first-order consumers')
    _, cut, cut_offer = round_step(life, cut_state, PHASES[1], risk, motor, fitted, repair, 'LIVE')
    _, rescue, _ = round_step(life, cut_state, PHASES[1], risk, motor, fitted, repair, 'LIVE', early_condition=later_offer['condition'])
    _, primary, _ = round_step(life, alive, PHASES[1], risk, motor, fitted, repair, 'LIVE', fixed_purchase=later['purchase'], primary=True)
    same = tuple(k for k in later_offer if k != 'condition')
    if not base.same(later_offer, cut_offer, same):
        raise ValueError('Interrupting retained calibration changed the following raw content, noise or budget')
    if not base.same(later, rescue, (*stable, 'purchase', 'reliance')):
        raise ValueError('Restoring only the delayed readout did not recover the actual decisions and physical outcomes')
    if not base.same(later, primary, ('purchase', 'pilots', 'in_bank', 'spent', 'evidence')):
        raise ValueError('The reliance-only intervention changed the actual acquired evidence or price')
    choice = later['purchase'] != cut['purchase']
    renewal = later['bought'] != cut['bought']
    calibrated = (later['command'] != cut['command']) | (later['routed'] != cut['routed'])
    changed = (later['registered'] != cut['registered']).any(1)
    # Non-booked lives have no held-calibration intervention and run outside the primary contrast.
    if np.any((choice | renewal | calibrated | changed) & ~diverted):
        raise ValueError('An unfunded or wrong-phase calibration affected the delayed causal path')
    fields = ('command', 'purchase', 'reliance', 'registered', 'verification', 'in_bank', 'earned_token', 'actions', 'bought', 'evidence')
    corpus = {name: {key: np.stack([period[0][key] for period in periods], axis=1) for key in fields}
              for name, periods in outcomes.items()}
    return corpus | {'lesion': {'booked': booked, 'diverted': diverted, 'old': original_calibration,
                               'cut_read': cut_offer['condition'], 'choice': choice, 'renewal': renewal,
                               'cut_purchase': cut['purchase'], 'repair': calibrated, 'error': changed,
                               'trust_repair': (later['command'] != primary['command']) & booked,
                               'trust_error': (later['registered'] != primary['registered']).any(1) & booked}}


def assess(corpus):
    split = corpus['lesion']
    booked = split['booked']
    count = int(booked.sum())
    metrics = {}
    for arm in ARMS:
        lane = corpus[arm]
        paid = (lane['in_bank'] > 0) & booked[:, None]
        calculation = {'verify': lane['verification'][booked], 'error': lane['registered'][booked, -1],
                       'earned': lane['earned_token'][booked], 'raw': lane['reliance'][booked] == PRIMARY,
                       'refresh': lane['purchase'][paid] == REFRESH, 'protect': lane['purchase'][paid] == DATA}
        metrics[arm] = {key: float(items.mean()) if items.size else 0. for key, items in calculation.items()}
    condition = int(split['diverted'].sum())
    live = corpus['LIVE']
    weighted = int((booked & (live['reliance'][:, -1] == WEIGHTED)).sum())
    changed = {key: int(split[key].sum()) for key in ('choice', 'renewal', 'repair', 'error', 'trust_repair', 'trust_error')}
    control = ('CURRENT', 'PROTECT', 'FRESH', 'FIXED_TRUST')
    verify = min(metrics[k]['verify'] for k in control) - metrics['LIVE']['verify']
    error = min(metrics[k]['error'] for k in control) - metrics['LIVE']['error']
    return {'arms': metrics, 'n': count, 'diverted': condition, 'weighted': weighted, **changed,
            'allocation': count >= 35 and min(metrics['LIVE']['refresh'], metrics['LIVE']['protect']) >= .10,
            'retention': condition >= 25 and changed['choice'] >= .10 * condition
                         and changed['renewal'] >= .05 * condition and changed['error'] >= .02 * condition,
            'reliance': weighted >= 25 and changed['trust_repair'] >= .10 * weighted and changed['trust_error'] >= .02 * weighted,
            'continuity': count >= 35 and verify >= .003 and error >= .01, 'verify_gain': verify, 'error_gain': error}


def job(bundle, upstream, inherited, witness, behavior_spec, repair_spec, earlier, recent, previous, reliability, directory=None):
    args, lineage, variance, threshold, prior = relay.prepared(bundle, upstream, inherited)
    seed = args[0]
    for spec in (witness, behavior_spec, repair_spec, earlier, recent, previous, reliability):
        if spec['seed'] != seed or spec['lineage'] != lineage:
            raise ValueError('The continued calibration used a different carrier lineage')
    monitor, _ = chain.closure.weights_of(witness)
    behavior = chain.weights_of(behavior_spec)
    repair, initial = base.history.parent.models(repair_spec)
    incumbent = timing.parent.inherited_fit(earlier)
    payment = cell.bookings.fit_as_inherited(recent)
    motor = parent.parent.archive_motor(previous)
    risk = inherited_risk(reliability)

    def ordinary(life, state, phase):
        return base.decide(life.quote(state, phase)[1], phase, 'CHECK', incumbent)

    parameters = (variance, threshold, prior, monitor, behavior)
    original = initial['LEARNED']
    fitted, arrays = develop(samples(args, False, range(5680, 5685), *parameters), original, payment, repair, ordinary, risk, motor)
    arrays.update({f'fit_{name}_{phase}_{head}_{key}': v for name, model in fitted.items() for phase, opportunity in model.items()
                   for head, fit in opportunity.items() for key, v in fit.items()})
    row = {'seed': seed, 'lineage': lineage, 'result': {}}
    for law, shifted in relay.LAWS:
        row['result'][law] = {}
        for mode in MODES:
            lives = samples(args, shifted, range(5690, 5696), *parameters)
            records = [execute(life, original, payment, repair, ordinary, risk, motor, fitted, mode) for life in lives]
            data = {name: relay.live.early.concatenate([row[name] for row in records]) for name in records[0]}
            row['result'][law][mode] = assess(data)
            arrays.update({f'{law}_{mode}_{name}_{key}': value for name, table in data.items() for key, value in table.items()})
    if directory is not None:
        row['archive'] = FILES.save_file(directory, seed, 'persistent_calibration', arrays)
        print(f'{seed}: learned calibration upkeep and later isolated reliance complete', flush=True)
    return row, arrays


def report(rows):
    lines = ['# P7ai paid calibration retention', '', f'Audited {len(rows)} substrates.', '']
    for law, _ in relay.LAWS:
        for mode in MODES:
            data = [row['result'][law][mode] for row in rows]
            lines += [f'## {law} {mode}', '', *(f'{key} {sum(row[key] for row in data)}/{len(data)}.'
                                                 for key in ('allocation', 'retention', 'reliance', 'continuity')), '',
                      '| Policy | Verification loss | Final register error | Earned units | Primary reliance | Paid refresh | Paid protection |',
                      '| --- | ---: | ---: | ---: | ---: | ---: | ---: |']
            for name in ARMS:
                fields = ('verify', 'error', 'earned', 'raw', 'refresh', 'protect')
                cells = [f'{median(row["arms"][name][key] for row in data):.6f}' for key in fields]
                lines.append(f'| {name} | ' + ' | '.join(cells) + ' |')
            lines += ['', *(f'{key} {sum(row[key] for row in data)}.' for key in
                            ('n', 'diverted', 'choice', 'renewal', 'repair', 'error', 'weighted', 'trust_repair', 'trust_error')),
                      '', *(f'{key} {median(row[key] for row in data):+.6f}.' for key in ('verify_gain', 'error_gain')), '']
    return '\n'.join(lines)


if __name__ == '__main__':
    run('run_p7ai_paid_calibration_retention', OUT, SOURCES, inputs, job, report, FILES.read_file, __doc__)
