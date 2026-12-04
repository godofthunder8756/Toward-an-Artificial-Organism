"""Learn correction-specific judgment risks at fixed first-order answers."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import itertools
import json
from pathlib import Path
from statistics import median

import numpy as np
import torch
from torch.nn import functional as F

import run_p6x_paid_maintenance_memory as memory
import run_p6zc_consumer_effect_routing as routing
from tools.provenance import record
from trackc_swap.monitor_forecast import SEEDS, sha


ledger = memory.ledger
OUT = Path('p6zd_judgment_reliability/audit')
SOURCES = ('../docs/P6ZD_JUDGMENT_RELIABILITY_PROTOCOL.md', 'run_p6zd_judgment_reliability.py',
           'test_p6zd_judgment_reliability.py', str(memory.OUT / 'raw.json'), str(routing.OUT / 'raw.json'),
           *memory.SOURCES, *routing.SOURCES)
READERS = ('MARGIN', 'FAULT', 'CONTEXT', 'CONTEXT_SWAP')
SITUATIONS = tuple(itertools.product((.008, .024), (.94, .98)))


def data(stay, paid, decoded):
    keys = ('batch', 'query', 'target', 'raw', 'residual', 'current', 'calibration', 'remeasured', 'score')
    if not ledger.recurrent.same(stay, paid, keys):
        raise ValueError('Correction changed its own input evidence')
    answer = np.column_stack((stay['answer'], paid['answer']))
    margin = np.column_stack((answer, np.abs(answer - .5), stay['query']))
    fault = np.column_stack((margin, stay['score'], stay['residual']))
    action = stay['decoded'] if decoded else stay['action']
    if not np.array_equal(action, stay['action']):
        raise ValueError('The live neural record failed exact decoding')
    group = 2 * action + stay['remeasured']
    errors = (answer > .5) != stay['target'][:, None]
    return margin, fault, group, errors


def design(x):
    return np.column_stack((x, np.square(x)))


def fit(x, y):
    expanded = design(x)
    center, scale = expanded.mean(axis=0), expanded.std(axis=0).clip(.025)
    z = torch.from_numpy((expanded - center) / scale)
    error = torch.as_tensor(y, dtype=z.dtype)
    weights = z.new_zeros((z.shape[1], 2), requires_grad=True)
    rate = error.mean(dim=0).clamp(.001, .999)
    bias = torch.logit(rate).detach().requires_grad_(True)
    optimizer = torch.optim.LBFGS((weights, bias), max_iter=80, line_search_fn='strong_wolfe', tolerance_grad=1e-9)

    def closure():
        optimizer.zero_grad()
        loss = F.binary_cross_entropy_with_logits(z @ weights + bias, error) + .005 * weights.square().sum()
        loss.backward()
        return loss

    optimizer.step(closure)
    return {'center': center, 'scale': scale, 'weights': weights.detach().numpy(), 'bias': bias.detach().numpy()}


def predict(x, model):
    z = (design(x) - model['center']) / model['scale']
    logit = z @ model['weights'] + model['bias']
    return 1. / (1. + np.exp(-logit.clip(-50., 50.)))


def context(fault, group):
    return np.column_stack((fault, np.eye(6)[group]))


def choose(risk, price, safe):
    value = 1. - risk
    value[:, 1] -= price
    return np.column_stack((value, np.full(len(risk), safe))).argmax(axis=1)


def utility(choice, errors, price, safe):
    value = np.column_stack((~errors, np.full(len(errors), safe))).astype(float)
    value[:, 1] -= price
    return value[np.arange(len(value)), choice]


def assess(seed, stay, paid, models):
    margin, fault, groups, errors = data(stay, paid, decoded=True)
    block = 2 * stay['query'] + stay['remeasured']
    donor = ledger.uncertainty.swap(seed, stay['batch'], block)
    if not np.array_equal(stay['batch'][donor], stay['batch']) or not np.array_equal(block[donor], block):
        raise ValueError('Context swap used partners outside the declared strata')
    features = {'MARGIN': margin, 'FAULT': fault, 'CONTEXT': context(fault, groups),
                'CONTEXT_SWAP': context(fault, groups[donor])}
    results, arrays = {}, {}
    for key, x in features.items():
        model = models['CONTEXT'] if key == 'CONTEXT_SWAP' else models[key]
        risk = predict(x, model)
        action = np.column_stack([choose(risk, *setting) for setting in SITUATIONS])
        determined = np.column_stack([utility(a, errors, *s) for a, s in zip(action.T, SITUATIONS, strict=True)])
        certain = []
        for b in np.unique(stay['batch']):
            rows = np.flatnonzero(stay['batch'] == b)
            certain.extend(rows[np.argsort(risk[rows, 0], kind='stable')[:3 * len(rows) // 4]])
        results[key] = {'brier': float(np.square(risk - errors).mean()), 'error_75': float(errors[certain, 0].mean()),
                        'utility': determined.mean(axis=0).tolist(),
                        'action_frequency': [np.bincount(a, minlength=3).tolist() for a in action.T]}
        arrays |= {f'{key}_risk': risk, f'{key}_action': action, f'{key}_utility': determined}
    active = results['CONTEXT']
    other = [results[k] for k in ('MARGIN', 'FAULT')]
    brier = min(r['brier'] - active['brier'] for r in other)
    difference = np.array(active['utility']) - np.array([r['utility'] for r in other])
    gain = difference.reshape(2, 2, 2).mean(axis=-1).min(axis=0).tolist()
    flip = float(np.mean(arrays['CONTEXT_action'] != arrays['CONTEXT_SWAP_action']))
    return {'arms': results, 'brier_gain': brier, 'utility_gain': gain, 'swap_flip': flip,
            'gate': bool(brier >= .0005 and min(gain) >= .001 and flip >= .02)}, arrays | {'errors': errors, 'donor': donor}


def inputs():
    collected = []
    for directory in (ledger.OUT, memory.OUT):
        runs = json.loads((directory / 'raw.json').read_text(encoding='utf-8'))['runs']
        if tuple(r['seed'] for r in runs) != SEEDS or not all(r['valid'] for r in runs):
            raise ValueError('Incomplete live archive')
        collected.append(runs)
    return list(zip(*collected, strict=True))


def job(pair, directory=None):
    torch.set_num_threads(1)
    dev, held = pair
    if dev['lineage'] != held['lineage']:
        raise ValueError('Development and held-out models differ')
    read = ledger.online.scheduled.live.live.continued.read_file
    train = [read(dev['traces'][f'MATCHED_{a}']) for a in ('STAY', 'PAID')]
    m, f, g, y = data(*train, decoded=False)
    models = {key: fit(x, y) for key, x in zip(READERS[:3], (m, f, context(f, g)), strict=True)}
    results, archive = {}, {f'{k}_{n}': v for k, model in models.items() for n, v in model.items()}
    for label in ('MATCHED', 'SHIFTED'):
        tapes = [read(held['traces'][f'{label}_{a}']) for a in ('STAY', 'PAID')]
        results[label], arrays = assess(held['seed'], *tapes, models)
        archive.update({f'{label}_{k}': v for k, v in arrays.items()})
    out = {'seed': held['seed'], 'lineage': held['lineage'], 'result': results}
    if directory is not None:
        out['archive'] = ledger.online.scheduled.live.live.continued.save_file(directory, held['seed'], 'judgment', archive)
    return out, archive


def report(runs):
    lines = ['# P6zd judgment reliability', '', f'Audited {len(runs)} substrates.', '']
    for label in ('MATCHED', 'SHIFTED'):
        rows = [r['result'][label] for r in runs]
        lines += [f'## {label}', '', f'Full gate {sum(r["gate"] for r in rows)}/{len(rows)}.', '',
                  '| Reliability reader | Brier | Error at 75% acceptance | Utility across costs and fallback values |',
                  '| --- | ---: | ---: | ---: |']
        for key in READERS:
            v = [r['arms'][key] for r in rows]
            lines.append(f'| {key} | {median(x["brier"] for x in v):.5f} | {median(x["error_75"] for x in v):.3%} '
                         f'| {median(np.mean(x["utility"]) for x in v):.5f} |')
        gain = ' / '.join(f'{median(r["utility_gain"][i] for r in rows):+.5f}' for i in range(2))
        lines += ['', f'Paired Brier gain {median(r["brier_gain"] for r in rows):+.5f}.',
                  f'Low / high price paired utility gain {gain}.', f'Context-swap flips {median(r["swap_flip"] for r in rows):.2%}.', '']
    return '\n'.join(lines)


def verify():
    raw = json.loads((OUT / 'raw.json').read_text(encoding='utf-8'))
    if any(sha(p) != h for p, h in (raw['sources'] | raw['provenance']['modules_sha256']).items()):
        raise ValueError('Source hash mismatch')
    read = ledger.online.scheduled.live.live.continued.read_file
    for pair, expected in zip(inputs(), raw['runs'], strict=True):
        value, arrays = job(pair)
        saved = read(expected['archive'])
        if value != {k: v for k, v in expected.items() if k != 'archive'} or not all(
                np.array_equal(v, saved[k]) for k, v in arrays.items()):
            raise ValueError('Replayed uncertainty and price-dependent choices differ')
    if (OUT / 'REPORT.md').read_text(encoding='utf-8') != report(raw['runs']):
        raise ValueError('Report differs')
    print('Replayed reliability fits, fixed-answer context swaps and priced choices')


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('--verify', action='store_true')
    if parser.parse_args().verify:
        verify()
        return
    provenance = record('run_p6zd_judgment_reliability')
    if not provenance['tracked_tree_clean']:
        raise SystemExit('Commit the design before evaluating')
    directory = OUT / 'artifacts'
    directory.mkdir(parents=True, exist_ok=False)
    with ProcessPoolExecutor(max_workers=4) as pool:
        pending = [pool.submit(job, pair, str(directory)) for pair in inputs()]
        runs = [f.result()[0] for f in pending]
    raw = {'runs': runs, 'provenance': provenance, 'sources': {p: sha(p) for p in SOURCES}}
    (OUT / 'raw.json').write_bytes((json.dumps(raw, indent=2) + '\n').encode())
    (OUT / 'REPORT.md').write_bytes(report(runs).encode())
    print(report(runs))


if __name__ == '__main__':
    main()
