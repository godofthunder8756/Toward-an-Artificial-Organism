"""Route the existing late repair using predicted effects on both consumers."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
from statistics import median

import numpy as np
import torch

import run_p6w_contextual_witness_correction as writing
import run_p6zb_prospective_upkeep as upkeep
from tools.provenance import record
from trackc_swap.monitor_forecast import sha


conditioned, prior = writing.conditioned, writing.prior
joint = writing.legacy.joint
OUT = Path('p6zc_consumer_effect_routing/discovery')
SOURCES = ('../docs/P6ZC_CONSUMER_EFFECT_ROUTING_PROTOCOL.md', 'run_p6zc_consumer_effect_routing.py',
           'test_p6zc_consumer_effect_routing.py', str(upkeep.OUT / 'raw.json'), *writing.SOURCES, *upkeep.SOURCES)
CONTROLS = ('STRATIFIED', 'DENSE', 'DISCREPANCY')
POLICIES = ('PREVIEW', 'PAYOFF_ONLY', *CONTROLS, 'YOKE', 'STAY')


@torch.no_grad()
def preview(tape, config):
    args, _, p, _, _, _ = config
    _, model, basis, _, _, _ = args
    current = torch.from_numpy(tape['current'])
    residual = torch.from_numpy(tape['raw'] - tape['calibration']) - current @ p
    moved = current + residual @ p.T
    q = tape['query']
    rows = np.arange(len(q))

    def heads(h):
        query = model(h, h.new_zeros((len(h), 2)))[0].sigmoid().numpy()[rows, q]
        step = joint.live.streaming.repair_advance(model.carrier.controller.cell, h @ basis.T, 'CARRY')
        body = model.carrier.controller.head(step).numpy()
        return query, body[:, 1] - body[:, 0]

    q0, b0 = heads(current)
    q1, b1 = heads(moved)
    group = 2 * tape['action'] + tape['remeasured']
    features = np.column_stack((residual.numpy(), residual.abs().numpy(), q, tape['score'], np.eye(6)[group],
                                q0, q1, q1 - q0, b0, b1, b1 - b0))
    flip = (q1 > .5).astype(np.int8) - (q0 > .5)
    return features, flip, q0 > .5, q1 > .5


def train(x, flips, target, gains):
    changes = flips != 0
    if not np.any(changes):
        raise ValueError('The development set has no query flips for the conditional fit')
    target_sign = (2 * target[changes].astype(float) - 1.)[:, None]
    return {'DENSE': prior.fit(x, gains), 'SIGN': prior.fit(x[changes], target_sign)}


def estimate(x, flips, fit):
    dense = writing.predict(x, fit['DENSE'])
    sign = writing.predict(x, fit['SIGN'])[:, 0].clip(-1., 1.)
    return np.column_stack((flips * sign, dense[:, 1])), dense


def verified_inputs(arms, config):
    stay, paid, local = (arms[k] for k in ('STAY', 'PAID', 'STRATIFIED'))
    features, flip, q0, q1 = preview(stay, config)
    if not (np.array_equal(q0, stay['answer'] > .5) and np.array_equal(q1, paid['answer'] > .5)):
        raise ValueError('Consumer previews do not match actual query outcomes')
    fields = ('batch', 'current', 'raw', 'calibration', 'residual', 'score', 'work', 'target', 'query', 'history_audit')
    if not (conditioned.recurrent.same(stay, paid, fields) and conditioned.recurrent.same(stay, local, fields)):
        raise ValueError('Live interventions changed pre-repair state')
    spent = local['late_spent']
    if any(not np.array_equal(conditioned.choose(stay[k], paid[k], spent), local[k])
           for k in ('answer', 'payoff', 'choice', 'risk', 'clear', 'live_state')):
        raise ValueError('Live treatment branches are not individually interchangeable')
    gains = joint.paired_gains(stay, paid)
    if not np.array_equal(gains[:, 0], flip * (2 * stay['target'].astype(np.int8) - 1)):
        raise ValueError('Realized query gains violate the preview sign identity')
    return features, flip, gains


def evaluate(seed, arms, config, fit):
    x, flip, gains = verified_inputs(arms, config)
    base, active = (arms[k] for k in ('STAY', 'STRATIFIED'))
    panel, native = base['batch'], active['late_spent']
    prediction, dense = estimate(x, flip, fit)
    rank = {'PREVIEW': prediction.sum(axis=1), 'PAYOFF_ONLY': prediction[:, 1], 'DENSE': dense.sum(axis=1),
            'DISCREPANCY': base['residual'].sum(axis=1)}
    partner = conditioned.uncertainty.swap(seed, panel)
    chosen = conditioned.matched_actions(panel, native, rank, partner)
    q = float(((base['answer'] > .5) != base['target']).mean())
    p = float(base['payoff'].sum(axis=1).mean())
    values = {}
    for key, mask in chosen.items():
        if key != 'STAY' and not np.array_equal(np.bincount(panel, weights=mask), np.bincount(panel, weights=native)):
            raise ValueError('Repair quota differs between active policies')
        dq, dp = gains[mask].sum(axis=0) / len(panel)
        values[key] = {'query': float(q - dq), 'payoff': float(p + dp)}
    best_q = min(values[k]['query'] for k in CONTROLS)
    best_p = max(values[k]['payoff'] for k in CONTROLS)
    frontier = joint.exact_frontier(gains, panel, native)
    allowed = [p + dp / len(panel) for dq, dp in frontier.items() if best_q - (q - dq / len(panel)) >= .005 - 1e-12]
    room = max(allowed) - best_p if allowed else None
    qgain, pgain = best_q - values['PREVIEW']['query'], values['PREVIEW']['payoff'] - best_p
    result = {'values': values, 'query_gain': qgain, 'payoff_gain': pgain, 'exact_payoff_room': room,
              'gate': bool(qgain >= .005 and pgain >= .010), 'query_flip': float(np.mean(flip != 0)),
              'allocation_change': float(np.mean(chosen['PREVIEW'] != chosen['PAYOFF_ONLY']))}
    archive = {'context': x, 'realized': gains, 'query_flip': flip, 'preview': prediction, 'dense': dense,
               'frontier': np.asarray(sorted(frontier.items())), **{f'spent_{k}': v for k, v in chosen.items()}}
    return result, archive


def job(row, directory=None):
    torch.set_num_threads(1)
    seed = row[0]['seed']
    cfg, grouped, readers, threshold, lineage = conditioned.references(row)
    training, valid = conditioned.execute(seed, cfg, grouped, readers, threshold, False, range(4610, 4622))
    if not valid:
        raise ValueError('Development lane failed live work validation')
    x, signs, y = verified_inputs(training, cfg)
    fit = train(x, signs, training['STAY']['target'], y)
    output, archived = {}, {f'{k}_{name}': v for k, model in fit.items() for name, v in model.items()}
    for label, shifted in (('MATCHED', False), ('SHIFTED', True)):
        world, valid = conditioned.execute(seed, cfg, grouped, readers, threshold, shifted, range(4630, 4636))
        if not valid:
            raise ValueError('Evaluation lane failed live work validation')
        output[label], arrays = evaluate(seed, world, cfg, fit)
        archived.update({f'{label}_{k}': v for k, v in arrays.items()})
    result = {'seed': seed, 'lineage': lineage, 'result': output, 'development_flips': int(np.count_nonzero(signs))}
    if directory is not None:
        result['archive'] = conditioned.online.scheduled.live.live.continued.save_file(directory, seed, 'effects', archived)
        print(f'{seed}: consumer routing {output["MATCHED"]["gate"]} / {output["SHIFTED"]["gate"]}', flush=True)
    return result, archived


def report(runs):
    lines = ['# P6zc consumer effect routing', '', f'Audited {len(runs)} substrates.', '']
    for condition in ('MATCHED', 'SHIFTED'):
        rows = [r['result'][condition] for r in runs]
        room = sum(r['exact_payoff_room'] is not None and r['exact_payoff_room'] >= .010 for r in rows)
        lines.extend((f'## {condition}', '', f'Joint gate {sum(r["gate"] for r in rows)}/{len(rows)}. '
                      f'Exact joint room {room}/{len(rows)}.', '', '| Policy | Query error | Original payoff |',
                      '| --- | ---: | ---: |'))
        for k in POLICIES:
            out = [r['values'][k] for r in rows]
            lines.append(f'| {k} | {median(r["query"] for r in out):.3%} | {median(r["payoff"] for r in out):.5f} |')
        lines.append('')
        for k in ('query_gain', 'payoff_gain', 'query_flip', 'allocation_change'):
            lines.append(f'{k} {median(r[k] for r in rows):+.5f}.')
        lines.append('')
    return '\n'.join(lines)


def verify():
    raw = json.loads((OUT / 'raw.json').read_text(encoding='utf-8'))
    if any(sha(p) != h for p, h in (raw['sources'] | raw['provenance']['modules_sha256']).items()):
        raise ValueError('Source hash mismatch')
    read = conditioned.online.scheduled.live.live.continued.read_file
    with ProcessPoolExecutor(max_workers=4) as pool:
        for (value, arrays), expected in zip(pool.map(job, conditioned.source_rows()), raw['runs'], strict=True):
            archive = read(expected['archive'])
            if value != {k: v for k, v in expected.items() if k != 'archive'} or not all(
                    np.array_equal(v, archive[k]) for k, v in arrays.items()):
                raise ValueError('Live outcomes or learned effect estimates do not replay')
    if (OUT / 'REPORT.md').read_text(encoding='utf-8') != report(raw['runs']):
        raise ValueError('Report differs')
    print('Replayed paired live world outcomes, effect predictions and exact allocation frontiers')


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('--verify', action='store_true')
    if parser.parse_args().verify:
        verify()
        return
    provenance = record('run_p6zc_consumer_effect_routing')
    if not provenance['tracked_tree_clean']:
        raise SystemExit('Commit the design before evaluating')
    directory = OUT / 'artifacts'
    directory.mkdir(parents=True, exist_ok=False)
    with ProcessPoolExecutor(max_workers=4) as pool:
        futures = [pool.submit(job, row, str(directory)) for row in conditioned.source_rows()]
        results = [future.result()[0] for future in futures]
    raw = {'provenance': provenance, 'sources': {p: sha(p) for p in SOURCES}, 'runs': results}
    (OUT / 'raw.json').write_bytes((json.dumps(raw, indent=2) + '\n').encode())
    (OUT / 'REPORT.md').write_bytes(report(results).encode())
    print(report(results))


if __name__ == '__main__':
    main()
