"""Test an acquired arrangement of a continuing maintenance process at matched energy."""

from pathlib import Path
from statistics import median

import numpy as np

import live_maintenance_map as mapped
from run_p6w_contextual_witness_correction import predict
from tools.engineering_run import run


chain, policy = mapped.chain, mapped.policy
relay = chain.relay
FILES = relay.ledger.online.scheduled.live.live.continued
OUT = Path('p7p_persistent_maintenance_map/discovery')
SOURCES = ('../docs/P7P_PERSISTENT_MAINTENANCE_MAP_PROTOCOL.md', 'run_p7p_persistent_maintenance_map.py',
           'live_maintenance_map.py', 'tools/engineering_run.py', *chain.SOURCES)
ARMS = mapped.ARMS
KEEP = ('choice', 'routed', 'physical', 'signal', 'extra', 'underlying', 'posterior', 'risk', 'first_adc', 'damage_error',
        'terminal_error', 'utility', 'paid', 'touched', 'input_projection', 'target', 'thresholds', 'port', 'protected',
        'checked', 'reads', 'actions', 'earned', 'renewed', 'process_pulses')


def selector_inputs(data, view):
    margin = (data['content'] - data['thresholds']).clip(-2., 2.)
    fields = [margin, np.abs(margin), data['priority'], data['threat']]
    if view != 'MARGIN':
        value = data['gap'] if view == 'RAW' else data['risk']
        if view == 'SWAP':
            value = value[:, ::-1]
        fields.extend((value, value[:, 1] - value[:, 0]))
    return np.column_stack(fields)


def forecast(data, view, model):
    design = selector_inputs(data, view)
    return (predict(design, model).ravel() > 0.).astype(np.int8)


def samples(args, shifted, offsets, variance, threshold, correction, monitor, behavior):
    axes = mapped.map_axes(args)
    seed = args[0]
    for trial in chain.study.sample(args, shifted, offsets, variance, threshold, correction):
        yield mapped.Life(trial, axes, seed, int(trial.tape['offset'][0]), shifted, monitor, behavior)


def fixed(episode, correction):
    return {k: episode.run(np.full(episode.initial.size, index, dtype=np.int8), correction, k)
            for index, k in enumerate(('BODY', 'WORLD'))}


def take(tape, field):
    if field == 'extra':
        return tape[field].ravel()
    return np.take_along_axis(tape[field], tape['routed'][:, :, None], axis=2).ravel()


def fit_auxiliary(lives):
    data = {k: [] for k in ('underlying', 'extra', 'risk', 'damage_error')}
    for episode in lives:
        for tape in fixed(episode, None).values():
            for k, pieces in data.items():
                pieces.append(take(tape, k))
    values = {k: np.concatenate(bits) for k, bits in data.items()}
    features = mapped.augmented_features(values['underlying'], values['extra'])
    trained = policy.logistic.fit(features, values['risk'], values['damage_error'], np.ones(len(features)))
    return trained, values


def fit_selector(lives, correction):
    probes, differences = [], []
    for episode in lives:
        options = fixed(episode, correction)
        probes.append(episode.probe)
        differences.append((options['WORLD']['utility'] - options['BODY']['utility']).mean(1))
    data = relay.live.early.concatenate(probes)
    gain = np.concatenate(differences)
    fitted = {k: chain.study.ridge(selector_inputs(data, k), gain[:, None]) for k in ('LEARNED', 'RAW', 'MARGIN')}
    return fitted, data | {'gain': gain}


def run_episode(episode, correction, fitted):
    learned = forecast(episode.probe, 'LEARNED', fitted['LEARNED'])
    options = fixed(episode, correction)

    def reactive(data):
        return forecast(data, 'LEARNED', fitted['LEARNED'])

    modes = {'LEARNED': learned, 'RAW': forecast(episode.probe, 'RAW', fitted['RAW']),
             'MARGIN': forecast(episode.probe, 'MARGIN', fitted['MARGIN']),
             'SWAP': forecast(episode.probe, 'SWAP', fitted['LEARNED']), 'CLAMP': learned, 'RESCUE': learned, 'REACTIVE': learned}
    for k, address in modes.items():
        options[k] = episode.run(address, correction, k, reactive if k == 'REACTIVE' else None)
    first = options['LEARNED']
    for k, tape in options.items():
        fields = ('target', 'thresholds', 'port', 'paid', 'process_pulses')
        if not relay.live.recurrent.same(first, tape, fields):
            raise ValueError(f'{k} changed energy, experiment conditions or the number of pulses')
        for f in ('input_projection', 'first_adc', 'damaged'):
            if not np.allclose(first[f][:, 0], tape[f][:, 0], rtol=0., atol=1e-8):
                raise ValueError(f'{k} altered the incoming first-order register before its first mapped decision')
    rescued, clamped = options['RESCUE'], options['CLAMP']
    if (not np.array_equal(first['physical'], 1 - clamped['physical'])
            or not np.array_equal(rescued['physical'], clamped['physical'])
            or not relay.live.recurrent.same(first, rescued, ('routed', 'touched', 'choice', *mapped.live.OUTCOMES))
            or not relay.close(first, rescued, ('posterior', 'renewed'), 1e-8)):
        raise ValueError('Restoring the address failed to restore the actual routed processor and its effects')
    for k in ('LEARNED', 'RAW', 'MARGIN', 'SWAP', 'CLAMP', 'RESCUE'):
        active = options[k]['routed'][:, 0] == 1
        for field in ('choice', 'utility', 'protected', 'checked', 'terminal_error'):
            a, b = options['BODY'][field], options['WORLD'][field]
            mask = active.reshape((len(active),) + (1,) * (a.ndim - 1))
            if not np.array_equal(options[k][field], np.where(mask, b, a)):
                raise ValueError(f'{k} disagreed with the matched forced routing branch on {field}')
    return options


def assess(arms):
    summary = {}
    for k, tape in arms.items():
        errors = tape['terminal_error'][:, -1]
        target = take(tape, 'damage_error')
        prior, after = (take(tape, f) for f in ('risk', 'posterior'))
        brier = (np.square(target - prior) - np.square(target - after)).mean()
        summary[k] = {'utility': float(tape['utility'].mean()), 'world_map': float(tape['routed'].mean()),
                      'body_error': float(errors[:, 0].mean()), 'world_error': float(errors[:, 1].mean()), 'brier_gain': float(brier)}
    own, cut, swapped = (arms[k] for k in ('LEARNED', 'CLAMP', 'SWAP'))
    flip = float((own['routed'][:, 0] != swapped['routed'][:, 0]).mean())
    outcome = summary['LEARNED']['utility']
    swap_gain = outcome - summary['SWAP']['utility']
    comparative = outcome - max(summary[k]['utility'] for k in ('BODY', 'WORLD', 'REACTIVE'))
    decision = float(((own['protected'][:, 0] != cut['protected'][:, 0]) | (own['checked'][:, 0] != cut['checked'][:, 0])).any(1).mean())
    renewal = float((np.abs(own['renewed'][:, -1] - cut['renewed'][:, -1]) > 1e-6).any(1).mean())
    error = float((own['terminal_error'][:, -1] != cut['terminal_error'][:, -1]).any(1).mean())
    return {'arms': summary, 'flip': flip, 'swap_gain': swap_gain, 'comparative': comparative,
            'decision': decision, 'renewal': renewal, 'error': error,
            'routing_gate': flip >= .05 and round(swap_gain, 12) >= .01,
            'causal_gate': decision >= .05 and renewal >= .02 and error >= .01,
            'value_gate': round(comparative, 12) >= .01}


def job(bundle, upstream, inherited, witness, fitted, directory=None):
    args, lineage, variance, threshold, correction = relay.prepared(bundle, upstream, inherited)
    seed = args[0]
    if any(p['seed'] != seed or p['lineage'] != lineage for p in (witness, fitted)):
        raise ValueError('The inherited controller and monitor must belong to the configured carrier')
    monitor, _ = chain.closure.weights_of(witness)
    behavior = chain.weights_of(fitted)
    arguments = (variance, threshold, correction, monitor, behavior)
    auxiliary, first_fit = fit_auxiliary(samples(args, False, range(5290, 5295), *arguments))
    fitted, second_fit = fit_selector(samples(args, False, range(5295, 5300), *arguments), auxiliary)
    row = {'seed': seed, 'lineage': lineage, 'result': {}}
    arrays = {f'aux_{k}': value for k, value in auxiliary.items()}
    arrays.update({f'fit_{m}_{k}': val for m, result in fitted.items() for k, val in result.items()})
    arrays.update({f'dev_{label}_{k}': val for label, stage in (('aux', first_fit), ('selector', second_fit)) for k, val in stage.items()})
    for law, shifted in relay.LAWS:
        trials = [run_episode(episode, auxiliary, fitted) for episode in samples(args, shifted, range(5300, 5306), *arguments)]
        lanes = {k: relay.live.early.concatenate([item[k] for item in trials]) for k in ARMS}
        row['result'][law] = assess(lanes)
        arrays.update({f'{law}_{k}_{f}': tape[f] for k, tape in lanes.items() for f in KEEP})
    if directory is not None:
        row['archive'] = FILES.save_file(directory, seed, 'map', arrays)
        print(f'{seed}: persistent map, physical routing and matched terminal states complete', flush=True)
    return row, arrays


def report(rows):
    lines = ['# P7p persistent maintenance map', '', f'Audited {len(rows)} substrates.', '']
    for law, _ in relay.LAWS:
        results = [r['result'][law] for r in rows]
        lines += [f'## {law}', '', *(f'{k} {sum(r[k] for r in results)}/{len(rows)}.' for k in
                                     ('routing_gate', 'causal_gate', 'value_gate')), '',
                  '| Arm | Net tokens | World map | Terminal body error | Terminal world error | Auxiliary Brier gain |',
                  '| --- | ---: | ---: | ---: | ---: | ---: |']
        for k in ARMS:
            fields = ('utility', 'world_map', 'body_error', 'world_error', 'brier_gain')
            values = [f'{median(r["arms"][k][f] for r in results):.6f}' for f in fields]
            lines.append(f'| {k} | ' + ' | '.join(values) + ' |')
        lines += ['', *(f'{k} {median(r[k] for r in results):+.6f}.' for k in
                        ('flip', 'swap_gain', 'comparative', 'decision', 'renewal', 'error')), '']
    return '\n'.join(lines)


if __name__ == '__main__':
    run('run_p7p_persistent_maintenance_map', OUT, SOURCES, chain.inputs, job, report, FILES.read_file, __doc__)
