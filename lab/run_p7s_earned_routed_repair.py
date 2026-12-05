"""Couple real world earnings to a physical map of the repair apparatus."""

import json
from pathlib import Path
from statistics import median

import numpy as np

import live_earned_routed_repair as repair
import run_p7q_earned_map_support as funding
import run_p7r_routed_state_repair as routed
from tools.engineering_run import run


relay, chain, FILES = routed.relay, routed.chain, routed.FILES
OUT = Path('p7s_earned_routed_repair/discovery')
SOURCES = ('../docs/P7S_EARNED_ROUTED_REPAIR_PROTOCOL.md', 'run_p7s_earned_routed_repair.py',
           'live_earned_routed_repair.py', str(routed.OUT / 'raw.json'), *funding.SOURCES, *routed.SOURCES)


def inputs():
    records = json.loads((routed.OUT / 'raw.json').read_text(encoding='utf-8'))['runs']
    index = {row['seed']: row for row in records}
    return [(*args, index[args[1]['seed']]) for args in chain.inputs()]


def models(item):
    result = FILES.read_file(item['archive'])
    prefixes = ('fit_repair_LEARNED_', 'fit_map_LEARNED_')
    return tuple({k.removeprefix(prefix): val for k, val in result.items() if k.startswith(prefix)} for prefix in prefixes)


def samples(args, shifted, offsets, variance, threshold, prior, monitor, behavior):
    axes = repair.geometry(args)
    for initial in chain.study.sample(args, shifted, offsets, variance, threshold, prior):
        yield repair.ResourceRepair(initial, axes, args[0], int(initial.tape['offset'][0]), shifted, monitor, behavior)


def assess(arms):
    result = funding.assess(arms)

    def checked(main, cut):
        a, b = arms[main], arms[cut]
        use = a['map_work'][:, 1]
        switched = a['address'][:, 1] != b['address'][:, 1]
        if np.any(switched & ~use):
            raise ValueError('An unpowered or directly protected life changed its mapped repair')
        error = (a['error'][:, 1] != b['error'][:, 1]).any(1)
        answer = (a['actions'][:, 1] != b['actions'][:, 1]).any(1)
        updated = (np.abs(a['renewed'][:, 1] - b['renewed'][:, 1]) > 1e-7).any(1)
        return {'terminal': float(error[use].mean()) if use.any() else 0., 'answer': float(answer[use].mean()) if use.any() else 0.,
                'data': float(updated[use].mean()) if use.any() else 0., 'n': int(use.sum()),
                'late_writes': int(switched.sum()), 'late_answer_changes': int(answer.sum())}

    result['forced_repair'] = checked('MAP', 'FORCED_CUT')
    result['learned_repair'] = checked('LEARNED', 'CUT')
    result['support_gate'] &= result['forced_repair']['terminal'] >= .01
    return result


def job(bundle, upstream, inherited, witness, behavior_spec, repair_spec, directory=None):
    args, lineage, variance, threshold, prior = relay.prepared(bundle, upstream, inherited)
    seed = args[0]
    if any(p['seed'] != seed or p['lineage'] != lineage for p in (witness, behavior_spec, repair_spec)):
        raise ValueError('A controller or repair fit targeted a different carrier')
    monitor, _ = chain.closure.weights_of(witness)
    behavior = chain.weights_of(behavior_spec)
    correction, selector = models(repair_spec)
    arguments = (variance, threshold, prior, monitor, behavior)
    allocation, development = funding.fit(samples(args, False, range(5360, 5366), *arguments), correction, selector)
    arrays = {f'dev_{k}': v for k, v in development.items()} | {f'fit_{k}': v for k, v in allocation.items()}
    result = {'seed': seed, 'lineage': lineage, 'result': {}}
    for law, shifted in relay.LAWS:
        trials = [funding.execute(episode, correction, selector, allocation)
                  for episode in samples(args, shifted, range(5370, 5376), *arguments)]
        arms = {k: relay.live.early.concatenate([trial[k] for trial in trials]) for k in funding.ARMS}
        result['result'][law] = assess(arms)
        arrays.update({f'{law}_{k}_{f}': val for k, tape in arms.items() for f, val in tape.items()})
    if directory is not None:
        result['archive'] = FILES.save_file(directory, seed, 'earned_repair', arrays)
        print(f'{seed}: world-earned maintenance topology and resulting physical repairs complete', flush=True)
    return result, arrays


def report(rows):
    lines = ['# P7s earned routed repair', '', f'Audited {len(rows)} substrates.', '']
    for law, _ in relay.LAWS:
        values = [item['result'][law] for item in rows]
        lines += [f'## {law}', '', *(f'{k} {sum(v[k] for v in values)}/{len(rows)}.' for k in
                                     ('support_gate', 'learned_gate', 'value_gate')), '',
                  '| Arm | Net tokens | Final powered | Of funded, map | Terminal error | Map voltage |',
                  '| --- | ---: | ---: | ---: | ---: | ---: |']
        for k in funding.ARMS:
            fields = ('utility', 'funded', 'map_use', 'last_error', 'voltage')
            cells = [f'{median(v["arms"][k][f] for v in values):.6f}' for f in fields]
            lines.append(f'| {k} | ' + ' | '.join(cells) + ' |')
        lines += ['', '| Contrast | Paid map lives | Route switch | Choice switch | State change | Error change | Either answer changes | Intact net advantage |',
                  '| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |']
        for k in ('forced', 'learned'):
            physical = f'{k}_repair'
            cells = [f'{median(v[k][f] for v in values):+.6f}' for f in ('route', 'decision')]
            cells += [f'{median(v[physical][f] for v in values):+.6f}' for f in ('data', 'terminal', 'answer')]
            cells.append(f'{median(v[k]["gain"] for v in values):+.6f}')
            lines.append(f'| {k} | {sum(v[k]["n"] for v in values)} | ' + ' | '.join(cells) + ' |')
        lines += ['', f'Comparative gain {median(v["comparative"] for v in values):+.6f}.', '']
    return '\n'.join(lines)


if __name__ == '__main__':
    run('run_p7s_earned_routed_repair', OUT, SOURCES, inputs, job, report, FILES.read_file, __doc__)
