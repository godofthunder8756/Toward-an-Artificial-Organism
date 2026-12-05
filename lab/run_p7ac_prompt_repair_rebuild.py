"""Learn whether to save earned energy and buy repair evidence before it ages."""

from pathlib import Path
from statistics import median

import numpy as np

import live_prompt_repair_rebuild as world
import run_p7ab_receipt_controls_allocation as parent
from run_p6w_contextual_witness_correction import predict
from tools.engineering_run import run


base = parent.base
relay, chain, FILES = base.relay, base.chain, base.FILES
OUT = Path('p7ac_prompt_repair_rebuild/discovery')
SOURCES = ('../docs/P7AC_PROMPT_REPAIR_REBUILD_PROTOCOL.md', 'run_p7ac_prompt_repair_rebuild.py',
           'live_prompt_repair_rebuild.py', 'test_p7ac_prompt_repair_rebuild.py',
           '../docs/P7AA_SHARED_REPAIR_BUDGET_RESULTS.md', str(parent.OUT / 'raw.json'), *parent.SOURCES)
MODELS = ('CHECK', 'CURRENT', 'TASK', 'REFERENCE')
ORDINARY, QUICK, DELAY, PROTECT = range(len(world.PLANS))
FIXED = ('ORDINARY', 'SAVE_ONLY', 'QUICK', 'DELAY', 'PROTECT')
ARMS = (*FIXED, *MODELS, 'CHECK_CUT', 'CHECK_RESCUE', 'QUICK_CUT', 'QUICK_RESCUE')


def samples(args, shifted, offsets, variance, threshold, prior, monitor, behavior):
    axes = world.geometry(args)
    for trial in chain.study.sample(args, shifted, offsets, variance, threshold, prior):
        offset = int(trial.tape['offset'][0])
        yield world.TimedLife(trial, axes, args[0], offset, shifted, monitor, behavior)


def affordable_plan(balance, desired):
    return np.where(balance == world.base.CAPACITY, desired, ORDINARY).astype(np.int8)


def terminal(life, phase3, plan, repair, ordinary, **intervention):
    after, window, ledger = life.window(phase3, plan, repair, ordinary, **intervention)
    _, finish = life.step(after, 6, ordinary(after, 6), repair)
    return base.stack((*window, finish)), ledger


def centered_scores(offer, model, fit):
    raw = predict(base.features(offer, model), fit)
    raw[offer['balance'] != world.base.CAPACITY] = -np.inf
    return np.column_stack((np.zeros(len(raw)), raw))


def discounted(model, outcomes):
    values = -outcomes['registered'].mean(2) if model == 'REFERENCE' else base.outcome(model, outcomes)
    return values @ (base.DISCOUNT ** np.arange(values.shape[1]))


def first_states(life, original, repair, ordinary):
    initial = base.initial_state(life, original, repair)

    def decide(state, phase):
        return ordinary(life, state, phase)

    return initial, decide


def learn_plans(lives, original, repair, ordinary):
    sections, targets = [], {model: [] for model in MODELS}
    for life in lives:
        initial, choose = first_states(life, original, repair, ordinary)
        for action in (choose(initial, 3), np.full(life.initial.size, base.SAVE)):
            start, _ = life.step(initial, 3, action, repair)
            sections.append(life.quote(start, 4)[1])
            options = [terminal(life, start, affordable_plan(start['balance'], p), repair, choose)[0]
                       for p in range(len(world.PLANS))]
            for model in MODELS:
                returns = [discounted(model, result) for result in options]
                targets[model].append(np.column_stack([value - returns[0] for value in returns[1:]]))
    offers = relay.live.early.concatenate(sections)
    eligible = offers['balance'] == world.base.CAPACITY
    t = {key: np.concatenate(values) for key, values in targets.items()}
    return {k: chain.study.ridge(base.features(offers, k)[eligible], t[k][eligible]) for k in MODELS}, offers, t


def learn_reserve(lives, original, repair, ordinary, plans):
    records, gains = [], {model: [] for model in MODELS}
    for life in lives:
        initial, choose = first_states(life, original, repair, ordinary)
        offered = life.quote(initial, 3)[1]
        usual = choose(initial, 3)
        distinct = usual != base.SAVE
        records.append(offered | {'can_defer': distinct})
        paired = {name: [] for name in MODELS}
        for action in (usual, np.full(life.initial.size, base.SAVE)):
            late, first = life.step(initial, 3, action, repair)
            offer = life.quote(late, 4)[1]
            common, _ = terminal(life, late, np.full(life.initial.size, ORDINARY), repair, choose)
            for name in MODELS:
                advantage = centered_scores(offer, name, plans[name]).max(1)
                paired[name].append(base.outcome(name, first) + base.DISCOUNT * (discounted(name, common) + advantage))
        for model, (take, defer) in paired.items():
            gains[model].append(defer - take)
    offers = relay.live.early.concatenate(records)
    use = offers['can_defer']
    t = {key: np.concatenate(values) for key, values in gains.items()}
    return {k: chain.study.ridge(base.features(offers, k)[use], t[k][use, None]) for k in MODELS}, offers, t


def execute(life, original, repair, ordinary, plans, reserve):
    initial, choose = first_states(life, original, repair, ordinary)
    start_offer = life.quote(initial, 3)[1]
    default = choose(initial, 3)
    incumbent, incumbent_trace = life.step(initial, 3, default, repair)
    saved, saved_trace = life.step(initial, 3, np.full(life.initial.size, base.SAVE), repair)
    available = saved['balance'] == world.base.CAPACITY
    tapes = {}

    def follow(start, setup, plan, **kwargs):
        rounds, evidence = terminal(life, start, plan, repair, choose, **kwargs)
        return rounds, evidence | {'first_action': setup['chosen'], 'first_reward': setup['utility'],
                                   'first_check': setup['check'], 'first_earn': setup['earned_token']}

    tapes['ORDINARY'] = follow(incumbent, incumbent_trace, affordable_plan(incumbent['balance'], ORDINARY))
    for p, name in zip(range(len(world.PLANS)), FIXED[1:], strict=True):
        tapes[name] = follow(saved, saved_trace, affordable_plan(saved['balance'], p))
    for model in MODELS:
        deferred = predict(base.features(start_offer, model), reserve[model]).ravel() > 0.
        action = np.where(deferred, base.SAVE, default)
        late, first = life.step(initial, 3, action, repair)
        offer = life.quote(late, 4)[1]
        plan = centered_scores(offer, model, plans[model]).argmax(1)
        tapes[model] = follow(late, first, plan)
        if model == 'CHECK':
            learned = (late, first, plan)
    early_plan = affordable_plan(saved['balance'], QUICK)
    for name, setup in (('CHECK', learned), ('QUICK', (saved, saved_trace, early_plan))):
        active = setup[-1] == QUICK
        rounds, trace = tapes[name]
        cut, trace_cut = tapes[f'{name}_CUT'] = follow(*setup, cut=active)
        rescued, _ = tapes[f'{name}_RESCUE'] = follow(*setup, cut=active, rescue=trace['first_read'])
        if (not base.same(trace, trace_cut, ('bank_at_booking', 'plan', 'probe_measured', 'probe_adc', 'units'))
                or not np.allclose(rounds['pre_data'][:, 0], cut['pre_data'][:, 0], rtol=0., atol=1e-8)):
            raise ValueError('Probe receipt diversion changed the probe, price, or incoming first-order data')
        stable = ('actions', 'registered', 'routed', 'actual', 'utility', 'balance', 'next_balance')
        if not base.same(rounds, rescued, stable):
            raise ValueError(f'{name} did not recover the continuing result when only its readout was restored')
        if np.any((rounds['routed'][:, 0] != cut['routed'][:, 0]) & ~active):
            raise ValueError('The isolated receipt changed a route outside its actual purchase')

    quick, early = tapes['QUICK']
    late, delayed = tapes['DELAY']
    keys = ('probe_pulse', 'probe_adc', 'probe_measured', 'bank_at_booking')
    if not base.same(early, delayed, keys) or not np.array_equal(early['units'][available], delayed['units'][available]):
        raise ValueError('The delay comparison changed its paid acquisition or two-unit cost')
    if not np.array_equal(early['units'][available], tapes['PROTECT'][1]['units'][available]):
        raise ValueError('The direct-protection control spent a different number of units')
    return tapes


def assess(tapes):
    table = {}
    for name, (trace, ledger) in tapes.items():
        funded = ledger['bank_at_booking'] == world.base.CAPACITY
        booked = ledger['plan'] == QUICK
        table[name] = {'check': float((trace['check'].sum(1) + ledger['first_check']).mean() / 4.),
                       'error': float(trace['registered'][:, -1].mean()), 'payoff': float((trace['utility'].sum(1) + ledger['first_reward']).mean() / 4.),
                       'funded': float(funded.mean()), 'reserve': float((ledger['first_action'] == base.SAVE).mean()),
                       'quick': float(booked[funded].mean()) if funded.any() else 0.}
    early, receipt = tapes['QUICK']
    later, _ = tapes['DELAY']
    eligible = receipt['bank_at_booking'] == world.base.CAPACITY
    reversal = early['fast'][:, 0] != later['fast'][:, 1]
    quicker = early['routed'][:, 0] == early['fast'][:, 0]
    slower = later['routed'][:, 1] == later['fast'][:, 1]
    effect = quicker.astype(float) - slower
    regular = eligible & ~reversal
    unstable = eligible & reversal
    reversal_gain = float(effect[unstable].mean()) if unstable.any() else 0.
    stable_gain = float(effect[regular].mean()) if regular.any() else 0.
    phase5_error = float(later['registered'][eligible, 1].mean() - early['registered'][eligible, 1].mean()) if eligible.any() else 0.
    paths = {}
    for name in ('QUICK', 'CHECK'):
        own, book = tapes[name]
        cut, _ = tapes[f'{name}_CUT']
        active = book['plan'] == QUICK
        paths[name] = {'paid': int(active.sum()), 'routes': int((own['routed'][:, 0] != cut['routed'][:, 0]).sum()),
                       'errors': int((own['registered'][:, 0] != cut['registered'][:, 0]).any(1).sum()),
                       'answers': int((own['actions'][:, 0] != cut['actions'][:, 0]).any(1).sum()),
                       'late_error': int((own['registered'][:, -1] != cut['registered'][:, -1]).any(1).sum())}
    earned = table['CHECK']['funded'] - table['ORDINARY']['funded']
    learned, forced = paths['CHECK'], paths['QUICK']
    best_check = min(table[k]['check'] for k in (*FIXED, 'CURRENT'))
    best_error = min(table[k]['error'] for k in (*FIXED, 'CURRENT'))
    check_gain, error_gain = best_check - table['CHECK']['check'], best_error - table['CHECK']['error']

    def causally_useful(path):
        width = path['paid']
        return width >= 25 and path['routes'] >= .10 * width and path['errors'] >= .02 * width

    return {'arms': table, 'paths': paths, 'changed_gain': reversal_gain, 'stable_gain': stable_gain,
            'phase5_gain': phase5_error, 'paired_double': int(eligible.sum()), 'reversed': int(unstable.sum()),
            'earned': earned, 'check_gain': check_gain, 'error_gain': error_gain,
            'timeliness': int(unstable.sum()) >= 25 and reversal_gain >= .10 and stable_gain >= -.05,
            'forced': causally_useful(forced), 'reserves': round(earned, 12) >= .08,
            'learned': table['CHECK']['quick'] >= .10 and causally_useful(learned),
            'continuity': round(check_gain, 12) >= .01 and round(error_gain, 12) >= .01}


def job(bundle, upstream, inherited, witness, behavior_spec, repair_spec, previous, directory=None):
    args, lineage, variance, threshold, prior = relay.prepared(bundle, upstream, inherited)
    seed = args[0]
    if any(p['lineage'] != lineage or p['seed'] != seed for p in (witness, behavior_spec, repair_spec, previous)):
        raise ValueError('A bank or a repair estimate came from another carrier')
    monitor, _ = chain.closure.weights_of(witness)
    behavior = chain.weights_of(behavior_spec)
    repair, initial = base.history.parent.models(repair_spec)
    original = initial['LEARNED']
    incumbent = parent.inherited_fit(previous)

    def ordinary(life, carrier, phase):
        return base.decide(life.quote(carrier, phase)[1], phase, 'CHECK', incumbent)

    params = (variance, threshold, prior, monitor, behavior)
    plans, first, contrast = learn_plans(samples(args, False, range(5550, 5555), *params), original, repair, ordinary)
    reserve, second, later = learn_reserve(samples(args, False, range(5560, 5565), *params), original, repair, ordinary, plans)
    arrays = {f'{phase}_{key}': value for phase, tape in (('plan', first), ('reserve', second), ('plan_y', contrast), ('reserve_y', later))
              for key, value in tape.items()}
    arrays.update({f'{phase}_fit_{name}_{key}': value for phase, collection in (('plan', plans), ('reserve', reserve))
                   for name, fit in collection.items() for key, value in fit.items()})
    row = {'seed': seed, 'lineage': lineage, 'result': {}}
    for law, shifted in relay.LAWS:
        records = [execute(life, original, repair, ordinary, plans, reserve)
                   for life in samples(args, shifted, range(5570, 5575), *params)]
        arms = {name: tuple(relay.live.early.concatenate([record[name][i] for record in records]) for i in range(2)) for name in ARMS}
        row['result'][law] = assess(arms)
        arrays.update({f'{law}_{arm}_{i}_{k}': value for arm, pair in arms.items() for i, tape in enumerate(pair) for k, value in tape.items()})
    if directory is not None:
        row['archive'] = FILES.save_file(directory, seed, 'prompt_rebuild', arrays)
        print(f'{seed}: compound two-unit purchase and delayed work-matched controls complete', flush=True)
    return row, arrays


def report(rows):
    lines = ['# P7ac prompt repair and rebuilding', '', f'Audited {len(rows)} substrates.', '']
    for law, _ in relay.LAWS:
        data = [row['result'][law] for row in rows]
        lines += [f'## {law}', '', *(f'{key} {sum(row[key] for row in data)}/{len(data)}.'
                                     for key in ('timeliness', 'forced', 'reserves', 'learned', 'continuity')), '',
                  '| Policy | Full bank before offer | Deferral | Quick buys if funded | Check gap | Final error | Net tokens |',
                  '| --- | ---: | ---: | ---: | ---: | ---: | ---: |']
        for name in (*FIXED, *MODELS):
            values = [f'{median(r["arms"][name][k] for r in data):.6f}' for k in ('funded', 'reserve', 'quick', 'check', 'error', 'payoff')]
            lines.append(f'| {name} | ' + ' | '.join(values) + ' |')
        lines += ['', '| Receipt transfer | Paid quick buys | Changed routes | Same-round errors | Changed answers | Final error patterns |',
                  '| --- | ---: | ---: | ---: | ---: | ---: |']
        for name in ('QUICK', 'CHECK'):
            values = [str(sum(r['paths'][name][k] for r in data)) for k in ('paid', 'routes', 'errors', 'answers', 'late_error')]
            lines.append(f'| {name} | ' + ' | '.join(values) + ' |')
        lines += ['', f'Two-unit opportunities after scheduled deferral {sum(r["paired_double"] for r in data)}.',
                  f'Hidden reversals between purchases {sum(r["reversed"] for r in data)}.', '',
                  *(f'{key} {median(r[key] for r in data):+.6f}.' for key in ('changed_gain', 'stable_gain', 'phase5_gain', 'earned', 'check_gain', 'error_gain')), '']
    return '\n'.join(lines)


if __name__ == '__main__':
    run('run_p7ac_prompt_repair_rebuild', OUT, SOURCES, parent.inputs, job, report, FILES.read_file, __doc__)
