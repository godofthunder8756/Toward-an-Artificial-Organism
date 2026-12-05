"""Let the carrier choose whether to strengthen a live corrective pulse for evidence."""

from copy import copy
from pathlib import Path
from statistics import median
from unittest.mock import patch

import numpy as np

import run_p7x_recurring_receipt_revision as revision
from run_p6w_contextual_witness_correction import predict
from tools.engineering_run import run


history, apparatus, relay, chain, FILES = revision.history, revision.apparatus, revision.relay, revision.chain, revision.FILES
OUT = Path('p7y_active_repair_diagnosis/discovery')
SOURCES = ('../docs/P7Y_ACTIVE_REPAIR_DIAGNOSIS_PROTOCOL.md', 'run_p7y_active_repair_diagnosis.py', *revision.SOURCES)
ARMS = ('PLAIN', 'PROBE', 'LEARNED', 'DIVERT', 'RESCUE')


def prepare(life, repair, initial, seed, offset):
    start, data, _ = history.prepare(life, initial, repair)
    address = data['history'].argmax(1)
    signal = .8 * (2. * address - 1.)
    state = apparatus.mapping.pulse(start['state'], life.contacts, 0, signal)
    rng = np.random.default_rng(np.random.SeedSequence([seed, offset, 86531]))
    changed = rng.random(life.initial.size) < .5
    stage = copy(life)
    stage.actuator = np.where(changed[:, None], life.actuator[:, ::-1], life.actuator)
    return stage, start | {'state': state}, data, changed


def first_pulse(stage, state, repair, probe):
    core = apparatus.parent
    normal = core.commands
    recorded = {}

    def choose(data, mode, fitted):
        nominal = normal(data, mode, fitted)
        sign = np.where(nominal == 0., stage.diagnostic_sign[:, 0], np.sign(nominal))
        enlarged = sign * np.maximum(np.abs(nominal), .20)
        command = np.where(probe, enlarged, nominal)
        recorded['bill'] = .16 * np.abs(command - nominal)
        recorded['nominal'] = nominal
        return command

    with patch.object(core, 'commands', choose):
        successor, movement = stage.act(state, 3, repair)
    return successor, movement | recorded


def choose_route(offer, reference):
    return (predict(revision.features(offer, 'LIVE'), reference).ravel() > .5).astype(np.int8)


def episodes(lives, seed):
    for life in lives:
        yield life, seed, int(life.initial.tape['offset'][0])


def train_decoder(lives, initial, repair):
    examples = []
    for life, seed, offset in lives:
        stage, start, _, _ = prepare(life, repair, initial, seed, offset)
        for diagnostic in (False, True):
            pulse = np.full(life.initial.size, diagnostic)
            later, movement = first_pulse(stage, start, repair, pulse)
            _, read = revision.update(stage, later, movement, False)
            examples.append(read)
    source = relay.live.early.concatenate(examples)
    fitted = chain.study.ridge(revision.features(source, 'LIVE'), source['gain_label'][:, None].astype(float))
    return fitted, source


def finish(stage, template, repair, pulse, earlier, decoder, diverted=False, rescue=None):
    state, read = revision.update(stage, template, earlier, diverted)
    if rescue is not None:
        read = read | {'history': rescue}
    address = choose_route(read, decoder)
    outcome = revision.run_endpoint(stage, state, address, repair)
    extra = {'accuracy': address == read['gain_label'], 'diagnostic': pulse, 'bill': earlier['bill'],
             'first_command': earlier['command'], 'first_target': earlier['routed'], 'first_action': earlier['actions'],
             'first_data': earlier['recovered'], 'net': outcome['utility'] + earlier['utility'] - earlier['bill']}
    return outcome | extra, read


def fixed(stage, start, repair, decoder, diagnostic):
    pulse = np.full(stage.initial.size, diagnostic)
    later, movement = first_pulse(stage, start, repair, pulse)
    return finish(stage, later, repair, pulse, movement, decoder)[0]


def objective(trace):
    return trace['net'] + .30 * trace['accuracy']


def train_offer(lives, initial, repair, decoder):
    samples = []
    for life, seed, offset in lives:
        stage, start, observed, _ = prepare(life, repair, initial, seed, offset)
        blank = fixed(stage, start, repair, decoder, False)
        probe = fixed(stage, start, repair, decoder, True)
        samples.append(observed | {'gain': objective(probe) - objective(blank)})
    table = relay.live.early.concatenate(samples)
    head = chain.study.ridge(history.inputs_for(table, True), table['gain'][:, None])
    return head, table


def execute(life, seed, offset, initial, repair, decoder, offer):
    stage, start, observed, changed = prepare(life, repair, initial, seed, offset)
    nominal = fixed(stage, start, repair, decoder, False)
    enhanced = fixed(stage, start, repair, decoder, True)
    selected = predict(history.inputs_for(observed, True), offer).ravel() > 0.
    later, movement = first_pulse(stage, start, repair, selected)
    intact, input_read = finish(stage, later, repair, selected, movement, decoder)
    interrupted, absent = finish(stage, later, repair, selected, movement, decoder, diverted=True)
    recovered, _ = finish(stage, later, repair, selected, movement, decoder, diverted=True, rescue=input_read['history'])
    lanes = dict(zip(ARMS, (nominal, enhanced, intact, interrupted, recovered), strict=True))
    for key, tape in lanes.items():
        if not relay.live.recurrent.same(intact, tape, ('paid', 'target', 'writes', 'first_target')):
            raise ValueError(f'{key} changed the work or experiment schedule')
    for k in ('DIVERT', 'RESCUE'):
        if not relay.live.recurrent.same(intact, lanes[k], ('first_command', 'first_action', 'first_data', 'diagnostic')):
            raise ValueError('A later receipt intervention changed the physical probe it recorded')
    if not all(np.allclose(input_read[k], absent[k], rtol=0., atol=1e-9) for k in input_read.keys() - {'history'}):
        raise ValueError('The later live evidence differed before a matched receipt comparison')
    if (not relay.live.recurrent.same(intact, recovered, ('actions', 'registered', 'routed', 'net'))
            or not relay.close(intact, recovered, ('actual', 'recovered', 'loss'), 1e-8)):
        raise ValueError('Restoring the actual observation did not restore the final physical route')
    for key in ('first_command', 'bill', 'first_data', 'actions', 'registered', 'routed', 'net', 'recovered'):
        a, b = nominal[key], enhanced[key]
        mask = selected.reshape((len(selected),) + (1,) * (a.ndim - 1))
        if not np.allclose(intact[key], np.where(mask, b, a), rtol=0., atol=1e-8):
            raise ValueError(f'The learned diagnostic failed physical forced-branch replay at {key}')
    return lanes, changed


def assess(arms, changed):
    info = {}
    for k, tape in arms.items():
        info[k] = {'correct': float(tape['accuracy'][changed].mean()), 'stable': float(tape['accuracy'][~changed].mean()),
                   'physical': float(tape['loss'].mean()), 'net': float(tape['net'].mean() / 2.),
                   'objective': float(objective(tape).mean()), 'probing': float(tape['diagnostic'].mean()),
                   'cost': float(tape['bill'].mean())}
    actual, cut = (arms[k] for k in ('LEARNED', 'DIVERT'))
    use = actual['diagnostic']
    alteration = float((actual['routed'][use] != cut['routed'][use]).mean()) if use.any() else 0.
    errors = float((actual['registered'] != cut['registered']).any(1).mean())
    information = info['PROBE']['correct'] - info['PLAIN']['correct']
    value = info['LEARNED']['objective'] - max(info[k]['objective'] for k in ('PROBE', 'PLAIN'))
    return {'arms': info, 'information': information, 'alteration': alteration, 'errors': errors, 'value': value,
            'information_gate': round(information, 12) >= .05,
            'use_gate': info['LEARNED']['probing'] >= .10 and alteration >= .05,
            'value_gate': round(value, 12) >= .01}


def job(bundle, upstream, inherited, witness, behavior_spec, repair_spec, directory=None):
    args, lineage, variance, threshold, prior = relay.prepared(bundle, upstream, inherited)
    seed = args[0]
    if any(p['lineage'] != lineage or p['seed'] != seed for p in (witness, behavior_spec, repair_spec)):
        raise ValueError('The rebuilding controls came from another carrier')
    monitor, _ = chain.closure.weights_of(witness)
    behavior = chain.weights_of(behavior_spec)
    repair, initial = history.parent.models(repair_spec)
    old = initial['LEARNED']
    params = (variance, threshold, prior, monitor, behavior)

    def sample(shifted, offsets):
        return episodes(history.samples(args, shifted, offsets, *params), seed)

    decoder, first = train_decoder(sample(False, range(5470, 5476)), old, repair)
    policy, second = train_offer(sample(False, range(5480, 5486)), old, repair, decoder)
    arrays = {f'dev_{key}_{k}': v for key, data in (('decoder', first), ('offer', second)) for k, v in data.items()}
    arrays.update({f'fit_{key}_{k}': v for key, data in (('decoder', decoder), ('offer', policy)) for k, v in data.items()})
    row = {'seed': seed, 'lineage': lineage, 'result': {}}
    for law, shifted in relay.LAWS:
        results = [execute(life, seed, offset, old, repair, decoder, policy) for life, seed, offset in sample(shifted, range(5490, 5496))]
        arms = {k: relay.live.early.concatenate([trace[k] for trace, _ in results]) for k in ARMS}
        change = np.concatenate([changed for _, changed in results])
        row['result'][law] = assess(arms, change)
        arrays.update({f'{law}_{arm}_{k}': v for arm, trace in arms.items() for k, v in trace.items()})
        arrays[f'{law}_changed'] = change
    if directory is not None:
        row['archive'] = FILES.save_file(directory, seed, 'active_diagnosis', arrays)
        print(f'{seed}: optional physical diagnosis and subsequent matched route reconstruction complete', flush=True)
    return row, arrays


def report(rows):
    lines = ['# P7y active repair diagnosis', '', f'Audited {len(rows)} substrates.', '']
    for law, _ in relay.LAWS:
        values = [r['result'][law] for r in rows]
        lines += [f'## {law}', '', *(f'{k} {sum(v[k] for v in values)}/{len(values)}.' for k in
                                     ('information_gate', 'use_gate', 'value_gate')), '',
                  '| Arm | Changed, correctly routed | Stable, correctly routed | Reconstruction loss | Net tokens / round | Diagnostic use | Cost |',
                  '| --- | ---: | ---: | ---: | ---: | ---: | ---: |']
        for k in ARMS:
            fields = ('correct', 'stable', 'physical', 'net', 'probing', 'cost')
            cells = [f'{median(v["arms"][k][f] for v in values):.6f}' for f in fields]
            lines.append(f'| {k} | ' + ' | '.join(cells) + ' |')
        lines += ['', *(f'{k} {median(v[k] for v in values):+.6f}.' for k in ('information', 'alteration', 'errors', 'value')), '']
    return '\n'.join(lines)


if __name__ == '__main__':
    run('run_p7y_active_repair_diagnosis', OUT, SOURCES, history.parent.inputs, job, report, FILES.read_file, __doc__)
