"""Test a persistent maintenance map that directs a real corrective write."""

from pathlib import Path
from statistics import median

import numpy as np

import live_routed_state_repair as hardware
import run_p7p_persistent_maintenance_map as mapping
from tools.engineering_run import run


relay, chain, live = mapping.relay, mapping.chain, hardware.live
FILES = mapping.FILES
OUT = Path('p7r_routed_state_repair/discovery')
SOURCES = ('../docs/P7R_ROUTED_STATE_REPAIR_PROTOCOL.md', 'run_p7r_routed_state_repair.py',
           'live_routed_state_repair.py', *mapping.SOURCES)
ARMS = hardware.ARMS
CONTROLS = ('BODY', 'WORLD', 'CONTENT', 'ANALYTIC', 'FRESH_ROUTE')
KEEP = (*live.OUTCOMES, 'routed', 'physical', 'prior', 'damaged_local', 'observed', 'signed', 'slope', 'gap', 'correction',
        'command', 'after_local', 'repaired', 'postwrite_adc', 'renewed', 'targets', 'terminal_error', 'paid', 'pulse', 'choice')


def samples(args, shifted, offsets, variance, threshold, prior, monitor, behavior):
    axes = mapping.mapped.map_axes(args)
    for initial in chain.study.sample(args, shifted, offsets, variance, threshold, prior):
        yield hardware.RepairLife(initial, axes, args[0], int(initial.tape['offset'][0]), shifted, monitor, behavior)


def fixed(episode, mechanism, fitted):
    return {k: episode.traverse(np.full(episode.initial.size, i, dtype=np.int8), mechanism, fitted, k)
            for i, k in enumerate(('BODY', 'WORLD'))}


def learn_repair(episodes):
    records = [tape for episode in episodes for tape in fixed(episode, 'NOOP', None).values()]
    packed = relay.live.early.concatenate(records)
    fields = ('routed', 'signed', 'slope', 'observed', 'gap', 'correction')
    data = {k: packed[k].ravel() for k in fields}
    fits = {k: chain.study.ridge(hardware.features(data, k), data['correction'][:, None]) for k in ('LEARNED', 'CONTENT')}
    return fits, data


def learn_routing(episodes, repairs):
    episodes = list(episodes)
    probes = relay.live.early.concatenate([life.probe for life in episodes])
    features = mapping.selector_inputs(probes, 'LEARNED')
    fitted, train = {}, {}
    for k in hardware.RULES:
        gains = []
        for life in episodes:
            lanes = fixed(life, k, repairs.get(k))
            gains.append((lanes['WORLD']['utility'] - lanes['BODY']['utility']).mean(1))
        train[k] = np.concatenate(gains)
        fitted[k] = chain.study.ridge(features, train[k][:, None])
    return fitted, train | {f'probe_{k}': v for k, v in probes.items()}


def execute(episode, repairs, routing):
    arms = fixed(episode, 'LEARNED', repairs['LEARNED'])

    def choose(probes):
        return mapping.forecast(probes, 'LEARNED', routing['LEARNED'])

    planned = choose(episode.probe)
    for k in ARMS[2:]:
        mechanism = k if k in hardware.RULES else 'LEARNED'
        command = mapping.forecast(episode.probe, 'LEARNED', routing[mechanism]) if mechanism != 'LEARNED' else planned
        arms[k] = episode.traverse(command, mechanism, repairs.get(mechanism), k, choose if k == 'FRESH_ROUTE' else None)
    own, cut, rescue, dummy = (arms[k] for k in ('LEARNED', 'CLAMP', 'RESCUE', 'DUMMY'))
    for k, tape in arms.items():
        if not relay.live.recurrent.same(own, tape, ('paid', 'targets', 'pulse')):
            raise ValueError(f'{k} changed energy, hidden targets or the actual repair work count')
    if (not relay.live.recurrent.same(own, rescue, ('routed', 'choice', 'terminal_error', *live.OUTCOMES))
            or not relay.close(own, rescue, ('prior', 'damaged_local', 'command', 'renewed'), 1e-8)
            or not np.array_equal(rescue['physical'], cut['physical'])
            or not np.array_equal(cut['physical'], 1 - own['physical'])):
        raise ValueError('The actual switch was not isolated or correctly rescued')
    for f in ('routed', 'prior', 'damaged_local', 'observed', 'signed', 'command'):
        if not np.array_equal(own[f][:, 0], dummy[f][:, 0]):
            raise ValueError('The matched dummy writer changed information before its first pulse')
    for k in ('LEARNED', 'CLAMP', 'RESCUE'):
        active = arms[k]['routed'][:, 0] == 1
        for field in ('choice', 'utility', 'terminal_error', 'renewed', 'repaired'):
            a, b = arms['BODY'][field], arms['WORLD'][field]
            mask = active.reshape((len(active),) + (1,) * (a.ndim - 1))
            difference = np.where(mask, b, a)
            if not np.allclose(arms[k][field], difference, rtol=0., atol=1e-8):
                raise ValueError(f'{k} failed to physically reproduce its forced repair endpoint')
    return arms


def assess(arms):
    report = {}
    for k, tape in arms.items():
        prior = tape['prior'][:, 0]
        before = tape['damaged_local'][:, 0]
        after = tape['after_local'][:, 0]
        errors = tape['terminal_error'][:, -1].mean(0)
        report[k] = {'utility': float(tape['utility'].mean()), 'world_map': float(tape['routed'].mean()),
                     'mse': float(np.square(prior - after).mean()), 'raw_mse': float(np.square(prior - before).mean()),
                     'body_error': float(errors[0]), 'world_error': float(errors[1])}
    own, cut = (arms[k] for k in ('LEARNED', 'CLAMP'))
    protected = own['protected'][:, 0] != cut['protected'][:, 0]
    checked = own['checked'][:, 0] != cut['checked'][:, 0]
    flip = float((protected | checked).any(1).mean())
    late = float((own['terminal_error'][:, -1] != cut['terminal_error'][:, -1]).any(1).mean())
    local = report['DUMMY']['mse'] - report['LEARNED']['mse']
    gain = report['LEARNED']['utility'] - max(report[k]['utility'] for k in CONTROLS)
    return {'arms': report, 'local_gain': local, 'route_effect': flip, 'late_effect': late, 'comparative': gain,
            'repair_gate': round(local, 12) >= .003, 'organization_gate': flip >= .05 and late >= .02,
            'value_gate': round(gain, 12) >= .01}


def job(bundle, upstream, inherited, witness, behavior_spec, directory=None):
    args, lineage, variance, threshold, prior = relay.prepared(bundle, upstream, inherited)
    seed = args[0]
    if any(p['seed'] != seed or p['lineage'] != lineage for p in (witness, behavior_spec)):
        raise ValueError('This carrier received foreign readout weights')
    monitor, _ = chain.closure.weights_of(witness)
    behavior = chain.weights_of(behavior_spec)
    arguments = (variance, threshold, prior, monitor, behavior)
    repair, first = learn_repair(samples(args, False, range(5330, 5336), *arguments))
    routing, second = learn_routing(samples(args, False, range(5340, 5346), *arguments), repair)
    row = {'seed': seed, 'lineage': lineage, 'result': {}}
    arrays = {f'train_{family}_{k}': val for family, values in (('repair', first), ('routing', second)) for k, val in values.items()}
    arrays.update({f'fit_{family}_{name}_{key}': val for family, model in (('repair', repair), ('map', routing))
                   for name, fitted in model.items() for key, val in fitted.items()})
    for law, shifted in relay.LAWS:
        trials = []
        private = []
        for life in samples(args, shifted, range(5350, 5356), *arguments):
            trials.append(execute(life, repair, routing))
            private.append({'prone': life.prone, 'gap': life.probe['gap'], 'risk': life.probe['risk'],
                            'row': life.initial.tape['row'], 'offset': life.initial.tape['offset']})
        arms = {k: relay.live.early.concatenate([trial[k] for trial in trials]) for k in ARMS}
        row['result'][law] = assess(arms)
        arrays.update({f'{law}_probe_{k}': v for k, v in relay.live.early.concatenate(private).items()})
        arrays.update({f'{law}_{k}_{f}': tape[f] for k, tape in arms.items() for f in KEEP})
    if directory is not None:
        row['archive'] = FILES.save_file(directory, seed, 'routed_repair', arrays)
        print(f'{seed}: coupled continuity sensor, mutable map and physical repair complete', flush=True)
    return row, arrays


def report(rows):
    lines = ['# P7r routed state repair', '', f'Audited {len(rows)} substrates.', '']
    for law, _ in relay.LAWS:
        results = [r['result'][law] for r in rows]
        lines += [f'## {law}', '', *(f'{k} {sum(r[k] for r in results)}/{len(rows)}.' for k in
                                     ('repair_gate', 'organization_gate', 'value_gate')), '',
                  '| Arm | Net tokens | World map | Pre-wear MSE | Original MSE | Terminal body error | Terminal world error |',
                  '| --- | ---: | ---: | ---: | ---: | ---: | ---: |']
        for k in ARMS:
            fields = ('utility', 'world_map', 'mse', 'raw_mse', 'body_error', 'world_error')
            values = [f'{median(r["arms"][k][f] for r in results):.6f}' for f in fields]
            lines.append(f'| {k} | ' + ' | '.join(values) + ' |')
        lines += ['', *(f'{k} {median(r[k] for r in results):+.6f}.' for k in ('local_gain', 'route_effect', 'late_effect', 'comparative')), '']
    return '\n'.join(lines)


if __name__ == '__main__':
    run('run_p7r_routed_state_repair', OUT, SOURCES, chain.inputs, job, report, FILES.read_file, __doc__)
