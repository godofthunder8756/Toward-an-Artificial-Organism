"""Compare learned resource priorities with the same actual simulator and tokens."""

from pathlib import Path
from statistics import median
from unittest.mock import patch

import numpy as np

import run_p7w_earned_configuration_reconstruction as rebuild
from tools.engineering_run import run


relay, chain, FILES = rebuild.relay, rebuild.chain, rebuild.FILES
funding = rebuild.funding
OUT = Path('p7z_developmental_repair_priority/discovery')
SOURCES = ('../docs/P7Z_DEVELOPMENTAL_REPAIR_PRIORITY_PROTOCOL.md', 'run_p7z_developmental_repair_priority.py',
           str(rebuild.OUT / 'raw.json'), *rebuild.SOURCES)
MODELS = ('TASK', 'PERSIST', 'REFERENCE')
ARMS = ('MAP', 'DATA', 'RULE', *MODELS, 'CUT', 'RESCUE')


def observed_targets(trace):
    return np.column_stack((trace['utility'], -trace['loss'], -trace['error'].mean(1)))


def training(episodes, repair, original):
    rows = []
    for life in episodes:
        intended = funding.mapping.forecast(life.probe, 'LEARNED', original)
        initial = life.install(intended)
        first = life.quote(initial, 1)
        continued = []
        for state, outcome in funding.paired(life, initial, 1, repair):
            possible = np.stack([observed_targets(trace) for _, trace in funding.paired(life, state, 2, repair)])
            later = life.quote(state, 2)
            rows.append(later | {'difference': possible[0] - possible[1]})
            continued.append(observed_targets(outcome) + possible.mean(0))
        rows.append(first | {'difference': continued[0] - continued[1]})
    data = relay.live.early.concatenate(rows)
    paid = data['paid'] > 0
    features = rebuild.assessment_inputs(data)[paid]
    params = {k: chain.study.ridge(features, data['difference'][paid, i, None]) for i, k in enumerate(MODELS)}
    return params, data


def execute(episode, repair, original, weights):
    all_rows = {}
    with patch.object(funding, 'KEEP', (*funding.KEEP, 'loss')):
        for k in MODELS:
            arms = rebuild.execute(episode, repair, original, weights[k])
            all_rows[k] = arms['LEARNED']
            if k == 'TASK':
                all_rows.update({name: arms[name] for name in ('MAP', 'DATA', 'RULE')})
            if k == 'PERSIST':
                all_rows.update({name: arms[name] for name in ('CUT', 'RESCUE')})
    for k, trace in all_rows.items():
        task = all_rows['TASK']
        if (not np.array_equal(trace['charge'][:, 0], task['charge'][:, 0])
                or not np.allclose(trace['first_adc'][:, 0], task['first_adc'][:, 0], rtol=0., atol=1e-8)
                or not np.array_equal(trace['outgoing'][:, 0].astype(bool), trace['charge'][:, 1])):
            raise ValueError(f'{k} changed the initial resources or an unactuated input before the first choice')
    return all_rows


def assess(arms):
    info = {}
    for k, v in arms.items():
        funded_all = v['charge']
        funded_final = funded_all[:, 1]
        info[k] = {'world': float(v['utility'].mean()), 'physical': float(v['loss'].mean()), 'error': float(v['error'][:, 1].mean()),
                   'map': float(v['map_work'][funded_all].mean()), 'final_map': float(v['map_work'][funded_final, 1].mean()),
                   'final_funded': float(funded_final.mean())}
    measured = rebuild.contrast(arms, 'PERSIST', 'CUT')
    priority = info['PERSIST']['final_map'] - info['TASK']['final_map']
    integrity = info['TASK']['physical'] - info['PERSIST']['physical']
    truth = info['TASK']['error'] - info['PERSIST']['error']
    task_value = info['PERSIST']['world'] - info['TASK']['world']
    return {'arms': info, 'path': measured, 'priority': priority, 'integrity': integrity, 'truth': truth,
            'task_value': task_value, 'priority_gate': round(priority, 12) >= .10,
            'physical_gate': measured['address'] >= .10 and measured['terminal'] >= .02,
            'persistence_gate': round(integrity, 12) >= .001}


def job(bundle, upstream, inherited, witness, behavior_spec, repair_spec, directory=None):
    args, lineage, variance, threshold, prior = relay.prepared(bundle, upstream, inherited)
    seed = args[0]
    if any(p['seed'] != seed or p['lineage'] != lineage for p in (witness, behavior_spec, repair_spec)):
        raise ValueError('The inherited allocator observations came from a different carrier')
    monitor, _ = chain.closure.weights_of(witness)
    behavior = chain.weights_of(behavior_spec)
    repair, original = rebuild.precedent.parent.models(repair_spec)
    old = original['LEARNED']
    args_after = (variance, threshold, prior, monitor, behavior, repair)
    model, train = training(rebuild.samples(args, False, range(5500, 5506), *args_after), repair, old)
    arrays = {f'train_{k}': v for k, v in train.items()}
    arrays.update({f'fit_{arm}_{k}': value for arm, fit in model.items() for k, value in fit.items()})
    row = {'seed': seed, 'lineage': lineage, 'result': {}}
    for law, shifted in relay.LAWS:
        records = [execute(episode, repair, old, model) for episode in rebuild.samples(args, shifted, range(5510, 5516), *args_after)]
        arms = {k: relay.live.early.concatenate([x[k] for x in records]) for k in ARMS}
        row['result'][law] = assess(arms)
        arrays.update({f'{law}_{arm}_{k}': v for arm, trace in arms.items() for k, v in trace.items()})
    if directory is not None:
        row['archive'] = FILES.save_file(directory, seed, 'priority', arrays)
        print(f'{seed}: equal-work training objectives, repair choices and physical controls complete', flush=True)
    return row, arrays


def report(rows):
    lines = ['# P7z developmental repair priority', '', f'Audited {len(rows)} substrates.', '']
    for law, _ in relay.LAWS:
        values = [r['result'][law] for r in rows]
        lines += [f'## {law}', '', *(f'{k} {sum(v[k] for v in values)}/{len(values)}.' for k in
                                     ('priority_gate', 'physical_gate', 'persistence_gate')), '',
                  '| Arm | Net tokens | Reconstruction loss | Terminal error | Map purchases | Final map purchases | Final funded |',
                  '| --- | ---: | ---: | ---: | ---: | ---: | ---: |']
        for k in ARMS:
            fields = ('world', 'physical', 'error', 'map', 'final_map', 'final_funded')
            cells = [f'{median(v["arms"][k][f] for v in values):.6f}' for f in fields]
            lines.append(f'| {k} | ' + ' | '.join(cells) + ' |')
        lines += ['', *(f'{k} {median(v[k] for v in values):+.6f}.' for k in ('priority', 'integrity', 'truth', 'task_value')),
                  f'In the physical contrast, {sum(v["path"]["moved"] for v in values)} changed repair addresses, '
                  f'{sum(v["path"]["errors"] for v in values)} terminal errors, '
                  f'{sum(v["path"]["answers"] for v in values)} changed answers.', '']
    return '\n'.join(lines)


if __name__ == '__main__':
    run('run_p7z_developmental_repair_priority', OUT, SOURCES, rebuild.precedent.parent.inputs, job, report, FILES.read_file, __doc__)
