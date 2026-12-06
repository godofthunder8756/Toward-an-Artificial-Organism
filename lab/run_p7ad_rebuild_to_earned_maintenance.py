"""Trace a purchased reconstruction through actual world earnings to later maintenance."""

import json
from pathlib import Path
from statistics import median

import numpy as np

import run_p7ac_prompt_repair_rebuild as parent
from run_p6w_contextual_witness_correction import predict
from tools.engineering_run import run


base, relay, chain, FILES = parent.base, parent.relay, parent.chain, parent.FILES
OUT = Path('p7ad_rebuild_to_earned_maintenance/discovery')
SOURCES = ('../docs/P7AD_REBUILD_TO_EARNED_MAINTENANCE_PROTOCOL.md', 'run_p7ad_rebuild_to_earned_maintenance.py',
           'test_p7ad_rebuild_to_earned_maintenance.py', str(parent.OUT / 'raw.json'), *parent.SOURCES)
POLICIES = ('CHECK', 'QUICK')


def inputs():
    saved = json.loads((parent.OUT / 'raw.json').read_text(encoding='utf-8'))
    rows = {row['seed']: row for row in saved['runs']}
    return [(*episode, rows[episode[1]['seed']]) for episode in parent.parent.inputs()]


def fit_as_inherited(spec):
    tape = FILES.read_file(spec['archive'])
    names = ('center', 'scale', 'weights', 'mean')
    return {stage: {key: tape[f'{stage}_fit_CHECK_{key}'] for key in names} for stage in ('plan', 'reserve')}


def select(life, initial, ordinary, repair, inherited, name):
    if name == 'QUICK':
        action = np.full(life.initial.size, base.SAVE)
    else:
        observed = life.quote(initial, 3)[1]
        ready = predict(base.features(observed, 'CHECK'), inherited['reserve']).ravel() > 0.
        action = np.where(ready, base.SAVE, ordinary(initial, 3))
    banked, _ = life.step(initial, 3, action, repair)
    if name == 'QUICK':
        plan = parent.affordable_plan(banked['balance'], parent.QUICK)
    else:
        offer = life.quote(banked, 4)[1]
        plan = parent.centered_scores(offer, 'CHECK', inherited['plan']).argmax(1)
    return banked, plan


def evaluate_path(life, banked, plan, repair, ordinary):
    paid = plan == parent.QUICK
    live, first, present = life.window(banked, plan, repair, ordinary)
    cut, absent, diverted = life.window(banked, plan, repair, ordinary, cut=paid)
    restored, repaired, _ = life.window(banked, plan, repair, ordinary, cut=paid, rescue=present['first_read'])
    if not base.same(present, diverted, ('probe_measured', 'probe_adc', 'bank_at_booking', 'plan', 'units')):
        raise ValueError('The receipt intervention changed the actual probe or initial work')
    if not base.same(first[0], repaired[0], ('actions', 'utility', 'earned_token', 'routed', 'actual', 'registered')):
        raise ValueError('The restored receipt did not recover the actual early route and payment')
    nominal_bank, diverted_bank = live['balance'], cut['balance']
    nominal_income = first[0]['earned_token'] + first[1]['earned_token']
    diverted_income = absent[0]['earned_token'] + absent[1]['earned_token']
    if not (np.array_equal(nominal_bank[paid], nominal_income[paid])
            and np.array_equal(diverted_bank[paid], diverted_income[paid])):
        raise ValueError('The bank after an equally paid quick purchase does not match the actual world responses')
    changed_income = nominal_bank != diverted_bank
    changed_route = first[0]['routed'] != absent[0]['routed']
    if np.any(changed_income & ~changed_route):
        raise ValueError('A receipt changed accumulated earnings without changing its actual repair route')
    if np.any(changed_income & ~paid) or not np.array_equal(nominal_bank, restored['balance']):
        raise ValueError('Altered world payments escaped the receipt path or did not recover')

    def next_action(state, bank):
        source = state | {'balance': bank}
        _, result = life.step(source, 6, ordinary(source, 6), repair)
        return result

    own = next_action(live, nominal_bank)
    removed = next_action(cut, diverted_bank)
    energy_cut = next_action(live, diverted_bank)
    energy_rescue = next_action(cut, nominal_bank)
    full_rescue = next_action(restored, nominal_bank)
    keys = ('chosen', 'actions', 'registered', 'actual', 'routed', 'balance', 'next_balance')
    if not base.same(own, full_rescue, keys):
        raise ValueError('Readout-only rescue did not restore the whole continuing trajectory')
    for intact, changed in ((own, energy_cut), (removed, energy_rescue)):
        if not base.same(intact, changed, ('pre_data', 'lost', 'history')):
            raise ValueError('The energy-only intervention changed current evidence or a disturbance')
        if np.any((intact['chosen'] != changed['chosen']) & ~changed_income):
            raise ValueError('The budget-only contrast changed choices at unchanged earnings')

    outcomes = {key: result for key, result in (('LIVE', own), ('CUT', removed), ('BANK_CUT', energy_cut), ('BANK_RESCUE', energy_rescue))}
    same_purchase = {'booked': paid, 'initial_bank': present['bank_at_booking'], 'probe': present['probe_adc'],
                     'first_live_route': first[0]['routed'], 'first_cut_route': absent[0]['routed'],
                     'live_payment': np.column_stack([period['earned_token'] for period in first]),
                     'cut_payment': np.column_stack([period['earned_token'] for period in absent]),
                     'live_bank': nominal_bank, 'cut_bank': diverted_bank}
    archived = ('chosen', 'routed', 'map_voltage', 'protected', 'registered', 'actions', 'command', 'utility', 'pre_data')
    return same_purchase | {f'{key}_{field}': result[field] for key, result in outcomes.items() for field in archived}


def execute(life, original, repair, ordinary, inherited):
    first, choose = parent.first_states(life, original, repair, ordinary)
    results = {}
    for name in POLICIES:
        funded, plan = select(life, first, choose, repair, inherited, name)
        results[name] = evaluate_path(life, funded, plan, repair, choose)
    return results


def compare(trace, first, second):
    def unequal(field):
        return trace[f'{first}_{field}'] != trace[f'{second}_{field}']

    changed = unequal('chosen')
    routed = unequal('routed')
    protection = unequal('protected').any(1)
    errors = unequal('registered').any(1)
    answers = unequal('actions').any(1)
    a, b = (trace[f'{key}_chosen'] for key in (first, second))
    voltage = np.abs(trace[f'{first}_map_voltage'] - trace[f'{second}_map_voltage']) > 1e-8
    configured = ((a == base.MAP) != (b == base.MAP)) & voltage
    probed = ((a == base.PROBE) != (b == base.PROBE)) & (np.abs(trace[f'{first}_command'] - trace[f'{second}_command']) > 1e-8)
    changed_bank = trace['live_bank'] != trace['cut_bank']
    if np.any((changed | protection | errors | routed | configured | probed | answers) & ~changed_bank):
        raise ValueError('An isolated physical outcome changed without a change in available energy')
    return {key: int(value.sum()) for key, value in (('action', changed), ('route', routed), ('protect', protection),
                                                     ('error', errors), ('configuration', configured | probed),
                                                     ('answer', answers))}


def assess(results):
    table = {}
    for key, trace in results.items():
        opportunities = int(trace['booked'].sum())
        routes = trace['first_live_route'] != trace['first_cut_route']
        earnings = trace['live_bank'] != trace['cut_bank']
        a = trace['live_payment'] != trace['cut_payment']
        table[key] = {'booked': opportunities, 'early_routes': int(routes.sum()), 'paid_rounds': int(a.sum()),
                      'bank': int(earnings.sum()), 'bank_cut': compare(trace, 'LIVE', 'BANK_CUT'),
                      'bank_restore': compare(trace, 'BANK_RESCUE', 'CUT'),
                      'net_bank': int((trace['live_bank'] - trace['cut_bank']).sum())}
    def acquire(path):
        return path['booked'] >= 40 and path['bank'] >= max(3, .01 * path['booked'])

    own, forced = (table[name] for name in POLICIES)
    causal = acquire(own) and own['bank_cut']['action'] >= max(2, .20 * own['bank'])
    return {'policies': table, 'forced_funding': acquire(forced), 'learned_funding': acquire(own),
            'bank_use': causal, 'organization': causal and own['bank_cut']['configuration'] >= 2 and own['bank_cut']['error'] >= 2}


def job(bundle, upstream, inherited, witness, behavior_spec, repair_spec, earlier, recent, directory=None):
    args, lineage, variance, threshold, prior = relay.prepared(bundle, upstream, inherited)
    seed = args[0]
    if any(p['lineage'] != lineage or p['seed'] != seed for p in (witness, behavior_spec, repair_spec, earlier, recent)):
        raise ValueError('The funding measurement used unrelated controllers')
    monitor, _ = chain.closure.weights_of(witness)
    behavior = chain.weights_of(behavior_spec)
    repair, initial = base.history.parent.models(repair_spec)
    incumbent = parent.parent.inherited_fit(earlier)
    latest = fit_as_inherited(recent)

    def ordinary(life, carrier, phase):
        return base.decide(life.quote(carrier, phase)[1], phase, 'CHECK', incumbent)

    row = {'seed': seed, 'lineage': lineage, 'result': {}}
    arrays = {}
    for law, shifted in relay.LAWS:
        sequences = [execute(life, initial['LEARNED'], repair, ordinary, latest)
                     for life in parent.samples(args, shifted, range(5580, 5588), variance, threshold, prior, monitor, behavior)]
        results = {name: relay.live.early.concatenate([x[name] for x in sequences]) for name in POLICIES}
        row['result'][law] = assess(results)
        arrays.update({f'{law}_{name}_{key}': value for name, entries in results.items() for key, value in entries.items()})
    if directory is not None:
        row['archive'] = FILES.save_file(directory, seed, 'earned_maintenance', arrays)
        print(f'{seed}: actual world payments separated from retained evidence in the next maintenance round', flush=True)
    return row, arrays


def report(rows):
    lines = ['# P7ad rebuilding to earned maintenance', '', f'Audited {len(rows)} substrates.', '']
    for law, _ in relay.LAWS:
        data = [row['result'][law] for row in rows]
        lines += [f'## {law}', '', *(f'{key} {sum(row[key] for row in data)}/{len(data)}.'
                                     for key in ('forced_funding', 'learned_funding', 'bank_use', 'organization')), '',
                  '| Policy | Quick buys | Early route changes | Changed world payments | Changed later banks | Net earned units |',
                  '| --- | ---: | ---: | ---: | ---: | ---: |']
        for key in POLICIES:
            values = (sum(row['policies'][key][name] for row in data) for name in ('booked', 'early_routes', 'paid_rounds', 'bank', 'net_bank'))
            lines.append(f'| {key} | ' + ' | '.join(map(str, values)) + ' |')
        lines += ['', '| Policy | Exchange | Changed purchases | Protected register | Repair route | Configuration or diagnostic pulse | Error pattern | Answer |',
                  '| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |']
        for key in POLICIES:
            for kind in ('bank_cut', 'bank_restore'):
                names = ('action', 'protect', 'route', 'configuration', 'error', 'answer')
                values = (sum(row['policies'][key][kind][name] for row in data) for name in names)
                lines.append(f'| {key} | {kind} | ' + ' | '.join(map(str, values)) + ' |')
        for key in POLICIES:
            rate = median(p['net_bank'] / p['booked'] if p['booked'] else 0. for p in (r['policies'][key] for r in data))
            lines.append(f'\n{key} paired net earned units per booking {rate:+.6f}.')
        lines.append('')
    return '\n'.join(lines)


if __name__ == '__main__':
    run('run_p7ad_rebuild_to_earned_maintenance', OUT, SOURCES, inputs, job, report, FILES.read_file, __doc__)
