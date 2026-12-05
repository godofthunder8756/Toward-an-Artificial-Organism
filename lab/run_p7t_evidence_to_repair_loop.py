"""Change early self-evidence and follow its physical effect through a persistent repair map."""

import json
from pathlib import Path
from statistics import median

import numpy as np

import run_p7r_routed_state_repair as parent
from tools.engineering_run import run


relay, chain, live = parent.relay, parent.chain, parent.live
FILES = parent.FILES
OUT = Path('p7t_evidence_to_repair_loop/discovery')
SOURCES = ('../docs/P7T_EVIDENCE_TO_REPAIR_LOOP_PROTOCOL.md', 'run_p7t_evidence_to_repair_loop.py',
           str(parent.OUT / 'raw.json'), *parent.SOURCES)
ARMS = ('BODY', 'WORLD', 'INTACT', 'SWAP', 'RESCUE', 'RAW', 'MARGIN')
KEEP = ('routed', 'physical', 'paid', 'pulse', 'targets', 'command', 'repaired', 'renewed', 'terminal_error',
        'utility', 'actions', 'earned', 'reads', 'checked', 'protected', 'choice')


def inputs():
    records = json.loads((parent.OUT / 'raw.json').read_text(encoding='utf-8'))['runs']
    index = {item['seed']: item for item in records}
    return [(*data, index[data[1]['seed']]) for data in chain.inputs()]


def models(item):
    raw = FILES.read_file(item['archive'])

    def parameters(prefix):
        return {k.removeprefix(prefix): value for k, value in raw.items() if k.startswith(prefix)}

    data = {k.removeprefix('probe_'): v for k, v in parameters('train_routing_').items() if k.startswith('probe_')}
    outcome = raw['train_routing_LEARNED'][:, None]
    selector = {'LEARNED': parameters('fit_map_LEARNED_')}
    selector.update({key: chain.study.ridge(parent.mapping.selector_inputs(data, key), outcome) for key in ('RAW', 'MARGIN')})
    return parameters('fit_repair_LEARNED_'), selector


def rescue(life, swapped, intact, fitted):
    carry = life.install(swapped)
    stages = []
    for phase in (1, 2):
        carry, row = life.repair(carry, phase, 'LEARNED', fitted, override=intact)
        stages.append(row)
    return {k: np.stack([stage[k] for stage in stages], axis=1) for k in KEEP}


def execute(life, repair, selector):
    actual = {k: parent.mapping.forecast(life.probe, view, selector['LEARNED' if view == 'SWAP' else view])
              for k, view in (('INTACT', 'LEARNED'), ('SWAP', 'SWAP'), ('RAW', 'RAW'), ('MARGIN', 'MARGIN'))}
    states = parent.fixed(life, 'LEARNED', repair)
    states.update({k: life.traverse(target, 'LEARNED', repair, k) for k, target in actual.items()})
    states['RESCUE'] = rescue(life, actual['SWAP'], actual['INTACT'], repair)
    first, swapped, recovered = (states[k] for k in ('INTACT', 'SWAP', 'RESCUE'))
    equal = relay.live.recurrent.same
    if (not equal(swapped, recovered, ('physical',)) or not equal(first, recovered, ('routed', 'choice', 'terminal_error', *live.OUTCOMES))
            or not relay.close(first, recovered, ('renewed', 'repaired', 'command'), 1e-8)):
        raise ValueError('The swapped map or its route-only rescue affected an undeclared pathway')
    for k, trace in states.items():
        if not equal(first, trace, ('paid', 'pulse', 'targets')):
            raise ValueError(f'{k} changed work or the hidden scoring targets')
        use = trace['routed'][:, 0] == 1
        if not np.array_equal(use, trace['routed'][:, 1] == 1):
            raise ValueError('A configuration unexpectedly changed within its period')
        for f in ('repaired', 'renewed', 'choice', 'utility', 'terminal_error'):
            a, b = (states[name][f] for name in ('BODY', 'WORLD'))
            mask = use.reshape((len(use),) + (1,) * (a.ndim - 1))
            if not np.allclose(trace[f], np.where(mask, b, a), rtol=0., atol=1e-8):
                raise ValueError(f'{k} failed the actual fixed-route replay for {f}')
    return {k: {f: v[f] for f in KEEP} for k, v in states.items()}


def assess(arms):
    base = arms['INTACT']
    measured = {}
    for k, row in arms.items():
        changed = (base['routed'] != row['routed']).any(1)
        choice = ((base['protected'][:, 0] != row['protected'][:, 0]) | (base['checked'][:, 0] != row['checked'][:, 0])).any(1)
        error = (base['terminal_error'][:, 1] != row['terminal_error'][:, 1]).any(1)
        available = (np.abs(base['renewed'][:, 1] - row['renewed'][:, 1]) > 1e-7).any(1)
        if np.any((choice | error | available) & ~changed):
            raise ValueError('An observed effect bypassed the physically changed repair configuration')
        measured[k] = {'payoff': float(row['utility'].mean()), 'map': float(changed.mean()), 'choice': float(choice.mean()),
                       'error': float(error.mean()), 'renewed': float(available.mean()),
                       'joint': int((choice & error).sum()), 'routes': int(changed.sum())}
    gain = measured['INTACT']['payoff'] - max(measured[k]['payoff'] for k in ('SWAP', 'BODY', 'WORLD', 'RAW', 'MARGIN'))
    swapped = measured['SWAP']
    return {'arms': measured, 'opportunities': len(base['routed']), 'value': gain,
            'gate': swapped['map'] >= .05 and min(swapped['choice'], swapped['error']) >= .01,
            'value_gate': round(gain, 12) >= .01}


def job(bundle, upstream, inherited, witness, behavior_spec, repair_spec, directory=None):
    args, lineage, variance, threshold, prior = relay.prepared(bundle, upstream, inherited)
    seed = args[0]
    if any(p['seed'] != seed or p['lineage'] != lineage for p in (witness, behavior_spec, repair_spec)):
        raise ValueError('The route or repair belonged to a different carrier')
    monitor, _ = chain.closure.weights_of(witness)
    behavior = chain.weights_of(behavior_spec)
    fitted, selector = models(repair_spec)
    row = {'seed': seed, 'lineage': lineage, 'result': {}}
    arrays = {f'fit_{arm}_{k}': value for arm, weights in selector.items() for k, value in weights.items()}
    for law, shifted in relay.LAWS:
        runs = []
        first = []
        for life in parent.samples(args, shifted, range(5380, 5386), variance, threshold, prior, monitor, behavior):
            runs.append(execute(life, fitted, selector))
            observations = ('content', 'risk', 'gap', 'threat', 'priority', 'thresholds')
            first.append({key: life.probe[key] for key in observations})
        arms = {k: relay.live.early.concatenate([r[k] for r in runs]) for k in ARMS}
        row['result'][law] = assess(arms)
        arrays.update({f'{law}_EARLY_{k}': v for k, v in relay.live.early.concatenate(first).items()})
        arrays.update({f'{law}_{key}_{f}': val for key, tape in arms.items() for f, val in tape.items()})
    if directory is not None:
        row['archive'] = FILES.save_file(directory, seed, 'evidence_repair', arrays)
        print(f'{seed}: evidence substitution, matched physical repairs and route rescue complete', flush=True)
    return row, arrays


def report(rows):
    lines = ['# P7t evidence to repair loop', '', f'Audited {len(rows)} substrates.', '']
    for law, _ in relay.LAWS:
        values = [r['result'][law] for r in rows]
        lines += [f'## {law}', '', *(f'{k} {sum(v[k] for v in values)}/{len(rows)}.' for k in ('gate', 'value_gate')), '',
                  '| Arm | Net tokens | Changed map | Changed early choice | Changed terminal error | Changed terminal state | Both changes, lives |',
                  '| --- | ---: | ---: | ---: | ---: | ---: | ---: |']
        for k in ARMS:
            fields = ('payoff', 'map', 'choice', 'error', 'renewed')
            cells = [f'{median(v["arms"][k][f] for v in values):.6f}' for f in fields]
            cells += [str(sum(v['arms'][k]['joint'] for v in values))]
            lines.append(f'| {k} | ' + ' | '.join(cells) + ' |')
        lines += ['', f'Comparative gain {median(v["value"] for v in values):+.6f}.',
                  f'Opportunities {sum(v["opportunities"] for v in values)}.', '']
    return '\n'.join(lines)


if __name__ == '__main__':
    run('run_p7t_evidence_to_repair_loop', OUT, SOURCES, inputs, job, report, FILES.read_file, __doc__)
