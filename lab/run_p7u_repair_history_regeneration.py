"""Erase the live route store and rebuild it from retained, addressed repair responses."""

from pathlib import Path
from statistics import median

import numpy as np

import live_repair_history as apparatus
import run_p7t_evidence_to_repair_loop as parent
from run_p6w_contextual_witness_correction import predict
from tools.engineering_run import run


relay, chain, FILES = parent.relay, parent.chain, parent.FILES
OUT = Path('p7u_repair_history_regeneration/discovery')
SOURCES = ('../docs/P7U_REPAIR_HISTORY_REGENERATION_PROTOCOL.md', 'run_p7u_repair_history_regeneration.py',
           'live_repair_history.py', *parent.SOURCES)
ARMS = ('BODY', 'WORLD', 'CURRENT', 'HISTORY', 'DIRECT', 'SWAP', 'ERASE_HISTORY', 'RESCUE', 'UNWRITTEN')


def samples(args, shifted, offsets, variance, threshold, prior, monitor, behavior):
    axes = apparatus.geometry(args)
    for trial in chain.study.sample(args, shifted, offsets, variance, threshold, prior):
        yield apparatus.EvidenceLife(trial, axes, args[0], int(trial.tape['offset'][0]), shifted, monitor, behavior)


def inputs_for(data, use_history):
    features = parent.parent.mapping.selector_inputs(data, 'LEARNED')
    if not use_history:
        return features
    earlier = data['history']
    return np.column_stack((features, earlier, earlier[:, 1] - earlier[:, 0]))


def choose(data, name, heads):
    if name == 'DIRECT':
        return (data['history'][:, 1] > data['history'][:, 0]).astype(np.int8)
    view = name != 'CURRENT'
    return (predict(inputs_for(data, view), heads['HISTORY' if view else 'CURRENT']).ravel() > 0.).astype(np.int8)


def prepare(life, initial_fit, repair):
    observed = life.probe
    previous = parent.parent.mapping.forecast(observed, 'LEARNED', initial_fit)
    start, view, receipts = life.departure_records(previous, repair)
    return start, view, receipts


def forced(life, start, repair):
    return {k: life.traverse(start, np.full(life.initial.size, i, dtype=np.int8), repair) for i, k in enumerate(('BODY', 'WORLD'))}


def learn(collection, initial, repair):
    sections = []
    for episode in collection:
        start, observed, _ = prepare(episode, initial, repair)
        branches = forced(episode, start, repair)
        benefit = (branches['BODY']['loss'] - branches['WORLD']['loss']).mean(1)
        sections.append(observed | {'benefit': benefit})
    data = relay.live.early.concatenate(sections)
    fits = {k: chain.study.ridge(inputs_for(data, k == 'HISTORY'), data['benefit'][:, None]) for k in ('CURRENT', 'HISTORY')}
    return fits, data


def execute(life, initial, repair, fits):
    start, observed, receipts = prepare(life, initial, repair)
    cleared = life.erase_receipts(start)
    absent = life.preview(cleared)
    for key in observed.keys() - {'history'}:
        if not np.allclose(observed[key], absent[key], rtol=0., atol=1e-9):
            raise ValueError('Current-sample evidence changed with an independent receipt intervention')

    arms = forced(life, start, repair)
    own = choose(observed, 'HISTORY', fits)
    reversed_history = observed | {'history': observed['history'][:, ::-1]}
    rebuilt = {'CURRENT': choose(observed, 'CURRENT', fits), 'HISTORY': own, 'DIRECT': choose(observed, 'DIRECT', fits),
               'SWAP': choose(reversed_history, 'HISTORY', fits), 'ERASE_HISTORY': choose(absent, 'HISTORY', fits),
               'RESCUE': own, 'UNWRITTEN': own}
    for k, command in rebuilt.items():
        source = cleared if k in ('ERASE_HISTORY', 'RESCUE') else start
        arms[k] = life.traverse(source, command, repair, blank=k == 'UNWRITTEN')

    base, rescued = arms['HISTORY'], arms['RESCUE']
    equal = relay.live.recurrent.same
    if (not equal(base, rescued, ('routed', 'actions', 'registered', 'checked', 'protected', 'utility', 'paid'))
            or not relay.close(base, rescued, ('actual', 'loss', 'recovered'), 1e-8)):
        raise ValueError('Receipt-only rescue did not restore the physical trajectory')
    for key, trace in arms.items():
        if not equal(trace, base, ('paid', 'target', 'writes')):
            raise ValueError(f'{key} changed the matched energy, physical work or initial scoring target')
        if key == 'UNWRITTEN':
            continue
        switch = trace['routed'][:, 0] == 1
        for f in ('actual', 'registered', 'protected', 'checked', 'utility', 'loss'):
            a, b = (arms[k][f] for k in ('BODY', 'WORLD'))
            mask = switch.reshape((len(switch),) + (1,) * (a.ndim - 1))
            if not np.allclose(trace[f], np.where(mask, b, a), rtol=0., atol=1e-8):
                raise ValueError(f'The rebuilt route in {key} failed matched physical replay at {f}')
    metadata = observed | {'receipt_raw': receipts, 'actuator_high_side': life.fast, 'cleared_adc': absent['history']}
    return arms, metadata


def assess(arms, data):
    base = arms['HISTORY']
    stats = {}
    for k, trace in arms.items():
        changed = (base['routed'] != trace['routed']).any(1)
        early = ((base['protected'][:, 0] != trace['protected'][:, 0]) | (base['checked'][:, 0] != trace['checked'][:, 0])).any(1)
        error = (base['registered'][:, 1] != trace['registered'][:, 1]).any(1)
        if np.any((early | error) & ~changed):
            raise ValueError('The measured change bypassed the rebuilt physical route')
        stats[k] = {'loss': float(trace['loss'].mean()), 'payoff': float(trace['utility'].mean()),
                    'changed_map': float(changed.mean()), 'early': float(early.mean()), 'terminal': float(error.mean()),
                    'joint': int((early & error).sum()), 'error': float(trace['registered'][:, 1].mean()),
                    'fast_route': float((trace['routed'][:, 0] == data['actuator_high_side']).mean())}
    swapped = stats['SWAP']
    current = stats['CURRENT']['loss'] - stats['HISTORY']['loss']
    value = min(stats[k]['loss'] for k in ('BODY', 'WORLD', 'DIRECT', 'UNWRITTEN')) - stats['HISTORY']['loss']
    return {'arms': stats, 'current_gain': current, 'value_gain': value, 'lives': len(base['routed']),
            'receipt_accuracy': float((data['history'].argmax(1) == data['actuator_high_side']).mean()),
            'causal_gate': swapped['changed_map'] >= .10 and swapped['terminal'] >= .02 and swapped['early'] >= .01,
            'continuation_gate': round(current, 12) >= .001, 'value_gate': round(value, 12) >= .001}


def job(bundle, upstream, inherited, witness, behavior_spec, map_spec, directory=None):
    args, lineage, variance, threshold, prior = relay.prepared(bundle, upstream, inherited)
    seed = args[0]
    if any(p['seed'] != seed or p['lineage'] != lineage for p in (witness, behavior_spec, map_spec)):
        raise ValueError('The earlier records must use this carrier and repair circuit')
    monitor, _ = chain.closure.weights_of(witness)
    behavior = chain.weights_of(behavior_spec)
    repair, initial = parent.models(map_spec)
    arguments = (variance, threshold, prior, monitor, behavior)
    fits, train = learn(samples(args, False, range(5390, 5396), *arguments), initial['LEARNED'], repair)
    arrays = {f'train_{k}': v for k, v in train.items()}
    arrays.update({f'fit_{arm}_{k}': v for arm, fit in fits.items() for k, v in fit.items()})
    row = {'seed': seed, 'lineage': lineage, 'result': {}}
    for law, shifted in relay.LAWS:
        records = [execute(life, initial['LEARNED'], repair, fits) for life in samples(args, shifted, range(5400, 5406), *arguments)]
        arms = {k: relay.live.early.concatenate([state[k] for state, _ in records]) for k in ARMS}
        data = relay.live.early.concatenate([d for _, d in records])
        row['result'][law] = assess(arms, data)
        arrays.update({f'{law}_{arm}_{k}': v for arm, trace in arms.items() for k, v in trace.items()})
        arrays.update({f'{law}_INPUT_{k}': v for k, v in data.items()})
    if directory is not None:
        row['archive'] = FILES.save_file(directory, seed, 'regeneration', arrays)
        print(f'{seed}: actual repair receipts, erased routes and paired reconstruction verified', flush=True)
    return row, arrays


def report(rows):
    lines = ['# P7u repair-history regeneration', '', f'Audited {len(rows)} substrates.', '']
    for law, _ in relay.LAWS:
        values = [row['result'][law] for row in rows]
        lines += [f'## {law}', '', *(f'{k} {sum(r[k] for r in values)}/{len(rows)}.' for k in
                                     ('causal_gate', 'continuation_gate', 'value_gate')), '',
                  '| Arm | Reconstruction loss | Correct stronger actuator | Later error | Net tokens | Map switch | Early choice | Terminal error switch | Both, lives |',
                  '| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |']
        for k in ARMS:
            fields = ('loss', 'fast_route', 'error', 'payoff', 'changed_map', 'early', 'terminal')
            cells = [f'{median(r["arms"][k][f] for r in values):.6f}' for f in fields]
            cells.append(str(sum(r['arms'][k]['joint'] for r in values)))
            lines.append(f'| {k} | ' + ' | '.join(cells) + ' |')
        lines += ['', *(f'{k} {median(r[k] for r in values):+.6f}.' for k in ('receipt_accuracy', 'current_gain', 'value_gain')),
                  f'Paired lives {sum(r["lives"] for r in values)}.', '']
    return '\n'.join(lines)


if __name__ == '__main__':
    run('run_p7u_repair_history_regeneration', OUT, SOURCES, parent.inputs, job, report, FILES.read_file, __doc__)
