"""Use the carrier's retained response observations before changing actuator magnitude."""

import json
from pathlib import Path
from statistics import median
from unittest.mock import patch

import numpy as np

import run_p7u_repair_history_regeneration as history
from run_p6w_contextual_witness_correction import predict
from tools.engineering_run import run


relay, chain, FILES = history.relay, history.chain, history.FILES
OUT = Path('p7v_receipt_calibrated_repair/discovery')
SOURCES = ('../docs/P7V_RECEIPT_CALIBRATED_REPAIR_PROTOCOL.md', 'run_p7v_receipt_calibrated_repair.py',
           str(history.OUT / 'raw.json'), *history.SOURCES)
ARMS = ('ONE', 'CURRENT', 'HISTORY', 'SWAP', 'INVERSE')
LEVELS = np.array([0., .65, 1., 1.6, 2.6])
KEEP = ('controller', 'choice', 'nominal', 'history', 'addressed_history', 'routed', 'physical', 'loss', 'command',
        'receipt', 'response', 'registered', 'actual', 'recovered', 'checked', 'protected', 'actions', 'utility', 'paid', 'target')


def inputs():
    raw = json.loads((history.OUT / 'raw.json').read_text(encoding='utf-8'))['runs']
    by_seed = {item['seed']: item for item in raw}
    return [(*args, by_seed[args[1]['seed']]) for args in history.parent.inputs()]


def archived_route(item):
    stored = FILES.read_file(item['archive'])
    return {k.removeprefix('fit_HISTORY_'): v for k, v in stored.items() if k.startswith('fit_HISTORY_')}


def install(life, original, repair, rebuilt):
    carry, observed, _ = history.prepare(life, original, repair)
    chosen = history.choose(observed, 'HISTORY', {'HISTORY': rebuilt})
    packed = .8 * (2. * chosen - 1.)
    state = history.apparatus.mapping.pulse(carry['state'], life.contacts, 0, packed)
    return carry | {'state': state}, chosen


def observations(incoming, nominal, phase):
    return np.column_stack((incoming['observed'].clip(-1.5, 1.5), incoming['signed'], incoming['slope'], incoming['gap'],
                            incoming['signed'] * incoming['slope'], nominal, incoming['routed'], np.full(len(nominal), phase - 3)))


def actual_step(life, start, repair, phase, decide):
    parent = history.apparatus.parent
    original = parent.commands
    offered = life.preview(start)['history']
    record = {}

    def select(incoming, kind, fitted):
        if record:
            raise ValueError('One opportunity was counted as multiple actuator movements')
        nominal = original(incoming, kind, fitted)
        measured = observations(incoming, nominal, phase)
        route = incoming['routed']
        addressed = offered[np.arange(len(route)), route]
        other = offered[np.arange(len(route)), 1 - route]
        choice = decide(measured, addressed, other)
        amount = (nominal * LEVELS[choice]).clip(-.40, .40)
        record.update({'controller': measured, 'choice': choice, 'nominal': nominal, 'history': offered,
                       'addressed_history': addressed})
        return amount

    with patch.object(parent, 'commands', select):
        state, trace = life.act(start, phase, repair)
    if not record or not np.array_equal(trace['physical'], trace['routed']):
        raise ValueError('The modified command left the actual rebuilt contact')
    return state, trace | record


def alternatives(life, start, repair, phase):
    return [actual_step(life, start, repair, phase, lambda x, own, other, i=i: np.full(len(x), i)) for i in range(len(LEVELS))]


def rollout_record(records):
    trace = records[2][1]
    losses = np.column_stack([t['loss'] for _, t in records])
    return {'current': trace['controller'], 'history': trace['addressed_history'], 'gain': losses[:, 2:3] - losses}


def fit(episodes, original, repair, rebuilt):
    pool = []
    for episode in episodes:
        initial, _ = install(episode, original, repair, rebuilt)
        first = alternatives(episode, initial, repair, 3)
        pool.append(rollout_record(first))
        pool.extend(rollout_record(alternatives(episode, result[0], repair, 4)) for result in first)
    data = relay.live.early.concatenate(pool)
    basic = data['current']
    full = np.column_stack((basic, data['history']))
    return {'HISTORY': chain.study.ridge(full, data['gain']), 'CURRENT': chain.study.ridge(basic, data['gain'])}, data


def select(arm, current, addressed, alternative, models):
    if arm == 'ONE':
        return np.full(len(current), 2)
    if arm == 'INVERSE':
        gain = (addressed / .75).clip(.35, 1.45)
        return np.abs(1. / gain[:, None] - LEVELS).argmin(1)
    if arm == 'CURRENT':
        return predict(current, models['CURRENT']).argmax(1)
    history_sample = alternative if arm == 'SWAP' else addressed
    return predict(np.column_stack((current, history_sample)), models['HISTORY']).argmax(1)


def execute(life, original, repair, rebuilt, models):
    initial, address = install(life, original, repair, rebuilt)
    arms = {}
    fields = ('loss', 'actual', 'recovered', 'registered', 'protected', 'checked', 'actions', 'utility')
    first = alternatives(life, initial, repair, 3)
    for k in ARMS:
        carry, stages = initial, []
        for phase in (3, 4):
            options = first if phase == 3 else alternatives(life, carry, repair, 4)
            carry, actual = actual_step(life, carry, repair, phase, lambda x, h, s: select(k, x, h, s, models))
            selected = actual['choice']
            for f in fields:
                possible = np.stack([trace[f] for _, trace in options], axis=1)
                paired = possible[np.arange(len(selected)), selected]
                if not np.allclose(actual[f], paired, rtol=0., atol=1e-8):
                    raise ValueError(f'The acquired setting in {k} failed matched physical replay at {f}')
            if not np.array_equal(actual['routed'], address):
                raise ValueError('A pulse calibration reconfigured the matched map')
            stages.append(actual)
        arms[k] = {f: np.stack([t[f] for t in stages], axis=1) for f in KEEP}
    first_history = arms['HISTORY']
    for k, trace in arms.items():
        if not relay.live.recurrent.same(first_history, trace, ('target', 'paid', 'routed')):
            raise ValueError(f'{k} changed a matched power or route opportunity')
        for f in ('controller', 'nominal', 'history', 'addressed_history'):
            if not np.array_equal(first_history[f][:, 0], trace[f][:, 0]):
                raise ValueError(f'{k} changed the earlier, unactuated state at {f}')
    return arms, life.fast


def assess(arms, fast):
    first = arms['HISTORY']
    stronger = first['routed'][:, 0] == fast
    rows = {}
    for k, tape in arms.items():
        rows[k] = {'loss': float(tape['loss'].mean()), 'weak': float(tape['loss'][~stronger].mean()),
                   'strong': float(tape['loss'][stronger].mean()), 'reward': float(tape['utility'].mean()),
                   'error': float(tape['registered'][:, -1].mean()), 'pulse': float(np.abs(tape['command']).mean())}
    change = float((first['choice'][:, 0] != arms['SWAP']['choice'][:, 0]).mean())
    paired = float((arms['SWAP']['loss'][:, 0] - first['loss'][:, 0]).mean())
    comparative = min(rows[k]['loss'] for k in ('ONE', 'CURRENT', 'INVERSE')) - rows['HISTORY']['loss']
    return {'arms': rows, 'changed': change, 'swap_cost': paired, 'comparative': comparative,
            'causal_gate': change >= .10 and round(paired, 12) >= .0005,
            'continuation_gate': round(comparative, 12) >= .0005}


def job(bundle, upstream, inherited, witness, behavior_spec, repair_spec, history_spec, directory=None):
    args, lineage, variance, threshold, prior = relay.prepared(bundle, upstream, inherited)
    seed = args[0]
    if any(item['seed'] != seed or item['lineage'] != lineage for item in (witness, behavior_spec, repair_spec, history_spec)):
        raise ValueError('The past sensor or command models came from another carrier')
    monitor, _ = chain.closure.weights_of(witness)
    behavior = chain.weights_of(behavior_spec)
    repair, initial = history.parent.models(repair_spec)
    original, rebuilt = initial['LEARNED'], archived_route(history_spec)
    before = (variance, threshold, prior, monitor, behavior)
    models, data = fit(history.samples(args, False, range(5410, 5416), *before), original, repair, rebuilt)
    arrays = {f'train_{k}': v for k, v in data.items()}
    arrays.update({f'fit_{arm}_{k}': v for arm, head in models.items() for k, v in head.items()})
    row = {'seed': seed, 'lineage': lineage, 'result': {}}
    for law, shifted in relay.LAWS:
        records = [execute(life, original, repair, rebuilt, models) for life in history.samples(args, shifted, range(5420, 5426), *before)]
        arms = {k: relay.live.early.concatenate([trace[k] for trace, _ in records]) for k in ARMS}
        fast = np.concatenate([side for _, side in records])
        row['result'][law] = assess(arms, fast)
        arrays[f'{law}_stronger'] = fast
        arrays.update({f'{law}_{k}_{f}': v for k, tape in arms.items() for f, v in tape.items()})
    if directory is not None:
        row['archive'] = FILES.save_file(directory, seed, 'calibration', arrays)
        print(f'{seed}: actual repair amplitude and same-state response calibration complete', flush=True)
    return row, arrays


def report(rows):
    lines = ['# P7v repair response calibration', '', f'Audited {len(rows)} substrates.', '']
    for law, _ in relay.LAWS:
        values = [row['result'][law] for row in rows]
        lines += [f'## {law}', '', *(f'{k} {sum(r[k] for r in values)}/{len(rows)}.' for k in ('causal_gate', 'continuation_gate')), '',
                  '| Arm | Reconstruction loss | Weak contact | Strong contact | Mean magnitude | Final error | Task tokens |',
                  '| --- | ---: | ---: | ---: | ---: | ---: | ---: |']
        for k in ARMS:
            fields = ('loss', 'weak', 'strong', 'pulse', 'error', 'reward')
            cells = [f'{median(v["arms"][k][f] for v in values):.6f}' for f in fields]
            lines.append(f'| {k} | ' + ' | '.join(cells) + ' |')
        lines += ['', *(f'{k} {median(v[k] for v in values):+.6f}.' for k in ('changed', 'swap_cost', 'comparative')), '']
    return '\n'.join(lines)


if __name__ == '__main__':
    run('run_p7v_receipt_calibrated_repair', OUT, SOURCES, inputs, job, report, FILES.read_file, __doc__)
