"""Learn when to sustain routing rather than directly protect a data register."""

import json
from pathlib import Path
from statistics import median

import numpy as np

import live_earned_map_support as support
import run_p7p_persistent_maintenance_map as mapping
from run_p6w_contextual_witness_correction import predict
from tools.engineering_run import run


relay, chain, live = mapping.relay, mapping.chain, support.live
FILES = mapping.FILES
OUT = Path('p7q_earned_map_support/discovery')
SOURCES = ('../docs/P7Q_EARNED_MAP_SUPPORT_PROTOCOL.md', 'run_p7q_earned_map_support.py', 'live_earned_map_support.py',
           str(mapping.OUT / 'raw.json'), *mapping.SOURCES)
ARMS = support.ARMS
KEEP = (*live.OUTCOMES, 'charge', 'map_work', 'dummy', 'active', 'data_work', 'address', 'voltage', 'readback',
        'used_address_adc', 'pre_voltage', 'outgoing', 'first_adc', 'renewed', 'initial_register', 'error', 'choice')


def inputs():
    rows = json.loads((mapping.OUT / 'raw.json').read_text(encoding='utf-8'))['runs']
    by_seed = {row['seed']: row for row in rows}
    return [(*data, by_seed[data[1]['seed']]) for data in chain.inputs()]


def inherited_models(item):
    saved = FILES.read_file(item['archive'])
    model = {k.removeprefix('aux_'): val for k, val in saved.items() if k.startswith('aux_')}
    selector = {k.removeprefix('fit_LEARNED_'): val for k, val in saved.items() if k.startswith('fit_LEARNED_')}
    return model, selector


def samples(args, shifted, offsets, variance, threshold, correction, witness, behavior):
    axes = support.mapped.map_axes(args)
    for trial in chain.study.sample(args, shifted, offsets, variance, threshold, correction):
        yield support.BudgetLife(trial, axes, args[0], int(trial.tape['offset'][0]), shifted, witness, behavior)


def design(data):
    prior = mapping.selector_inputs(data, 'LEARNED')
    strength = data['strength']
    return np.column_stack((prior, strength, data['last'], strength * data['last']))


def paired(episode, prior, phase, correction):
    yes = np.ones(episode.initial.size, dtype=bool)
    return [episode.step(prior, phase, offered, correction) for offered in (yes, ~yes)]


def fit(lives, correction, selector):
    collected = []
    for episode in lives:
        intended = mapping.forecast(episode.probe, 'LEARNED', selector)
        start = episode.install(intended)
        preview = episode.quote(start, 1)
        complete = []
        for state, report in paired(episode, start, 1, correction):
            later = episode.quote(state, 2)
            last = np.column_stack([result['utility'] for _, result in paired(episode, state, 2, correction)])
            collected.append(later | {'gain': last[:, 0] - last[:, 1]})
            complete.append(report['utility'] + last.mean(1))
        collected.append(preview | {'gain': complete[0] - complete[1]})
    data = relay.live.early.concatenate(collected)
    use = data['paid'] > 0
    fitted = chain.study.ridge(design(data)[use], data['gain'][use, None])
    return fitted, data


def select(arm, data, fitted):
    shape = data['paid'].shape
    if arm in ('MAP', 'FORCED_CUT', 'FORCED_RESCUE'):
        return np.ones(shape, dtype=bool)
    if arm == 'DATA':
        return np.zeros(shape, dtype=bool)
    if arm == 'RULE':
        return data['strength'] < .20
    return predict(design(data), fitted).ravel() > 0.


def execute(episode, correction, selector, fitted):
    first = mapping.forecast(episode.probe, 'LEARNED', selector)
    initial = episode.install(first)
    tapes = {}
    for k in ARMS:
        state = initial
        periods = []
        for phase in (1, 2):
            data = episode.quote(state, phase)
            wanted = select(k, data, fitted)
            diverted = phase == 2 and k in ('CUT', 'RESCUE', 'FORCED_CUT', 'FORCED_RESCUE')
            rescued = {'RESCUE': 'LEARNED', 'FORCED_RESCUE': 'MAP'}.get(k)
            restore = tapes[rescued]['readback'][:, 1] if diverted and rescued is not None else None
            state, result = episode.step(state, phase, wanted, correction, diverted, restore)
            periods.append(result)
        tapes[k] = {f: np.stack([item[f] for item in periods], axis=1) for f in KEEP}
    for control, cut, rescue in (('LEARNED', 'CUT', 'RESCUE'), ('MAP', 'FORCED_CUT', 'FORCED_RESCUE')):
        before, altered, restored = (tapes[k] for k in (control, cut, rescue))
        stable = ('charge', 'map_work', 'data_work', 'first_adc', 'initial_register', 'pre_voltage')
        if not np.array_equal(before['active'][:, 1], altered['dummy'][:, 1]):
            raise ValueError('The isolated test changed work rather than its destination')
        for k in stable:
            if not (np.allclose(before[k], altered[k], rtol=0., atol=1e-8) and np.allclose(before[k], restored[k], rtol=0., atol=1e-8)):
                raise ValueError(f'The map-only cut changed the earlier state, resources, or first-order access at {k}')
        for k in ('address', 'choice', *live.OUTCOMES, 'outgoing'):
            if not np.array_equal(before[k], restored[k]):
                raise ValueError(f'Paired ADC restore failed to rescue {k}')
        if not np.array_equal(altered['voltage'], restored['voltage']):
            raise ValueError('The ADC rescue restored the physical support as well')
    return tapes


def assess(tapes):
    arms = {}
    for k, tape in tapes.items():
        funded = tape['charge'][:, -1]
        arms[k] = {'utility': float(tape['utility'].mean()), 'funded': float(funded.mean()),
                   'map_use': float(tape['map_work'][funded, -1].mean()), 'last_error': float(tape['error'][:, -1].mean()),
                   'voltage': float(np.abs(tape['voltage'][:, -1]).mean())}

    def contrast(main, intervention):
        own, cut = tapes[main], tapes[intervention]
        use = own['map_work'][:, -1]
        changed = np.any((own['checked'][:, -1] != cut['checked'][:, -1]) | (own['protected'][:, -1] != cut['protected'][:, -1]), axis=1)
        if not use.any():
            return {'n': 0, 'route': 0., 'decision': 0., 'gain': 0.}
        return {'n': int(use.sum()), 'route': float((own['address'][use, -1] != cut['address'][use, -1]).mean()),
                'decision': float(changed[use].mean()), 'gain': float((own['utility'][use, -1] - cut['utility'][use, -1]).mean())}

    forced, learned = contrast('MAP', 'FORCED_CUT'), contrast('LEARNED', 'CUT')
    comparative = arms['LEARNED']['utility'] - max(arms[k]['utility'] for k in ('MAP', 'DATA', 'RULE'))
    return {'arms': arms, 'forced': forced, 'learned': learned, 'comparative': comparative,
            'value_gate': round(comparative, 12) >= .01,
            'support_gate': forced['route'] >= .03 and forced['decision'] >= .01,
            'learned_gate': (arms['LEARNED']['map_use'] >= .10 and learned['route'] >= .02 and learned['decision'] >= .01
                             and round(learned['gain'], 12) >= .01)}


def job(bundle, upstream, inherited, witness, fitted, route, directory=None):
    args, lineage, variance, threshold, prior = relay.prepared(bundle, upstream, inherited)
    seed = args[0]
    if any(item['seed'] != seed or item['lineage'] != lineage for item in (witness, fitted, route)):
        raise ValueError('An inherited fit targeted another carrier')
    monitor, _ = chain.closure.weights_of(witness)
    behavior = chain.weights_of(fitted)
    auxiliary, selector = inherited_models(route)
    arguments = (variance, threshold, prior, monitor, behavior)
    learned, development = fit(samples(args, False, range(5310, 5316), *arguments), auxiliary, selector)
    arrays = {f'dev_{k}': v for k, v in development.items()} | {f'fit_{k}': v for k, v in learned.items()}
    row = {'seed': seed, 'lineage': lineage, 'result': {}}
    for law, shifted in relay.LAWS:
        trials = [execute(episode, auxiliary, selector, learned) for episode in samples(args, shifted, range(5320, 5326), *arguments)]
        lanes = {k: relay.live.early.concatenate([t[k] for t in trials]) for k in ARMS}
        row['result'][law] = assess(lanes)
        arrays.update({f'{law}_{k}_{f}': v for k, tape in lanes.items() for f, v in tape.items()})
    if directory is not None:
        row['archive'] = FILES.save_file(directory, seed, 'map_support', arrays)
        print(f'{seed}: map versus data allocation and physical support controls complete', flush=True)
    return row, arrays


def report(rows):
    lines = ['# P7q earned map support', '', f'Audited {len(rows)} substrates.', '']
    for law, _ in relay.LAWS:
        results = [r['result'][law] for r in rows]
        lines += [f'## {law}', '', *(f'{k} {sum(r[k] for r in results)}/{len(rows)}.' for k in
                                     ('value_gate', 'support_gate', 'learned_gate')), '',
                  '| Arm | Net tokens | Last funded | Last map use if funded | Last error | Last map voltage |',
                  '| --- | ---: | ---: | ---: | ---: | ---: |']
        for k in ARMS:
            fields = ('utility', 'funded', 'map_use', 'last_error', 'voltage')
            cells = [f'{median(r["arms"][k][f] for r in results):.6f}' for f in fields]
            lines.append(f'| {k} | ' + ' | '.join(cells) + ' |')
        lines += ['', '| Contrast | Lives | Route switches | Action switches | Intact gain |',
                  '| --- | ---: | ---: | ---: | ---: |']
        for k in ('forced', 'learned'):
            cells = [f'{median(r[k][f] for r in results):+.6f}' for f in ('route', 'decision', 'gain')]
            lines.append(f'| {k} | {sum(r[k]["n"] for r in results)} | ' + ' | '.join(cells) + ' |')
        lines += ['', f'Comparative gain {median(r["comparative"] for r in results):+.6f}.', '']
    return '\n'.join(lines)


if __name__ == '__main__':
    run('run_p7q_earned_map_support', OUT, SOURCES, inputs, job, report, FILES.read_file, __doc__)
