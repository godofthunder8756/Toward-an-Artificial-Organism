"""Learn where to apply a physical upkeep action from the observed outcomes."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
from statistics import median

import numpy as np
import torch

import run_p7e_matched_self_world_disturbance as source
from run_p6w_contextual_witness_correction import predict
from tools.provenance import record
from trackc_swap.monitor_forecast import sha


prior, ledger, model, live = source.prior, source.ledger, source.model, source.live
OUT = Path('p7g_outcome_trained_source_upkeep/discovery')
SOURCES = ('../docs/P7G_OUTCOME_TRAINED_SOURCE_UPKEEP_PROTOCOL.md', 'run_p7g_outcome_trained_source_upkeep.py',
           str(source.OUT / 'raw.json'), *source.SOURCES)
CONTROLS = ('WORLD_ONLY', 'LABEL', 'ANALYTIC')
LANES = ('OUTCOME', *CONTROLS, 'REPLACED', 'FORCE_BODY', 'FORCE_WORLD')
KEEP = source.KEEP


def outcome_features(data, world_only):
    observed = data | {'body_prediction': data['world_prediction']} if world_only else data
    return source.features(observed, 'FULL')


def error(tape, use):
    body = np.square(tape['after_body'][use] - tape['before_shock'][use])
    world = np.square(tape['after_external'][use] - tape['world_target'][use])
    return body, world


def fit(lanes):
    check(lanes)
    body, world = (live.early.concatenate(lanes[k]) for k in ('FORCE_BODY', 'FORCE_WORLD'))
    use = prior.eligible(body)
    context = {k: body[k][use] for k in source.OBSERVED}
    benefit = sum(error(world, use)) - sum(error(body, use))
    fitted = {k: live.prior.fit(outcome_features(context, k == 'WORLD_ONLY'), benefit[:, None])
              for k in ('OUTCOME', 'WORLD_ONLY')}
    labels = body['internal'][use]
    fitted['LABEL'] = source.coherent.fit(source.features(context, 'FULL'), np.full(len(labels), .5), labels, np.ones(len(labels)))
    return fitted


def policies(fit=None):
    original = {'ANALYTIC': source.live_test.analytic, 'FORCE_BODY': lambda x: True, 'FORCE_WORLD': lambda x: False}
    if fit is None:
        return original

    def choose(data, head, world_only):
        return predict(outcome_features(data, world_only), fit[head]).ravel() > 0.

    return original | {'OUTCOME': lambda x: choose(x, 'OUTCOME', False),
                       'WORLD_ONLY': lambda x: choose(x, 'WORLD_ONLY', True),
                       'REPLACED': lambda x: choose(x, 'OUTCOME', True),
                       'LABEL': source.policies({'FULL': fit['LABEL']})['FULL']}


def check(lanes):
    source.check(lanes)
    for i, (body, world) in enumerate(zip(lanes['FORCE_BODY'], lanes['FORCE_WORLD'], strict=True)):
        use = prior.eligible(body)
        if not np.array_equal(body['repaired_body'], use) or world['repaired_body'].any():
            raise ValueError('A forced action did not reach its registered physical coordinate')
        for k, arms in lanes.items():
            tape = arms[i]
            paid = tape['repaired_body']
            for key in ('after_body', 'after_external'):
                if not np.array_equal(tape[key], np.where(paid, body[key], world[key]), equal_nan=True):
                    raise ValueError(f'{k} does not reproduce its actual forced physical outcome')


def assess(lanes):
    check(lanes)
    combined = {k: live.early.concatenate(v) for k, v in lanes.items()}
    use = prior.eligible(combined['OUTCOME'])
    stats = {}
    for k, tape in combined.items():
        body, world = error(tape, use)
        action = tape['repaired_body'][use]
        stats[k] = {'joint': float((body + world).mean()), 'body': float(body.mean()), 'world': float(world.mean()),
                    'accuracy': float(np.mean(action == tape['internal'][use])), 'body_rate': float(action.mean())}
    full = stats['OUTCOME']
    gain = min(stats[k]['joint'] - full['joint'] for k in CONTROLS)
    harm = max(full[f] - stats[k][f] for k in CONTROLS for f in ('body', 'world'))
    switched = float(np.mean(combined['OUTCOME']['repaired_body'][use] != combined['REPLACED']['repaired_body'][use]))
    replacement = stats['REPLACED']['joint'] - full['joint']
    ceiling = np.minimum(sum(error(combined['FORCE_BODY'], use)), sum(error(combined['FORCE_WORLD'], use))).mean()
    return {'arms': stats, 'gain': gain, 'harm': harm, 'flip': switched, 'replacement_loss': replacement,
            'oracle_room': float(min(stats[k]['joint'] for k in CONTROLS) - ceiling),
            'value_gate': gain >= .001 and harm <= .002, 'causal_gate': switched >= .10 and replacement >= .0005}


def job(bundle, policy, directory=None):
    torch.set_num_threads(1)
    ((configuration, frozen), witness), original = bundle
    seed = frozen['seed']
    cfg, group, detectors, cutoff, lineage = ledger.references(configuration)
    if any(x['seed'] != seed for x in (witness, original, policy)) or any(x['lineage'] != lineage for x in (original, frozen, policy)):
        raise ValueError('The physical outcome fit received a different substrate')
    files = ledger.online.scheduled.live.live.continued
    reads = live.policy_fit(files.read_file(frozen['archive']))
    variance = model.estimate_prior_variance(model.lane(files.read_file(original['archive']), 'MATCHED', '00'))
    args = (seed, cfg, group, detectors, cutoff, reads)
    threshold = policy['threshold']
    fits = fit(source.collect(*args, False, range(5150, 5154), variance, threshold, policies()))
    row = {'seed': seed, 'lineage': lineage, 'result': {}}
    arrays = {f'{k}_{param}': v for k, weights in fits.items() for param, v in weights.items()}
    for law, shifted in (('MATCHED', False), ('SHIFTED', True)):
        lanes = source.collect(*args, shifted, range(5160, 5164), variance, threshold, policies(fits))
        row['result'][law] = assess(lanes)
        arrays.update({f'{law}_{k}_{i}_{f}': tape[f] for k, pair in lanes.items() for i, tape in enumerate(pair) for f in KEEP})
    if directory is not None:
        row['archive'] = files.save_file(directory, seed, 'outcome', arrays)
        print(f'{seed}: outcome-trained body–world actions completed', flush=True)
    return row, arrays


def report(rows):
    lines = ['# P7g outcome-trained source upkeep', '', f'Audited {len(rows)} substrates.', '']
    for law in ('MATCHED', 'SHIFTED'):
        values = [row['result'][law] for row in rows]
        lines += [f'## {law}', '', *(f'{k} {sum(v[k] for v in values)}/{len(rows)}.' for k in ('value_gate', 'causal_gate')), '',
                  '| Arm | Joint MSE | Body MSE | World MSE | Attribution accuracy | Body write rate |',
                  '| --- | ---: | ---: | ---: | ---: | ---: |']
        for k in LANES:
            fields = ('joint', 'body', 'world', 'accuracy', 'body_rate')
            lines.append(f'| {k} | ' + ' | '.join(f'{median(v["arms"][k][m] for v in values):.6f}' for m in fields) + ' |')
        lines += ['', *(f'{k} {median(v[k] for v in values):+.6f}.' for k in
                        ('gain', 'harm', 'flip', 'replacement_loss', 'oracle_room')), '']
    return '\n'.join(lines)


def verify():
    saved = json.loads((OUT / 'raw.json').read_text(encoding='utf-8'))
    if any(sha(p) != h for p, h in (saved['sources'] | saved['provenance']['modules_sha256']).items()):
        raise ValueError('Source hash mismatch')
    read = ledger.online.scheduled.live.live.continued.read_file
    with ProcessPoolExecutor(max_workers=4) as pool:
        jobs = [pool.submit(job, *data) for data in source.inputs()]
        for future, item in zip(jobs, saved['runs'], strict=True):
            actual, arrays = future.result()
            archived = read(item['archive'])
            if actual != {k: v for k, v in item.items() if k != 'archive'} or not all(
                    np.array_equal(v, archived[k], equal_nan=True) for k, v in arrays.items()):
                raise ValueError('Outcome learning or a physical target write did not replay')
    if (OUT / 'REPORT.md').read_text(encoding='utf-8') != report(saved['runs']):
        raise ValueError('Report differs')
    print('Replayed physically targeted action outcomes and the learned decision')


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('--verify', action='store_true')
    if parser.parse_args().verify:
        verify()
        return
    provenance = record('run_p7g_outcome_trained_source_upkeep')
    if not provenance['tracked_tree_clean']:
        raise SystemExit('Commit the design before evaluating')
    destination = OUT / 'artifacts'
    destination.mkdir(parents=True, exist_ok=False)
    with ProcessPoolExecutor(max_workers=4) as pool:
        jobs = [pool.submit(job, *data, str(destination)) for data in source.inputs()]
        rows = [future.result()[0] for future in jobs]
    raw = {'runs': rows, 'provenance': provenance, 'sources': {p: sha(p) for p in SOURCES}}
    (OUT / 'raw.json').write_bytes((json.dumps(raw, indent=2) + '\n').encode())
    (OUT / 'REPORT.md').write_bytes(report(rows).encode())
    print(report(rows))


if __name__ == '__main__':
    main()
