"""Learn maintenance allocations through a common earned budget and live repair evidence."""

from pathlib import Path
from statistics import median

import numpy as np

import live_shared_repair_budget as world
import run_p7u_repair_history_regeneration as history
from run_p6w_contextual_witness_correction import predict
from tools.engineering_run import run


relay, chain, FILES = history.relay, history.chain, history.FILES
OUT = Path('p7aa_shared_repair_budget/discovery')
SOURCES = ('../docs/P7AA_SHARED_REPAIR_BUDGET_PROTOCOL.md', 'run_p7aa_shared_repair_budget.py',
           'live_shared_repair_budget.py', 'test_p7aa_shared_repair_budget.py', '../docs/P7Y_ACTIVE_REPAIR_DIAGNOSIS_RESULTS.md',
           '../docs/P7Z_DEVELOPMENTAL_REPAIR_PRIORITY_RESULTS.md', *history.SOURCES)
MODELS = ('CHECK', 'CURRENT', 'TASK', 'REFERENCE')
ARMS = (*MODELS, 'RULE', 'FIXED_DATA', 'CYCLE')
PHASES = world.PHASES
SAVE, PROBE, MAP, DATA = world.SAVE, world.PROBE, world.MAP, world.DATA
DISCOUNT = .85


def samples(args, shifted, offsets, variance, threshold, prior, monitor, behavior):
    axes = history.apparatus.geometry(args)
    for trial in chain.study.sample(args, shifted, offsets, variance, threshold, prior):
        offset = int(trial.tape['offset'][0])
        yield world.BudgetLife(trial, axes, args[0], offset, shifted, monitor, behavior)


def initial_state(life, original, repair):
    route = history.parent.parent.mapping.forecast(life.probe, 'LEARNED', original)
    return life.start(route, repair)


def features(offer, model):
    voltage = offer['voltage']
    bank = offer['balance']
    base = np.column_stack((history.inputs_for(offer, model != 'CURRENT'), voltage, np.abs(voltage), bank,
                            bank * np.abs(voltage), offer['gap']))
    if model == 'CURRENT':
        return base
    delta = offer['history'][:, 1] - offer['history'][:, 0]
    return np.column_stack((base, np.abs(delta), delta * np.sign(voltage), bank * np.abs(delta)))


def afford(bank, action):
    return np.where(bank > 0, action, SAVE).astype(np.int8)


def scores(offer, model, fitted):
    values = predict(features(offer, model), fitted)
    values[offer['balance'] == 0, 1:] = -np.inf
    return values


def outcome(name, trace):
    if name == 'TASK':
        return trace['utility']
    if name == 'REFERENCE':
        return -trace['registered'].mean(1)
    return -trace['check']


def develop(episodes, original, repair):
    combine = relay.live.early.concatenate
    decisions = {phase: [] for phase in PHASES}
    for life in episodes:
        start = initial_state(life, original, repair)
        seed = int(life.initial.tape['offset'][0])
        rng = np.random.default_rng(np.random.SeedSequence([seed, 86721]))
        shape = life.initial.size
        for phase in PHASES:
            _, offer = life.quote(start, phase)
            options = [life.step(start, phase, afford(offer['balance'], candidate), repair)
                       for candidate in range(len(world.ACTIONS))]
            decisions[phase].append((offer, options))
            if phase != PHASES[-1]:
                exploration = afford(offer['balance'], rng.integers(0, len(world.ACTIONS), shape))
                start, _ = life.step(start, phase, exploration, repair)

    fits, archive = {key: {} for key in MODELS}, {}
    for phase in reversed(PHASES):
        gathered = decisions[phase]
        offers = combine([offer for offer, _ in gathered])
        eligible = offers['balance'] > 0
        for key, values in offers.items():
            archive[f'{phase}_input_{key}'] = values
        for model in MODELS:
            targets = []
            for episode, (_, options) in zip(episodes, gathered, strict=True):
                branches = []
                for successor, tape in options:
                    reward = outcome(model, tape)
                    if phase != PHASES[-1]:
                        _, later = episode.quote(successor, phase + 1)
                        reward = reward + DISCOUNT * scores(later, model, fits[model][phase + 1]).max(1)
                    branches.append(reward)
                targets.append(np.column_stack(branches))
            target = np.concatenate(targets)
            fitted = chain.study.ridge(features(offers, model)[eligible], target[eligible])
            fits[model][phase] = fitted
            archive[f'{phase}_{model}_targets'] = target
            archive.update({f'{phase}_{model}_fit_{key}': value for key, value in fitted.items()})
    return fits, archive


def decide(offer, phase, name, fits):
    if name in MODELS:
        return scores(offer, name, fits[name][phase]).argmax(1).astype(np.int8)
    if name == 'FIXED_DATA':
        return afford(offer['balance'], DATA)
    if name == 'CYCLE':
        return afford(offer['balance'], PROBE if phase % 2 else MAP)
    strength = np.abs(offer['voltage'])
    disagreement = np.abs(offer['history'][:, 1] - offer['history'][:, 0])
    stable = (offer['gap'].max(1) < .30) & (offer['balance'] == 1)
    choice = np.select((strength < .17, disagreement < .24, stable), (MAP, PROBE, SAVE), default=DATA)
    return afford(offer['balance'], choice)


def collect(life, start, repair, fits, name):
    snapshots, results = [], []
    for phase in PHASES:
        _, offer = life.quote(start, phase)
        action = decide(offer, phase, name, fits)
        snapshots.append(start)
        start, outcome_row = life.step(start, phase, action, repair)
        results.append(outcome_row)
    snapshots.append(start)
    return snapshots, results


def same(rows, control, keys):
    return all(np.allclose(rows[key], control[key], rtol=0., atol=1e-8) for key in keys)


def causal_paths(life, states, rows, repair):
    paths = []
    for i, (phase, intact) in enumerate(zip(PHASES, rows, strict=True)):
        wanted = intact['chosen']
        paid_map = wanted == MAP
        _, dummy = life.step(states[i], phase, wanted, repair, divert_map=paid_map)
        if not same(intact, dummy, ('balance', 'chosen', 'pre_data')):
            raise ValueError('A map contact diversion touched its incoming resources or observations')
        map_change = intact['routed'] != dummy['routed']
        map_error = (intact['registered'] != dummy['registered']).any(1)
        if np.any(map_change & ~paid_map) or np.any(map_error & ~map_change):
            raise ValueError('The map intervention bypassed the actual repair route')
        path = {'paid_map': paid_map, 'map_route': map_change, 'map_error': map_error,
                'map_answer': (intact['actions'] != dummy['actions']).any(1)}
        if i == 0:
            empty = np.zeros_like(paid_map)
            paths.append(path | dict.fromkeys(('linked', 'receipt_route', 'receipt_error', 'receipt_answer'), empty))
            continue
        earlier = rows[i - 1]
        linked = (earlier['chosen'] == PROBE) & paid_map
        after, diverted = life.step(states[i - 1], phase - 1, earlier['chosen'], repair, divert_receipt=linked)
        if not same(earlier, diverted, ('command', 'routed', 'actual', 'registered', 'actions', 'balance', 'next_balance')):
            raise ValueError('A receipt contact diversion changed the diagnostic command, carrier or earnings')
        _, altered = life.step(after, phase, wanted, repair)
        _, rescued = life.step(after, phase, wanted, repair, restored_history=intact['history'])
        if not same(intact, altered, ('balance', 'chosen', 'pre_data')):
            raise ValueError('The receipt intervention altered the map purchase opportunity')
        if not same(intact, rescued, ('routed', 'map_voltage', 'actions', 'actual', 'registered', 'utility', 'next_balance')):
            raise ValueError('The paired readback did not restore the rebuilt route and its endpoint')
        changed = intact['routed'] != altered['routed']
        errors = (intact['registered'] != altered['registered']).any(1)
        if np.any(changed & ~linked) or np.any(errors & ~changed):
            raise ValueError('The receipt bypassed the funded probe-to-rebuild path')
        paths.append(path | {'linked': linked, 'receipt_route': changed, 'receipt_error': errors,
                             'receipt_answer': (intact['actions'] != altered['actions']).any(1)})
    return paths


def stack(rows):
    return {key: np.stack([period[key] for period in rows], axis=1) for key in rows[0]}


def execute(life, original, repair, fits):
    start = initial_state(life, original, repair)
    records = {name: collect(life, start, repair, fits, name) for name in ARMS}
    arms = {name: stack(rows) for name, (_, rows) in records.items()}
    paths = {name: stack(causal_paths(life, *records[name], repair)) for name in ('CHECK', 'CYCLE')}
    for name, tape in arms.items():
        balance = tape['balance']
        spent = tape['chosen'] != SAVE
        if (not np.array_equal(balance[:, 0], start['balance'])
                or not np.array_equal(balance[:, 1:], tape['next_balance'][:, :-1])
                or not np.array_equal(balance - spent + tape['earned_token'], tape['next_balance'] + tape['spilled'])):
            raise ValueError(f'{name} leaked energy across a decision or round')
    return arms, paths


def assess(arms, paths):
    summary = {}
    for name, tape in arms.items():
        chosen = tape['chosen']
        funded = tape['balance'] > 0
        summary[name] = {'payoff': float(tape['utility'].mean()), 'check': float(tape['check'].mean()),
                         'error': float(tape['registered'][:, -1].mean()),
                         'funded': float(funded.mean()), 'correct_route': float((tape['routed'] == tape['fast']).mean())}
        for i, action in enumerate(world.ACTIONS):
            summary[name][action] = float((chosen[funded] == i).mean())
    causal = {name: {key: int(value.sum()) for key, value in tape.items()} for name, tape in paths.items()}
    learned, fixed = causal['CHECK'], causal['CYCLE']
    check_gain = min(summary[k]['check'] for k in ('CURRENT', 'RULE', 'FIXED_DATA', 'CYCLE')) - summary['CHECK']['check']
    error_gain = summary['CURRENT']['error'] - summary['CHECK']['error']
    allocation = min(summary['CHECK'][name] for name in world.ACTIONS)

    def has_path(row):
        linked = row['linked']
        return linked >= 20 and row['receipt_route'] >= .10 * linked and row['receipt_error'] >= .02 * linked

    return {'arms': summary, 'paths': causal, 'check_gain': check_gain, 'error_gain': error_gain,
            'allocates': allocation >= .05, 'available_path': has_path(fixed), 'learned_path': has_path(learned),
            'continuity': round(check_gain, 12) >= .01 and error_gain >= .01}


def job(bundle, upstream, inherited, witness, behavior_spec, repair_spec, directory=None):
    args, lineage, variance, threshold, prior = relay.prepared(bundle, upstream, inherited)
    seed = args[0]
    if any(p['lineage'] != lineage or p['seed'] != seed for p in (witness, behavior_spec, repair_spec)):
        raise ValueError('The shared controller received unrelated inherited observations')
    monitor, _ = chain.closure.weights_of(witness)
    behavior = chain.weights_of(behavior_spec)
    repair, initial = history.parent.models(repair_spec)
    original = initial['LEARNED']
    common = (variance, threshold, prior, monitor, behavior)
    development = list(samples(args, False, range(5520, 5525), *common))
    fits, arrays = develop(development, original, repair)
    row = {'seed': seed, 'lineage': lineage, 'result': {}}
    for law, shifted in relay.LAWS:
        tracks = [execute(life, original, repair, fits) for life in samples(args, shifted, range(5530, 5535), *common)]
        arms, paths = ({name: relay.live.early.concatenate([track[i][name] for track in tracks]) for name in tracks[0][i]}
                       for i in (0, 1))
        row['result'][law] = assess(arms, paths)
        for variant, traces in (('arm', arms), ('path', paths)):
            arrays.update({f'{law}_{variant}_{name}_{key}': v for name, item in traces.items() for key, v in item.items()})
    if directory is not None:
        row['archive'] = FILES.save_file(directory, seed, 'shared_budget', arrays)
        print(f'{seed}: multi-round earned maintenance and causal repair paths complete', flush=True)
    return row, arrays


def report(rows):
    lines = ['# P7aa shared repair budget', '', f'Audited {len(rows)} substrates.', '']
    for law, _ in relay.LAWS:
        results = [row['result'][law] for row in rows]
        lines += [f'## {law}', '', *(f'{name} {sum(row[name] for row in results)}/{len(rows)}.'
                                     for name in ('available_path', 'allocates', 'learned_path', 'continuity')), '',
                  '| Policy | Payoff | Check gap | Final register error | Funded | Stronger route | Save | Probe | Map | Data |',
                  '| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |']
        fields = ('payoff', 'check', 'error', 'funded', 'correct_route', *world.ACTIONS)
        for name in ARMS:
            cells = [f'{median(row["arms"][name][key] for row in results):.6f}' for key in fields]
            lines.append(f'| {name} | ' + ' | '.join(cells) + ' |')
        lines += ['', '| Causal path | Map buys | Map route flips | Map error flips | Map answer flips | Linked buys | Receipt route flips | Receipt error flips | Receipt answer flips |',
                  '| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |']
        keys = ('paid_map', 'map_route', 'map_error', 'map_answer', 'linked', 'receipt_route', 'receipt_error', 'receipt_answer')
        for name in ('CHECK', 'CYCLE'):
            cells = [str(sum(row['paths'][name][key] for row in results)) for key in keys]
            lines.append(f'| {name} | ' + ' | '.join(cells) + ' |')
        lines += ['', *(f'{name} {median(row[name] for row in results):+.6f}.' for name in ('check_gain', 'error_gain')), '']
    return '\n'.join(lines)


if __name__ == '__main__':
    run('run_p7aa_shared_repair_budget', OUT, SOURCES, history.parent.inputs, job, report, FILES.read_file, __doc__)
