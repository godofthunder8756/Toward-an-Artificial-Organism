"""Compare a causal calibrated planner to P6za policies on independent worlds."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
from statistics import median

import numpy as np
import torch

import prospective_upkeep as prospective
import run_p6za_realized_upkeep_return as returns
from tools.provenance import record
from trackc_swap.monitor_forecast import sha


upkeep = returns.upkeep
OUT = Path('p6zb_prospective_upkeep/audit')
SOURCES = ('../docs/P6ZB_PROSPECTIVE_UPKEEP_PROTOCOL.md', 'prospective_upkeep.py',
           'run_p6zb_prospective_upkeep.py', 'test_p6zb_prospective_upkeep.py', str(returns.OUT / 'raw.json'),
           *returns.SOURCES)
CONTROLS = (*returns.CONTROLS, 'PAIRED_RETURN')
ARMS = (*prospective.MODES, *CONTROLS, 'HINDSIGHT')


def evaluate(seed, tape, cfg, fits, paired, penalties, shifted):
    world = upkeep.weather(seed, tape['batch'], 34700 if shifted else 34600, shifted)
    sensor = upkeep.archived_evidence(seed, tape, cfg[2], shifted)
    outcomes = {k: prospective.run(world, k) for k in prospective.MODES}
    outcomes.update({k: upkeep.run(world, *fits, k, penalties.get(k, 0.))
                     for k in (*returns.CONTROLS, 'HINDSIGHT')})
    outcomes['PAIRED_RETURN'] = upkeep.run(world, paired, fits[1], 'HORIZON')
    bound = outcomes['HINDSIGHT']['cost'] @ upkeep.WEIGHT
    result, trace = {}, {}
    for key in ARMS:
        rows = outcomes[key]
        spent = (rows['action'] != upkeep.WAIT).sum(axis=1)
        if not np.array_equal(spent + rows['unspent'], 1 + world['replenish']):
            raise ValueError('An arm failed token conservation')
        if not np.all((rows['action'] != 2) | world['port']):
            raise ValueError('An arm remeasured through a closed port')
        loss = rows['cost'] @ upkeep.WEIGHT
        if np.any(loss + 1e-10 < bound):
            raise ValueError('A realized path fell below the exact bound')
        brier, auc = upkeep.detector(tape, cfg, world, rows, sensor)
        result[key] = {'weighted': float(loss.mean()), 'windows': rows['cost'].mean(axis=0).tolist(),
                       'spent': float(spent.mean()), 'brier': brier, 'auc': auc}
        trace.update({f'{key}_{name}': value for name, value in rows.items()})
    active = result['PROSPECTIVE']
    gain = min(result[k]['weighted'] - active['weighted'] for k in CONTROLS)
    late = min(result[k]['windows'][2] - active['windows'][2] for k in CONTROLS)
    return {'arms': result, 'weighted_gain': gain, 'late_gain': late, 'gate': bool(gain >= .004 and late >= .003),
            'port_flip': outcomes['PROSPECTIVE']['port_flip'].mean(axis=0).tolist()}, trace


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
    fits = upkeep.train(base)
    paired = returns.train_rollout(upkeep.tree(base), paired=True)
    penalties = {k: upkeep.select_penalty(validation, fits, k) for k in ('GREEDY', 'RESERVE')}
    results, tapes = {}, {}
    for condition, shifted in (('MATCHED', False), ('SHIFTED', True)):
        old = files.read_file(observed['traces'][f'{condition}_ACTIVE'])
        parts, trace = evaluate(seed, old, cfg, fits, paired, penalties, shifted)
        results[condition] = parts
        tapes.update({f'{condition}_{k}': v for k, v in trace.items()})
    summary = {'seed': seed, 'lineage': lineage, 'penalties': penalties, 'result': results}
    if directory is not None:
        summary['archive'] = files.save_file(directory, seed, 'prospective', tapes)
        print(f'{seed}: prospective timing {results["MATCHED"]["gate"]} / {results["SHIFTED"]["gate"]}', flush=True)
    return summary, tapes


def report(runs):
    lines = ['# P6zb prospective upkeep', '', f'Audited {len(runs)} substrates.', '']
    for condition in ('MATCHED', 'SHIFTED'):
        rows = [r['result'][condition] for r in runs]
        lines += [f'## {condition}', '', f'Prospective gate {sum(r["gate"] for r in rows)}/{len(rows)}.', '',
                  '| Policy | Weighted MSE | Final MSE | Active tokens | Late Brier |', '| --- | ---: | ---: | ---: | ---: |']
        for key in ARMS:
            values = [r['arms'][key] for r in rows]
            medians = (median(r['weighted'] for r in values), median(r['windows'][2] for r in values),
                       median(r['spent'] for r in values), median(r['brier'] for r in values))
            lines.append(f'| {key} | ' + ' | '.join(f'{x:.5f}' for x in medians) + ' |')
        gain = ' / '.join(f'{median(r[k] for r in rows):+.5f}' for k in ('weighted_gain', 'late_gain'))
        flips = ' / '.join(f'{median(r["port_flip"][step] for r in rows):.2%}' for step in range(3))
        lines.extend(('', f'Paired weighted / final gain {gain}.', f'Port-history flips by window {flips}.', ''))
    return '\n'.join(lines)


def verify():
    raw = json.loads((OUT / 'raw.json').read_text(encoding='utf-8'))
    if any(sha(p) != h for p, h in (raw['sources'] | raw['provenance']['modules_sha256']).items()):
        raise ValueError('Source hash mismatch')
    read = upkeep.online.scheduled.live.live.continued.read_file
    for row, prior in zip(upkeep.source_rows(), raw['runs'], strict=True):
        result, arrays = job(row)
        saved = read(prior['archive'])
        if result != {k: v for k, v in prior.items() if k != 'archive'} or not all(
                np.array_equal(v, saved[k]) for k, v in arrays.items()):
            raise ValueError('Replay of causal decisions differs')
    if (OUT / 'REPORT.md').read_text(encoding='utf-8') != report(raw['runs']):
        raise ValueError('Report differs')
    print('Replayed prospective beliefs, paired timing paths and sensor readouts')


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('--verify', action='store_true')
    if parser.parse_args().verify:
        verify()
        return
    provenance = record('run_p6zb_prospective_upkeep')
    if not provenance['tracked_tree_clean']:
        raise SystemExit('Commit the design before evaluating')
    directory = OUT / 'artifacts'
    directory.mkdir(parents=True, exist_ok=False)
    with ProcessPoolExecutor(max_workers=4) as pool:
        futures = [pool.submit(job, row, str(directory)) for row in upkeep.source_rows()]
        results = [future.result()[0] for future in futures]
    raw = {'provenance': provenance, 'sources': {p: sha(p) for p in SOURCES}, 'runs': results}
    (OUT / 'raw.json').write_bytes((json.dumps(raw, indent=2) + '\n').encode())
    (OUT / 'REPORT.md').write_bytes(report(results).encode())
    print(report(results))


if __name__ == '__main__':
    main()
