"""Estimate one posterior for both first-order answers to the same query."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
from statistics import median

import numpy as np
import torch
from torch.nn import functional as F

import run_p6ze_early_judgment_witness as early
from tools.provenance import record
from trackc_swap.monitor_forecast import SEEDS, sha


memory, ledger = early.memory, early.ledger
OUT = Path('p6zf_coherent_judgment_risk/discovery')
SOURCES = ('../docs/P6ZF_COHERENT_JUDGMENT_RISK_PROTOCOL.md', 'run_p6zf_coherent_judgment_risk.py',
           'test_p6zf_coherent_judgment_risk.py', str(early.OUT / 'raw.json'), *early.SOURCES)
COHERENT = ('LATE', 'FOCUSED_LATE', 'CACHE', 'FOCUSED_CACHE')
ARMS = (*COHERENT, 'INDEPENDENT_LATE', 'INDEPENDENT_ACQUIRED', 'SWAPPED')
CONTROLS = ('FOCUSED_LATE', 'INDEPENDENT_ACQUIRED')


def risks(probability, answer):
    return np.where(answer, 1. - probability[:, None], probability[:, None])


def log_odds(probability):
    return torch.logit(torch.as_tensor(probability, dtype=torch.float64).clamp(.001, .999))


def fit(x, probability, target, weights):
    """Fit an adjustment to the existing query log odds."""
    data = torch.as_tensor(x, dtype=torch.float64)
    center = data.mean(dim=0)
    scale = data.std(dim=0, unbiased=False).clamp_min(.025)
    z = (data - center) / scale
    anchor = log_odds(probability)
    label = torch.as_tensor(target, dtype=torch.float64)
    weight = torch.as_tensor(weights, dtype=torch.float64)
    coefficient = z.new_zeros(z.shape[1], requires_grad=True)
    bias = z.new_zeros((), requires_grad=True)
    optimizer = torch.optim.LBFGS([coefficient, bias], max_iter=80, tolerance_grad=1e-9, line_search_fn='strong_wolfe')

    def closure():
        optimizer.zero_grad()
        score = anchor + z @ coefficient + bias
        loss = F.binary_cross_entropy_with_logits(score, label, weight, reduction='sum') / weight.sum()
        loss = loss + .005 * coefficient.square().sum()
        loss.backward()
        return loss

    optimizer.step(closure)
    return {k: v.detach().numpy() for k, v in {'center': center, 'scale': scale, 'weight': coefficient, 'bias': bias}.items()}


def predict(x, probability, model):
    z = (x - model['center']) / model['scale']
    linear = log_odds(probability).numpy() + z @ model['weight'] + model['bias']
    return 1. / (1. + np.exp(-linear.clip(-50., 50.)))


def focused(stay, paid):
    return (stay['answer'] > .5) != (paid['answer'] > .5)


def noise(seed, shape, stream):
    rng = torch.Generator().manual_seed(seed + stream)
    return .04 * torch.randn(shape, generator=rng)


def train(seed, stay, paid, state):
    data = early.features(stay, paid, state)
    old = early.train(seed, data, stay['target'])
    first, late, _ = data
    with torch.no_grad():
        cache = old['CACHE'].code(first)
    extended = np.column_stack((late.numpy(), (cache + noise(seed, cache.shape, 85580)).numpy()))
    important = focused(stay, paid)
    fitted = {}
    for key in COHERENT:
        features = extended if key.endswith('CACHE') else late.numpy()
        weight = 1. + 4. * important if key.startswith('FOCUSED') else np.ones(len(late))
        fitted[key] = fit(features, stay['answer'], stay['target'], weight)
    return fitted, old


def collect(seed, cfg, grouped, detectors, cutoff, shifted):
    raw = {k: [] for k in ('STAY', 'PAID')}
    states = []
    for off in range(4820, 4824):
        h, healthy = memory.batch(seed, off, cfg, grouped, detectors, cutoff, shifted, 'HEALTHY')
        a, state = early.capture(seed, off, cfg, grouped, detectors, cutoff, shifted, h['current'])
        b, paid = memory.batch(seed, off, cfg, grouped, detectors, cutoff, shifted, 'PAID', h['current'])
        if not (healthy and paid and np.allclose(early.preview(a, cfg), b['answer'], rtol=0., atol=1e-6)):
            raise ValueError('Held live arm failed work or query-branch validation')
        raw['STAY'].append(a)
        raw['PAID'].append(b)
        states.append(state)
    stay, paid = (early.concatenate(raw[k]) for k in ('STAY', 'PAID'))
    return stay, paid, np.concatenate(states)


@torch.no_grad()
def assess(seed, stay, paid, state, fit_models, witnesses, shifted):
    first, late, y = early.features(stay, paid, state)
    errors = y.numpy().astype(bool)
    answer = np.column_stack((stay['answer'] > .5, paid['answer'] > .5))
    conflict = focused(stay, paid)
    strata = 4 * stay['query'] + 2 * stay['remeasured'] + conflict
    swap = ledger.uncertainty.swap(seed, stay['batch'], strata)
    if not np.array_equal(strata[swap], strata) or not np.array_equal(stay['batch'][swap], stay['batch']):
        raise ValueError('Cache swap crossed a causal stratum')
    code = witnesses['CACHE'].code(first)
    noise_read = noise(seed, code.shape, 85585 + shifted)
    features = {k: np.column_stack((late.numpy(), (code + noise_read).numpy()))
                if k.endswith('CACHE') else late.numpy() for k in COHERENT}
    features['SWAPPED'] = np.column_stack((late.numpy(), (code[swap] + noise_read).numpy()))
    probabilities = {k: risks(predict(x, stay['answer'], fit_models['FOCUSED_CACHE' if k == 'SWAPPED' else k]), answer)
                     for k, x in features.items()}
    for k in ('LATE', 'ACQUIRED'):
        net = witnesses[k]
        signal = net.code(first) + (noise_read if k == 'ACQUIRED' else 0.)
        probabilities[f'INDEPENDENT_{k}'] = net.read(late, signal).sigmoid().numpy()
    values, archive = {}, {'conflict': conflict, 'errors': errors, 'swap': swap, 'answer': answer, 'early': state}
    count = int(conflict.sum())
    for key, risk in probabilities.items():
        values[key], decisions = early.decision_metrics(risk, errors, stay['batch'])
        values[key]['on_conflict'] = float(np.square(risk[conflict] - errors[conflict]).mean()) if count else None
        if not key.startswith('INDEPENDENT'):
            np.testing.assert_allclose(risk.sum(axis=1)[conflict], 1., atol=1e-12)
            np.testing.assert_array_equal(risk[:, 0][~conflict], risk[:, 1][~conflict])
        archive.update({f'{key}_risk': risk, f'{key}_choice': decisions})
    active, swapped = (values[k] for k in ('FOCUSED_CACHE', 'SWAPPED'))
    gain = min(values[k]['on_conflict'] - active['on_conflict'] for k in CONTROLS) if count else None
    brier = min(values[k]['brier'] - active['brier'] for k in CONTROLS)
    util = np.min([np.asarray(active['utility']) - values[k]['utility'] for k in CONTROLS], axis=0).tolist()
    flip = archive['FOCUSED_CACHE_choice'] != archive['SWAPPED_choice']
    result = {'arms': values, 'count': count, 'conditional_gain': gain, 'brier_gain': brier, 'utility_gain': util,
              'swap_harm': swapped['on_conflict'] - active['on_conflict'] if count else None,
              'swap_flip': float(flip.mean()), 'swap_flip_conflict': float(flip[conflict].mean()) if count else None,
              'focus_gate': bool(count >= 5 and gain >= .010 and brier >= -.0005),
              'value_gate': bool(min(util) >= .001)}
    return result, archive


def inputs():
    captures = json.loads((early.OUT / 'raw.json').read_text(encoding='utf-8'))['runs']
    if tuple(r['seed'] for r in captures) != SEEDS:
        raise ValueError('Early-state capture archive incomplete')
    return list(zip(early.inputs(), captures, strict=True))


def job(row, directory=None):
    torch.set_num_threads(1)
    (source, held), old = row
    seed = held['seed']
    cfg, grouped, detectors, cutoff, lineage = ledger.references(source)
    if seed != old['seed'] or lineage != old['lineage'] or lineage != held['lineage']:
        raise ValueError('Training carrier lineage differs')
    files = ledger.online.scheduled.live.live.continued
    base = [files.read_file(held['traces'][f'MATCHED_{k}']) for k in ('STAY', 'PAID')]
    state = files.read_file(old['archive'])['MATCHED_earlier_state']
    fit_models, witnesses = train(seed, *base, state)
    results = {}
    archive = {f'{key}_{n}': v for key, fit in fit_models.items() for n, v in fit.items()}
    archive.update({f'WITNESS_{key}_{n}': value.detach().numpy()
                    for key, model in witnesses.items() for n, value in model.state_dict().items()})
    for label, shifted in (('MATCHED', False), ('SHIFTED', True)):
        parts = collect(seed, cfg, grouped, detectors, cutoff, shifted)
        results[label], trace = assess(seed, *parts, fit_models, witnesses, shifted)
        archive.update({f'{label}_{k}': v for k, v in trace.items()})
    block = {'seed': seed, 'lineage': lineage, 'result': results}
    if directory is not None:
        block['archive'] = files.save_file(directory, seed, 'coherent', archive)
        print(f'{seed}: focused reliability {results["MATCHED"]["focus_gate"]} / {results["SHIFTED"]["focus_gate"]}', flush=True)
    return block, archive


def midpoint(rows, key):
    values = [r[key] for r in rows if r[key] is not None]
    return f'{median(values):+.5f}' if values else 'unavailable'


def report(runs):
    lines = ['# P6zf coherent judgment risk', '', f'Audited {len(runs)} substrates.', '']
    for label in ('MATCHED', 'SHIFTED'):
        rows = [r['result'][label] for r in runs]
        lines += [f'## {label}', '', '| Reader | Brier | Brier on disagreement | Mean utility |', '| --- | ---: | ---: | ---: |']
        for key in ARMS:
            v = [r['arms'][key] for r in rows]
            lines.append(f'| {key} | {median(r["brier"] for r in v):.5f} | {midpoint(v, "on_conflict")} '
                         f'| {median(np.mean(r["utility"]) for r in v):.5f} |')
        lines += ['', f'Focus / value gates {sum(r["focus_gate"] for r in rows)}/{len(rows)} / '
                  f'{sum(r["value_gate"] for r in rows)}/{len(rows)}. Median disagreements {median(r["count"] for r in rows)}.']
        for key in ('conditional_gain', 'brier_gain', 'swap_harm', 'swap_flip', 'swap_flip_conflict'):
            lines.append(f'{key} {midpoint(rows, key)}.')
        lines.append('utility_gain ' + ' / '.join(f'{median(r["utility_gain"][j] for r in rows):+.5f}' for j in range(2)) + '.')
        lines.append('')
    return '\n'.join(lines)


def verify():
    raw = json.loads((OUT / 'raw.json').read_text(encoding='utf-8'))
    if any(sha(p) != h for p, h in (raw['sources'] | raw['provenance']['modules_sha256']).items()):
        raise ValueError('Source hash mismatch')
    read = ledger.online.scheduled.live.live.continued.read_file
    with ProcessPoolExecutor(max_workers=4) as pool:
        for (value, arrays), prior in zip(pool.map(job, inputs()), raw['runs'], strict=True):
            previous = read(prior['archive'])
            if value != {k: v for k, v in prior.items() if k != 'archive'} or not all(
                    np.array_equal(v, previous[k]) for k, v in arrays.items()):
                raise ValueError('Live counterfactuals or the coherent risk model change on replay')
    if (OUT / 'REPORT.md').read_text(encoding='utf-8') != report(raw['runs']):
        raise ValueError('Report differs')
    print('Replayed live judgments, coherent target risks and matched causal interventions')


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('--verify', action='store_true')
    if parser.parse_args().verify:
        verify()
        return
    provenance = record('run_p6zf_coherent_judgment_risk')
    if not provenance['tracked_tree_clean']:
        raise SystemExit('Commit the design before evaluating')
    directory = OUT / 'artifacts'
    directory.mkdir(parents=True, exist_ok=False)
    with ProcessPoolExecutor(max_workers=4) as pool:
        jobs = [pool.submit(job, row, str(directory)) for row in inputs()]
        runs = [f.result()[0] for f in jobs]
    raw = {'runs': runs, 'provenance': provenance, 'sources': {p: sha(p) for p in SOURCES}}
    (OUT / 'raw.json').write_bytes((json.dumps(raw, indent=2) + '\n').encode())
    (OUT / 'REPORT.md').write_bytes(report(runs).encode())
    print(report(runs))


if __name__ == '__main__':
    main()
