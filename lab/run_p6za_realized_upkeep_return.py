"""Fit a repeated upkeep policy from realized feasible continuations."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
from statistics import median

import numpy as np
import torch

import run_p6z_repeated_observer_upkeep as upkeep
from tools.provenance import record
from trackc_swap.monitor_forecast import sha


OUT = Path('p6za_realized_upkeep_return/audit')
SOURCES = ('../docs/P6ZA_REALIZED_UPKEEP_RETURN_PROTOCOL.md', 'run_p6za_realized_upkeep_return.py',
           'test_p6za_realized_upkeep_return.py', str(upkeep.OUT / 'raw.json'), *upkeep.SOURCES)
CANDIDATES = ('ROLLOUT', 'PAIRED_RETURN')
CONTROLS = ('HORIZON', 'GREEDY', 'RESERVE')
USES = (*CANDIDATES, *CONTROLS, 'HINDSIGHT')


def return_targets(path, costs, future, weight):
    targets = costs * weight
    if future is not None:
        targets = targets + np.column_stack([future[path + (action,)] for action in range(4)])
    return targets


def fit_step(nodes, future, step, paired):
    training = [([], []) for _ in range(4)]
    realized = {}
    for path, node in nodes.items():
        targets = return_targets(path, node['cost'], future, upkeep.WEIGHT[step])
        realized[path] = targets
        effect = targets - targets[:, upkeep.WAIT, None] if paired else targets
        for action, (features, losses) in enumerate(training):
            keep = node['reachable'] & node['legal'][:, action]
            features.append(node['features'][keep])
            losses.append(effect[keep, action, None])
    fitted = [upkeep.prior.fit(np.concatenate(x), np.concatenate(y)) for x, y in training]
    return fitted, realized


def train_rollout(levels, paired):
    fits = []
    future = None
    for step in reversed(range(3)):
        fitted, realized = fit_step(levels[step], future, step, paired)
        fits.append(fitted)
        if step:
            future = {}
            for path, node in levels[step].items():
                selected = upkeep.actions(node['features'], node['legal'], fitted).argmin(axis=1)
                future[path] = realized[path][np.arange(len(selected)), selected]
    return fits[::-1]


def evaluate(seed, tape, cfg, horizon, immediate, policies, penalties, shifted):
    world = upkeep.weather(seed, tape['batch'], 34500 if shifted else 34400, shifted)
    sensor = upkeep.archived_evidence(seed, tape, cfg[2], shifted)
    outcomes = {key: upkeep.run(world, fit, immediate, 'HORIZON') for key, fit in policies.items()}
    outcomes.update({key: upkeep.run(world, horizon, immediate, key, penalties.get(key, 0.))
                     for key in (*CONTROLS, 'HINDSIGHT')})
    summary, spent, archive = {}, {}, {}
    for key, arm in outcomes.items():
        spent[key] = (arm['action'] != upkeep.WAIT).sum(axis=1)
        if not np.array_equal(spent[key] + arm['unspent'], 1 + world['replenish']):
            raise ValueError('Upkeep spent more than its available ledger')
        if np.any(outcomes['HINDSIGHT']['cost'] @ upkeep.WEIGHT > arm['cost'] @ upkeep.WEIGHT + 1e-10):
            raise ValueError('The exact hindsight loss does not bound the realized policy loss')
        brier, auc = upkeep.detector(tape, cfg, world, arm, sensor)
        summary[key] = {'weighted': float((arm['cost'] @ upkeep.WEIGHT).mean()),
                        'windows': arm['cost'].mean(axis=0).tolist(), 'spent': float(spent[key].mean()),
                        'brier': brier, 'auc': auc}
        archive.update({f'{key}_{name}': array for name, array in arm.items()})
    tests = {}
    for key in CANDIDATES:
        arm = summary[key]
        gain = min(summary[k]['weighted'] - arm['weighted'] for k in CONTROLS)
        terminal = min(summary[k]['windows'][2] - arm['windows'][2] for k in CONTROLS)
        equal = {}
        for rival in CONTROLS:
            use = spent[key] == spent[rival]
            diff = outcomes[rival]['cost'][use] - outcomes[key]['cost'][use]
            equal[rival] = {'rows': int(use.sum()), 'weighted': float((diff @ upkeep.WEIGHT).mean()) if len(diff) else None,
                            'final': float(diff[:, 2].mean()) if len(diff) else None}
        tests[key] = {'gate': bool(gain >= .004 and terminal >= .003), 'weighted_gain': gain,
                      'final_gain': terminal, 'equal_spend': equal}
    return {'arms': summary, 'tests': tests}, archive


def job(row, directory=None):
    torch.set_num_threads(1)
    observed, source = row
    seed = observed['seed']
    cfg, lineage = upkeep.online.references(source)
    if lineage != observed['lineage']:
        raise ValueError('Archived carrier lineage differs')
    files = upkeep.online.scheduled.live.live.continued
    development = files.read_file(source[1][0]['traces']['HEALTHY'])

    def combine(draws):
        worlds = [upkeep.weather(seed, development['batch'], n) for n in draws]
        return {k: np.concatenate([w[k] for w in worlds]) for k in worlds[0]}

    base = combine(range(34100, 34104))
    validation = combine(range(34110, 34112))
    levels = upkeep.tree(base)
    horizon, immediate = upkeep.train(base)
    policies = {key: train_rollout(levels, paired) for key, paired in zip(CANDIDATES, (False, True), strict=True)}
    penalties = {key: upkeep.select_penalty(validation, (horizon, immediate), key) for key in CONTROLS[1:]}
    outcomes, tapes = {}, {}
    for condition, shifted in (('MATCHED', False), ('SHIFTED', True)):
        old = files.read_file(observed['traces'][f'{condition}_ACTIVE'])
        outcomes[condition], values = evaluate(seed, old, cfg, horizon, immediate, policies, penalties, shifted)
        tapes.update({f'{condition}_{key}': value for key, value in values.items()})
    for name, policy in policies.items():
        for step, frame in enumerate(policy):
            tapes.update({f'{name}_{step}_{a}_{k}': v for a, coeff in enumerate(frame) for k, v in coeff.items()})
    result = {'seed': seed, 'lineage': lineage, 'penalties': penalties, 'result': outcomes}
    if directory is not None:
        result['archive'] = files.save_file(directory, seed, 'returns', tapes)
    return result, tapes


def report(runs):
    lines = ['# P6za realized upkeep returns', '', f'Audited {len(runs)} substrates.', '']
    for condition in ('MATCHED', 'SHIFTED'):
        outcomes = [r['result'][condition] for r in runs]
        lines += [f'## {condition}', '', '| Policy | Weighted MSE | Final MSE | Active tokens | Late Brier |',
                  '| --- | ---: | ---: | ---: | ---: |']
        for key in USES:
            rows = [r['arms'][key] for r in outcomes]
            vals = [median(r['weighted'] for r in rows), median(r['windows'][2] for r in rows),
                    median(r['spent'] for r in rows), median(r['brier'] for r in rows)]
            lines.append(f'| {key} | ' + ' | '.join(f'{x:.5f}' for x in vals) + ' |')
        lines.append('')
        for key in CANDIDATES:
            test = [r['tests'][key] for r in outcomes]
            count = sum(r['gate'] for r in test)
            wm = median(r['weighted_gain'] for r in test)
            fm = median(r['final_gain'] for r in test)
            lines += [f'{key} gate {count}/{len(test)}. Paired weighted / final gain {wm:+.5f} / {fm:+.5f}.', '']
    return '\n'.join(lines)


def verify():
    raw = json.loads((OUT / 'raw.json').read_text(encoding='utf-8'))
    if any(sha(p) != h for p, h in (raw['sources'] | raw['provenance']['modules_sha256']).items()):
        raise ValueError('Source hash mismatch')
    for row, saved in zip(upkeep.source_rows(), raw['runs'], strict=True):
        result, tapes = job(row)
        replay = upkeep.online.scheduled.live.live.continued.read_file(saved['archive'])
        if result != {k: v for k, v in saved.items() if k != 'archive'} or not all(
                np.array_equal(v, replay[k]) for k, v in tapes.items()):
            raise ValueError('Realized paths, fits or matched expenditure audit differ')
    if (OUT / 'REPORT.md').read_text(encoding='utf-8') != report(raw['runs']):
        raise ValueError('Report differs')
    print('Replayed realized continuation fits, feasible actions, and spending comparisons')


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('--verify', action='store_true')
    if parser.parse_args().verify:
        verify()
        return
    provenance = record('run_p6za_realized_upkeep_return')
    if not provenance['tracked_tree_clean']:
        raise SystemExit('Commit the design before evaluating')
    directory = OUT / 'artifacts'
    directory.mkdir(parents=True, exist_ok=False)
    with ProcessPoolExecutor(max_workers=4) as pool:
        futures = [pool.submit(job, row, str(directory)) for row in upkeep.source_rows()]
        results = [f.result()[0] for f in futures]
    raw = {'provenance': provenance, 'sources': {p: sha(p) for p in SOURCES}, 'runs': results}
    (OUT / 'raw.json').write_bytes((json.dumps(raw, indent=2) + '\n').encode())
    (OUT / 'REPORT.md').write_bytes(report(results).encode())
    print(report(results))


if __name__ == '__main__':
    main()
