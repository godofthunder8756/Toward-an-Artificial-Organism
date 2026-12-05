"""Separate an acquired allocator's use of its diagnosis from a route writer's use."""

import json
from pathlib import Path
from statistics import median

import numpy as np

import run_p7aa_shared_repair_budget as base
from tools.engineering_run import run


relay, chain, FILES = base.relay, base.chain, base.FILES
OUT = Path('p7ab_receipt_controls_allocation/discovery')
SOURCES = ('../docs/P7AB_RECEIPT_CONTROLS_ALLOCATION_PROTOCOL.md', 'run_p7ab_receipt_controls_allocation.py',
           str(base.OUT / 'raw.json'), *base.SOURCES)
POLICIES = ('CHECK', 'TASK', 'CURRENT')


def inputs():
    saved = json.loads((base.OUT / 'raw.json').read_text(encoding='utf-8'))
    rows = {row['seed']: row for row in saved['runs']}
    return [(*episode, rows[episode[1]['seed']]) for episode in base.history.parent.inputs()]


def inherited_fit(spec):
    tape = FILES.read_file(spec['archive'])
    names = ('center', 'scale', 'weights', 'mean')
    return {model: {phase: {key: tape[f'{phase}_{model}_fit_{key}'] for key in names}
                    for phase in base.PHASES} for model in POLICIES}


def intervene(life, phase, own_state, own, previous_state, previous, policy, fitted, repair):
    probe = previous['chosen'] == base.PROBE
    eligible = probe & (own['balance'] > 0)
    cut_state, prior = life.step(previous_state, phase - 1, previous['chosen'], repair, divert_receipt=eligible)
    if not base.same(previous, prior, ('actual', 'actions', 'registered', 'earned_token', 'command', 'next_balance')):
        raise ValueError('A diverted diagnosis changed its own command, physical outcome or payment')
    _, no_receipt = life.quote(cut_state, phase)
    _, live_offer = life.quote(own_state, phase)
    if not base.same(no_receipt, live_offer, tuple(k for k in live_offer if k != 'history')):
        raise ValueError('Different physical evidence leaked outside the diagnosis channels')
    chosen = own['chosen']
    without = base.decide(no_receipt, phase, policy, fitted)
    if np.any((chosen != without) & ~eligible):
        raise ValueError('A maintenance decision changed without a purchased observation')
    restored_offer = no_receipt | {'history': live_offer['history']}
    restored_purchase = base.decide(restored_offer, phase, policy, fitted)
    if not np.array_equal(chosen, restored_purchase):
        raise ValueError('Restoring the receipt to the allocator failed to recover its purchase')

    # Intervene at each consumer of the same receipt, from the same physical cut.
    _, both = life.step(cut_state, phase, without, repair)
    _, budget = life.step(cut_state, phase, without, repair, restored_history=live_offer['history'])
    _, route = life.step(cut_state, phase, chosen, repair)
    _, saved = life.step(cut_state, phase, restored_purchase, repair, restored_history=live_offer['history'])
    stable = ('chosen', 'actions', 'actual', 'registered', 'routed', 'next_balance', 'utility')
    mismatches = [key for key in stable if not base.same(own, saved, (key,))]
    # The checksum evaluates a gain-normalized noisy measurement through cosine.
    if not np.allclose(own['check'], saved['check'], rtol=0., atol=1e-6):
        mismatches.append('check')
    if mismatches:
        differences = {key: float(np.max(np.abs(own[key].astype(float) - saved[key]))) for key in mismatches}
        raise ValueError(f'Receipt readout rescue failed for {policy} in round {phase}: {differences}')

    def difference(trace):
        return {'route': own['routed'] != trace['routed'], 'choice': chosen != trace['chosen'],
                'protection': (own['protected'] != trace['protected']).any(1),
                'error_pattern': (own['registered'] != trace['registered']).any(1),
                'answer': (own['actions'] != trace['actions']).any(1),
                'error_gain': (trace['registered'].mean(1) - own['registered'].mean(1)),
                'check_gain': trace['check'] - own['check'], 'payoff': own['utility'] - trace['utility']}

    pathways = {key: difference(result) for key, result in (('budget', budget), ('route', route), ('both', both))}
    for name, endpoint in pathways.items():
        if np.any(endpoint['error_pattern'] & ~eligible):
            raise ValueError(f'{name} changed first-order data without a linked receipt')
    changes = pathways['budget']
    if any(np.any(changes[key] & ~changes['choice']) for key in ('route', 'protection', 'error_pattern', 'answer')):
        raise ValueError('A budget-only effect bypassed the changed allocation')
    if (np.any(pathways['route']['choice']) or np.any(pathways['route']['protection'])
            or np.any(pathways['route']['error_pattern'] & ~pathways['route']['route'])):
        raise ValueError('A map-only endpoint bypassed the route assignment')
    return {'funded_diagnosis': eligible, 'receipt': live_offer['history'], 'cut_receipt': no_receipt['history'],
            'choice': chosen, 'cut_choice': without, 'balance': own['balance'], 'pre_data': own['pre_data'],
            'probe_command': previous['command'], 'probe_address': previous['routed'],
            'probe_payment': previous['earned_token']} | {
                f'{name}_{key}': value for name, data in pathways.items() for key, value in data.items()}


def execute(life, original, repair, fitted):
    start = base.initial_state(life, original, repair)
    traces = {}
    for policy in POLICIES:
        states, rows = base.collect(life, start, repair, fitted, policy)
        traces[policy] = base.stack([intervene(life, phase, states[i], rows[i], states[i - 1], rows[i - 1], policy,
                                               fitted, repair) for i, phase in enumerate(base.PHASES) if i > 0])
    return traces


def assess(traces):
    report = {}
    names = ('budget', 'route', 'both')
    for policy, tape in traces.items():
        selected = tape['funded_diagnosis']
        opportunities = int(selected.sum())
        cases = ('choice', 'route', 'protection', 'error_pattern', 'answer')
        counts = {f'{prefix}_{key}': int(tape[f'{prefix}_{key}'].sum()) for prefix in names for key in cases}
        utility = {f'{prefix}_{key}': float(tape[f'{prefix}_{key}'][selected].mean()) if opportunities else 0.
                   for prefix in names for key in ('error_gain', 'check_gain', 'payoff')}
        report[policy] = {'diagnoses': opportunities} | counts | utility
    check = report['CHECK']
    n = check['diagnoses']
    if report['CURRENT']['budget_choice'] or report['CURRENT']['budget_error_pattern']:
        raise ValueError('The control without receipt inputs showed a receipt-driven budget change')
    return {'policies': report, 'allocation': n >= 30 and check['budget_choice'] >= .10 * n,
            'physical': n >= 30 and check['budget_error_pattern'] >= .02 * n and check['budget_protection'] >= .03 * n,
            'adaptive': check['budget_check_gain'] >= .01 and check['budget_error_gain'] >= .005}


def job(bundle, upstream, inherited, witness, behavior_spec, repair_spec, parent, directory=None):
    args, lineage, variance, threshold, prior = relay.prepared(bundle, upstream, inherited)
    seed = args[0]
    if any(p['lineage'] != lineage or p['seed'] != seed for p in (witness, behavior_spec, repair_spec, parent)):
        raise ValueError('The allocation intervention received a different inherited carrier')
    monitor, _ = chain.closure.weights_of(witness)
    behavior = chain.weights_of(behavior_spec)
    repair, initial = base.history.parent.models(repair_spec)
    model = inherited_fit(parent)
    row = {'seed': seed, 'lineage': lineage, 'result': {}}
    arrays = {}
    for law, shifted in relay.LAWS:
        examples = [execute(life, initial['LEARNED'], repair, model) for life in
                    base.samples(args, shifted, range(5540, 5545), variance, threshold, prior, monitor, behavior)]
        traces = {k: relay.live.early.concatenate([example[k] for example in examples]) for k in POLICIES}
        row['result'][law] = assess(traces)
        arrays.update({f'{law}_{policy}_{k}': v for policy, tape in traces.items() for k, v in tape.items()})
    if directory is not None:
        row['archive'] = FILES.save_file(directory, seed, 'allocation', arrays)
        print(f'{seed}: live receipt inputs separated at the two maintenance decisions', flush=True)
    return row, arrays


def report(rows):
    lines = ['# P7ab receipt controls allocation', '', f'Audited {len(rows)} substrates.', '']
    for law, _ in relay.LAWS:
        results = [row['result'][law] for row in rows]
        lines += [f'## {law}', '', *(f'{key} {sum(row[key] for row in results)}/{len(rows)}.'
                                     for key in ('allocation', 'physical', 'adaptive')), '',
                  '| Policy | Intervention | Eligible | Allocation changes | Route changes | Protection changes | Error changes | Answer changes | Check gain | Error gain | Payoff gain |',
                  '| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |']
        for policy in POLICIES:
            all_rows = [row['policies'][policy] for row in results]
            for name in ('budget', 'route', 'both'):
                counts = [sum(row['diagnoses'] for row in all_rows)]
                counts += [sum(row[f'{name}_{k}'] for row in all_rows) for k in ('choice', 'route', 'protection', 'error_pattern', 'answer')]
                values = [f'{median(row[f"{name}_{k}"] for row in all_rows):+.6f}' for k in ('check_gain', 'error_gain', 'payoff')]
                lines.append(f'| {policy} | {name} | ' + ' | '.join([*(str(n) for n in counts), *values]) + ' |')
        lines += ['', 'Gains are the effect of the original live observation relative to its diversion.', '']
    return '\n'.join(lines)


if __name__ == '__main__':
    run('run_p7ab_receipt_controls_allocation', OUT, SOURCES, inputs, job, report, FILES.read_file, __doc__)
