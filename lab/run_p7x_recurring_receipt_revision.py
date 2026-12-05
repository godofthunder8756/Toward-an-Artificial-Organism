"""Physically revise evidence after a repair and rebuild a lost map a second time."""

from copy import copy
from pathlib import Path
from statistics import median

import numpy as np

import run_p7u_repair_history_regeneration as history
from run_p6w_contextual_witness_correction import predict
from tools.engineering_run import run


relay, chain, FILES = history.relay, history.chain, history.FILES
apparatus, live = history.apparatus, history.apparatus.live
OUT = Path('p7x_recurring_receipt_revision/discovery')
SOURCES = ('../docs/P7X_RECURRING_RECEIPT_REVISION_PROTOCOL.md', 'run_p7x_recurring_receipt_revision.py',
           str(history.OUT / 'raw.json'), *history.SOURCES)
ARMS = ('BODY', 'WORLD', 'LIVE', 'DIVERT', 'RESCUE', 'PRIOR', 'DIRECT', 'CURRENT')


def begin(life, repair, route, seed, offset):
    start, evidence, _ = history.prepare(life, route, repair)
    built = evidence['history'].argmax(1)
    pulse = .8 * (2. * built - 1.)
    state = apparatus.mapping.pulse(start['state'], life.contacts, 0, pulse)
    after_loss = start | {'state': state}
    rnd = np.random.default_rng(np.random.SeedSequence([seed, offset, 86531]))
    changed = rnd.random(life.initial.size) < .5
    continued = copy(life)
    continued.actuator = np.where(changed[:, None], life.actuator[:, ::-1], life.actuator)
    next_state, movement = continued.act(after_loss, 3, repair)
    if not np.array_equal(movement['routed'], built):
        raise ValueError('The initial reconstructed route was not used before the later intervention')
    return continued, next_state, movement, changed


def update(life, prior, movement, diverted):
    original = prior['state']
    physical = live.projection(original, life.receipts).numpy()
    old = physical / life.age_gain
    gain = life.age_gain * .8
    aged = live.write(original, life.receipts, physical * .8)
    measured = live.projection(aged, life.receipts).numpy()
    address = movement['routed']
    i = np.arange(len(address))
    command = movement['command']
    weight = command**2 / (command**2 + .01)
    fresh = movement['response'] * command / (command**2 + .01)
    next_value = ((1. - weight) * old[i, address] + fresh).clip(-.6, 1.6)
    target = next_value * gain[i, address]
    # Clear the three original routing and scratch coordinates before the rebuild.
    erased = live.write(aged, life.contacts, np.zeros((len(address), 3)))
    if diverted:
        stored = apparatus.mapping.pulse(erased, life.contacts, 2, target)
    else:
        updated = measured.copy()
        updated[i, address] = target
        stored = live.write(erased, life.receipts, updated)

    base = live.projection(original, life.initial.contacts).numpy()
    after = live.projection(stored, life.initial.contacts).numpy()
    traces = live.projection(stored, life.receipts).numpy()
    if not np.allclose(base, after, rtol=0., atol=1e-9):
        raise ValueError('The later receipt pulse changed its own first-order observation')
    expected = measured[i, address] if diverted else target
    if (not np.allclose(traces[i, address], expected, rtol=0., atol=1e-9)
            or not np.allclose(traces[i, 1-address], measured[i, 1-address], rtol=0., atol=1e-9)):
        raise ValueError('The actual receipt update touched an unexpected address')
    m = live.projection(stored, life.contacts).numpy()
    if not np.allclose(m[:, 0], 0., rtol=0., atol=1e-9):
        raise ValueError('A preexisting map survived the second reconstruction test')
    ready = prior | {'state': stored}
    view = life.preflight(ready, 4)
    data = view | {'history': (traces + life.trace_adc) / gain, 'last': address,
                   'magnitude': np.abs(command), 'gain_label': (life.actuator[:, 1] > life.actuator[:, 0]).astype(np.int8)}
    return ready, data


def features(data, name):
    previous = data['last']
    magnitude = data['magnitude']
    initial = history.inputs_for(data, name != 'CURRENT')
    words = data['history'][np.arange(len(previous)), previous]
    if name == 'CURRENT':
        return np.column_stack((initial, previous, magnitude, magnitude * previous))
    return np.column_stack((initial, previous, magnitude, magnitude * previous, words, words * magnitude, words * previous))


def fit(rows, repair, original, seed):
    views = {'LIVE': [], 'PRIOR': []}
    for life, offset in rows:
        stage, current, movement, _ = begin(life, repair, original, seed, offset)
        views['LIVE'].append(update(stage, current, movement, False)[1])
        views['PRIOR'].append(update(stage, current, movement, True)[1])
    data = {k: relay.live.early.concatenate(items) for k, items in views.items()}
    fitted = {}
    for k in ('LIVE', 'PRIOR', 'CURRENT'):
        source = data['PRIOR' if k == 'PRIOR' else 'LIVE']
        fitted[k] = chain.study.ridge(features(source, k), source['gain_label'][:, None].astype(float))
    return fitted, data


def run_endpoint(life, ready, selected, repair):
    amplitude = .8 * (2. * selected - 1.)
    prepared = apparatus.mapping.pulse(ready['state'], life.contacts, 0, amplitude)
    _, result = life.act(ready | {'state': prepared}, 4, repair)
    if not np.array_equal(result['routed'], selected):
        raise ValueError('The final rebuilt address did not route the actual correction')
    return result


def execute(life, offset, seed, repair, original, fit):
    stage, state, movement, changed = begin(life, repair, original, seed, offset)
    intact, new = update(stage, state, movement, False)
    diverted, old = update(stage, state, movement, True)
    if not all(np.allclose(new[k], old[k], rtol=0., atol=1e-9) for k in new.keys() - {'history'}):
        raise ValueError('The postrepair revision touched contemporaneous control information')

    def choose(data, name):
        return (predict(features(data, name), fit[name]).ravel() > .5).astype(np.int8)

    carrier_size = life.initial.size
    own = choose(new, 'LIVE')
    announced = {'BODY': np.zeros(carrier_size, dtype=np.int8), 'WORLD': np.ones(carrier_size, dtype=np.int8),
                 'LIVE': own, 'DIVERT': choose(old, 'LIVE'), 'RESCUE': own, 'PRIOR': choose(old, 'PRIOR'),
                 'DIRECT': new['history'].argmax(1), 'CURRENT': choose(new, 'CURRENT')}
    results = {k: run_endpoint(stage, diverted if k in ('DIVERT', 'RESCUE', 'PRIOR') else intact, address, repair)
               for k, address in announced.items()}
    first, recovered = results['LIVE'], results['RESCUE']
    if (not relay.live.recurrent.same(first, recovered, ('routed', 'utility', 'paid', 'registered', 'actions'))
            or not relay.close(first, recovered, ('actual', 'recovered', 'loss'), 1e-8)):
        raise ValueError('Restoring just the revised evidence did not recover the later repair')
    for arm, result in results.items():
        if not relay.live.recurrent.same(first, result, ('paid', 'target', 'writes')):
            raise ValueError(f'{arm} got a different task, repair pulse count or power budget')
        for f in ('actual', 'recovered', 'actions', 'registered', 'utility'):
            a, b = (results[k][f] for k in ('BODY', 'WORLD'))
            compare = announced[arm].astype(bool)
            compare = compare.reshape((carrier_size,) + (1,) * (a.ndim - 1))
            if not np.allclose(result[f], np.where(compare, b, a), rtol=0., atol=1e-8):
                raise ValueError(f'The actual repaired state in {arm} failed endpoint replay at {f}')
    data = new | {'stale': old['history'], 'changed': changed, 'receipt_new': movement['receipt']}
    return results, data


def assess(arms, data):
    switched = data['changed']
    scoreboard = {}
    for k, trace in arms.items():
        correct = trace['routed'] == data['gain_label']
        scoreboard[k] = {'changed': float(correct[switched].mean()), 'stable': float(correct[~switched].mean()),
                         'loss': float(trace['loss'].mean()), 'error': float(trace['registered'].mean()),
                         'payoff': float(trace['utility'].mean())}
    left, right = (arms[k] for k in ('LIVE', 'DIVERT'))
    change = float((left['routed'][switched] != right['routed'][switched]).mean())
    error = float((left['registered'] != right['registered']).any(1).mean())
    full, prior = (scoreboard[k] for k in ('LIVE', 'PRIOR'))
    gained = full['changed'] - prior['changed']
    stability = full['stable'] - prior['stable']
    value = min(scoreboard[k]['loss'] for k in ('BODY', 'WORLD', 'CURRENT', 'DIRECT', 'PRIOR')) - full['loss']
    return {'arms': scoreboard, 'map_change': change, 'error_change': error, 'gained': gained, 'stability': stability,
            'value': value, 'update_gate': change >= .05 and error >= .01,
            'adaptation_gate': full['changed'] > .60 and round(gained, 12) >= .06 and round(stability, 12) >= -.05,
            'value_gate': round(value, 12) >= .0005}


def job(bundle, upstream, inherited, witness, behavior_spec, repair_spec, directory=None):
    args, lineage, variance, threshold, prior = relay.prepared(bundle, upstream, inherited)
    seed = args[0]
    if any(p['lineage'] != lineage or p['seed'] != seed for p in (witness, behavior_spec, repair_spec)):
        raise ValueError('The repair or observe model belonged to another carrier')
    monitor, _ = chain.closure.weights_of(witness)
    behavior = chain.weights_of(behavior_spec)
    repair, original = history.parent.models(repair_spec)
    route = original['LEARNED']
    params = (variance, threshold, prior, monitor, behavior)

    def sample(shifted, offsets):
        for life in history.samples(args, shifted, offsets, *params):
            yield life, int(life.initial.tape['offset'][0])

    learned, data = fit(sample(False, range(5450, 5456)), repair, route, seed)
    arrays = {f'train_{arm}_{key}': v for arm, vals in data.items() for key, v in vals.items()}
    arrays.update({f'fit_{arm}_{key}': v for arm, vals in learned.items() for key, v in vals.items()})
    row = {'seed': seed, 'lineage': lineage, 'result': {}}
    for law, shifted in relay.LAWS:
        records = [execute(life, offset, seed, repair, route, learned) for life, offset in sample(shifted, range(5460, 5466))]
        arms = {k: relay.live.early.concatenate([lanes[k] for lanes, _ in records]) for k in ARMS}
        data = relay.live.early.concatenate([x for _, x in records])
        row['result'][law] = assess(arms, data)
        arrays.update({f'{law}_INPUT_{k}': v for k, v in data.items()})
        arrays.update({f'{law}_{arm}_{k}': v for arm, trace in arms.items() for k, v in trace.items()})
    if directory is not None:
        row['archive'] = FILES.save_file(directory, seed, 'recurring_receipt', arrays)
        print(f'{seed}: actual repaired observation updates and repeated map reconstruction complete', flush=True)
    return row, arrays


def report(rows):
    lines = ['# P7x recurring receipt revision', '', f'Audited {len(rows)} substrates.', '']
    for law, _ in relay.LAWS:
        values = [r['result'][law] for r in rows]
        lines += [f'## {law}', '', *(f'{k} {sum(v[k] for v in values)}/{len(values)}.' for k in
                                     ('update_gate', 'adaptation_gate', 'value_gate')), '',
                  '| Arm | Correct under changed gain | Correct under stable gain | Reconstruction loss | Terminal error | Net tokens |',
                  '| --- | ---: | ---: | ---: | ---: | ---: |']
        for k in ARMS:
            fields = ('changed', 'stable', 'loss', 'error', 'payoff')
            stats = [f'{median(v["arms"][k][f] for v in values):.6f}' for f in fields]
            lines.append(f'| {k} | ' + ' | '.join(stats) + ' |')
        lines += ['', *(f'{k} {median(v[k] for v in values):+.6f}.' for k in
                        ('map_change', 'error_change', 'gained', 'stability', 'value')), '']
    return '\n'.join(lines)


if __name__ == '__main__':
    run('run_p7x_recurring_receipt_revision', OUT, SOURCES, history.parent.inputs, job, report, FILES.read_file, __doc__)
